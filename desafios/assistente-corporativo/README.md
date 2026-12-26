# Desafio 2 - Assistente Corporativo (RAG com LangGraph)

- **Autor:** Pedro Palmieri (`pedropalmieri`) — Desenvolvedor Sênior Full Stack evoluindo em Engenharia de Dados e IA
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **Apresentação completa do projeto (slides + roteiro de demo):** [APRESENTACAO.md](APRESENTACAO.md)
- **Enunciado original:** [ENUNCIADO.md](ENUNCIADO.md)
- **Desenho do fluxo, arquitetura e bancos de dados:** [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md)
- **Contrato da API REST (Swagger / Postman):** [CONTRATO_API.md](CONTRATO_API.md)
- **Como conectar e consultar os bancos (SQLite e ChromaDB):** [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md)
- **Guia visual de qualidade, busca vetorial e ranking:** [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md)
- **Documentação do front-end em React:** [frontend/README.md](frontend/README.md)
- **Guia passo a passo completo (criação, bancos, Gemini e testes):** [PASSO_A_PASSO.md](PASSO_A_PASSO.md)
- **Evidências dos testes reais:** [evidencias_testes.md](evidencias_testes.md)

---

## 1. O que foi feito

Neste desafio da trilha de Inteligência Artificial, construí um assistente virtual para responder dúvidas de colaboradores sobre uma política fictícia de viagens corporativas e reembolsos.

O assistente usa **RAG (Retrieval-Augmented Generation)** organizado em um grafo do **LangGraph**, com **Google Gemini** (embeddings, reranking e geração de respostas) e **ChromaDB** como banco vetorial local persistente.

### Atendimento aos requisitos do enunciado

| Requisito | Descrição | Onde foi implementado |
|---|---|---|
| **RF01** | Gerar embeddings dos chunks e salvar em banco vetorial | [src/indexing.py](src/indexing.py) |
| **RF02** | Busca semântica com `Top-K` configurável | [src/retrieval.py](src/retrieval.py) (`buscar_chunks`) |
| **RF03** | Fluxo de recuperação e geração em grafo no LangGraph | [src/graph.py](src/graph.py) (`criar_grafo_rag`) |
| **RF04** | Etapa de reranking para reordenar chunks por relevância | [src/retrieval.py](src/retrieval.py) (`reordenar_chunks`) |
| **RF05** | Geração de respostas com LLM usando o contexto recuperado | [src/generation.py](src/generation.py) (`gerar_resposta`) |
| **RF06** | Responder apenas com base na documentação, sem inventar | `PROMPT_GERACAO` em [src/generation.py](src/generation.py) |
| **RF07** | Avisar quando não houver informação suficiente na base | Filtro `rerank_min_score` + `RESPOSTA_SEM_CONTEXTO` |

---

## 2. Entendimento do problema

### O que é RAG e por que usar aqui
Um modelo de linguagem (LLM) não sabe as regras internas de uma empresa específica. Se eu perguntar diretamente qual é o limite de alimentação ou o prazo de devolução de adiantamento, ele pode chutar um número qualquer ou inventar uma regra.

Com **RAG**, o sistema primeiro procura na documentação da empresa os trechos mais parecidos com a pergunta e envia apenas esses trechos como contexto para o LLM montar a resposta.

### Papel de cada etapa
1. **Indexação:** lê os 15 arquivos da pasta `chunks/` sem mexer no texto original, extrai o ID e o título pelo nome do arquivo (por exemplo, `006_alimentacao.txt`), gera os vetores (embeddings) e grava tudo no ChromaDB.
2. **Recuperação e Reranking:** transforma a pergunta em embedding, busca os `Top-K` chunks mais próximos no ChromaDB e depois pede ao modelo uma nota de `0` a `10` para cada trecho, descartando o que não responde à dúvida.
3. **Geração:** monta um contexto identificando cada chunk (ex.: `[Chunk 006 - Alimentacao]`) e pede ao LLM para responder somente com base nesse texto.

