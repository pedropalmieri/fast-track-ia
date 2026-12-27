# Passo a Passo Completo - Desafio 2 (Assistente Corporativo)

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **README principal do desafio:** [README.md](README.md)
- **Desenho do fluxo, arquitetura e bancos de dados:** [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md)
- **Contrato da API REST (`/index`, `/conversations`, `/ask`):** [CONTRATO_API.md](CONTRATO_API.md)
- **Documentação do front-end em React:** [frontend/README.md](frontend/README.md)

Aqui eu documentei, na ordem em que fui construindo e testando o projeto, todas as etapas: criação da estrutura, indexação no ChromaDB, validação da chave e dos modelos do Google Gemini, testes automatizados e validação final das 9 perguntas do enunciado.

---

## Parte 1 - Etapas de criação do projeto

Montei o desafio em partes pequenas, criando e testando um módulo por vez antes de passar para o próximo:

1. **Base documental e ambiente inicial**
   - Copiei os 15 arquivos `.txt` da política para a pasta `chunks/` sem alterar o conteúdo interno (conforme pedido no enunciado).
   - Salvei o enunciado em `ENUNCIADO.md`, criei `requirements.txt` com as dependências do projeto e criei `.env.example` para servir de modelo de configuração.
   - Adicionei `chroma_db/` ao `.gitignore` da raiz (o `.env` já estava ignorado) para não subir banco local nem chave de API para o GitHub.
2. **Configuração e modelos de dados (`src/config.py` e `src/schemas.py`)**
   - `config.py` lê as variáveis de ambiente (`GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`, `RETRIEVAL_TOP_K`, `RERANK_TOP_N`, `RERANK_MIN_SCORE`, `ENABLE_RERANK`, `CHROMA_DIR`) e valida se a chave foi realmente preenchida.
   - `schemas.py` define a classe `Chunk` (para guardar ID, título, arquivo, texto e notas) e os modelos Pydantic `AvaliacaoChunk` e `ResultadoRerank` (para obrigar o reranker a devolver nota entre `0` e `10` com motivo).
3. **Indexação no banco vetorial (`src/indexing.py`)**
   - Lê os 15 arquivos `.txt` em ordem (`001` a `015`), extrai `chunk_id` e `titulo` do nome do arquivo, gera embeddings com `gemini-embedding-001` e salva tudo no ChromaDB local (`chroma_db/`).
4. **Busca semântica `Top-K` (`src/retrieval.py`)**
   - Gera o embedding da pergunta com o mesmo modelo de embedding da indexação, busca os `Top-K` chunks mais próximos por distância de cosseno no ChromaDB e converte a distância em similaridade (`1 - distância`).
5. **Reranking de relevância - RF04 (`src/retrieval.py`)**
   - Envia os `Top-K` candidatos para `gemini-3.5-flash-lite` com saída estruturada (`ResultadoRerank`), ordena pela nota (`0` a `10`) e descarta tudo que ficar abaixo de `RERANK_MIN_SCORE` (`3.0`), limitando a `RERANK_TOP_N` (`3`).
6. **Geração fundamentada - RF05, RF06 e RF07 (`src/generation.py`)**
   - Se nenhum chunk passar no filtro do reranking, aciona `gerar_resposta_fora_escopo()` com a lista real dos temas indexados no ChromaDB para responder de forma natural sem inventar regras (com fallback estático `RESPOSTA_SEM_CONTEXTO` em caso de falha de rede).
   - Se houver chunks válidos, monta o contexto com os IDs (`[Chunk 006 - Alimentacao]`) e pede ao Gemini para responder somente com o texto recebido, incluindo restrições, aprovações, cálculos simples e as fontes ao final.
7. **Orquestração no LangGraph - RF03 (`src/graph.py`)**
   - Conecta os 3 nós no `StateGraph(EstadoRAG)` na ordem `START -> retrieve -> rerank -> generate -> END`.
8. **Interface de terminal e avaliação (`main.py` e `evaluate.py`)**
   - `main.py` permite indexar (`--index --reset`), fazer pergunta única (`--ask`), desligar o reranking (`--no-rerank`) ou conversar em modo chat.
   - `evaluate.py` roda automaticamente as 9 perguntas do enunciado e salva `evidencias_testes.md` e `evidencias_testes.json`.
9. **Testes automatizados (`tests/`)**
   - Criei 12 arquivos de teste com `unittest` (**59 testes** no total) cobrindo todos os módulos, guardrails, métricas de qualidade, banco SQLite, ChromaDB, utilitário de inspeção e todas as 12 rotas da API antes e depois de cada alteração.
