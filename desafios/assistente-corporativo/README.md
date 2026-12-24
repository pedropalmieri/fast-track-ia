# Desafio 2 - Assistente Corporativo (RAG com LangGraph)

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **Enunciado:** [ENUNCIADO.md](ENUNCIADO.md)

Neste desafio da trilha de IA, construí um assistente para responder dúvidas de colaboradores sobre a política fictícia de viagens corporativas e reembolsos. A ideia foi praticar na prática como funciona uma arquitetura **RAG (Retrieval-Augmented Generation)** organizada com **LangGraph**, usando **Google Gemini** e **ChromaDB**.

Procurei manter o código simples e dividido em arquivos pequenos para conseguir entender e testar cada etapa separadamente.

---

## 1. Entendimento do problema

### O que é RAG e como entra neste caso
Um modelo de linguagem (LLM) não conhece as regras internas de uma empresa. Se eu mandar uma pergunta direta sobre o valor da diária de alimentação ou o prazo de devolução de adiantamento, o modelo pode chutar um valor ou inventar uma regra.

Com **RAG**, o fluxo muda: antes de responder, o sistema procura nos arquivos da política os trechos mais parecidos com a pergunta e envia apenas esses trechos junto com a dúvida para o LLM formular a resposta.

### Papel de cada etapa
- **Indexação (`src/indexing.py`):** lê os 15 arquivos da pasta `chunks/` sem mexer no texto original, extrai o ID e o título pelo nome do arquivo (por exemplo, `006_alimentacao.txt`), gera os embeddings e salva tudo no ChromaDB.
- **Recuperação e Reranking (`src/retrieval.py`):** transforma a pergunta em embedding, busca os `Top-K` trechos mais próximos no ChromaDB e depois passa por um **reranking (RF04)**, onde o modelo dá uma nota de 0 a 10 para cada trecho e descarta o que não tem relação com a pergunta.
- **Geração (`src/generation.py`):** monta o texto de contexto com o número de cada chunk e pede ao LLM para responder somente com base nisso. Se não houver contexto suficiente, o assistente avisa que a documentação não traz aquela informação.

### Por que fundamentar na documentação e quais são as limitações
Regras de viagem envolvem valores em reais, prazos em dias úteis e autorizações da diretoria. Uma resposta inventada pode orientar o colaborador errado e gerar problema no reembolso.

As principais limitações desta solução são:
- **Base fechada:** só responde o que está nos 15 chunks. Assuntos fora dessa política (como levar acompanhante ou regras de viagens internacionais) não podem ser respondidos.
- **Índice estático:** se a política mudar, é preciso rodar a indexação novamente para atualizar o ChromaDB.
- **Sem integração com sistemas internos:** o assistente não consulta feriados reais, aprovações de gestor nem o financeiro; ele apenas explica o que está escrito na política.

---

## 2. Escolhas técnicas

- **Embeddings (`gemini-embedding-001`) e LLM (`gemini-3.5-flash-lite`):** escolhi o Google Gemini porque funciona bem em português e usa uma única chave de API (`GEMINI_API_KEY`) para embeddings, reranking e resposta. Usei `temperature=0.0` para deixar as respostas mais consistentes e fiéis ao texto.
- **Banco vetorial (`ChromaDB`):** escolhi o ChromaDB local (`PersistentClient`) por ser leve e gravar em disco sem precisar subir Docker ou servidor externo. Usei distância de cosseno (`cosine`) e o próprio `chunk_id` como identificador, assim rodar a indexação de novo atualiza sem duplicar dados.
- **Reranking (`RF04`):** fiz um reranking simples com saída estruturada (Pydantic), atribuindo nota de 0 a 10 e um motivo curto para cada chunk recuperado. Ele ajuda a manter todos os trechos relevantes quando a pergunta junta dois assuntos (como hospedagem e alimentação) e corta trechos irrelevantes quando a pergunta está fora da base (`RF07`).
- **Orquestração (`LangGraph`):** usei `StateGraph` com um estado compartilhado (`EstadoRAG`) passando por três nós em ordem:
  `START -> retrieve -> rerank -> generate -> END`

---

## 3. Estrutura dos arquivos

