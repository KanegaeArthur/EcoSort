
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from ultralytics import YOLO
from pathlib import Path
from datetime import datetime
import cv2
import numpy as np
import base64
import sqlite3
import json
import threading

BASE = Path(__file__).resolve().parent

app = FastAPI(
    title="EcoSort API",
    description="Sistema inteligente de triagem de residuos",
    version="1.0"
)

# Carregar nosso modelo treinado
MODELO = BASE / "resultados" / "treino_v1" / "weights" / "best.pt"

model = YOLO(str(MODELO))
lock = threading.Lock()

# Configuracoes das classes
CLASSES = {
    0: "Plástico",
    1: "Papel",
    2: "Metal",
    3: "Vidro"
}

CORES = {
    0: (0, 0, 255),
    1: (255, 0, 0),
    2: (0, 215, 255),
    3: (0, 180, 0)
}

RECOMENDACOES = {
    "Plástico": "Lixeira vermelha. Limpar antes do descarte.",
    "Papel": "Lixeira azul. Manter limpo e seco.",
    "Metal": "Lixeira amarela. Separar embalagens metálicas.",
    "Vidro": "Lixeira verde. Proteger materiais quebrados."
}

# Banco de dados
BANCO = BASE / "historico.db"

with sqlite3.connect(BANCO) as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS analises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT,
            arquivo TEXT,
            total INTEGER,
            contagens TEXT
        )
    """)


# Processamento com o modelo treinado
def analisar_imagem(imagem, confianca):

    with lock:
        resultado = model.predict(
            imagem,
            conf=confianca,
            iou=0.30,
            agnostic_nms=True,
            imgsz=640,
            device="cpu",
            verbose=False
        )[0]

    contagens = {nome: 0 for nome in CLASSES.values()}
    deteccoes = []
    for box in resultado.boxes:

        classe = int(box.cls.item())
        score = float(box.conf.item())
        nome = CLASSES[classe]

        x1, y1, x2, y2 = map(
            int, box.xyxy[0].tolist()
        )

        contagens[nome] += 1

        deteccoes.append({
            "classe": nome,
            "confianca": round(score * 100, 2),
            "caixa": [x1, y1, x2, y2]
        })

        # Desenhar caixas com OpenCV
        cor = CORES[classe]

        cv2.rectangle(
            imagem, (x1, y1), (x2, y2), cor, 2
        )

        texto = f"{model.names[classe]} {score:.0%}"

        cv2.putText(
            imagem,
            texto,
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            cor,
            2
        )

    total = sum(contagens.values())

    percentuais = {
        nome: round(qtd / total * 100, 2) if total else 0
        for nome, qtd in contagens.items()
    }

    _, buffer = cv2.imencode(".jpg", imagem)

    imagem_base64 = base64.b64encode(
        buffer.tobytes()
    ).decode("utf-8")

    return {
        "total": total,
        "contagens": contagens,
        "percentuais": percentuais,
        "deteccoes": deteccoes,
        "recomendacoes": {
            nome: RECOMENDACOES[nome]
            for nome, qtd in contagens.items()
            if qtd > 0
        },
        "imagem": imagem_base64
    }


# Endpoint de deteccao
@app.post("/api/detectar")
async def detectar(
    arquivo: UploadFile = File(...),
    confianca: float = Form(0.25)
):

    if not 0.05 <= confianca <= 0.95:
        raise HTTPException(
            status_code=400,
            detail="Confiança inválida."
        )

    conteudo = await arquivo.read()

    imagem = cv2.imdecode(
        np.frombuffer(conteudo, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    if imagem is None:
        raise HTTPException(
            status_code=400,
            detail="Imagem inválida."
        )

    resultado = analisar_imagem(imagem, confianca)

    # Registrar analise no historico
    with sqlite3.connect(BANCO) as conn:
        conn.execute(
            """
            INSERT INTO analises
            (data, arquivo, total, contagens)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                arquivo.filename,
                resultado["total"],
                json.dumps(resultado["contagens"])
            )
        )

    return resultado


# Endpoint para consultar historico
@app.get("/api/historico")
def historico():

    with sqlite3.connect(BANCO) as conn:
        conn.row_factory = sqlite3.Row

        registros = conn.execute(
            "SELECT * FROM analises ORDER BY id DESC LIMIT 50"
        ).fetchall()

    return [
        {
            **dict(registro),
            "contagens": json.loads(registro["contagens"])
        }
        for registro in registros
    ]


# Endpoint para verificar o modelo
@app.get("/api/status")
def status():
    return {
        "status": "online",
        "modelo": "YOLO11n personalizado",
        "classes": list(CLASSES.values()),
        "pesos": "best.pt"
    }


# Interface web
app.mount(
    "/static",
    StaticFiles(directory=str(BASE / "static")),
    name="static"
)


@app.get("/")
def inicio():
    return FileResponse(BASE / "static" / "index.html")



