# Fast Track IA

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Perfil:** Desenvolvedor Sênior Full Stack, evoluindo em Engenharia de Dados e estudando Inteligência Artificial na prática
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **Apresentação do Desafio 2 (em formato de slides + roteiro de demo):** [desafios/assistente-corporativo/APRESENTACAO.md](desafios/assistente-corporativo/APRESENTACAO.md)

Aqui eu organizo meus estudos, checkpoints e desafios da trilha de Inteligência Artificial da Compass UOL. Como já atuo como Desenvolvedor Sênior Full Stack e venho me aprofundando em Engenharia de Dados e IA, fui documentando tudo passo a passo conforme fui aprendendo e testando cada parte.

---

## 1. Visão geral do repositório

| Projeto | Pasta | O que faz | Como executar | Documentação |
|---|---|---|---|---|
| **Checkpoint 01 - Monitoramento da Fauna** | `checkpoints/01-monitoramento-da-fauna/` | Limpa 5.000 registros JSON de câmeras de fauna e gera relatório em Markdown | `python checkpoints/01-monitoramento-da-fauna/analise_fauna.py` | [README](checkpoints/01-monitoramento-da-fauna/README.md) |
| **Desafio 1 - Análise de Crédito (CredAIR)** | `desafios/analise-credito/` | Limpeza, EDA, engenharia de atributos e classificação com Regressão Logística em notebook | `cd desafios/analise-credito && jupyter lab analise_credito.ipynb` | [Enunciado](desafios/analise-credito/README.md) |
| **Desafio 2 - Assistente Corporativo (RAG)** | `desafios/assistente-corporativo/` | Assistente RAG com LangGraph, Gemini, ChromaDB, SQLite, API FastAPI, chat em React, logs, guardrails, painel visual de busca vetorial e 59 testes | `cd desafios/assistente-corporativo && uvicorn api:app --reload` | [README](desafios/assistente-corporativo/README.md) · [Apresentação](desafios/assistente-corporativo/APRESENTACAO.md) |

---

## 2. Estrutura de pastas

```text
fast-track-ia/
├── checkpoints/
│   └── 01-monitoramento-da-fauna/
│       ├── analise_fauna.py                 # Script de limpeza e geração do relatório
│       ├── checkpoint_monitoramento_fauna.md# Enunciado do checkpoint
│       ├── dataset_monitoramento_fauna.json # Base sintética com 5.000 registros
│       ├── relatorio_monitoramento_fauna.md # Relatório final gerado pelo script
│       └── README.md                        # Guia explicativo do checkpoint
├── desafios/
│   ├── analise-credito/
│   │   ├── analise_credito.ipynb            # Notebook completo (EDA + Regressão Logística)
│   │   ├── dataset.csv                      # Base sintética com 5.000 propostas
│   │   └── README.md                        # Enunciado do Desafio 1
│   └── assistente-corporativo/
│       ├── chunks/                          # 15 arquivos .txt da política de viagens
│       ├── src/                             # Módulos do RAG e LangGraph (ver src/README.md)
│       ├── tests/                           # 59 testes automatizados (ver tests/README.md)
│       ├── frontend/                        # Interface web de chat em React com conversas (ver frontend/README.md)
│       ├── api.py                           # API REST com FastAPI (/index/*, /conversations/*, /evaluation/*, /debug/*)
│       ├── main.py                          # CLI: indexação, pergunta única e chat
│       ├── evaluate.py                      # Bateria das 9 perguntas oficiais + scorecard e histórico
│       ├── inspecionar_bancos.py            # Utilitário para consultar ChromaDB e SQLite no terminal
│       ├── evidencias_testes.md             # Relatório das evidências reais (9/9)
│       ├── evidencias_testes.json           # Evidências estruturadas em JSON
│       ├── historico_avaliacoes.json        # Histórico de evolução das rodadas de avaliação
│       ├── APRESENTACAO.md                  # Apresentação completa em slides + roteiro de demo
│       ├── ARQUITETURA_E_FLUXO.md           # Desenho do fluxo, ChromaDB + SQLite e indexação
│       ├── CONSULTANDO_BANCOS.md            # Como conectar e consultar SQLite e ChromaDB (código e ferramenta visual)
│       ├── CONTRATO_API.md                  # Contrato das 12 rotas REST e integração com React
│       ├── QUALIDADE_E_AVALIACAO.md         # Guia visual de busca vetorial, ranking e qualidade do RAG
│       ├── PASSO_A_PASSO.md                 # Guia passo a passo (criação, Gemini, bancos e testes)
│       ├── .env.example                     # Modelo de variáveis de ambiente
│       ├── requirements.txt                 # Dependências específicas do Desafio 2
│       ├── ENUNCIADO.md                     # Enunciado original do Desafio 2
│       └── README.md                        # Documentação completa passo a passo
├── requirements.txt                         # Dependências base (Checkpoint 01 e Desafio 1)
├── .gitignore                               # Ignora .venv, .env, __pycache__, chroma_db/, chat_history.db e logs/
└── README.md                                # Este guia geral do repositório
```

