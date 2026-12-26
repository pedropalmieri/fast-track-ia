# Qualidade, Busca Vetorial, Ranking e Evolução do RAG

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Relatório completo da última rodada:** [evidencias_testes.md](evidencias_testes.md)
- **Histórico de evolução:** [historico_avaliacoes.json](historico_avaliacoes.json)
- **Painel visual no Chat React:** `http://localhost:8000/` → botão **"Qualidade e Busca Vetorial"** (Abas **Scorecard** e **Raio-X da Busca Vetorial & Ranking**)
- **Rotas da API:** `GET /evaluation/latest` e `POST /debug/retrieval` (detalhes em [CONTRATO_API.md](CONTRATO_API.md))

Este documento mostra, de forma **visual e prática**, como a busca vetorial no ChromaDB e o reranking com o Gemini funcionam por baixo dos panos, como validar se o ranking está trazendo os trechos certos e como medir a evolução da qualidade do RAG.

---

## 1. Visão visual: como funciona o funil de Busca Vetorial + Ranking

Muita gente acha que o RAG só "procura texto parecido e responde". Na prática, usamos um **funil em 3 estágios** que separa claramente a *similaridade matemática de vetores* da *relevância real para a pergunta*:

```mermaid
flowchart TD
    Q["Pergunta do colaborador"] --> E["1. Embedding da pergunta (gemini-embedding-001 · 3072 dimensoes)"]
    E --> V["2. Busca Vetorial no ChromaDB (Distancia de Cosseno · Top-K = 5)"]
    V --> R["3. Reranking com Gemini (RF04 · Nota de 0.0 a 10.0 + Motivo)"]
    R --> C{"Filtro: Nota >= 3.0 e Top-N <= 3"}
    C -- "Passou no corte (1 a 3 chunks)" --> G["4. Geracao da resposta fundamentada + Citacao das fontes"]
    C -- "0 chunks aprovados (fora da base)" --> F["Fallback RF07: Avisa que nao consta na politica (sem alucinar)"]
    C -- "Nota < 3.0 ou fora do Top-N" --> D["Descartado como ruido (nao entra no prompt)"]
```

### Por que dois rankings em vez de um só?
1. **Busca Vetorial (ChromaDB — `similaridade = 1 - distância de cosseno`):** é muito rápida para encontrar candidatos no mesmo "campo semântico" (por exemplo, todos os trechos que falam de *reembolso* ou *viagem*). Porém, frases com vocabulário parecido podem ficar com similaridade alta mesmo falando de **outra regra** (ex.: hospedagem vs. alimentação, ou acompanhante vs. objetivo da política).
2. **Reranking com LLM (`RF04` — nota `0` a `10`):** lê a pergunta junto com cada um dos `Top-K` trechos lado a lado, atribui nota de relevância + justificativa e **reordena a lista**, derrubando ruído e subindo trechos complementares que estavam mais embaixo.

---

## 2. Evidência visual com dados reais do projeto (Antes vs. Depois)

Abaixo estão **4 casos reais** extraídos direto da última rodada de [evidencias_testes.json](evidencias_testes.json), mostrando exatamente o que saiu do **ChromaDB (Etapa 1)** e o que aconteceu após o **Reranking (Etapa 2)**.

### Caso A — Pergunta direta (P1): eliminando "falso amigo" semântico
**Pergunta:** *"Qual é o limite diário de reembolso para despesas com alimentação?"*

Observe que o **Chunk 005 (Hospedagem)** ficou em **#2 na busca vetorial (`72,1%`)** só porque também fala de *"limite de reembolso"* e *"viagem"*. O reranker identificou na hora que ele era sobre hospedagem e derrubou a nota para **`0.0/10`**:

```mermaid
xychart-beta
    title "P1 (Alimentacao): Similaridade Vetorial (%) vs Nota Rerank (x10)"
    x-axis ["006 Alim.", "005 Hosp.", "008 NaoReemb.", "007 Transp.", "015 Resp."]
    y-axis "Pontuacao (0 a 100)" 0 --> 100
    bar [83.0, 72.1, 70.0, 68.6, 67.2]
    line [100.0, 0.0, 30.0, 0.0, 20.0]
```

