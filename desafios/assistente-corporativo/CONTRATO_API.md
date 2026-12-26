# Contrato da API REST e Integração com o Front-end React

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Base URL local:** `http://localhost:8000`
- **Swagger interativo:** `http://localhost:8000/docs`
- **Chat Web (React):** `http://localhost:8000/`
- **Cabeçalho de rastreio em todas as respostas:** `X-Request-ID` (mesmo ID registrado em `logs/assistente.log` e no console do navegador)
- **Guardrails ativos:** limite de `1000` caracteres na pergunta, validação de `conversation_id`, bloqueio de *prompt injection* (`bloqueado_guardrail: true`), proteção contra vazamento de credenciais e tratamento global de erros sem expor stacktrace.

Este documento descreve todas as rotas da API (`api.py`), os formatos de entrada/saída em JSON, a estrutura do banco SQLite (`src/database.py`) e como cada ação no front-end em React (`frontend/app.js`) conversa com o back-end.

---

## 1. Banco de dados local de conversas (SQLite)

As conversas são gravadas localmente em `desafios/assistente-corporativo/chat_history.db` (arquivo ignorado no `.gitignore`). O banco possui duas tabelas simples criadas automaticamente na primeira chamada:

### Tabela `conversas`
| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | `TEXT PRIMARY KEY` | `conversation_id` único gerado (12 caracteres hexadecimais) |
| `usuario` | `TEXT` | Usuário dono da sessão (padrão: `pedropalmieri`) |
| `titulo` | `TEXT` | Começa como `"Nova conversa"` e assume o início da 1ª pergunta automaticamente |
| `criada_em` | `TEXT` | Data/hora de criação (`YYYY-MM-DD HH:MM:SS`) |
| `atualizada_em` | `TEXT` | Data/hora da última interação na conversa |

### Tabela `mensagens`
| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | `INTEGER PRIMARY KEY` | Identificador sequencial da mensagem |
| `conversa_id` | `TEXT` (FK) | Referência para `conversas.id` (`ON DELETE CASCADE`) |
| `autor` | `TEXT` | `"usuario"` ou `"assistente"` |
| `conteudo` | `TEXT` | Texto da pergunta ou da resposta |
| `fontes_json` | `TEXT` | Lista JSON dos chunks citados (ex.: `["006"]`) |
| `chunks_json` | `TEXT` | Lista JSON dos chunks avaliados no reranking (com similaridade e nota) |
| `criada_em` | `TEXT` | Data/hora do envio |

---

## 2. Mapa de integração: Front-end React ↔ API

| Ação no Front-end (`frontend/app.js`) | Rota chamada | O que acontece |
|---|---|---|
| Abrir a página `http://localhost:8000/` | `GET /health` e `GET /conversations` | Carrega o badge de status (chunks + modelo) e preenche a barra lateral com as conversas salvas de `pedropalmieri` |
| Clicar em **"+ Nova conversa"** | `POST /conversations` | Cria um registro novo no SQLite, recebe o `conversation_id`, adiciona no topo da barra lateral e abre o chat limpo |
| Clicar em uma conversa da barra lateral | `GET /conversations/{conversation_id}` | Busca o histórico completo de mensagens daquela conversa e renderiza no chat |
| Enviar pergunta (ou clicar em exemplo) | `POST /conversations/{conversation_id}/messages` | Se não houver conversa ativa, cria uma antes; depois executa o RAG no LangGraph, grava pergunta + resposta no SQLite e atualiza título/contador |
| Clicar no botão **`×`** de uma conversa | `DELETE /conversations/{conversation_id}` | Remove a conversa e suas mensagens do SQLite e atualiza a barra lateral |
| Clicar em **"Qualidade e Busca Vetorial"** | `GET /evaluation/latest` | Abre o modal com o scorecard das 9 perguntas, saúde do índice ChromaDB e o Raio-X salvo de cada pergunta |
| Clicar em **"Simular busca"** (aba Raio-X) | `POST /debug/retrieval` | Executa apenas busca vetorial + reranking ao vivo e desenha as barras de similaridade, notas, variação de posição e corte |