```text
desafios/assistente-corporativo/
├── chunks/                  # 15 arquivos .txt originais (sem alteração)
├── src/
│   ├── config.py            # Leitura do .env e validação das configurações
│   ├── schemas.py           # Classe Chunk e modelos Pydantic do reranking
│   ├── indexing.py          # Leitura dos chunks, embeddings e gravação no ChromaDB
│   ├── retrieval.py         # Busca semântica Top-K e reranking por nota (0-10)
│   ├── generation.py        # Montagem do contexto, prompt estrito e chamada ao LLM
│   └── graph.py             # EstadoRAG e fluxo compilado no LangGraph
├── tests/                   # Testes unitários e integrados (unittest)
├── main.py                  # Execução pelo terminal (indexar, perguntar ou chat)
├── evaluate.py              # Roda as 9 perguntas do enunciado e gera relatório
├── .env.example             # Modelo de variáveis de ambiente
├── requirements.txt         # Dependências deste desafio
├── ENUNCIADO.md             # Cópia do enunciado original
└── README.md                # Documentação do projeto
```

---

## 4. Como instalar e configurar

Na raiz do repositório (`fast-track-ia`), ative o ambiente virtual e instale as dependências do desafio:

```bash
source .venv/bin/activate
python -m pip install -r desafios/assistente-corporativo/requirements.txt
```

Crie o arquivo `.env` a partir do modelo e coloque sua chave da API do Google Gemini (gerada em https://aistudio.google.com/apikey):

```bash
cp desafios/assistente-corporativo/.env.example desafios/assistente-corporativo/.env
```

Preencha `GEMINI_API_KEY` dentro de `desafios/assistente-corporativo/.env`. O arquivo `.env` está no `.gitignore` para não subir a chave para o GitHub.

---

## 5. Como rodar

Entre na pasta do desafio:

```bash
cd desafios/assistente-corporativo
```

### Rodar os testes automatizados (não consome API)
```bash
python -m unittest discover -s tests -v
```

### 1) Indexar os 15 chunks no ChromaDB
```bash
python main.py --index --reset
```

### 2) Fazer uma pergunta única (Top-K configurável)
```bash
python main.py --ask "Qual é o limite diário de reembolso para despesas com alimentação?" --top-k 5
```

Para testar sem a etapa de reranking e comparar o comportamento:
```bash
python main.py --ask "Quais são os limites financeiros para hospedagem e alimentação?" --no-rerank
```

### 3) Conversar no modo chat
```bash
python main.py
```

### 4) Rodar as 9 perguntas de avaliação do enunciado
```bash
python evaluate.py --reindex
```

Esse script testa todas as 9 perguntas do enunciado, confere se os chunks esperados foram recuperados e gera os arquivos `evidencias_testes.md` e `evidencias_testes.json`.

---

## 6. Resultados dos testes

Os testes automatizados (`unittest`) passaram **31/31** e a execução real das 9 perguntas oficiais do enunciado (registrada em [evidencias_testes.md](evidencias_testes.md) e [evidencias_testes.json](evidencias_testes.json)) atingiu:

- **Busca semântica Top-K:** 9/9 casos com os chunks esperados recuperados.
- **Reranking e filtro de relevância:** 9/9 casos validados, incluindo:
  - combinação de múltiplos chunks na pergunta 3 (`Chunk 005` e `Chunk 006`, ambos nota `10.0/10`);
  - cálculos derivados da política nas perguntas 2, 5 e 6 (5 dias úteis, R$ 2.800,00 de adiantamento e R$ 600,00 de devolução);
  - bloqueio total na pergunta 7 (acompanhante, fora da base): nenhum chunk passou pelo filtro e o assistente informou ausência de informação sem inventar regra.

---

## 7. O que pratiquei neste desafio

Neste exercício, consegui ver na prática como cada peça do RAG se encaixa: preparar metadados sem mexer nos chunks, gravar e consultar vetores no ChromaDB, usar um reranker para filtrar ruído, controlar o prompt para evitar respostas inventadas e organizar tudo em um grafo do LangGraph. Também adicionei testes com `unittest` para validar cada módulo antes de gastar chamadas reais da API.