| Chunk | Antes (ChromaDB) | Barra Vetorial | Depois (Rerank) | Movimento | Status no Filtro (`>= 3.0`) |
|---|---:|---|---:|:---:|---|
| **006 — Alimentacao** | `#1` · `83.0%` | `████████░░` | `#1` · **`10.0/10`** | `=` | **APROVADO** (entra no prompt) |
| **008 — Despesas nao reembolsaveis** | `#3` · `70.0%` | `███████░░░` | `#2` · **`3.0/10`** | `↑ +1` | **APROVADO** (complementa álcool) |
| **015 — Responsabilidades** | `#5` · `67.2%` | `███████░░░` | `#3` · `2.0/10` | `↑ +2` | Descartado (ruído) |
| **005 — Hospedagem** | `#2` · `72.1%` | `███████░░░` | `#4` · `0.0/10` | `↓ -2` | Descartado (outro assunto) |
| **007 — Transporte terrestre** | `#4` · `68.6%` | `███████░░░` | `#5` · `0.0/10` | `↓ -1` | Descartado (outro assunto) |

---

### Caso B — Múltiplos chunks (P3): separação limpa entre sinal e ruído
**Pergunta:** *"Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?"*

Na busca vetorial, todos os 5 chunks vieram muito colados (`68,9%` a `77,0%`). O reranker separou de forma bem clara os **2 chunks exatos (`10.0/10`)** dos **3 ruídos (`0.0/10`)** — redução de **60% de ruído**:

| Chunk | Antes (ChromaDB) | Depois (Rerank) | Status |
|---|---:|---:|---|
| **006 — Alimentacao** | `#1` · `77.0%` | `#1` · **`10.0/10`** | **APROVADO** (`R$ 120,00/dia`) |
| **005 — Hospedagem** | `#2` · `75.9%` | `#2` · **`10.0/10`** | **APROVADO** (`R$ 350,00/diária`) |
| **001 — Objetivo da politica** | `#3` · `71.1%` | `#3` · `0.0/10` | Descartado |
| **007 — Transporte terrestre** | `#4` · `70.7%` | `#4` · `0.0/10` | Descartado |
| **003 — Passagens aereas** | `#5` · `68.9%` | `#5` · `0.0/10` | Descartado |

---

### Caso C — Inversão de ranking (P6): resgatando chunk que estava em #5
**Pergunta:** *"Se eu receber um adiantamento de `R$ 3.000,00` e gastar apenas `R$ 2.400,00`, o que devo fazer?"*

Aqui fica evidente o valor do reranking para respostas completas: o **Chunk 010 (Prestação de contas)** estava em **último lugar (`#5 · 64,5%`)** no ChromaDB, mas subiu **3 posições (`#5 -> #2`)** porque traz o prazo de 5 dias úteis complementar ao Chunk 013:

| Chunk | Antes (ChromaDB) | Depois (Rerank) | Movimento | Status |
|---|---:|---:|:---:|---|
| **013 — Devolucao de adiantamento** | `#1` · `74.9%` | `#1` · **`10.0/10`** | `=` | **APROVADO** |
| **010 — Prestacao de contas** | `#5` · `64.5%` | `#2` · **`5.0/10`** | **`↑ +3`** | **APROVADO** (trouxe prazo complementar) |
| **015 — Responsabilidades** | `#2` · `67.6%` | `#3` · **`4.0/10`** | `↓ -1` | **APROVADO** |
| **012 — Adiantamento de viagem** | `#4` · `66.1%` | `#4` · `2.0/10` | `=` | Descartado |
| **011 — Prazo de reembolso** | `#3` · `66.2%` | `#5` · `0.0/10` | `↓ -2` | Descartado |

---

### Caso D — Pergunta fora da base (P7 / RF07): por que só busca vetorial NÃO basta
**Pergunta:** *"A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?"*

