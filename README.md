
# EcoSort — Sistema Inteligente de Triagem de Resíduos

Aplicação de visão computacional para identificação, classificação e contabilização de resíduos recicláveis em imagens e vídeos utilizando YOLO.

## Identificação acadêmica

- Integrante: Arthur Kanegae Lemes
- Disciplina: N188 - Processamento Digital de Imagens
- Instituição: UNITRI
- Projeto: V2

## 1. Objetivo

O EcoSort tem como objetivo auxiliar na triagem de resíduos recicláveis por meio de técnicas de visão computacional e inteligência artificial.

O sistema identifica quatro categorias de materiais:

- Plástico
- Papel
- Metal
- Vidro

Além da detecção, a aplicação apresenta estatísticas, orientações de descarte, rastreamento de objetos em vídeos e histórico de análises.

A proposta possui aplicabilidade em centros de reciclagem, educação ambiental e sistemas automatizados de triagem.

## 2. Modelo utilizado

- Arquitetura: YOLO11
- Modelo base: yolo11n.pt
- Variante: Nano (n)
- Tarefa: Detecção de objetos
- Biblioteca: Ultralytics

A variante Nano foi escolhida por apresentar menor custo computacional, permitindo treinamento em GPU e execução local em computadores sem placa de vídeo dedicada.

O modelo foi treinado com um dataset personalizado, utilizando aprendizado por transferência (Transfer Learning).

## 3. Dataset

O dataset foi adaptado da base pública TACO (Trash Annotations in Context).

Fonte original:

https://github.com/pedropro/TACO

Foram baixadas originalmente 1.500 imagens. Após a preparação e adaptação, o dataset utilizado ficou com 1.316 imagens e 3.059 objetos anotados.

As anotações originais, disponibilizadas no formato COCO/JSON, foram convertidas para o formato YOLO por meio de processamento em Python.

As categorias originais foram agrupadas em quatro classes:

| ID | Classe |
|---|---|
| 0 | Plástico |
| 1 | Papel |
| 2 | Metal |
| 3 | Vidro |

### Divisão do dataset

| Conjunto | Imagens | Proporção aproximada |
|---|---:|---:|
| Treinamento | 921 | 70% |
| Validação | 263 | 20% |
| Teste | 132 | 10% |
| Total | 1316 | 100% |

### Quantidade de objetos por classe

| Classe | Treino | Validação | Teste | Total |
|---|---:|---:|---:|---:|
| Plástico | 1409 | 393 | 208 | 2010 |
| Papel | 210 | 69 | 34 | 313 |
| Metal | 333 | 118 | 31 | 482 |
| Vidro | 178 | 66 | 10 | 254 |
| Total | 2130 | 646 | 283 | 3059 |

### Quantidade de imagens por classe

| Classe | Treino | Validação | Teste |
|---|---:|---:|---:|
| Plástico | 716 | 204 | 108 |
| Papel | 153 | 51 | 21 |
| Metal | 182 | 49 | 20 |
| Vidro | 67 | 20 | 8 |

Uma imagem pode conter objetos de diferentes classes.

As estatísticas completas estão disponíveis em resultados/estatisticas.json.

## 4. Treinamento

O treinamento foi realizado no Google Colab, utilizando uma GPU NVIDIA Tesla T4.

### Configurações

| Parâmetro | Treinamento V1 | Treinamento V2 |
|---|---|---|
| Modelo inicial | YOLO11n | best.pt da V1 |
| Épocas máximas | 30 | 100 |
| Resolução | 640 x 640 | 640 x 640 |
| Batch size | 16 | 16 |
| GPU | Tesla T4 | Tesla T4 |
| Dataset | Personalizado | Sobreamostragem |

No segundo treinamento, foi aplicada uma estratégia de sobreamostragem das imagens contendo classes menos representadas.

O segundo treinamento foi encerrado automaticamente após 51 épocas pelo mecanismo Early Stopping, tendo apresentado seu melhor resultado na época 31.

### Comparação na validação

| Métrica | V1 | V2 |
|---|---:|---:|
| Precision | 37,7% | 25,0% |
| Recall | 23,9% | 28,4% |
| mAP50 | 22,8% | 19,4% |
| mAP50-95 | 16,3% | 13,7% |

O primeiro modelo foi selecionado para a aplicação por apresentar melhores resultados nas métricas mAP50 e mAP50-95.

### Avaliação do modelo selecionado no conjunto de teste

| Métrica | Resultado |
|---|---:|
| Precision | 25,25% |
| Recall | 30,97% |
| mAP50 | 23,67% |
| mAP50-95 | 17,50% |

### Curvas de treinamento

![Resultados do treinamento](resultados/treino_v1/results.png)

### Matriz de confusão

![Matriz de confusão](resultados/treino_v1/confusion_matrix.png)

### Matriz de confusão do teste

![Matriz de confusão do teste](resultados/avaliacao_teste/confusion_matrix.png)

## 5. Funcionalidades

- Upload de imagens.
- Upload de vídeos.
- Detecção de resíduos recicláveis.
- Exibição de caixas delimitadoras.
- Configuração do limite de confiança.
- Rastreamento de objetos com ByteTrack.
- Contagem acumulada por identificador.
- Estatísticas por categoria.
- Distribuição percentual dos materiais.
- Orientações de descarte seletivo.
- Histórico de análises com SQLite.
- Reprodução e download dos vídeos processados.

## 6. Arquitetura da aplicação

A aplicação possui uma interface web própria, separada da lógica de processamento por uma API REST.

