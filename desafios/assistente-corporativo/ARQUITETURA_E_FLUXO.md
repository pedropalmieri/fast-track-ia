# Arquitetura, Desenho do Fluxo e Guia de Indexação

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **README do desafio:** [README.md](README.md)
- **Passo a passo de instalação e testes:** [PASSO_A_PASSO.md](PASSO_A_PASSO.md)

Este documento reúne o desenho completo de como o Assistente Corporativo funciona, como fazer a indexação no banco vetorial ChromaDB passo a passo e o que acontece em cada etapa do projeto.

---

## 1. Como fazer a indexação (passo a passo)

A **indexação** é a etapa que lê os 15 arquivos de texto da política (`chunks/`), transforma cada texto em um vetor numérico (embedding) com o Google Gemini e grava tudo no banco vetorial local **ChromaDB** (`chroma_db/`).

Você precisa rodar a indexação **pelo menos uma vez** antes de fazer perguntas (ou sempre que alterar algum arquivo em `chunks/`).

### Antes de indexar (pré-requisitos)
1. Ambiente virtual ativado e dependências instaladas:
   ```bash
   source .venv/bin/activate
   python -m pip install -r desafios/assistente-corporativo/requirements.txt
   ```
2. Chave `GEMINI_API_KEY` preenchida em `desafios/assistente-corporativo/.env`.

### Forma 1 — Pela linha de comando (recomendada)
Entre na pasta do desafio e execute:

```bash
cd desafios/assistente-corporativo
python main.py --index --reset
```

- `--index`: executa a leitura dos 15 chunks, gera os embeddings e grava no ChromaDB.
- `--reset`: apaga a coleção antiga antes de gravar, garantindo um índice limpo do zero.

Saída esperada no terminal:
```text
Indexação concluída:
  - total_chunks: 15
  - dimensao_embedding: 3072
  - modelo_embedding: gemini-embedding-001
  - colecao: politica_viagens_corporativas
  - pasta_chroma: .../desafios/assistente-corporativo/chroma_db
```

### Forma 2 — Pela API REST (Swagger `/docs` ou Postman — ideal para apresentação)
Com a API rodando (`uvicorn api:app --reload`), abra http://localhost:8000/docs na seção **Indexação** ou use no Postman/`curl`:

```bash
# 1) Ver o estado atual do que já está indexado (lista os chunks 001..015)
curl http://localhost:8000/index/status

# 2) Fazer a indexação (ou reindexação com reset: true) sem usar o terminal
curl -X POST http://localhost:8000/index \
  -H "Content-Type: application/json" \
  -d '{"reset": true}'

# 3) (Opcional) Limpar o índice para demonstrar a indexação do zero
curl -X DELETE http://localhost:8000/index
```

### Forma 3 — Junto com a bateria oficial de testes
```bash
python evaluate.py --reindex
```

### Como confirmar que a indexação deu certo
Rode este comando local (não consome API) para conferir quantos registros estão salvos no ChromaDB e ver um exemplo:

```bash
python -c "from src.config import carregar_config; from src.indexing import abrir_colecao_chroma; col = abrir_colecao_chroma(carregar_config()); print('Total indexado:', col.count()); print(col.get(ids=['006'], include=['documents', 'metadatas']))"
```

---

## 2. Desenho completo do sistema (visão geral)

O projeto tem **dois momentos separados**:
1. **Fluxo de Indexação** (roda uma vez para preparar a base no ChromaDB);
2. **Fluxo de Consulta** (roda toda vez que o colaborador envia uma pergunta).