### Por que fundamentar as respostas e quais são as limitações
Políticas de viagem envolvem dinheiro (limites de diária, adiantamentos), prazos em dias úteis e autorizações da diretoria. Uma resposta inventada orienta o colaborador errado e pode causar rejeição de reembolso.

Principais limitações que observei:
- **Base fechada:** o assistente só conhece o conteúdo dos 15 chunks. Assuntos fora disso (como levar acompanhante ou viagem internacional) precisam ser recusados com honestidade.
- **Reindexação manual:** se algum texto da política mudar, é necessário rodar a indexação de novo para atualizar os vetores no ChromaDB.
- **Sem consulta a sistemas internos:** ele explica a política, mas não verifica calendário de feriados, saldos reais ou aprovações no sistema financeiro.

---

## 3. Como funciona (passo a passo interno)

Quando o colaborador envia uma pergunta, o fluxo roda nesta ordem dentro do **LangGraph** (`EstadoRAG`):

```mermaid
flowchart LR
    A([Pergunta do colaborador]) --> B["1. Nó retrieve<br/>Gera embedding da pergunta e busca<br/>Top-K chunks no ChromaDB"]
    B --> C["2. Nó rerank<br/>Dá nota 0 a 10 por relevância<br/>e descarta abaixo da nota mínima"]
    C --> D["3. Nó generate<br/>Monta contexto com fontes e gera<br/>resposta ou avisa falta de contexto"]
    D --> E([Resposta + Fontes])
```

1. **Antes das perguntas (Indexação — `main.py --index --reset`):**
   - `src/indexing.py` lê os 15 arquivos `.txt` em `chunks/` na ordem `001` a `015`.
   - Envia os textos para `gemini-embedding-001`, que gera vetores de 3072 dimensões.
   - Salva os vetores, o texto original e os metadados (`chunk_id`, `titulo`, `arquivo`) na pasta local `chroma_db/` usando distância de cosseno (`cosine`) e `upsert` pelo ID (assim não duplica registros se rodar de novo).
2. **Nó `retrieve` (`src/retrieval.py`):**
   - Gera o embedding da pergunta com o mesmo modelo `gemini-embedding-001`.
   - Consulta os `Top-K` (padrão `5`) chunks mais próximos no ChromaDB e converte distância de cosseno em similaridade (`1 - distância`).
3. **Nó `rerank` (`src/retrieval.py`):**
   - Envia a pergunta e os `Top-K` trechos ao `gemini-3.5-flash-lite` pedindo saída estruturada em Pydantic (`ResultadoRerank`), com nota `0` a `10` e um motivo curto em português para cada chunk.
   - Reordena pela maior nota, descarta o que ficou abaixo de `RERANK_MIN_SCORE` (padrão `3.0`) e mantém no máximo `RERANK_TOP_N` (padrão `3`) chunks.
   - Se a opção `--no-rerank` for usada, este nó apenas pega os `Top-N` primeiros da busca semântica para permitir comparação.
4. **Nó `generate` (`src/generation.py`):**
   - Se a lista de chunks selecionados estiver vazia (caso típico de pergunta fora da base, como a pergunta 7 sobre acompanhante, ou de mensagens livres fora do tema), aciona `gerar_resposta_fora_escopo()` usando apenas os títulos reais indexados no ChromaDB para avisar que a documentação não traz aquela informação (**RF07**) e direcionar o usuário de forma natural para os temas disponíveis (com fallback estático `RESPOSTA_SEM_CONTEXTO` em caso de falha).
   - Se houver chunks válidos, monta o contexto com os IDs e envia ao `gemini-3.5-flash-lite` com `PROMPT_GERACAO`, orientando a responder apenas pelo texto recuperado e citar as fontes ao final.

---

## 4. Escolhas técnicas

