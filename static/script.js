
const arquivo = document.getElementById("arquivo");
const confianca = document.getElementById("confianca");
const mensagem = document.getElementById("mensagem");

let urlOriginal = null;

const materiais = [
    { nome: "Plástico", id: "plastico", cor: "#c0392b" },
    { nome: "Papel", id: "papel", cor: "#2471a3" },
    { nome: "Metal", id: "metal", cor: "#9a7200" },
    { nome: "Vidro", id: "vidro", cor: "#278650" }
];

function ehVideo(file) {
    return file.type.startsWith("video/") ||
        /\.(mp4|avi|mov|mkv|webm)$/i.test(file.name);
}

confianca.addEventListener("input", () => {
    document.getElementById("valorConfianca").textContent =
        confianca.value + "%";
});

arquivo.addEventListener("change", () => {

    const file = arquivo.files[0];

    if (urlOriginal) {
        URL.revokeObjectURL(urlOriginal);
    }

    ["original", "resultado", "videoOriginal",
     "videoResultado", "baixarVideo"].forEach(id => {

        const elemento = document.getElementById(id);

        if (elemento.tagName === "VIDEO") {
            elemento.pause();
            elemento.removeAttribute("src");
            elemento.load();
        }

        elemento.hidden = true;
    });

    document.getElementById("total").textContent = 0;

    materiais.forEach(material => {
        document.getElementById(material.id).textContent = 0;
    });

    atualizarGrafico({});
    atualizarRecomendacoes({});
    mensagem.textContent = "";

    if (!file) return;

    urlOriginal = URL.createObjectURL(file);

    const elemento = document.getElementById(
        ehVideo(file) ? "videoOriginal" : "original"
    );

    elemento.src = urlOriginal;
    elemento.hidden = false;
});

async function analisar() {

    if (!arquivo.files.length) {
        mensagem.textContent = "Selecione um arquivo primeiro.";
        return;
    }

    const file = arquivo.files[0];
    const video = ehVideo(file);
    const botao = document.getElementById("btnAnalisar");

    botao.disabled = true;
    arquivo.disabled = true;
    confianca.disabled = true;

    mensagem.textContent = video
        ? "Processando vídeo... Isso pode levar alguns minutos."
        : "Processando imagem... Aguarde.";

    const dados = new FormData();

    dados.append("arquivo", file);
    dados.append("confianca", confianca.value / 100);

    try {

        const endpoint = video
            ? "/api/video"
            : "/api/detectar";

        const resposta = await fetch(endpoint, {
            method: "POST",
            body: dados
        });

        const resultado = await resposta.json();

        if (!resposta.ok) {
            throw new Error(
                resultado.detail || "Erro na análise."
            );
        }

        if (video) {

            const player = document.getElementById(
                "videoResultado"
            );

            player.src = resultado.video;
            player.hidden = false;
            player.load();

            const link = document.getElementById(
                "baixarVideo"
            );

            link.href = resultado.video;
            link.hidden = false;

        } else {

            const imagem = document.getElementById(
                "resultado"
            );

            imagem.src =
                "data:image/jpeg;base64," + resultado.imagem;

            imagem.hidden = false;
        }

        document.getElementById("total").textContent =
            resultado.total;

        materiais.forEach(material => {

            document.getElementById(material.id).textContent =
                resultado.contagens[material.nome] || 0;
        });

        atualizarGrafico(resultado.percentuais);
        atualizarRecomendacoes(resultado.recomendacoes);

        if (video) {

            mensagem.textContent =
                "Vídeo processado! " +
                resultado.frames + " frames analisados. " +
                resultado.total + " objetos contabilizados.";

        } else {

            mensagem.textContent =
                "Análise concluída! " +
                resultado.total + " objetos identificados.";
        }

        await carregarHistorico();

    } catch (erro) {

        mensagem.textContent = "Erro: " + erro.message;

    } finally {

        botao.disabled = false;
        arquivo.disabled = false;
        confianca.disabled = false;
    }
}

function atualizarGrafico(percentuais) {

    const grafico = document.getElementById("grafico");

    grafico.innerHTML = "";

    materiais.forEach(material => {

        const percentual = percentuais[material.nome] || 0;

        const item = document.createElement("div");
        item.className = "barra-item";

        const titulo = document.createElement("strong");
        titulo.textContent =
            material.nome + ": " + percentual + "%";

        const fundo = document.createElement("div");
        fundo.className = "barra-fundo";

        const barra = document.createElement("div");
        barra.className = "barra";
        barra.style.width = percentual + "%";
        barra.style.backgroundColor = material.cor;

        fundo.appendChild(barra);
        item.appendChild(titulo);
        item.appendChild(fundo);
        grafico.appendChild(item);
    });
}

function atualizarRecomendacoes(recomendacoes) {

    const painel = document.getElementById("recomendacoes");

    painel.innerHTML = "";

    if (!Object.keys(recomendacoes).length) {
        painel.textContent = "Nenhum material identificado.";
        return;
    }

    Object.entries(recomendacoes).forEach(([nome, texto]) => {

        const item = document.createElement("div");

        item.className = "recomendacao";
        item.textContent = nome + ": " + texto;

        painel.appendChild(item);
    });
}

async function carregarHistorico() {

    try {

        const resposta = await fetch("/api/historico");

        if (!resposta.ok) {
            throw new Error("Falha ao consultar histórico");
        }

        const registros = await resposta.json();
        const tabela = document.getElementById("historico");

        tabela.innerHTML = "";

        registros.forEach(registro => {

            const linha = document.createElement("tr");

            const valores = [
                new Date(registro.data).toLocaleString("pt-BR"),
                registro.arquivo,
                registro.total,
                registro.contagens["Plástico"] || 0,
                registro.contagens["Papel"] || 0,
                registro.contagens["Metal"] || 0,
                registro.contagens["Vidro"] || 0
            ];

            valores.forEach(valor => {

                const celula = document.createElement("td");
                celula.textContent = valor;
                linha.appendChild(celula);
            });

            tabela.appendChild(linha);
        });

    } catch (erro) {

        console.error("Erro no histórico:", erro);
    }
}

async function verificarStatus() {

    const status = document.getElementById("status");

    try {

        const resposta = await fetch("/api/status");

        if (!resposta.ok) {
            throw new Error("API indisponível");
        }

        const dados = await resposta.json();

        status.textContent = "● Modelo online";
        status.title = dados.modelo;

    } catch (erro) {

        status.textContent = "● Modelo offline";
        status.style.backgroundColor = "#a93226";
    }
}

document.getElementById("videoResultado")
    .addEventListener("error", () => {

        mensagem.textContent =
            "O navegador não conseguiu reproduzir o vídeo. " +
            "Utilize o botão para baixar o arquivo processado.";
    });

verificarStatus();
carregarHistorico();