```mermaid
flowchart TD
    A[Usuario] <--> B[Interface HTML CSS JavaScript]
    B <-->|HTTP e JSON| C[API FastAPI]
    C --> D[Modelo YOLO11n treinado]
    D --> E[Deteccao de residuos]
    E --> F[OpenCV e ByteTrack]
    F --> G[Contagens e estatisticas]
    G --> C
    C <--> H[Banco SQLite]
    F --> I[FFmpeg H264]
    I --> C
```

O usuário envia uma imagem ou vídeo pela interface.

A API recebe o arquivo e realiza a inferência utilizando o modelo treinado localmente.

Os resultados são devolvidos à interface, que apresenta as detecções, estatísticas e orientações de descarte.

## 7. Endpoints da API

| Método | Rota | Finalidade |
|---|---|---|
| GET | / | Interface principal |
| GET | /api/status | Verificação da disponibilidade do modelo |
| POST | /api/detectar | Processamento de imagens |
| POST | /api/video | Processamento e rastreamento em vídeos |
| GET | /api/historico | Consulta ao histórico de análises |
| GET | /videos/{arquivo} | Acesso ao vídeo processado |
| GET | /docs | Documentação interativa Swagger |

Os endpoints de processamento recebem arquivos e o limite de confiança por meio de multipart/form-data.

Os resultados são retornados em formato JSON, contendo contagens, percentuais e informações sobre os materiais detectados.

## 8. Tecnologias utilizadas

### Back-end

- Python
- FastAPI
- Uvicorn
- Ultralytics YOLO
- PyTorch
- OpenCV
- NumPy
- ByteTrack
- SQLite
- FFmpeg

### Front-end

- HTML5
- CSS3
- JavaScript

### Ferramentas de desenvolvimento

- Visual Studio Code
- Google Colab
- GitHub

## 9. Estrutura do projeto

```text
EcoSort/
├── resultados/
│   ├── avaliacao_teste/
│   ├── treino_v1/
│   │   ├── weights/
│   │   │   └── best.pt
│   │   ├── results.png
│   │   ├── results.csv
│   │   └── confusion_matrix.png
│   ├── data.yaml
│   └── estatisticas.json
├── static/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── .gitignore
├── main.py
├── README.md
└── requirements.txt
```

O banco de dados local e a pasta de vídeos processados são utilizados durante a execução da aplicação.

## 10. Instalação e execução

É necessário possuir Python instalado.

Após baixar o repositório, abra um terminal na pasta principal do projeto.

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

Caso ocorram problemas de permissão no Windows:

```bash
python -m pip install --user -r requirements.txt
```

Inicie o servidor:

```bash
python -m uvicorn main:app --reload
```

Acesse a aplicação:

http://127.0.0.1:8000

Documentação da API:

http://127.0.0.1:8000/docs

A aplicação é executada localmente, sem necessidade de serviços externos de inferência.

## 11. Rastreamento de objetos

O sistema utiliza ByteTrack para acompanhar os objetos detectados ao longo dos frames de um vídeo.

Cada objeto rastreado recebe um identificador.

A lógica implementada registra cada identificador apenas uma vez, reduzindo a contagem repetida de um mesmo objeto durante o processamento.

Caso um objeto perca seu identificador e receba outro, poderá ocorrer uma nova contabilização.

## 12. Pesos do modelo treinado

Os pesos utilizados pela aplicação estão disponíveis em:

[resultados/treino_v1/weights/best.pt](resultados/treino_v1/weights/best.pt)

O arquivo corresponde ao primeiro treinamento realizado com o dataset personalizado.

## 13. Dificuldades e limitações

Durante o desenvolvimento, foram identificadas as seguintes dificuldades:

- Desbalanceamento entre as classes do dataset.
- Dificuldade de reconhecimento de materiais visualmente semelhantes.
- Detecções separadas de componentes de um mesmo resíduo.
- Erros de classificação em imagens e vídeos reais.
- Limitações de acesso gratuito à GPU do Google Colab.
- Custo computacional do processamento de vídeos em CPU.
- Incompatibilidade inicial do codec de vídeo com o navegador.

O problema de reprodução de vídeos foi resolvido por meio da conversão para H.264 utilizando FFmpeg.

O segundo treinamento não apresentou melhoria suficiente nas métricas gerais, portanto foi mantido o primeiro modelo.

O sistema deve ser considerado um protótipo acadêmico, não uma solução industrial validada.

## 14. Melhorias futuras

- Ampliação e balanceamento do dataset.
- Revisão das anotações dos resíduos.
- Inclusão de imagens capturadas em ambientes reais de reciclagem.
- Aprimoramento das métricas de detecção.
- Melhoria da estabilidade do rastreamento.
- Processamento de câmera em tempo real.
- Exportação de relatórios.
- Hospedagem da aplicação na nuvem.

## 15. Referências

- TACO: https://github.com/pedropro/TACO
- Ultralytics: https://docs.ultralytics.com/
- FastAPI: https://fastapi.tiangolo.com/
- OpenCV: https://opencv.org/
- ByteTrack: https://github.com/ifzhang/ByteTrack
- FFmpeg: https://ffmpeg.org/

## 16. Considerações finais

O EcoSort demonstra o ciclo de desenvolvimento de uma aplicação de visão computacional, abrangendo preparação de dados, treinamento, avaliação, inferência, integração com API e desenvolvimento de interface gráfica.

Apesar das limitações de precisão do modelo, o projeto demonstra a aplicação prática das técnicas estudadas na disciplina de Processamento Digital de Imagens.

Projeto desenvolvido para fins acadêmicos.
