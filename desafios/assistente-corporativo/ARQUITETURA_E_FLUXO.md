# Arquitetura, Desenho do Fluxo, Bancos de Dados e Indexação

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **README do desafio:** [README.md](README.md)
- **Contrato completo da API:** [CONTRATO_API.md](CONTRATO_API.md)
- **Documentação do front-end React:** [frontend/README.md](frontend/README.md)
- **Passo a passo de instalação e testes:** [PASSO_A_PASSO.md](PASSO_A_PASSO.md)

Este documento explica como todas as peças do Assistente Corporativo se conectam de ponta a ponta: os dois bancos de dados usados, o processo de indexação, o fluxo no LangGraph, a API FastAPI e o chat em React.

---

## 1. Os dois bancos de dados do projeto

Neste desafio, usei **dois bancos locais leves**, cada um com uma responsabilidade diferente (ambos ignorados no `.gitignore` para não versionar arquivos binários locais no GitHub):

| Banco | Arquivo / Pasta local | Tecnologia | Para que serve | Módulo responsável |
|---|---|---|---|---|
| **Banco Vetorial** | `chroma_db/` | **ChromaDB** (`PersistentClient`, distância de cosseno) | Guarda os 15 vetores de embedding (3072 dimensões), os textos originais dos chunks e seus metadados (`chunk_id`, `titulo`, `arquivo`) para fazer **busca semântica `Top-K`** | [src/indexing.py](src/indexing.py) e [src/retrieval.py](src/retrieval.py) |
| **Banco de Conversas** | `chat_history.db` | **SQLite** (`sqlite3` nativo do Python) | Guarda o histórico das conversas criadas no chat React ou via Postman, separadas por `conversation_id`, em duas tabelas (`conversas` e `mensagens`) | [src/database.py](src/database.py) |

### Por que separar em dois bancos
- O **ChromaDB** é especializado em buscar textos por significado (similaridade entre vetores numéricos), mas não foi feito para guardar histórico relacional de chats por `conversation_id`.
- O **SQLite** é nativo do Python, simples de consultar e perfeito para gravar linhas de `conversas` e `mensagens` com chave estrangeira (`ON DELETE CASCADE`) sem precisar subir servidor externo.

---

## 2. Como fazer a indexação (passo a passo)

A **indexação** lê os 15 arquivos `.txt` de `chunks/`, gera os embeddings com `gemini-embedding-001` e salva tudo no **ChromaDB** (`chroma_db/`). Você precisa rodar isso pelo menos uma vez antes de consultar (ou sempre que alterar algum chunk).

### Forma 1 — Pelo Swagger (`/docs`) ou Postman (mais visual para apresentação)
Com a API rodando (`uvicorn api:app --reload`), abra http://localhost:8000/docs na seção **Indexação** ou execute via Postman/`curl`:

```bash
# 1) Ver o estado atual do ChromaDB (lista os chunks 001..015 já gravados)
curl http://localhost:8000/index/status

# 2) Indexar ou reindexar todos os 15 chunks pela API
curl -X POST http://localhost:8000/index \
  -H "Content-Type: application/json" \
  -d '{"reset": true}'

# 3) (Opcional para demo) Limpar o ChromaDB para mostrar a indexação do zero
curl -X DELETE http://localhost:8000/index
```

### Forma 2 — Pelo Chat Web em React (`http://localhost:8000/`)
Se o ChromaDB estiver vazio (`0/15 chunks`), aparece o botão **"Indexar base"** no cabeçalho do chat. Clicar nele dispara `POST /index` com `{"reset": true}` e atualiza o selo para `15/15 chunks`.

### Forma 3 — Pela linha de comando (`main.py` ou `evaluate.py`)
```bash
cd desafios/assistente-corporativo
python main.py --index --reset
```
*(Ou `python evaluate.py --reindex` para reindexar e já rodar as 9 perguntas do enunciado.)*

---

## 3. Desenho completo do sistema (ponta a ponta)