- **Google Gemini (`gemini-embedding-001` e `gemini-3.5-flash-lite`):** bom entendimento de português e apenas uma chave (`GEMINI_API_KEY`) para embeddings, reranking e geração.
- **ChromaDB local (`PersistentClient`):** banco vetorial em disco (`chroma_db/`, ignorado no `.gitignore`) para os 15 embeddings e busca por similaridade de cosseno, sem precisar de Docker nem servidor externo.
- **SQLite local (`sqlite3` nativo):** banco relacional simples (`chat_history.db`, ignorado no `.gitignore`) com duas tabelas (`conversas` e `mensagens`) para manter múltiplos chats separados por `conversation_id`.
- **FastAPI + React 18 sem Node.js:** um único comando (`uvicorn api:app --reload`) entrega a API REST com Swagger (`/docs`) e o chat web (`/`).
- **Reranking com saída estruturada (Pydantic):** garante nota numérica válida entre `0` e `10`, trata perguntas que precisam juntar dois chunks (hospedagem + alimentação) e barra perguntas fora da política.
- **LangGraph (`StateGraph`):** separa cada responsabilidade em um nó claro (`retrieve`, `rerank`, `generate`) compartilhando o dicionário tipado `EstadoRAG`.

---

## 5. Estrutura de arquivos (o que cada arquivo faz)

```text
desafios/assistente-corporativo/
├── chunks/                  # 15 arquivos .txt originais da política (sem alteração)
├── src/                     # Código modular do assistente (ver src/README.md)
│   ├── config.py            # Lê o .env e valida parâmetros (API key, Top-K, Top-N)
│   ├── schemas.py           # Classe Chunk e modelos Pydantic do reranking
│   ├── indexing.py          # Lê chunks/, gera embeddings e grava no ChromaDB
│   ├── retrieval.py         # Busca semântica Top-K e reranking com nota 0-10
│   ├── generation.py        # Monta contexto, aplica prompt estrito e gera resposta
│   ├── graph.py             # Define EstadoRAG e compila o grafo no LangGraph
│   ├── database.py          # Persistência simples de conversas e mensagens no SQLite
│   ├── guardrails.py        # Guardrails de entrada (injection/tamanho) e saída (fontes/segredos)
│   ├── quality.py           # Métricas de RAG (Recall@K, Top-1, fatos, Juiz LLM e scorecard)
│   └── logging_config.py    # Logs estruturados no terminal e em logs/assistente.log
├── tests/                   # 59 testes automatizados com unittest (ver tests/README.md)
├── frontend/                # Interface web de chat em React com múltiplas conversas (ver frontend/README.md)
│   ├── index.html           # Página principal do chat (React 18)
│   ├── app.js               # Barra lateral, chat, painel de qualidade e Raio-X da busca vetorial
│   ├── styles.css           # Estilo moderno e responsivo do chat
│   └── README.md            # Documentação completa do front-end em React
├── api.py                   # API REST com FastAPI (/health, /index, /ask, /conversations, /evaluation, /debug)
├── main.py                  # Entrada de terminal: indexar, perguntar ou abrir chat
├── evaluate.py              # Roda as 9 perguntas do enunciado e gera evidências
├── inspecionar_bancos.py    # Script rápido para consultar ChromaDB e SQLite no terminal
├── evidencias_testes.md     # Relatório em Markdown com scorecard e detalhes das 9 perguntas
├── evidencias_testes.json   # Saída estruturada em JSON (scorecard + resultados)
├── historico_avaliacoes.json# Histórico de rodadas para acompanhar evolução das métricas
├── .env.example             # Modelo de configuração de variáveis de ambiente
├── requirements.txt         # Bibliotecas Python necessárias para este desafio
├── ENUNCIADO.md             # Cópia do enunciado original do desafio
├── APRESENTACAO.md          # Apresentação completa do projeto (slides + roteiro de demonstração)
├── ARQUITETURA_E_FLUXO.md   # Desenho do fluxo completo (Mermaid) e guia de indexação
├── CONSULTANDO_BANCOS.md    # Como conectar e consultar SQLite e ChromaDB (DBeaver, terminal e Python)
├── CONTRATO_API.md          # Contrato das 12 rotas REST (/index, /conversations, /evaluation, /debug)
├── QUALIDADE_E_AVALIACAO.md # Guia visual da busca vetorial, ranking e evolução do RAG
├── PASSO_A_PASSO.md         # Guia detalhado: criação, ChromaDB, validação do Gemini e testes
└── README.md                # Esta documentação
```

