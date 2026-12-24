# Fast Track IA

Repositório de estudos, checkpoints e desafios da trilha de Inteligência
Artificial da Compass UOL.

## Conteúdo

```text
.
├── checkpoints/
│   └── 01-monitoramento-da-fauna/
│       ├── analise_fauna.py
│       ├── checkpoint_monitoramento_fauna.md
│       ├── dataset_monitoramento_fauna.json
│       └── relatorio_monitoramento_fauna.md
└── desafios/
    ├── analise-credito/
    │   ├── analise_credito.ipynb
    │   ├── dataset.csv
    │   └── README.md
    └── assistente-corporativo/
        ├── chunks/
        ├── src/
        ├── tests/
        ├── main.py
        ├── evaluate.py
        ├── requirements.txt
        └── README.md
```

## Requisitos

- Python 3.9 ou superior
- `pip`

Crie e ative um ambiente virtual na raiz do repositório e instale as
dependências:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

## Análises

### Monitoramento da fauna

Execute a partir da raiz do repositório:

```bash
python checkpoints/01-monitoramento-da-fauna/analise_fauna.py
```

O script lê `dataset_monitoramento_fauna.json` e atualiza
`relatorio_monitoramento_fauna.md` no mesmo diretório.

### Análise de crédito

Inicie o Jupyter no diretório do desafio para que o notebook encontre o dataset
usando o caminho relativo configurado:

```bash
cd desafios/analise-credito
jupyter lab analise_credito.ipynb
```

No Jupyter, execute todas as células em ordem. O contexto, os dados e as etapas
do desafio estão descritos em [desafios/analise-credito/README.md](desafios/analise-credito/README.md).

### Assistente corporativo (RAG + LangGraph)

Instale as dependências do desafio, configure sua `GEMINI_API_KEY` em
`desafios/assistente-corporativo/.env` (a partir do `.env.example`) e execute:

```bash
python -m pip install -r desafios/assistente-corporativo/requirements.txt
cd desafios/assistente-corporativo
python -m unittest discover -s tests -v
python main.py --index --reset
python evaluate.py
```

Os detalhes das escolhas técnicas, do fluxo no LangGraph e dos comandos estão em
[desafios/assistente-corporativo/README.md](desafios/assistente-corporativo/README.md).