```mermaid
flowchart TD
    subgraph F1["FASE 1: INDEXAÇÃO (preparação da base)"]
        A1["15 arquivos .txt em chunks/ (texto original sem alteração)"]
        A2["src/indexing.py: extrai chunk_id e titulo do nome do arquivo"]
        A3["Gemini gemini-embedding-001: gera 15 vetores de 3072 dimensões"]
        A4[("ChromaDB local em chroma_db/ (coleção com distância de cosseno)")]
        A1 --> A2 --> A3 --> A4
    end

    subgraph F2["FASE 2: CONSULTA EM TEMPO REAL (LangGraph)"]
        B1["Entrada da pergunta: CLI (main.py), Postman (/ask), Chat React (/) ou evaluate.py"]
        B2["Nó 1 - retrieve (src/retrieval.py): gera embedding da pergunta e busca Top-K no ChromaDB"]
        B3["Nó 2 - rerank (src/retrieval.py): Gemini dá nota 0 a 10 com Pydantic e filtra nota >= 3.0"]
        B4{"Passou algum chunk no filtro?"}
        B5["Nó 3 - generate (src/generation.py): monta contexto com IDs e gera resposta fundamentada"]
        B6["Fallback RF07: devolve resposta padrão de ausência de contexto (sem chamar LLM)"]
        B7["Saída final: resposta clara + lista de fontes (ex.: Chunk 005, Chunk 006)"]

        B1 --> B2 --> B3 --> B4
        B4 -- "Sim (Top-N chunks)" --> B5 --> B7
        B4 -- "Não (0 chunks)" --> B6 --> B7
    end

    A4 -. "Consulta semântica Top-K" .-> B2
```

---

## 3. Fluxo de sequência de uma pergunta

O diagrama abaixo mostra exatamente a troca de informações entre cada componente quando o usuário faz uma pergunta:

```mermaid
sequenceDiagram
    actor Colaborador
    participant Interface as Interface (CLI / API / Chat React)
    participant Grafo as LangGraph (EstadoRAG)
    participant GeminiEmb as Gemini Embedding (gemini-embedding-001)
    participant Chroma as ChromaDB (chroma_db/)
    participant GeminiLLM as Gemini Chat (gemini-3.5-flash-lite)

    Colaborador->>Interface: Envia pergunta
    Interface->>Grafo: consultar_assistente(pergunta, top_k, top_n)

    Note over Grafo: Nó 1: retrieve
    Grafo->>GeminiEmb: embed_query(pergunta)
    GeminiEmb-->>Grafo: Vetor numérico (3072 dimensões)
    Grafo->>Chroma: query(vetor, n_results=Top-K)
    Chroma-->>Grafo: Top-K chunks + metadados + distâncias de cosseno

    Note over Grafo: Nó 2: rerank (RF04)
    Grafo->>GeminiLLM: Avalia Top-K chunks com saída Pydantic (nota 0 a 10)
    GeminiLLM-->>Grafo: Notas + motivos por chunk
    Grafo->>Grafo: Ordena por nota, descarta < 3.0 e limita a Top-N

    Note over Grafo: Nó 3: generate (RF05, RF06, RF07)
    alt Nenhum chunk selecionado (pergunta fora da base)
        Grafo-->>Interface: RESPOSTA_SEM_CONTEXTO (sem chamar LLM)
    else Pelo menos 1 chunk relevante
        Grafo->>GeminiLLM: PROMPT_GERACAO + contexto com IDs + pergunta
        GeminiLLM-->>Grafo: Resposta fundamentada + Fontes
        Grafo-->>Interface: EstadoRAG completo (resposta, fontes, chunks)
    end

    Interface-->>Colaborador: Exibe resposta e fontes utilizadas
```

---

## 4. Como funciona cada etapa em detalhe

### Etapa 1 — Leitura dos documentos (`chunks/` e `src/indexing.py`)
- A pasta `chunks/` guarda 15 arquivos `.txt` (`001_objetivo_e_abrangencia.txt` até `015_responsabilidades_do_colaborador.txt`).
- Como o enunciado pede para **não fazer novo chunking**, o texto dentro de cada arquivo é lido exatamente como veio.
- Os metadados (`chunk_id`, `titulo` e `arquivo`) são extraídos automaticamente do nome do arquivo. Por exemplo, `006_alimentacao.txt` vira `chunk_id="006"` e `titulo="Alimentacao"`.

### Etapa 2 — Geração de embeddings (`gemini-embedding-001`)
- Um embedding é uma lista de números (aqui, **3072 números**) que representa o significado do texto.
- Textos com assuntos parecidos ficam "próximos" nesse espaço numérico, mesmo que usem palavras diferentes (por exemplo, *"quanto posso gastar almoçando"* fica próximo de *"despesas com alimentação"*).
- Usamos o **mesmo modelo** (`gemini-embedding-001`) tanto para indexar os 15 chunks quanto para vetorizar a pergunta do usuário.