Para detalhes internos de cada parte do projeto, consulte também:
- [APRESENTACAO.md](APRESENTACAO.md) — apresentação completa em slides (perfil, objetivo, stack, passo a passo, resultados e roteiro de demo)
- [src/README.md](src/README.md) — documentação técnica dos módulos em `src/` (incluindo ChromaDB e SQLite)
- [frontend/README.md](frontend/README.md) — documentação do front-end em React e sua integração com a API
- [tests/README.md](tests/README.md) — guia dos 59 testes automatizados em `tests/`
- [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md) — como conectar e consultar SQLite e ChromaDB por ferramenta visual, terminal ou Python
- [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md) — guia visual da busca vetorial, ranking, saúde do índice e evolução do RAG
- [CONTRATO_API.md](CONTRATO_API.md) — contrato completo das 12 rotas REST para Swagger e Postman
- [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md) — diagramas Mermaid de fluxo, sequência e dos dois bancos de dados
- [PASSO_A_PASSO.md](PASSO_A_PASSO.md) — roteiro de ponta a ponta (criação, validação do Gemini, bancos e testes)

---

## 6. Passo a passo para instalar e configurar

### Passo 1: Ativar o ambiente virtual e instalar dependências
Na raiz do repositório (`fast-track-ia`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r desafios/assistente-corporativo/requirements.txt
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

### Passo 2: Gerar a chave da API do Google Gemini
1. Acesse https://aistudio.google.com/apikey com sua conta Google.
2. Crie uma chave de API e copie o valor gerado.

### Passo 3: Configurar o arquivo `.env`
Crie o `.env` local a partir do modelo:

```bash
cp desafios/assistente-corporativo/.env.example desafios/assistente-corporativo/.env
```

Abra `desafios/assistente-corporativo/.env` e preencha `GEMINI_API_KEY`:

```env
GEMINI_API_KEY=sua_chave_real_aqui
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
RETRIEVAL_TOP_K=5
RERANK_TOP_N=3
RERANK_MIN_SCORE=3.0
ENABLE_RERANK=true
```

O arquivo `.env` está listado no `.gitignore` da raiz e **nunca é versionado no Git**.

---

## 7. O que executar e quando executar

Todos os comandos abaixo devem ser rodados dentro da pasta `desafios/assistente-corporativo/` (com a `.venv` ativada):

```bash
cd desafios/assistente-corporativo
```

| Comando | O que faz | Quando executar |
|---|---|---|
| `python -m unittest discover -s tests -v` | Roda os **59 testes automatizados** offline (usando mocks, sem gastar API) | Sempre que alterar algum código ou quiser validar a instalação antes de usar a API |
| `python inspecionar_bancos.py` | Mostra no terminal os 15 chunks + vetores no ChromaDB e as conversas/mensagens no SQLite | Quando quiser conferir rapidamente as inserções nos dois bancos locais |
| `python main.py --index --reset` | Limpa a coleção anterior, gera embeddings dos 15 chunks e grava no `chroma_db/` | **Obrigatório na 1ª vez** (ou sempre que algum arquivo de `chunks/` ou o modelo de embedding mudar) |
| `python main.py --ask "Sua pergunta" --top-k 5` | Executa uma única pergunta e mostra busca semântica, notas de reranking, fontes e resposta | Para testar dúvidas pontuais ou experimentar diferentes valores de `--top-k` e `--top-n` |
| `python main.py --ask "Sua pergunta" --no-rerank` | Faz a mesma consulta desligando o nó de reranking | Para comparar na prática o efeito do reranking na seleção dos trechos |
| `python main.py` | Abre um chat interativo no terminal (digite `sair` para encerrar) | Para conversar com o assistente fazendo várias perguntas seguidas |
| `python evaluate.py` | Roda as **9 perguntas oficiais** do enunciado e atualiza `evidencias_testes.md` e `.json` | Para validar a solução completa e gerar evidências atualizadas (use `--reindex` se quiser recriar o banco antes) |
| `uvicorn api:app --reload` | Sobe a **API REST (Postman/Swagger)** e o **chat web em React** em `http://localhost:8000` | Quando quiser testar rotas no Postman/Swagger (`/docs`) ou conversar pelo navegador em `/` |

### Subir o Front-end React + Back-end FastAPI juntos (1 comando)

O back-end em FastAPI já serve o front-end React na rota `/` — não precisa rodar dois terminais nem instalar Node.js:

```bash
cd desafios/assistente-corporativo
source ../../.venv/bin/activate
uvicorn api:app --reload
```

Depois basta abrir:
- **Chat web em React (com painel "Qualidade e Busca Vetorial"):** http://localhost:8000/
- **Documentação interativa (Swagger):** http://localhost:8000/docs
- **Status do índice no ChromaDB:** http://localhost:8000/index/status
- **Scorecard e histórico do RAG:** http://localhost:8000/evaluation/latest

### Logs e Guardrails implementados

- **Logs de ponta a ponta:**
  - **Back-end:** toda requisição HTTP ganha um `X-Request-ID` único e registra método, rota, status HTTP e tempo em ms no terminal e em `logs/assistente.log` (ignorado no `.gitignore`). Os módulos `indexing`, `retrieval`, `generation`, `graph` e `database` também registram cada etapa (sem nunca gravar a `GEMINI_API_KEY`).
  - **Front-end React:** todas as chamadas à API (`apiFetch`) são registradas no console do navegador (`F12 → Console`) com duração em ms e o mesmo `X-Request-ID` devolvido pela API (também disponível em `window.__assistenteLogs`), além de exibir `req: ... · ... ms` no rodapé de cada resposta.
- **Guardrails de entrada, saída e interface (`src/guardrails.py`, `api.py` e `frontend/app.js`):**
  - Bloqueio de perguntas vazias e limite máximo de **1000 caracteres** (no input do React, no Pydantic e em `validar_pergunta_entrada`).
  - Bloqueio preventivo de tentativas de *prompt injection* (ex.: *"ignore todas as instruções anteriores"*) antes mesmo de chamar o Gemini, com selo visual no chat.
  - Validação de formato seguro para `conversation_id` e tratamento global de erros sem vazar stacktrace para o usuário.
  - Guardrail de saída impedindo vazamento de chaves de API, garantindo citação de `Fontes:` quando há chunks usados e aplicando fallback `RF07` quando nenhum trecho passa no reranking.
  - No front-end: timeout de 45s (`AbortController`), trava contra duplo envio e aviso imediato caso o ChromaDB esteja vazio (`0/15 chunks`).

Rotas disponíveis para testar no **Swagger (`/docs`)**, **Postman** ou `curl` (contrato completo em [CONTRATO_API.md](CONTRATO_API.md)):
- `GET http://localhost:8000/health` — status da API, modelos, chunks no ChromaDB e conversas salvas.
- `GET http://localhost:8000/index/status` — consulta o estado do índice e lista os chunks já gravados no ChromaDB (`?incluir_texto=true` opcional).
- `POST http://localhost:8000/index` — executa a indexação pela API (`{"reset": true}` para recriar do zero).
- `DELETE http://localhost:8000/index` — limpa o ChromaDB (útil para demonstrar a indexação do zero).
- `POST http://localhost:8000/conversations` — cria uma nova conversa no SQLite e retorna o `conversation_id`.
- `GET http://localhost:8000/conversations` — lista todas as conversas da sessão (`pedropalmieri`).
- `GET http://localhost:8000/conversations/{conversation_id}` — consulta o histórico completo de uma conversa.
- `POST http://localhost:8000/conversations/{conversation_id}/messages` — envia uma pergunta dentro da conversa e salva pergunta + resposta.
- `DELETE http://localhost:8000/conversations/{conversation_id}` — exclui uma conversa e suas mensagens.
- `POST http://localhost:8000/ask` — faz uma pergunta avulsa sem gravar histórico:
  ```json
  {
    "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
    "top_k": 5,
    "usar_rerank": true
  }
  ```
- `GET http://localhost:8000/evaluation/latest` — devolve o diagnóstico ao vivo do índice ChromaDB (`precisa_reindexar`), o último scorecard das 9 perguntas, o Raio-X de ranking e o histórico de evolução.
- `POST http://localhost:8000/debug/retrieval` — simula apenas busca vetorial + reranking ao vivo (sem gerar texto nem gravar no SQLite) para validar similaridade, notas de corte e variação de posição.

### Exemplo rápido de uso completo

```bash
# 1. Validar que o código e os testes unitários estão OK
python -m unittest discover -s tests -v

# 2. Indexar os 15 chunks no ChromaDB
python main.py --index --reset

# 3. Fazer uma pergunta de teste
python main.py --ask "Qual é o limite diário de reembolso para despesas com alimentação?" --top-k 5

# 4. Rodar a bateria oficial das 9 perguntas
python evaluate.py
```

---

## 8. Resultados dos testes

- **Testes automatizados (`unittest`):** **59/59 passando** cobrindo `config`, `schemas`, `indexing`, `retrieval`, `generation`, `graph`, `database`, `guardrails`, `quality`, `inspecionar_bancos`, `main`, `evaluate` e `api`.
- **Avaliação oficial das 9 perguntas (`evaluate.py`):** status **`SAUDÁVEL`** com **Recall@5 = 100%**, **Top-1 = 100%**, **redução de ruído = 57,8%**, **cobertura de fatos = 96,3%** e **nota média do Juiz LLM = 10.0/10** (detalhes em [evidencias_testes.md](evidencias_testes.md) e [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md)):
  - Recuperação direta (perguntas 1, 4 e 9): encontrou os chunks exatos (`006`, `004`, `011`) com nota `10.0/10`.
  - Múltiplos chunks (pergunta 3): selecionou `Chunk 005` e `Chunk 006` juntos (`10.0/10` nos dois).
  - Cálculos e prazos derivados das regras (perguntas 2, 5 e 6): respondeu corretamente 5 dias úteis (segunda-feira seguinte, ressalvando feriados), adiantamento máximo de R$ 2.800,00 (70% de R$ 4.000,00) e devolução de R$ 600,00 em até 5 dias úteis.
  - Exceção de emergência (pergunta 8): combinou `Chunk 014` e `Chunk 002` explicando a dispensa dos 7 dias mediante justificativa formal e aprovação do gestor.
  - Fora da base (pergunta 7 — acompanhante): o reranker descartou todos os trechos irrelevantes (`Selecionados: Nenhum`) e o assistente respondeu corretamente que a política não traz essa informação (**RF07**).

---

## 9. O que pratiquei neste desafio

Como desenvolvedor Sênior Full Stack evoluindo em Engenharia de Dados e estudando IA, aproveitei este desafio para construir e entender o ciclo completo de um sistema RAG na prática: ler os documentos sem alterar os 15 chunks originais, gerar e persistir embeddings no ChromaDB, consultar por similaridade de cosseno, filtrar ruído com reranking estruturado (RF04), controlar o prompt para evitar respostas inventadas (RF06/RF07) e conectar tudo em um grafo do LangGraph (RF03).

Além dos requisitos obrigatórios, também implementei partes do desafio adicional e boas práticas de engenharia: avaliação de relevância dos trechos, avaliação de fidelidade/coerência/completude da resposta com Juiz LLM (`src/quality.py`), detecção de defasagem no índice vetorial, simulador visual de busca vetorial e ranking no React (`POST /debug/retrieval`), histórico de conversas em SQLite, logs com `X-Request-ID`, guardrails, resposta guiada para qualquer entrada livre fora da base (usando os temas reais indexados no ChromaDB) e **59 testes automatizados**. O resumo completo para apresentação está em [APRESENTACAO.md](APRESENTACAO.md).