---

## 3. Contrato detalhado das rotas

### 1) `GET /health` — Status da API
Verifica se a API está ativa, qual modelo Gemini está configurado, quantos chunks estão no ChromaDB e quantas conversas existem para `pedropalmieri`.

**Resposta `200 OK`:**
```json
{
  "status": "ok",
  "usuario_padrao": "pedropalmieri",
  "modelo_llm": "gemini-3.5-flash-lite",
  "modelo_embedding": "gemini-embedding-001",
  "colecao": "politica_viagens_corporativas",
  "chunks_indexados": 15,
  "conversas_salvas": 2
}
```

---

### 2) `GET /index/status` — Consultar o estado atual da indexação
Mostra se o ChromaDB já está indexado, se o total bate com os 15 arquivos em `chunks/` e lista os chunks gravados em ordem (`001` a `015`). Aceita o parâmetro opcional `?incluir_texto=true` para trazer o conteúdo inteiro de cada chunk.

**Resposta `200 OK`:**
```json
{
  "indexado": true,
  "sincronizado": true,
  "total_arquivos_chunks": 15,
  "total_chunks_indexados": 15,
  "modelo_embedding": "gemini-embedding-001",
  "colecao": "politica_viagens_corporativas",
  "pasta_chroma": ".../desafios/assistente-corporativo/chroma_db",
  "chunks": [
    {
      "chunk_id": "001",
      "titulo": "Objetivo e abrangencia",
      "arquivo": "001_objetivo_e_abrangencia.txt",
      "tamanho_caracteres": 369,
      "previa": "A Política de Viagens Corporativas estabelece as regras..."
    }
  ]
}
```

---

### 3) `POST /index` — Executar indexação dos chunks no ChromaDB
Lê os 15 arquivos de `chunks/`, gera embeddings com `gemini-embedding-001` e salva no ChromaDB diretamente pela API (sem precisar rodar comando no terminal).

**Request JSON (opcional):**
```json
{
  "reset": true
}
```

**Resposta `200 OK`:**
```json
{
  "status": "ok",
  "total_chunks": 15,
  "dimensao_embedding": 3072,
  "modelo_embedding": "gemini-embedding-001",
  "colecao": "politica_viagens_corporativas",
  "pasta_chroma": ".../desafios/assistente-corporativo/chroma_db"
}
```

---

### 4) `DELETE /index` — Limpar a coleção do ChromaDB
Apaga os registros indexados no ChromaDB (útil em apresentações para mostrar o ciclo completo: `DELETE /index` → `GET /index/status` com `0/15` → `POST /index` → `GET /index/status` com `15/15`).

**Resposta `200 OK`:**
```json
{
  "status": "ok",
  "colecao": "politica_viagens_corporativas",
  "total_chunks_indexados": 0
}
```

---

### 5) `POST /conversations` — Criar uma nova conversa
Cria uma conversa vazia na sessão e devolve o `conversation_id`.

**Request JSON (todos os campos são opcionais):**
```json
{
  "titulo": "Dúvidas sobre hospedagem",
  "usuario": "pedropalmieri"
}
```

**Resposta `201 Created`:**
```json
{
  "conversation_id": "a7895e0e5429",
  "usuario": "pedropalmieri",
  "titulo": "Dúvidas sobre hospedagem",
  "total_mensagens": 0,
  "criada_em": "2026-12-24 15:20:00",
  "atualizada_em": "2026-12-24 15:20:00"
}
```

---

### 6) `GET /conversations` — Listar conversas da sessão
Retorna todas as conversas salvas do usuário (query opcional `?usuario=pedropalmieri`), ordenadas da mais recente para a mais antiga.

**Resposta `200 OK`:**
```json
{
  "usuario": "pedropalmieri",
  "total": 2,
  "conversas": [
    {
      "conversation_id": "a7895e0e5429",
      "usuario": "pedropalmieri",
      "titulo": "Qual o limite de hospedagem?",
      "criada_em": "2026-12-24 15:20:00",
      "atualizada_em": "2026-12-24 15:21:10",
      "total_mensagens": 2
    }
  ]
}
```