10. **Persistência de conversas em SQLite (`src/database.py`)**
    - Criei duas tabelas simples (`conversas` e `mensagens`) em `chat_history.db` para permitir múltiplos chats independentes por `conversation_id`.
11. **API REST, front-end em React, logs, guardrails e qualidade (`api.py`, `frontend/`, `src/guardrails.py`, `src/quality.py`, `inspecionar_bancos.py`)**
    - Criei uma API com FastAPI organizada em 5 seções no Swagger (`/docs`): **Status** (`/health`), **Indexação** (`GET /index/status`, `POST /index`, `DELETE /index`), **Conversas** (`/conversations/*`), **Consultas** (`/ask`) e **Qualidade e Testes** (`GET /evaluation/latest`, `POST /debug/retrieval`), além do chat moderno em React servido em `GET /` com o laboratório visual de busca vetorial.

---

## Parte 2 - Preparação do ambiente e chave do Gemini

### 1) Criar e ativar o ambiente virtual
Na raiz do repositório (`fast-track-ia`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r desafios/assistente-corporativo/requirements.txt
```

No Windows, ative com `.venv\Scripts\activate`.

### 2) Gerar e configurar a `GEMINI_API_KEY`
1. Acesse https://aistudio.google.com/apikey com sua conta Google e gere uma chave de API.
2. Copie o modelo de variáveis de ambiente:
   ```bash
   cp desafios/assistente-corporativo/.env.example desafios/assistente-corporativo/.env
   ```
3. Abra `desafios/assistente-corporativo/.env` e coloque sua chave em `GEMINI_API_KEY`:
   ```env
   GEMINI_API_KEY=sua_chave_aqui
   GEMINI_MODEL=gemini-3.5-flash-lite
   GEMINI_EMBEDDING_MODEL=gemini-embedding-001
   RETRIEVAL_TOP_K=5
   RERANK_TOP_N=3
   RERANK_MIN_SCORE=3.0
   ENABLE_RERANK=true
   CHROMA_DIR=chroma_db
   CHROMA_COLLECTION=politica_viagens_corporativas
   ```
4. Confirme que o `.env` está protegido pelo `.gitignore` antes de qualquer commit:
   ```bash
   git check-ignore -v desafios/assistente-corporativo/.env
   ```
   A saída deve mostrar `.gitignore:151:.env`.

---

## Parte 3 - Validação dos modelos do Google Gemini

Antes de rodar a bateria completa de perguntas, vale validar rapidamente se a chave e os dois modelos configurados (embedding e chat) estão ativos.

Entre na pasta do desafio:

```bash
cd desafios/assistente-corporativo
```

### 1) Validar o carregamento do `.env` (sem imprimir a chave)
```bash
python -c "from src.config import carregar_config; c = carregar_config(); print('Chave configurada:', bool(c.exigir_api_key()), '| LLM:', c.llm_model, '| Embedding:', c.embedding_model)"
```

### 2) Validar o modelo de embedding (`gemini-embedding-001`)
```bash
python -c "from src.config import carregar_config; from src.indexing import criar_cliente_embeddings; v = criar_cliente_embeddings(carregar_config()).embed_query('teste de conexao'); print('Embedding OK! Dimensoes:', len(v))"
```
Saída esperada: `Embedding OK! Dimensoes: 3072`.

### 3) Validar o modelo de chat (`gemini-3.5-flash-lite`)
```bash
python -c "from langchain_google_genai import ChatGoogleGenerativeAI; from src.config import carregar_config; c = carregar_config(); r = ChatGoogleGenerativeAI(model=c.llm_model, google_api_key=c.exigir_api_key()).invoke('Responda apenas: OK'); print('LLM OK! Resposta:', r.content)"
```
Saída esperada: `LLM OK! Resposta: OK`.

> **Observação importante registrada durante o desenvolvimento:**
> - Inicialmente tentei usar `gemini-2.5-flash`, mas a API retornou erro `404 NOT_FOUND` informando que o modelo foi descontinuado para novas chaves e recomendou `gemini-3.5-flash-lite`.
> - Também percebi que modelos da família `gemini-3` usam amostragem fixa e exibiam um `UserWarning` ao receber `temperature`. Por isso, `src/retrieval.py` e `src/generation.py` só enviam `temperature` quando o modelo configurado não começa com `gemini-3`.

---

## Parte 4 - Indexação passo a passo no banco vetorial (ChromaDB)

### 1) Executar a indexação do zero
Dentro de `desafios/assistente-corporativo/`:

```bash
python main.py --index --reset
```

O que acontece internamente nesse comando:
1. `carregar_chunks()` lê os 15 arquivos `.txt` de `chunks/` mantendo o texto original intacto.
2. `extrair_metadados_arquivo()` separa o ID e o título de cada nome de arquivo (ex.: `006_alimentacao.txt` -> `chunk_id="006"`, `titulo="Alimentacao"`).
3. `embed_documents()` chama `gemini-embedding-001` e transforma os 15 textos em 15 vetores de 3072 dimensões.
4. `abrir_colecao_chroma(config, limpar=True)` apaga qualquer coleção antiga e cria `politica_viagens_corporativas` em `chroma_db/` usando distância de cosseno (`hnsw:space: cosine`).
5. `colecao.upsert(...)` grava IDs, vetores, textos originais e metadados juntos em disco.

Saída esperada:
```text
Indexação concluída:
  - total_chunks: 15
  - dimensao_embedding: 3072
  - modelo_embedding: gemini-embedding-001
  - colecao: politica_viagens_corporativas
  - pasta_chroma: .../desafios/assistente-corporativo/chroma_db
```

### 2) Conferir o que foi gravado no ChromaDB e no SQLite
Você pode inspecionar os dois bancos locais sem chamar a API do Gemini usando o utilitário pronto (para DBeaver, DB Browser e queries SQL prontas, veja [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md)):

```bash
python inspecionar_bancos.py
```

### 3) Quando reindexar
- **Obrigatório:** na primeira execução em uma máquina nova (como `chroma_db/` não vai para o GitHub).
- **Opcional / manutenção:** sempre que editar algum arquivo em `chunks/` ou trocar `GEMINI_EMBEDDING_MODEL` no `.env` (use `--index --reset`).

---

## Parte 5 - Como testar tudo (passo a passo)

Todos os comandos abaixo partem de `desafios/assistente-corporativo/` com a `.venv` ativada.

### Etapa A - Validação de sintaxe Python (`py_compile`)
Confere rapidamente se não há nenhum erro de sintaxe em nenhum arquivo:

```bash
python -m py_compile src/*.py main.py evaluate.py api.py inspecionar_bancos.py tests/*.py
```
Se não imprimir nada e retornar código `0`, a sintaxe está 100% válida.

### Etapa B - Testes automatizados offline (`unittest` - 59 testes)
Testa toda a lógica de configuração, leitura de chunks, gravação/consulta/inspeção no ChromaDB (em pasta temporária), persistência de conversas no SQLite, guardrails, métricas de qualidade, reranking, geração sem contexto, fluxo do LangGraph, CLI, rotas da API e gerador de relatório - **sem consumir cota da API**:

```bash
# Rodar todos os 59 testes (com verificação de avisos)
python -W default -m unittest discover -s tests -v

# Ou rodar um módulo específico (exemplos)
python -m unittest tests/test_indexing.py -v
python -m unittest tests/test_database.py -v
python -m unittest tests/test_quality.py -v
python -m unittest tests/test_api.py -v
```
Resultado esperado: `Ran 59 tests ... OK`.

### Etapa C - Testes manuais na CLI (`main.py`)
Com o ChromaDB já indexado (Parte 4), teste diferentes cenários no terminal:

1. **Pergunta direta (1 chunk):**
   ```bash
   python main.py --ask "Qual é o limite diário de reembolso para despesas com alimentação?" --top-k 5
   ```
   Verifique se o `Chunk 006` aparece com nota alta (`10.0/10`) e se a resposta cita R$ 120,00, café/almoço/jantar e a restrição de bebidas alcoólicas.

2. **Pergunta com múltiplos chunks:**
   ```bash
   python main.py --ask "Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?" --top-k 5
   ```
   Verifique se `Chunk 005` e `Chunk 006` aparecem ambos selecionados e citados nas fontes.

3. **Pergunta fora da base documental (teste de RF07 / anti-alucinação):**
   ```bash
   python main.py --ask "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?" --top-k 5
   ```
   Verifique se `Chunks usados na resposta: nenhum` aparece no terminal e se o assistente informa que a documentação não contém essa informação.

4. **Comparação com e sem reranking (`--no-rerank`):**
   ```bash
   python main.py --ask "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?" --no-rerank
   ```
   Compare como, sem reranking, os `Top-N` chunks são enviados direto ao LLM, enquanto com reranking os trechos irrelevantes já são barrados antes da geração.

5. **Modo chat interativo:**
   ```bash
   python main.py
   ```
   Digite suas perguntas no prompt `Você:` e digite `sair` quando quiser encerrar.

### Etapa D - Bateria oficial das 9 perguntas (`evaluate.py`)
Executa automaticamente todas as 9 perguntas do enunciado e grava o relatório completo:

```bash
python evaluate.py
```
*(Se quiser recriar o banco vetorial antes de avaliar, rode `python evaluate.py --reindex`.)*

Ao final, confira os arquivos gerados:
- [evidencias_testes.md](evidencias_testes.md): tabela resumo (`9/9` na busca `Top-K` e `9/9` após reranking/filtro) + detalhes por pergunta com similaridade, nota de reranking, motivo, resposta gerada e resposta esperada do enunciado.
- [evidencias_testes.json](evidencias_testes.json): todos os dados da execução em formato JSON para consulta programática.

### Etapa E - Testar pela API (Swagger / Postman / curl), SQLite e Chat em React

1. Suba o servidor local dentro de `desafios/assistente-corporativo/`:
   ```bash
   uvicorn api:app --reload
   ```
2. **Pelo Swagger (documentação interativa):** abra http://localhost:8000/docs. As 12 rotas REST ficam agrupadas em **Status**, **Indexação**, **Conversas**, **Consultas** e **Qualidade e Testes**. Você pode testar a indexação e a busca vetorial por lá:
   - `GET /index/status` -> vê os `15/15` chunks indexados e se o índice está sincronizado com `chunks/`;
   - `DELETE /index` -> zera o ChromaDB para demonstração;
   - `POST /index` com `{"reset": true}` -> reindexa os 15 chunks sem usar o terminal;
   - `POST /debug/retrieval` -> simula apenas busca vetorial + reranking para validar similaridade e corte;
   - `GET /evaluation/latest` -> devolve o scorecard das 9 perguntas e o histórico de evolução.
3. **Pelo navegador (front-end em React):** abra http://localhost:8000/.
   - Clique em **"+ Nova conversa"** na barra lateral para abrir chats separados;
   - Use os 4 cards de exemplo ou digite sua dúvida, ajuste `Top-K` e o checkbox de reranking;
   - Clique no selo `ID: ...` no cabeçalho para copiar o `conversation_id` e consultar o mesmo histórico no Swagger/Postman (`GET /conversations/{conversation_id}`);
   - Abra **"Ver rastreio do RAG"** abaixo de qualquer resposta para ver as barras de similaridade e nota de reranking de cada chunk;
   - Clique em **"Qualidade e Busca Vetorial"** na barra lateral para ver o scorecard geral e testar perguntas ao vivo na aba **Raio-X da Busca Vetorial & Ranking**.
4. **Pelo Postman ou `curl`** (contrato completo em [CONTRATO_API.md](CONTRATO_API.md)):
   ```bash
   # 1) Conferir status geral e do índice
   curl http://localhost:8000/health
   curl http://localhost:8000/index/status

   # 2) Criar uma conversa e guardar o conversation_id
   curl -X POST http://localhost:8000/conversations \
     -H "Content-Type: application/json" \
     -d '{}'

   # 3) Enviar uma pergunta dentro da conversa criada
   curl -X POST http://localhost:8000/conversations/SEU_CONVERSATION_ID/messages \
     -H "Content-Type: application/json" \
     -d '{"pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?", "top_k": 5, "usar_rerank": true}'

   # 4) Listar todas as conversas da sessão e inspecionar uma específica
   curl http://localhost:8000/conversations
   curl http://localhost:8000/conversations/SEU_CONVERSATION_ID
   ```
5. **Inspecionar diretamente os bancos ChromaDB e SQLite (`inspecionar_bancos.py` e DBeaver):**
   ```bash
   python inspecionar_bancos.py
   ```
   Para conectar via DBeaver, DB Browser for SQLite, VS Code ou `sqlite3` no terminal com queries prontas, consulte [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md).

---

## Parte 6 - Solução de problemas comuns

| Problema | Causa provável | Como resolver |
|---|---|---|
| `ValueError: Chave da API do Gemini não encontrada` | `.env` não foi criado ou ainda está com `sua_chave_aqui` | Copie `.env.example` para `.env` e coloque sua chave real em `GEMINI_API_KEY` |
| `RuntimeError: O banco vetorial está vazio` | Ainda não rodou a indexação nesta máquina | Execute `python main.py --index --reset` |
| `404 NOT_FOUND` no modelo Gemini | Modelo antigo configurado em `GEMINI_MODEL` | Confira se `GEMINI_MODEL=gemini-3.5-flash-lite` e `GEMINI_EMBEDDING_MODEL=gemini-embedding-001` no `.env` |
| Erro de importação (`ModuleNotFoundError`) | Ambiente virtual `.venv` não ativado ou dependências não instaladas | Ative `.venv` e rode `pip install -r desafios/assistente-corporativo/requirements.txt` |