# Processamento de videos
import tempfile
import uuid
import shutil
import imageio_ffmpeg
import subprocess

PASTA_VIDEOS = BASE / "videos_processados"
PASTA_VIDEOS.mkdir(exist_ok=True)

app.mount(
    "/videos",
    StaticFiles(directory=str(PASTA_VIDEOS)),
    name="videos"
)


@app.post("/api/video")
def processar_video(
    arquivo: UploadFile = File(...),
    confianca: float = Form(0.25)
):

    if not 0.05 <= confianca <= 0.95:
        raise HTTPException(
            status_code=400,
            detail="Confiança inválida."
        )

    identificador = uuid.uuid4().hex
    entrada = None
    captura = None
    gravador = None

    nome_saida = identificador + ".mp4"
    saida = PASTA_VIDEOS / nome_saida

    contagens = {
        nome: 0 for nome in CLASSES.values()
    }

    objetos = {}
    frames = 0
    concluido = False

    try:
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".mp4"
        ) as temporario:

            entrada = Path(temporario.name)
            shutil.copyfileobj(
                arquivo.file, temporario
            )

        captura = cv2.VideoCapture(str(entrada))

        if not captura.isOpened():
            raise HTTPException(
                status_code=400,
                detail="Vídeo inválido."
            )

        fps = captura.get(cv2.CAP_PROP_FPS)

        if not np.isfinite(fps) or fps <= 0:
            fps = 25

        largura = int(
            captura.get(cv2.CAP_PROP_FRAME_WIDTH)
        )

        altura = int(
            captura.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

        if largura <= 0 or altura <= 0:
            raise HTTPException(
                status_code=400,
                detail="Resolução inválida."
            )

        escala = min(1, 640 / max(largura, altura))

        largura = max(2, int(largura * escala) // 2 * 2)
        altura = max(2, int(altura * escala) // 2 * 2)

        gravador = cv2.VideoWriter(
            str(saida),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (largura, altura)
        )

        if not gravador.isOpened():
            raise HTTPException(
                status_code=500,
                detail="Não foi possível gerar o vídeo."
            )

        # Modelo independente para cada video
        modelo_video = YOLO(str(MODELO))

        while True:

            sucesso, frame = captura.read()

            if not sucesso:
                break

            frame = cv2.resize(
                frame, (largura, altura)
            )

            resultado = modelo_video.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                conf=confianca,
                iou=0.30,
                agnostic_nms=True,
                imgsz=640,
                device="cpu",
                verbose=False
            )[0]

            for box in resultado.boxes:

                classe = int(box.cls.item())
                score = float(box.conf.item())

                if box.id is None:
                    continue

                objeto_id = int(box.id.item())
                nome = CLASSES[classe]

                # Contabilizar cada ID apenas uma vez
                if objeto_id not in objetos:
                    objetos[objeto_id] = nome
                    contagens[nome] += 1

                x1, y1, x2, y2 = map(
                    int, box.xyxy[0].tolist()
                )

                cor = CORES[classe]

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    cor,
                    2
                )

                texto = (
                    f"ID {objeto_id} "
                    f"{modelo_video.names[classe]} "
                    f"{score:.0%}"
                )

                cv2.putText(
                    frame,
                    texto,
                    (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    cor,
                    2
                )

            total = sum(contagens.values())

            cv2.putText(
                frame,
                f"Total rastreado: {total}",
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            gravador.write(frame)
            frames += 1

        if frames == 0:
            raise HTTPException(
                status_code=400,
                detail="Nenhum frame encontrado."
            )

        concluido = True

    finally:

        if captura is not None:
            captura.release()

        if gravador is not None:
            gravador.release()

        if entrada is not None:
            entrada.unlink(missing_ok=True)

        if not concluido:
            saida.unlink(missing_ok=True)

    # Converter para formato compativel com navegadores
    saida_convertida = PASTA_VIDEOS / (
        identificador + "_h264.mp4"
    )

    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-i", str(saida),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(saida_convertida)
        ],
        check=True,
        capture_output=True
    )

    saida.unlink(missing_ok=True)
    nome_saida = saida_convertida.name

    total = sum(contagens.values())

    percentuais = {
        nome: round(qtd / total * 100, 2)
        if total else 0
        for nome, qtd in contagens.items()
    }

    with sqlite3.connect(BANCO) as conn:

        conn.execute(
            """
            INSERT INTO analises
            (data, arquivo, total, contagens)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(
                    timespec="seconds"
                ),
                arquivo.filename,
                total,
                json.dumps(contagens)
            )
        )

    return {
        "total": total,
        "contagens": contagens,
        "percentuais": percentuais,
        "frames": frames,
        "duracao": round(frames / fps, 2),
        "video": "/videos/" + nome_saida,
        "recomendacoes": {
            nome: RECOMENDACOES[nome]
            for nome, qtd in contagens.items()
            if qtd > 0
        }
    }
