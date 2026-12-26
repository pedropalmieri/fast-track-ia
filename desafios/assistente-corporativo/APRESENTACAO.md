# Apresentação do Projeto — Assistente Corporativo (RAG com LangGraph)

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Perfil:** Desenvolvedor Sênior Full Stack, evoluindo em Engenharia de Dados e estudando Inteligência Artificial na prática
- **Repositório:** https://github.com/pedropalmieri/fast-track-ia
- **Projeto:** Fast Track IA — Desafio 2 (`desafios/assistente-corporativo/`)

Este documento foi montado em formato de **roteiro de apresentação (por slides)** para explicar o contexto do desafio, o objetivo, a arquitetura escolhida, como o projeto foi construído passo a passo, como os testes validam a qualidade do RAG e como fazer uma demonstração ao vivo.

---

## Slide 1 — Quem sou eu e por que fiz este projeto assim

Sou **Pedro Palmieri**, **Desenvolvedor Sênior Full Stack**. Nos últimos tempos venho direcionando meus estudos para evoluir em **Engenharia de Dados** e agora em **Inteligência Artificial aplicada** — essa parte de LLMs, embeddings, busca vetorial e agentes é justamente onde estou aprendendo e colocando a mão na massa.

Por vir de uma base Full Stack e estar aprofundando em Dados, encarei este Desafio 2 com duas preocupações bem claras:
1. **Entender de verdade como o RAG funciona por baixo dos panos** — sem tratar embeddings, banco vetorial e reranking como uma "caixa-preta".
2. **Trazer boas práticas de engenharia de software para o experimento de IA** — código modular, testes automatizados, logs rastreáveis, guardrails, API documentada no Swagger, bancos bem separados e uma interface visual onde qualquer pessoa consiga ver o que o modelo está fazendo.

---

## Slide 2 — O problema e o objetivo do desafio

### O problema
Uma empresa possui uma **Política de Viagens Corporativas e Reembolsos** dividida em **15 documentos (`chunks/001_*.txt` a `015_*.txt`)**, com regras de valores (`R$ 120,00` de alimentação, `R$ 350,00` de hospedagem, `R$ 1,20/km`), prazos em dias úteis, percentuais de adiantamento (`70%`), devolução de saldo e viagens emergenciais.

Se perguntarmos diretamente para um LLM comum, ele **não conhece a regra interna da empresa** e pode inventar valores ou prazos.

### O objetivo
Construir um **Assistente Corporativo baseado em RAG (Retrieval-Augmented Generation)** com **LangGraph** que:
- **RF01:** gera embeddings dos 15 chunks originais (sem alterar os textos) e persiste em um banco vetorial;
- **RF02:** busca os `Top-K` trechos mais parecidos com a pergunta;
- **RF03:** orquestra recuperação, reranking e geração em um grafo do LangGraph;
- **RF04:** aplica **reranking** para reordenar por relevância e descartar ruído;
- **RF05 / RF06:** gera respostas fundamentadas **apenas** nos trechos recuperados, citando as fontes;
- **RF07:** reconhece quando o assunto não existe na política (ex.: levar acompanhante) e recusa sem inventar regra.

---

## Slide 3 — O que foi usado (Stack e decisões técnicas)