---

## 3. Preparação do ambiente (passo a passo)

### Pré-requisitos
- **Python 3.10 ou superior** (testado em Python 3.13)
- `pip` e `git`

### Passo 1: Clonar e criar o ambiente virtual
Na raiz do repositório:

```bash
git clone https://github.com/pedropalmieri/fast-track-ia.git
cd fast-track-ia
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

### Passo 2: Instalar as dependências
- Para o **Checkpoint 01** e o **Desafio 1** (ciência de dados e Jupyter):
  ```bash
  python -m pip install -r requirements.txt
  ```
- Para o **Desafio 2** (RAG com LangGraph, Google Gemini e ChromaDB):
  ```bash
  python -m pip install -r desafios/assistente-corporativo/requirements.txt
  ```

---

## 4. Como executar cada projeto (passo a passo)

### A) Checkpoint 01 - Monitoramento da Fauna
- **O que faz:** trata os dados brutos de sensores/câmeras (`dataset_monitoramento_fauna.json`) e responde aos 5 desafios no relatório `relatorio_monitoramento_fauna.md`.
- **Quando executar:** quando quiser regenerar o relatório a partir do dataset ou validar alterações no script.
- **Como executar (a partir da raiz):**
  ```bash
  python checkpoints/01-monitoramento-da-fauna/analise_fauna.py
  ```
- Detalhes completos em [checkpoints/01-monitoramento-da-fauna/README.md](checkpoints/01-monitoramento-da-fauna/README.md).

---

### B) Desafio 1 - Análise de Crédito (CredAIR)
- **O que faz:** percorre todas as 8 etapas de um projeto de Machine Learning em `analise_credito.ipynb` - entendimento do problema, limpeza (padronização de UF, remoção de duplicatas, tratamento de idades/tempos inválidos), análise exploratória com gráficos, criação de duas razões derivadas (`renda_sobre_valor` e `valor_por_prazo`), `Pipeline` + `ColumnTransformer` e modelo de Regressão Logística.
- **Quando executar:** quando quiser reproduzir os gráficos, tabelas, matriz de confusão e métricas (acurácia de 73,03% vs. 65,57% da referência; ROC-AUC de 0,7642).
- **Como executar:**
  ```bash
  cd desafios/analise-credito
  jupyter lab analise_credito.ipynb
  ```
  No Jupyter, execute todas as células em ordem (*Run All Cells*). O enunciado está em [desafios/analise-credito/README.md](desafios/analise-credito/README.md).

---

### C) Desafio 2 - Assistente Corporativo (RAG + LangGraph)
- **O que faz:** responde dúvidas em linguagem natural sobre a política interna de viagens corporativas e reembolsos usando embeddings do Google Gemini (`gemini-embedding-001`), banco vetorial local ChromaDB, busca semântica `Top-K`, reranking estruturado (`0–10`) e geração fundamentada (`gemini-3.5-flash-lite`) orquestrada no LangGraph (`START -> retrieve -> rerank -> generate -> END`).
- **Configuração inicial (1ª vez):**
  ```bash
  cp desafios/assistente-corporativo/.env.example desafios/assistente-corporativo/.env
  ```
  Preencha sua `GEMINI_API_KEY` (gerada em https://aistudio.google.com/apikey) dentro de `desafios/assistente-corporativo/.env`. Esse arquivo é ignorado pelo `.gitignore`.
- **O que executar e quando:**
  ```bash
  cd desafios/assistente-corporativo

  # 1) Testes automatizados offline (sempre que mudar o código - 59 testes)
  python -m unittest discover -s tests -v

  # 2) Indexação no ChromaDB (obrigatório na 1ª vez ou se mudar chunks/)
  python main.py --index --reset

  # 3) Pergunta única no terminal (com Top-K configurável)
  python main.py --ask "Qual é o limite diário de reembolso para despesas com alimentação?" --top-k 5

  # 4) Modo chat interativo no terminal
  python main.py

  # 5) Bateria oficial das 9 perguntas do enunciado (atualiza evidencias_testes.md e .json)
  python evaluate.py

  # 6) API REST (Postman / Swagger em /docs) + Chat web em React (http://localhost:8000/)
  uvicorn api:app --reload

  # 7) Conferir inserções nos dois bancos locais (ChromaDB e SQLite) pelo terminal
  python inspecionar_bancos.py
  ```
- **Guias detalhados do Desafio 2:**
  - Apresentação em slides + roteiro de demonstração: [desafios/assistente-corporativo/APRESENTACAO.md](desafios/assistente-corporativo/APRESENTACAO.md)
  - Guia geral e escolhas técnicas: [desafios/assistente-corporativo/README.md](desafios/assistente-corporativo/README.md)
  - Desenho do fluxo, arquitetura e bancos de dados (`ChromaDB` + `SQLite`): [desafios/assistente-corporativo/ARQUITETURA_E_FLUXO.md](desafios/assistente-corporativo/ARQUITETURA_E_FLUXO.md)
  - Como conectar e consultar SQLite e ChromaDB (DBeaver, terminal e Python): [desafios/assistente-corporativo/CONSULTANDO_BANCOS.md](desafios/assistente-corporativo/CONSULTANDO_BANCOS.md)
  - Contrato das 12 rotas REST (`/index/*`, `/conversations/*`, `/evaluation/latest`, `/debug/retrieval`, `/ask`): [desafios/assistente-corporativo/CONTRATO_API.md](desafios/assistente-corporativo/CONTRATO_API.md)
  - Guia visual de busca vetorial, ranking, métricas e evolução do RAG: [desafios/assistente-corporativo/QUALIDADE_E_AVALIACAO.md](desafios/assistente-corporativo/QUALIDADE_E_AVALIACAO.md)
  - Passo a passo completo (criação, bancos, validação do Gemini e testes): [desafios/assistente-corporativo/PASSO_A_PASSO.md](desafios/assistente-corporativo/PASSO_A_PASSO.md)
  - Documentação do front-end em React (`frontend/`): [desafios/assistente-corporativo/frontend/README.md](desafios/assistente-corporativo/frontend/README.md)
  - Módulos em `src/`: [desafios/assistente-corporativo/src/README.md](desafios/assistente-corporativo/src/README.md)
  - Testes automatizados em `tests/`: [desafios/assistente-corporativo/tests/README.md](desafios/assistente-corporativo/tests/README.md)
  - Evidências reais (9/9 acertos): [desafios/assistente-corporativo/evidencias_testes.md](desafios/assistente-corporativo/evidencias_testes.md)