### Etapa 3 — Armazenamento no ChromaDB (`chroma_db/`)
- O `PersistentClient` grava a coleção `politica_viagens_corporativas` em disco na pasta `chroma_db/` (ignorada pelo `.gitignore`).
- Configuramos a métrica de distância de cosseno (`hnsw:space: cosine`).
- Usamos `colecao.upsert(ids=...)` passando o `chunk_id` como identificador fixo: assim, se você rodar a indexação novamente, o ChromaDB atualiza os 15 registros sem criar duplicatas.

### Etapa 4 — Busca semântica `Top-K` (`src/retrieval.py` → `buscar_chunks`)
- A pergunta do usuário é transformada em vetor e comparada com os 15 vetores do ChromaDB.
- O banco devolve os `Top-K` trechos mais próximos (padrão `5`, configurável no `.env`, na CLI `--top-k`, na API e no Chat React).
- Como o ChromaDB retorna distância de cosseno (quanto menor, mais parecido), o código converte para similaridade (`1 - distância`) para ficar mais fácil de ler e depurar.

### Etapa 5 — Reranking e filtro de relevância (`src/retrieval.py` → `reordenar_chunks`)
- A busca vetorial sempre devolve `Top-K` resultados, mesmo quando a pergunta não tem nada a ver com a política (como *"Posso levar acompanhante?"*).
- Para resolver isso, o nó `rerank` envia a pergunta + os `Top-K` candidatos para o `gemini-3.5-flash-lite` com validação Pydantic (`ResultadoRerank`), pedindo uma nota de `0` a `10` e um motivo curto para cada trecho.
- Depois o código:
  1. reordena os chunks pela maior nota;
  2. descarta qualquer chunk com nota menor que `RERANK_MIN_SCORE` (`3.0`);
  3. mantém no máximo `RERANK_TOP_N` (`3`) chunks.
- Na pergunta sobre acompanhante, todos os trechos recebem nota baixa e são descartados (`0` chunks selecionados). Na pergunta sobre hospedagem e alimentação, tanto `Chunk 005` quanto `Chunk 006` recebem nota `10.0/10` e seguem juntos para a geração.

### Etapa 6 — Geração fundamentada (`src/generation.py` → `gerar_resposta`)
- **Se `chunks_selecionados` estiver vazio:** retorna imediatamente `RESPOSTA_SEM_CONTEXTO`, avisando que a documentação não tem aquela informação, sem gastar chamada no LLM (**RF07**).
- **Se houver chunks selecionados:** `montar_contexto()` formata os textos identificando cada trecho (`[Chunk 006 - Alimentacao (006_alimentacao.txt)]`) e envia ao Gemini com `PROMPT_GERACAO`, que obriga o modelo a:
  - responder só pelo contexto;
  - não inventar regras;
  - incluir restrições, exceções e aprovações presentes no texto;
  - mostrar cálculos passo a passo (incluindo contagem dia a dia em dias úteis);
  - citar as fontes usadas ao final.

### Etapa 7 — Orquestração com LangGraph (`src/graph.py` → `criar_grafo_rag`)
- O LangGraph gerencia um estado único (`EstadoRAG`) que atravessa os três nós em sequência (`START -> retrieve -> rerank -> generate -> END`).
- Cada nó lê o que precisa do estado e devolve apenas os campos novos que produziu (`chunks_recuperados`, depois `chunks_rerankeados` e `chunks_selecionados`, e por fim `contexto`, `resposta` e `fontes`).

### Etapa 8 — Formas de uso e validação
Com o grafo pronto em `src/graph.py`, o mesmo núcleo atende quatro interfaces sem duplicar lógica:
- **Terminal (`main.py`):** indexação (`--index --reset`), pergunta única (`--ask`) e chat interativo.
- **Avaliação oficial (`evaluate.py`):** roda as 9 perguntas do enunciado e gera `evidencias_testes.md` e `evidencias_testes.json` (**9/9 acertos**).
- **API REST (`api.py`):** rotas `GET /health`, `POST /index`, `POST /ask` e Swagger `/docs` para Postman e integrações.
- **Chat Web em React (`frontend/`):** interface simples servida em `GET /` para conversar pelo navegador e inspecionar os chunks avaliados.
- **Testes automatizados (`tests/`):** **37 testes** `unittest` offline cobrindo todos os módulos e rotas.