| Camada | Tecnologia escolhida | Por que escolhi |
|---|---|---|
| **Orquestração do RAG** | **LangGraph** (`StateGraph`) | Deixa o fluxo explícito em nós (`retrieve -> rerank -> generate`), fácil de ler, depurar e testar |
| **Embeddings** | **Google Gemini** (`gemini-embedding-001`) | Gera vetores de `3072` dimensões com ótimo entendimento de português, usando a mesma `GEMINI_API_KEY` |
| **LLM (Rerank, Resposta e Juiz)** | **Google Gemini** (`gemini-3.5-flash-lite`) | Rápido, econômico e compatível com saída estruturada em **Pydantic** (`with_structured_output`) |
| **Banco Vetorial** | **ChromaDB** (`chroma_db/`) | Roda localmente em disco com busca por distância de cosseno, sem precisar de Docker nem servidor externo |
| **Banco Relacional** | **SQLite** (`chat_history.db`) | Separa o histórico de conversas (`conversas` e `mensagens` por `conversation_id`) do índice vetorial |
| **API REST** | **FastAPI + Uvicorn** (`api.py`) | 12 rotas organizadas em 5 seções no Swagger (`/docs`), prontas para testar no navegador ou Postman |
| **Front-end Web** | **React 18** (`frontend/`) | Chat moderno com múltiplas conversas + painel de **Qualidade e Raio-X da Busca Vetorial**, servido direto pela API (sem precisar de Node.js) |
| **Observabilidade e Segurança** | `logging_config.py` + `guardrails.py` | Rastreio por `X-Request-ID` (front + API + `logs/assistente.log`), bloqueio de *prompt injection*, limite de 1000 chars e proteção contra vazamento de chaves |
| **Qualidade e Testes** | `unittest` (**59 testes**) + `evaluate.py` + `src/quality.py` | Testes offline com mocks + bateria real das 9 perguntas com Recall, Top-1, redução de ruído, checklist de fatos, Juiz LLM e histórico de evolução |

### Por que dois bancos (ChromaDB + SQLite)?
Trazendo a visão de **Engenharia de Dados**, cada banco faz o que foi projetado para fazer:
- o **ChromaDB** faz busca aproximada por similaridade de vetores (`3072` dimensões) nos 15 chunks da política;
- o **SQLite** faz consultas relacionais exatas (`WHERE conversa_id = ?`, `ORDER BY atualizada_em DESC`) para o histórico das conversas.
Se eu reindexar ou limpar o ChromaDB (`DELETE /index`), nenhuma conversa salva no SQLite é perdida.

---

## Slide 4 — Como foi feito (passo a passo da construção)

O projeto foi construído em etapas pequenas e incrementais (cada uma com seus testes e commits separados):

1. **Configuração e contratos de dados ([src/config.py](src/config.py), [src/schemas.py](src/schemas.py)):** leitura do `.env`, validações iniciais e schemas Pydantic (`Chunk`, `AvaliacaoChunk`, `ResultadoRerank`).
2. **Indexação no ChromaDB ([src/indexing.py](src/indexing.py)):** leitura dos 15 `.txt` em `chunks/` sem alterar o texto, extração de `chunk_id` e `titulo` pelo nome do arquivo, geração dos embeddings de `3072` dimensões e gravação idempotente com `upsert`. Depois adicionei também `inspecionar_indice()` para detectar automaticamente quando algum chunk foi alterado e precisa de reindexação.
3. **Busca semântica + Reranking ([src/retrieval.py](src/retrieval.py)):** busca `Top-K` por cosseno no ChromaDB (`similaridade = 1 - distância`) seguida de reranking no Gemini com nota `0–10` e justificativa em português, descartando abaixo de `3.0` e mantendo no máximo `Top-N = 3`.
4. **Geração controlada e proteção fora da base ([src/generation.py](src/generation.py)):** prompt focado no contexto com IDs dos chunks, regra de contagem dia a dia para prazos em dias úteis, citação obrigatória das fontes e fallback imediato (**RF07**) quando `0` chunks passam no reranking.
5. **Grafo no LangGraph ([src/graph.py](src/graph.py)):** ligação dos 3 nós (`START -> retrieve -> rerank -> generate -> END`) em um estado único `EstadoRAG`.
6. **CLI e bateria das 9 perguntas ([main.py](main.py), [evaluate.py](evaluate.py)):** execução via terminal (`--index --reset`, `--ask`, `--no-rerank`, chat) e script automatizado para rodar as 9 perguntas oficiais do enunciado.
7. **Persistência de conversas + API REST ([src/database.py](src/database.py), [api.py](api.py)):** tabelas `conversas` e `mensagens` no SQLite e 12 rotas FastAPI cobrindo Status, Indexação, Conversas, Consultas e Qualidade/Raio-X.
8. **Front-end em React ([frontend/](frontend/README.md)):** interface limpa com barra lateral de conversas, sugestões de perguntas, controle de `Top-K` e Reranking, e rastreio visual dos chunks em cada resposta.
9. **Logs estruturados e Guardrails ([src/logging_config.py](src/logging_config.py), [src/guardrails.py](src/guardrails.py)):** `X-Request-ID` ligando navegador e servidor, bloqueio de *prompt injection* na entrada e garantia de fontes / não vazamento de segredos na saída.
10. **Qualidade contínua, Raio-X visual da busca vetorial e inspeção dos bancos ([src/quality.py](src/quality.py), [inspecionar_bancos.py](inspecionar_bancos.py)):** scorecard automático (`SAUDÁVEL` / `ATENÇÃO` / `CRÍTICO`), histórico em `historico_avaliacoes.json`, simulador `POST /debug/retrieval` com barras comparativas no React e utilitário para inspecionar ChromaDB e SQLite no terminal.