---

### 7) `GET /conversations/{conversation_id}` — Consultar histórico de uma conversa
Retorna os metadados da conversa e a lista ordenada de mensagens (do usuário e do assistente).

**Resposta `200 OK`:**
```json
{
  "conversation_id": "a7895e0e5429",
  "usuario": "pedropalmieri",
  "titulo": "Qual o limite de hospedagem?",
  "criada_em": "2026-12-24 15:20:00",
  "atualizada_em": "2026-12-24 15:21:10",
  "total_mensagens": 2,
  "mensagens": [
    {
      "id": 1,
      "autor": "usuario",
      "conteudo": "Qual o limite de hospedagem?",
      "fontes": [],
      "chunks_rerankeados": [],
      "criada_em": "2026-12-24 15:21:10"
    },
    {
      "id": 2,
      "autor": "assistente",
      "conteudo": "O limite de reembolso para hospedagem é de R$ 350,00 por diária... Fontes: Chunk 005",
      "fontes": ["005"],
      "chunks_rerankeados": [
        {
          "chunk_id": "005",
          "titulo": "Hospedagem",
          "arquivo": "005_hospedagem.txt",
          "conteudo": "...",
          "similaridade": 0.89,
          "nota_rerank": 10.0,
          "motivo_rerank": "Responde diretamente ao limite de hospedagem."
        }
      ],
      "criada_em": "2026-12-24 15:21:10"
    }
  ]
}
```

**Erro `404 Not Found`:** quando `conversation_id` não existe.

---

### 8) `POST /conversations/{conversation_id}/messages` — Enviar pergunta em uma conversa
Executa o grafo LangGraph (`retrieve -> rerank -> generate`), grava a pergunta e a resposta no SQLite e devolve o resultado completo.

**Request JSON:**
```json
{
  "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
  "top_k": 5,
  "top_n": 3,
  "usar_rerank": true
}
```
*(Apenas `pergunta` é obrigatório; os demais usam os padrões do `.env`.)*

**Resposta `200 OK`:**
```json
{
  "conversation_id": "a7895e0e5429",
  "titulo": "Qual é o limite diário de reembolso para despesas com...",
  "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
  "resposta": "O limite diário de reembolso para despesas com alimentação é de R$ 120,00...",
  "fontes": ["006"],
  "sugestoes": [
    "Qual é o limite de diária para hospedagem?",
    "Quais despesas não são reembolsáveis?",
    "Como devo comprovar as despesas da viagem?"
  ],
  "mensagem_usuario": { "id": 1, "autor": "usuario", "conteudo": "..." },
  "mensagem_assistente": { "id": 2, "autor": "assistente", "conteudo": "...", "fontes": ["006"] },
  "chunks_recuperados": [ "..." ],
  "chunks_rerankeados": [ "..." ],
  "chunks_selecionados": [ "..." ]
}
```

**Códigos de erro:**
- `400 Bad Request`: pergunta vazia ou chave `GEMINI_API_KEY` inválida.
- `404 Not Found`: `conversation_id` não encontrado.
- `409 Conflict`: ChromaDB ainda vazio (falta rodar `POST /index` ou `main.py --index`).

---

### 9) `DELETE /conversations/{conversation_id}` — Excluir conversa
Apaga a conversa e todas as mensagens vinculadas.

**Resposta `200 OK`:**
```json
{
  "status": "ok",
  "conversation_id": "a7895e0e5429"
}
```

---

### 10) `POST /ask` — Pergunta avulsa (sem histórico)
Mantida para testes rápidos no Postman quando você não precisa salvar histórico em uma conversa. Usa o mesmo Request JSON de `POST /conversations/{conversation_id}/messages` e retorna `pergunta`, `resposta`, `fontes`, `chunks_recuperados`, `chunks_rerankeados` e `chunks_selecionados`.

---