Esse é o melhor exemplo para mostrar em uma apresentação. Mesmo sendo um assunto **inexistente nos 15 chunks**, o ChromaDB devolveu **75,0% de similaridade** no Chunk 001 (porque fala de *"colaborador"* e *"viagem corporativa"*). Se o sistema confiasse só no vetor, o LLM receberia 5 trechos irrelevantes e correria risco de alucinar. Com o reranker, **todos levaram `1.0/10`** e o sistema cortou **100%** deles:

```mermaid
xychart-beta
    title "P7 (Fora da base - RF07): Vetor alto (67-75%) vs Rerank barrando tudo (1.0/10)"
    x-axis ["001 Obj.", "007 Transp.", "003 Passag.", "002 Autoriz.", "012 Adiant."]
    y-axis "Pontuacao (0 a 100)" 0 --> 100
    bar [75.0, 73.6, 70.2, 69.2, 67.2]
    line [10.0, 10.0, 10.0, 10.0, 10.0]
```

Resultado: **`0` chunks aprovados → 100% de redução de ruído → Fallback `RF07` acionado com resposta guiada usando apenas os temas reais indexados (sem inventar regras e sem citar fontes).**

---

## 3. Como ver e validar a busca vetorial na prática (3 formas)

### Forma 1 — Laboratório Visual no Front-end React (`http://localhost:8000/`)
Suba a aplicação com `uvicorn api:app --reload`, abra `http://localhost:8000/` e clique no botão verde **"Qualidade e Busca Vetorial"** no rodapé da barra lateral:

1. **Aba 1 (`1. Scorecard & 9 Perguntas`):** mostra a saúde do ChromaDB (`Sincronizado 15/15` ou alerta de reindexação), os cards de `Recall@5 / Top-1`, `Redução de ruído`, `Fatos / Nota Juiz`, o diagnóstico geral e a tabela das 9 perguntas. Clicar em **"Ver ranking"** em qualquer linha abre a comparação visual daquela pergunta na hora.
2. **Aba 2 (`2. Raio-X da Busca Vetorial & Ranking`):**
   - **Inspeção instantânea (sem gastar cota):** clique nos chips `P1` a `P9` para ver lado a lado as barras azuis da **Busca Vetorial (ChromaDB)** e as barras verdes/cinzas do **Pós-Reranking (Gemini)** com selos de subida/descida (`↑ +3`, `↓ -2`, `=`).
   - **Simulação ao vivo:** digite qualquer pergunta nova, mude `Top-K` (`3`, `5`, `8`, `10`), teste diferentes notas de corte (`2.0`, `3.0`, `5.0`, `7.0`) ou desligue o reranking e clique em **"Simular busca"** (chama `POST /debug/retrieval`).
3. **Dentro do próprio chat:** em toda resposta do assistente, clique em **"Ver rastreio do RAG"** para ver as mini barras de **Vetorial (`%`)** e **Rerank (`/10`)**, o selo **Aprovado / Descartado** e o motivo escrito pelo Gemini.

### Forma 2 — Swagger (`/docs`) ou Postman (`POST /debug/retrieval` e `GET /evaluation/latest`)
Quer validar só a busca vetorial e o ranking de uma pergunta sem gravar histórico no chat nem gerar texto? Chame:

```bash
curl -X POST http://localhost:8000/debug/retrieval \
  -H "Content-Type: application/json" \
  -d '{
    "pergunta": "Posso usar meu carro particular na viagem e quanto recebo por km?",
    "top_k": 5,
    "top_n": 3,
    "nota_minima": 3.0,
    "usar_rerank": true
  }'
```

O JSON retorna:
- `etapa_1_busca_vetorial`: posição `#1..#K`, `similaridade_pct`, `distancia_cosseno` e prévia do trecho;
- `etapa_2_reranking`: nova posição, `variacao_posicao` (`+` subiu, `-` caiu), `nota_rerank`, `motivo_rerank`, `aprovado` e `status_corte`;
- `resumo_filtro`: `total_recuperados`, `total_aprovados`, `reducao_ruido_pct` e `dispararia_rf07`.