```mermaid
flowchart TD
    subgraph F1["FASE 1: INDEXAÇÃO NO BANCO VETORIAL"]
        A1["15 arquivos .txt em chunks/ (texto intacto)"]
        A2["src/indexing.py: extrai chunk_id e titulo"]
        A3["Gemini gemini-embedding-001: vetores de 3072 dimensões"]
        A4[("ChromaDB local (chroma_db/) - busca por cosseno")]
        A1 --> A2 --> A3 --> A4
    end

    subgraph F2["FASE 2: INTERFACES E API FASTAPI"]
        U1["Chat React em GET / (frontend/)"]
        U2["Swagger (/docs) e Postman"]
        U3["CLI (main.py) e Avaliação (evaluate.py)"]
        API["FastAPI (api.py): /health, /index/*, /conversations/*, /ask"]
        SQL[("SQLite local (chat_history.db) - tabelas conversas e mensagens")]

        U1 --> API
        U2 --> API
        API <--> SQL
    end

    subgraph F3["FASE 3: PIPELINE RAG NO LANGGRAPH (src/graph.py)"]
        B1["Nó 1 - retrieve (src/retrieval.py): embedding da pergunta + Top-K no ChromaDB"]
        B2["Nó 2 - rerank (src/retrieval.py): Gemini dá nota 0 a 10 com Pydantic e filtra >= 3.0"]
        B3{"Passou algum chunk no filtro?"}
        B4["Nó 3 - generate (src/generation.py): monta contexto + PROMPT_GERACAO no Gemini"]
        B5["Fallback RF07: resposta guiada fora de escopo com os temas reais indexados"]
        B6["Retorno: resposta fundamentada + fontes + notas de reranking"]

        B1 --> B2 --> B3
        B3 -- "Sim (Top-N chunks)" --> B4 --> B6
        B3 -- "Não (0 chunks)" --> B5 --> B6
    end

    API --> B1
    U3 --> B1
    A4 -. "Consulta Top-K" .-> B1
    B6 -. "Grava histórico na conversa" .-> API
```

---

## 4. Fluxo de sequência de uma conversa completa (Front-end + API + 2 Bancos)

```mermaid
sequenceDiagram
    actor Usuario as Colaborador (pedropalmieri)
    participant Front as Front-end React (/)
    participant API as FastAPI (api.py)
    participant SQLite as SQLite (chat_history.db)
    participant Grafo as LangGraph (EstadoRAG)
    participant Emb as Gemini Embedding
    participant Chroma as ChromaDB (chroma_db/)
    participant LLM as Gemini Chat (gemini-3.5-flash-lite)

    Usuario->>Front: Clica em "+ Nova conversa" ou envia pergunta
    Front->>API: POST /conversations
    API->>SQLite: INSERT INTO conversas (id, usuario, titulo)
    SQLite-->>API: conversation_id criado
    API-->>Front: 201 Created { conversation_id }

    Front->>API: POST /conversations/{id}/messages { pergunta, top_k, usar_rerank }
    API->>SQLite: Valida se conversation_id existe
    API->>Grafo: consultar_assistente(pergunta, config, top_k, usar_rerank)

    Note over Grafo: Nó 1: retrieve
    Grafo->>Emb: embed_query(pergunta)
    Emb-->>Grafo: Vetor (3072 dimensões)
    Grafo->>Chroma: query(vetor, n_results=Top-K)
    Chroma-->>Grafo: Top-K chunks + distâncias de cosseno

    Note over Grafo: Nó 2: rerank (RF04)
    Grafo->>LLM: Avalia Top-K chunks (nota 0 a 10 + motivo)
    LLM-->>Grafo: ResultadoRerank (Pydantic)
    Grafo->>Grafo: Ordena, descarta < 3.0 e limita a Top-N

    Note over Grafo: Nó 3: generate (RF05, RF06, RF07)
    alt 0 chunks selecionados (fora da base)
        Grafo->>LLM: PROMPT_FORA_DO_ESCOPO + títulos reais indexados + mensagem
        LLM-->>Grafo: Resposta natural guiada (ou RESPOSTA_SEM_CONTEXTO em erro)
        Grafo-->>API: Resposta RF07 sem fontes
    else Chunks relevantes selecionados
        Grafo->>LLM: PROMPT_GERACAO + contexto com IDs + pergunta
        LLM-->>Grafo: Resposta fundamentada + Fontes
        Grafo-->>API: EstadoRAG completo
    end

    API->>SQLite: INSERT mensagem do usuário + atualiza título se for a 1ª pergunta
    API->>SQLite: INSERT mensagem do assistente (resposta + fontes + chunks)
    API-->>Front: 200 OK { conversation_id, titulo, resposta, fontes, chunks_rerankeados }
    Front-->>Usuario: Exibe resposta, tags de fontes e rastreio do RAG
```

