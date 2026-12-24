# Como Conectar e Consultar os Bancos de Dados (SQLite e ChromaDB)

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Arquitetura dos dois bancos:** [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md)
- **Script pronto para inspecionar os dois bancos:** [inspecionar_bancos.py](inspecionar_bancos.py)

Este guia mostra de forma direta como abrir, conectar e conferir as inserções feitas tanto no **SQLite** (conversas e mensagens do chat) quanto no **ChromaDB** (chunks e vetores da busca semântica), seja por **código Python**, **terminal** ou **ferramenta visual** (DBeaver, DB Browser for SQLite ou VS Code).

---

## Resumo dos arquivos no disco

Os dois bancos são locais (não precisam de Docker, servidor rodando nem usuário/senha) e ficam dentro de `desafios/assistente-corporativo/`:

| Banco | Onde fica | O que guarda | Quando é criado |
|---|---|---|---|
| **SQLite** | `chat_history.db` | Tabelas `conversas` e `mensagens` (por `conversation_id`) | Na primeira chamada em `/health` ou `/conversations` |
| **ChromaDB** | `chroma_db/` (metadados em `chroma_db/chroma.sqlite3` + vetores HNSW na subpasta UUID) | Os 15 chunks, metadados (`chunk_id`, `titulo`, `arquivo`) e embeddings de `3072` dimensões | Na primeira indexação (`POST /index` ou `python main.py --index --reset`) |

---

## 1. Jeito mais rápido: 1 comando em Python (mostra os 2 bancos)

Criei o script [inspecionar_bancos.py](inspecionar_bancos.py) justamente para conferir tudo em um segundo sem precisar configurar nada:

```bash
cd desafios/assistente-corporativo
source ../../.venv/bin/activate

# Mostra ChromaDB (15 chunks + dimensão + amostra dos vetores) e SQLite (conversas + mensagens)
python inspecionar_bancos.py

# Mostrar só o ChromaDB
python inspecionar_bancos.py --chroma

# Mostrar só o SQLite
python inspecionar_bancos.py --sqlite

# Ver todas as mensagens de uma conversa específica pelo ID
python inspecionar_bancos.py --conversa SEU_CONVERSATION_ID
```

---

## 2. Conectando com ferramenta visual (DBeaver, DB Browser for SQLite ou VS Code)

### A) Abrir o SQLite (`chat_history.db`)

**No DBeaver (gratuito):**
1. Clique em **Nova Conexão** (ícone de tomada) e escolha **SQLite**.
2. Em **Path**, selecione o arquivo:
   `desafios/assistente-corporativo/chat_history.db`
3. Não precisa preencher usuário, senha nem porta. Clique em **Finish**.
4. Expanda `Tables` para ver `conversas` e `mensagens`, ou abra um **SQL Editor** e rode as consultas abaixo.

**No DB Browser for SQLite ou extensão SQLite Viewer (VS Code):**
- Basta abrir direto o arquivo `desafios/assistente-corporativo/chat_history.db` (no VS Code, clique no arquivo após instalar a extensão *SQLite Viewer*).

**Queries SQL prontas para validar o histórico do chat:**

```sql
-- 1) Listar todas as conversas com a contagem de mensagens
SELECT
    c.id AS conversation_id,
    c.usuario,
    c.titulo,
    COUNT(m.id) AS total_mensagens,
    c.criada_em,
    c.atualizada_em
FROM conversas c
LEFT JOIN mensagens m ON m.conversa_id = c.id
GROUP BY c.id
ORDER BY c.atualizada_em DESC;

-- 2) Ver toda a troca de mensagens (pergunta + resposta + fontes) de uma conversa
SELECT
    m.id,
    m.conversa_id,
    m.autor,
    m.conteudo,
    m.fontes_json,
    m.criada_em
FROM mensagens m
ORDER BY m.conversa_id, m.id ASC;
```

---

### B) Abrir os metadados do ChromaDB (`chroma_db/chroma.sqlite3`)

Internamente, o ChromaDB salva **os textos, IDs e metadados** em um arquivo SQLite (`chroma_db/chroma.sqlite3`) e os **vetores numéricos (índice HNSW)** nos arquivos binários da subpasta de UUID dentro de `chroma_db/`.

Por isso, você também consegue abrir `desafios/assistente-corporativo/chroma_db/chroma.sqlite3` no **DBeaver** ou **DB Browser for SQLite** da mesma forma que o SQLite acima e rodar:

```sql
-- 1) Ver as coleções cadastradas no ChromaDB
SELECT id, name FROM collections;

-- 2) Conferir os 15 chunks inseridos (ID, título, arquivo e texto gravado)
SELECT
    e.embedding_id AS chunk_id,
    MAX(CASE WHEN em.key = 'titulo' THEN em.string_value END) AS titulo,
    MAX(CASE WHEN em.key = 'arquivo' THEN em.string_value END) AS arquivo,
    MAX(CASE WHEN em.key = 'chroma:document' THEN em.string_value END) AS texto_chunk
FROM embeddings e
JOIN embedding_metadata em ON em.id = e.id
GROUP BY e.id
ORDER BY e.embedding_id;
```

> **Atenção:** abra `chroma_db/chroma.sqlite3` apenas para **leitura** (SELECT). Nunca faça `UPDATE` ou `DELETE` manual nele para não dessincronizar com os arquivos de vetores HNSW — para alterar ou limpar o ChromaDB, use sempre `POST /index`, `DELETE /index` ou `python main.py --index --reset`.

---

## 3. Consultando pelo terminal (sem instalar ferramenta visual)

### SQLite com o comando nativo `sqlite3` (já vem no macOS e Linux)

```bash
cd desafios/assistente-corporativo

# Listar tabelas
sqlite3 chat_history.db ".tables"

# Ver todas as conversas em formato de tabela
sqlite3 -header -column chat_history.db "SELECT id, usuario, titulo, atualizada_em FROM conversas ORDER BY atualizada_em DESC;"

# Ver as últimas 10 mensagens gravadas
sqlite3 -header -column chat_history.db "SELECT id, conversa_id, autor, substr(conteudo, 1, 70) AS trecho, fontes_json FROM mensagens ORDER BY id DESC LIMIT 10;"
```

### ChromaDB direto em Python (mostrando textos e vetores)

```bash
cd desafios/assistente-corporativo
source ../../.venv/bin/activate

python -c "
import chromadb
client = chromadb.PersistentClient(path='chroma_db')
col = client.get_collection('politica_viagens_corporativas')
print('Total de chunks no ChromaDB:', col.count())
dados = col.get(include=['metadatas', 'documents', 'embeddings'])
for cid, meta, doc, emb in sorted(zip(dados['ids'], dados['metadatas'], dados['documents'], dados['embeddings'])):
    print(f'Chunk {cid} | {meta[\"titulo\"]} | dim={len(emb)} | inicio_vetor={[round(float(x), 4) for x in emb[:3]]}')
"
```

---

## 4. Consultando direto pela API (Swagger / Postman / navegador)

Com a API rodando (`uvicorn api:app --reload`), você também confere os dois bancos sem sair do navegador:

- **Ver o que está no ChromaDB (com texto completo de cada chunk):**
  `GET http://localhost:8000/index/status?incluir_texto=true`
- **Ver as conversas gravadas no SQLite:**
  `GET http://localhost:8000/conversations`
- **Ver todas as mensagens de uma conversa no SQLite:**
  `GET http://localhost:8000/conversations/{conversation_id}`