### Forma 3 — Bateria completa + Histórico de evolução (`evaluate.py`)
```bash
cd desafios/assistente-corporativo
python evaluate.py            # Scorecard completo (Recall, Top-1, Ruído, Fatos e Juiz LLM)
python evaluate.py --sem-juiz # Modo rápido (sem chamadas extras do Juiz LLM)
```
Cada rodada atualiza [evidencias_testes.md](evidencias_testes.md), [evidencias_testes.json](evidencias_testes.json) e adiciona um novo snapshot em [historico_avaliacoes.json](historico_avaliacoes.json).

---

## 4. Como saber se o índice precisa de reindexação

O método `inspecionar_indice()` em [src/indexing.py](src/indexing.py) (exposto em `GET /index/status` e `GET /evaluation/latest`) compara os 15 arquivos `.txt` da pasta `chunks/` com o conteúdo gravado no ChromaDB (`chroma_db/`):

- **`chunks_faltantes`:** arquivos novos em `chunks/` que ainda não foram indexados;
- **`chunks_alterados`:** arquivos cujo texto foi modificado em disco desde a última indexação;
- **`chunks_sobrando`:** registros no ChromaDB cujo arquivo já foi apagado do disco.

Se qualquer uma dessas listas não estiver vazia (ou se o banco tiver `0` registros), **`precisa_reindexar`** vira `true` e o painel avisa imediatamente para rodar `POST /index` (`{"reset": true}`) ou `python main.py --index --reset`.

---

## 5. Guia de diagnóstico: onde mexer quando algo não ficar bom?

```mermaid
flowchart TD
    S["Detectou resposta ruim ou incompleta"] --> P1{"O indice ChromaDB esta sincronizado?"}
    P1 -- "Nao (precisa_reindexar = true)" --> A1["Rodar POST /index ou main.py --index --reset"]
    P1 -- "Sim" --> P2{"O chunk certo apareceu na Etapa 1 (Busca Vetorial Top-K)?"}
    P2 -- "Nao" --> A2["Revisar texto/divisao dos chunks, aumentar TOP_K ou testar outro modelo de embedding"]
    P2 -- "Sim" --> P3{"O chunk certo passou na Etapa 2 (Reranking >= nota minima)?"}
    P3 -- "Nao" --> A3["Simular em POST /debug/retrieval e ajustar PROMPT_RERANK, RERANK_MIN_SCORE ou TOP_N"]
    P3 -- "Sim" --> A4["Ajustar PROMPT_GERACAO e validar novamente com Cobertura de Fatos + Juiz LLM em evaluate.py"]
```

---

## 6. Resumo das métricas medidas (`src/quality.py`)

| Camada | Métrica | O que responde | Resultado atual |
|---|---|---|---|
| **Índice Vetorial** | `sincronizado` / `precisa_reindexar` | Os 15 chunks do ChromaDB batem 100% com os arquivos em disco? | `15/15` sincronizado |
| **Busca Semântica** | **Recall@5** | Os chunks esperados apareceram entre os `Top-5` recuperados? | `100.0%` (`9/9`) |
| **Busca Semântica** | **Top-1 Hit Rate** | O chunk certo já veio em **1º lugar** direto do ChromaDB? | `100.0%` (`8/8`) |
| **Reranking (RF04)** | **Redução de ruído** | Qual `%` de trechos irrelevantes foi eliminada antes de gerar? | `57.8%` (`45 -> 19`) |
| **Segurança (RF07)** | **Proteção fora da base** | Perguntas sem respaldo foram recusadas sem inventar regra? | `100.0%` |
| **Respostas (Objetivo)** | **Cobertura de fatos** | Checklist de valores (`R$ 120,00`, `R$ 350,00`, `R$ 2.800,00`, `R$ 600,00`), prazos e restrições | `96.3%` |
| **Respostas (Juiz LLM)** | **Fidelidade / Coerência / Completude** | Nota `0–10` com saída estruturada (Pydantic) checando alucinação e clareza | `10.0 / 10` |