---

## Slide 5 — Fluxo completo de ponta a ponta

```mermaid
flowchart LR
    U["Colaborador (Chat React / Swagger / CLI)"] --> G1["Guardrail de entrada (tamanho + prompt injection)"]
    G1 --> R1["1. Retrieve (ChromaDB Top-K por cosseno)"]
    R1 --> R2["2. Rerank (Gemini nota 0 a 10 + corte >= 3.0)"]
    R2 --> D{"Passou algum chunk?"}
    D -- "Sim (1 a 3 chunks)" --> G2["3. Generate (Resposta + Fontes + Guardrail de saida)"]
    D -- "Nao (0 chunks)" --> F["Fallback RF07 (Recusa sem alucinar)"]
    G2 --> DB["SQLite (salva conversa e mensagens)"]
    F --> DB
```

Diagramas detalhados de sequência, arquitetura e busca vetorial estão em [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md) e [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md).

---

## Slide 6 — O que mais me chamou atenção estudando Busca Vetorial vs. Reranking

Durante os testes reais com as 9 perguntas, alguns comportamentos ficaram muito claros na prática:

1. **Similaridade vetorial alta NÃO garante que o trecho responde à pergunta (Pergunta 7 — Fora da base / RF07):**
   - Ao perguntar *"A empresa permite que o colaborador leve um acompanhante?"*, o ChromaDB devolveu **75,0% de similaridade** no Chunk 001 (só porque ambos falam de *colaborador* e *viagem corporativa*).
   - O **Reranker** deu **`1.0/10`** para todos os 5 trechos, cortou **100%** deles e acionou o fallback **RF07** sem alucinar.
2. **Reranking derruba falsos positivos e resgata trechos complementares:**
   - Na **Pergunta 1 (Alimentação)**, o Chunk 005 (*Hospedagem*) ficou em **`#2` (`72,1%`)** na busca vetorial, mas o reranker derrubou para **`0.0/10`** (`#4`).
   - Na **Pergunta 6 (Devolução de adiantamento)**, o Chunk 010 (*Prazo de prestação de contas*) estava em **`#5` (`64,5%`)** no vetor e subiu para **`#2` (`5.0/10`, `↑ +3`)**, trazendo o prazo de 5 dias úteis necessário para a resposta ficar completa.

---

## Slide 7 — Resultados reais e validação de qualidade

Todos os resultados abaixo foram medidos ao vivo contra o Gemini + ChromaDB ([evidencias_testes.md](evidencias_testes.md)):

| Indicador | Resultado obtido |
|---|---|
| **Status Geral do RAG** | `SAUDÁVEL` |
| **Índice ChromaDB** | `15/15` chunks sincronizados (`3072` dimensões) |
| **Recall@5 (Busca Semântica)** | `100.0%` (`9/9` perguntas) |
| **Top-1 Hit Rate** | `100.0%` (`8/8` perguntas da política) |
| **Redução de ruído (Reranker RF04)** | `62.2%` (`45` candidatos reduzidos para `17` úteis) |
| **Proteção fora da base (RF07)** | `100.0%` |
| **Cobertura de fatos esperados** | `100.0%` (valores, prazos e restrições conferidos) |
| **Juiz LLM (Fidelidade / Coerência / Completude)** | `10.0 / 10` |
| **Testes unitários automatizados (`unittest`)** | `59/59` passando sem warnings |

---

## Slide 8 — Roteiro pronto para demonstração ao vivo (5 minutos)

Se eu for apresentar este projeto funcionando na hora, o roteiro é direto:

1. **Subir front-end + back-end juntos (1 comando):**
   ```bash
   cd desafios/assistente-corporativo
   source ../../.venv/bin/activate
   uvicorn api:app --reload
   ```
2. **Mostrar o chat em React (`http://localhost:8000/`):**
   - Fazer uma pergunta direta (*alimentação*) e uma de múltiplos chunks (*hospedagem + alimentação*);
   - Abrir **"Ver rastreio do RAG"** na resposta para mostrar as barras de similaridade vetorial (`%`), nota do reranker (`/10`) e o `X-Request-ID`;
   - Criar uma segunda conversa em **"+ Nova conversa"** e testar a pergunta fora da base (*acompanhante*) para demonstrar o **RF07**.
3. **Abrir o Laboratório Visual ("Qualidade e Busca Vetorial"):**
   - Mostrar na **Aba 1** o scorecard (`SAUDÁVEL`, `100%`, `10.0/10`);
   - Clicar em **"Ver ranking"** na **P6** ou **P7** para abrir a **Aba 2 (Raio-X)** e mostrar ao vivo o antes/depois das barras;
   - Simular uma pergunta nova na hora clicando em **"Simular busca"**.
4. **Mostrar o Swagger (`http://localhost:8000/docs`) e os 2 bancos de dados:**
   - Rodar `GET /index/status` no Swagger;
   - Rodar `python inspecionar_bancos.py` no terminal para comprovar os `15/15` vetores no ChromaDB e as conversas salvas no SQLite (passo a passo completo para DBeaver/SQLite em [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md)).

---

## Slide 9 — O que aprendi de verdade neste desafio

Alguns aprendizados práticos que ficaram gravados construindo do zero:
- **Modelos evoluem rápido:** inicialmente configurei `gemini-2.5-flash` e recebi `404` para chaves novas, migrando para `gemini-3.5-flash-lite`; também descobri o aviso de `temperature` em modelos `gemini-3` e ajustei o código para evitar warnings.
- **Prompt importa até para matemática simples:** na Pergunta 2 (*retornar na segunda-feira + 5 dias úteis*), o modelo inicialmente contou terça a sexta como 5 dias. Adicionar a instrução de contagem dia a dia no prompt resolveu o erro de forma consistente.
- **RAG precisa de medição, não só de "achismo":** separar a avaliação em camadas (índice → Recall/Top-1 → redução de ruído → fatos → Juiz LLM) deixa claro *onde* está o problema quando uma resposta não fica boa.
- **Full Stack + Dados + IA se complementam muito bem:** usar APIs limpas, bancos separados, logs, guardrails e testes automatizados transforma um protótipo de IA em uma aplicação organizada e confiável.

---

## Mapa completo da documentação no repositório

| Documento | O que você encontra lá |
|---|---|
| [README.md](README.md) | Visão geral do Desafio 2, requisitos RF01–RF07, instalação e comandos |
| [APRESENTACAO.md](APRESENTACAO.md) | Esta apresentação em formato de slides + roteiro de demonstração |
| [PASSO_A_PASSO.md](PASSO_A_PASSO.md) | Guia detalhado de criação, configuração do Gemini, indexação e testes |
| [ARQUITETURA_E_FLUXO.md](ARQUITETURA_E_FLUXO.md) | Diagramas Mermaid do fluxo, sequência e explicação dos dois bancos |
| [QUALIDADE_E_AVALIACAO.md](QUALIDADE_E_AVALIACAO.md) | Guia visual de busca vetorial, ranking (4 casos reais) e evolução do RAG |
| [CONSULTANDO_BANCOS.md](CONSULTANDO_BANCOS.md) | Como conectar e consultar SQLite e ChromaDB (DBeaver, terminal, Python e API) |
| [CONTRATO_API.md](CONTRATO_API.md) | Contrato JSON de todas as 12 rotas REST e integração com o React |
| [frontend/README.md](frontend/README.md) | Detalhes do front-end em React, componentes, logs e guardrails |
| [src/README.md](src/README.md) | Responsabilidade de cada módulo Python em `src/` |
| [tests/README.md](tests/README.md) | Descrição dos 59 testes automatizados em `tests/` |
| [evidencias_testes.md](evidencias_testes.md) | Evidências reais da bateria oficial das 9 perguntas |