---

## 5. Explicação de cada etapa do processo

1. **Leitura dos chunks (`src/indexing.py`):** lê `chunks/001_*.txt` a `015_*.txt` mantendo o texto intacto (sem chunking adicional) e extrai `chunk_id` e `titulo` do nome do arquivo.
2. **Embeddings (`gemini-embedding-001`):** converte cada texto em um vetor de 3072 números. O mesmo modelo vetoriza os chunks na indexação e a pergunta na hora da consulta.
3. **Armazenamento vetorial (`ChromaDB`):** salva vetores, textos originais e metadados em `chroma_db/` com distância de cosseno e `upsert` pelo `chunk_id` (evitando duplicatas). Pode ser inspecionado por `GET /index/status` e limpo por `DELETE /index`.
4. **Busca semântica `Top-K` (`src/retrieval.py` → `buscar_chunks`):** busca os `K` trechos mais próximos da pergunta e converte distância de cosseno em similaridade (`1 - distância`).
5. **Reranking e corte de ruído (`src/retrieval.py` → `reordenar_chunks`):** o `gemini-3.5-flash-lite` avalia cada candidato de `0` a `10` com validação Pydantic, reordena pela maior nota, descarta o que fica abaixo de `RERANK_MIN_SCORE` (`3.0`) e mantém no máximo `RERANK_TOP_N` (`3`).
6. **Geração fundamentada (`src/generation.py` → `gerar_resposta`):** se nenhum chunk passar no filtro, aciona `gerar_resposta_fora_escopo()` (**RF07**) usando apenas os títulos reais indexados no ChromaDB para avisar que o assunto não consta na política e direcionar o usuário de forma natural (mantendo `RESPOSTA_SEM_CONTEXTO` como fallback estático em caso de erro). Havendo chunks, monta o contexto identificado por ID e instrui o modelo a responder só pelo texto, incluindo restrições, aprovações, cálculos passo a passo e fontes.
7. **Orquestração (`src/graph.py`):** o LangGraph (`StateGraph`) conecta `START -> retrieve -> rerank -> generate -> END` compartilhando o estado `EstadoRAG`.
8. **Persistência das conversas (`src/database.py`):** ao usar as rotas `/conversations` (via front-end React, Swagger ou Postman), cada chat ganha um `conversation_id` único no SQLite (`chat_history.db`), mantendo histórico independente por conversa.
9. **Interfaces, laboratório visual, inspeção de bancos e testes (`api.py`, `frontend/`, `main.py`, `evaluate.py`, `inspecionar_bancos.py`, `tests/`):** o mesmo núcleo RAG alimenta o chat React (`/`), o painel visual de **Qualidade e Raio-X da Busca Vetorial** (`GET /evaluation/latest` e `POST /debug/retrieval`), a API REST (`/docs`, `/index/*`, `/conversations/*`, `/ask`), a CLI (`main.py`), o inspetor de bancos (`inspecionar_bancos.py`), a bateria das 9 perguntas (`evaluate.py`) e os **59 testes** automatizados (`unittest`). Veja o guia visual de busca vetorial em [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md) e como conectar nos bancos em [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md).