### 11) `GET /evaluation/latest` — Scorecard de qualidade e evolução do RAG
Retorna o diagnóstico ao vivo do índice ChromaDB (incluindo `precisa_reindexar` e `chunks_alterados`), o último scorecard das 9 perguntas (`Recall@K`, `Top-1`, redução de ruído, cobertura de fatos, notas de Fidelidade/Coerência/Completude do Juiz LLM e recomendações automáticas), o resumo de cada pergunta (já incluindo o bloco `raio_x` com busca vetorial vs. reranking) e o histórico de execuções (`historico_avaliacoes.json`). Consumida pelo botão **"Qualidade e Busca Vetorial"** no chat React.

---

### 12) `POST /debug/retrieval` — Raio-X da busca vetorial e ranking (simulação ao vivo)
Executa **apenas** a Etapa 1 (busca semântica no ChromaDB) e a Etapa 2 (reranking com o Gemini), sem gerar texto nem gravar no SQLite. Ideal para demonstrar e validar a busca vetorial no Swagger, no Postman ou na aba **"Raio-X da Busca Vetorial & Ranking"** do front-end React.

**Request JSON:**
```json
{
  "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
  "top_k": 5,
  "top_n": 3,
  "nota_minima": 3.0,
  "usar_rerank": true
}
```
*(Apenas `pergunta` é obrigatório; os demais parâmetros têm valores padrão.)*

**Resposta `200 OK` (resumida):**
```json
{
  "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
  "config": {
    "top_k": 5,
    "top_n": 3,
    "nota_minima": 3.0,
    "usar_rerank": true,
    "modelo_embedding": "gemini-embedding-001",
    "modelo_llm": "gemini-3.5-flash-lite"
  },
  "etapa_1_busca_vetorial": [
    {
      "posicao_vetorial": 1,
      "chunk_id": "006",
      "titulo": "Alimentacao",
      "similaridade": 0.8303,
      "similaridade_pct": 83.0,
      "distancia_cosseno": 0.1697,
      "trecho": "As despesas com alimentação poderão ser reembolsadas até o limite de R$ 120,00..."
    }
  ],
  "etapa_2_reranking": [
    {
      "posicao_rerank": 1,
      "posicao_vetorial": 1,
      "variacao_posicao": 0,
      "chunk_id": "006",
      "titulo": "Alimentacao",
      "similaridade_pct": 83.0,
      "nota_rerank": 10.0,
      "motivo_rerank": "Responde diretamente à pergunta informando o limite diário...",
      "aprovado": true,
      "status_corte": "Aprovado"
    }
  ],
  "resumo_filtro": {
    "usar_rerank": true,
    "nota_minima": 3.0,
    "total_recuperados": 5,
    "total_aprovados": 2,
    "total_descartados": 3,
    "reducao_ruido_pct": 60.0,
    "dispararia_rf07": false
  }
}
```

**Códigos de erro:**
- `400 Bad Request`: pergunta vazia ou chave `GEMINI_API_KEY` inválida.
- `409 Conflict`: ChromaDB vazio (execute `POST /index` antes).

---

## 4. Exemplo rápido de validação no Swagger (`/docs`), Postman ou `curl`

No **Swagger** (`http://localhost:8000/docs`), as rotas ficam organizadas em cinco seções: **Status**, **Indexação**, **Conversas**, **Consultas** e **Qualidade e Testes**. Um roteiro simples para apresentar o experimento:

```bash
# 1) Consultar o que já está indexado no ChromaDB
curl http://localhost:8000/index/status

# 2) (Opcional para demo) Zerar o índice e reindexar pela API
curl -X DELETE http://localhost:8000/index
curl -X POST http://localhost:8000/index -H "Content-Type: application/json" -d '{"reset": true}'

# 3) Criar conversa e guardar o ID
curl -X POST http://localhost:8000/conversations \
  -H "Content-Type: application/json" \
  -d '{}'

# 4) Enviar uma pergunta usando o conversation_id retornado acima
curl -X POST http://localhost:8000/conversations/SEU_CONVERSATION_ID/messages \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Qual o prazo de prestação de contas?", "top_k": 5, "usar_rerank": true}'

# 5) Listar todas as conversas da sessão
curl http://localhost:8000/conversations

# 6) Consultar o histórico salvo daquela conversa
curl http://localhost:8000/conversations/SEU_CONVERSATION_ID
```
