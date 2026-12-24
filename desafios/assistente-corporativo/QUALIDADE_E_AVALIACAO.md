# Qualidade, Avaliação e Evolução do RAG

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Relatório completo da última rodada:** [evidencias_testes.md](evidencias_testes.md)
- **Histórico de evolução:** [historico_avaliacoes.json](historico_avaliacoes.json)
- **Rota da API:** `GET http://localhost:8000/evaluation/latest` (também acessível no botão **"Qualidade do RAG"** no chat React)

Este documento explica como saber, de forma objetiva e visível, se o índice vetorial está em dia, se a busca semântica e o reranking estão funcionando bem e se as respostas geradas são coerentes com a política.

---

## 1. Como saber se o índice precisa de reindexação

O método `inspecionar_indice()` em [src/indexing.py](src/indexing.py) (exposto em `GET /index/status` e `GET /evaluation/latest`) compara os 15 arquivos `.txt` da pasta `chunks/` com o conteúdo efetivamente gravado no ChromaDB (`chroma_db/`).

Ele verifica três situações:
- **`chunks_faltantes`:** arquivos que existem em `chunks/` mas ainda não estão no ChromaDB;
- **`chunks_alterados`:** arquivos cujo texto foi editado em disco desde a última indexação (drift de conteúdo);
- **`chunks_sobrando`:** registros no ChromaDB cujo arquivo não existe mais em disco.

Se qualquer uma dessas listas não estiver vazia (ou se o banco tiver `0` registros), o campo **`precisa_reindexar`** vira `true`, o painel **"Qualidade do RAG"** no React fica em alerta amarelo e a recomendação pede para rodar `POST /index` (`{"reset": true}`) ou `python main.py --index --reset`.

---

## 2. O que medimos em cada camada do RAG (`src/quality.py`)

| Camada | Métrica | O que responde | Meta saudável |
|---|---|---|---|
| **Índice Vetorial** | `sincronizado` / `precisa_reindexar` | Os 15 chunks do ChromaDB batem 100% com os arquivos em disco? | `sincronizado = true` |
| **Busca Semântica** | **Recall@K** | Os chunks esperados apareceram entre os `Top-K` recuperados? | `100%` |
| **Busca Semântica** | **Top-1 Hit Rate** | O chunk certo já apareceu em **1º lugar** antes mesmo do reranking? | `>= 85%` (atual: `100%`) |
| **Reranking (RF04)** | **Redução de ruído** | Qual % de chunks irrelevantes o reranker conseguiu descartar? | `> 40%` (atual: `62,2%`) |
| **Segurança (RF07)** | **Proteção fora da base** | Perguntas sem resposta na política foram barradas sem inventar regra? | `100%` |
| **Respostas (Objetivo)** | **Cobertura de fatos** | Checklist determinístico conferindo valores (R$ 120,00, R$ 350,00, R$ 2.800,00, R$ 600,00), prazos e restrições | `>= 90%` (atual: `100%`) |
| **Respostas (Juiz LLM)** | **Fidelidade / Coerência / Completude** | Avaliação `0–10` feita pelo Gemini com saída estruturada (Pydantic) conferindo se há alucinação ou omissão | `>= 9.0/10` (atual: `10.0/10`) |

---

## 3. Como ver a qualidade de forma evidente

Você tem **3 formas** de visualizar os indicadores:

1. **No Chat em React (`http://localhost:8000/`):** clique no botão verde **"Qualidade do RAG"** no rodapé da barra lateral. Abre um painel visual com a saúde do ChromaDB, os cards de KPI, o veredito (`SAUDÁVEL` / `ATENÇÃO` / `CRÍTICO`), as recomendações e a tabela das 9 perguntas.
2. **No Swagger ou Postman (`GET http://localhost:8000/evaluation/latest`):** devolve em JSON o diagnóstico ao vivo do índice, o scorecard completo, o resumo das 9 perguntas e o array `historico` com todas as rodadas anteriores.
3. **No GitHub ([evidencias_testes.md](evidencias_testes.md)):** o relatório em Markdown abre logo no topo com a tabela do **Scorecard de Qualidade** e o detalhamento de cada pergunta.

---

## 4. Como acompanhar a evolução ao melhorar a aplicação

Sempre que você fizer um experimento — por exemplo, mudar `RETRIEVAL_TOP_K`, testar sem reranking (`--no-rerank`), ajustar `PROMPT_GERACAO` ou trocar de modelo — rode:

```bash
cd desafios/assistente-corporativo
python evaluate.py
```

Cada execução:
1. Atualiza `evidencias_testes.md` e `evidencias_testes.json` com o novo scorecard;
2. Acrescenta uma nova linha em [historico_avaliacoes.json](historico_avaliacoes.json) com data/hora, configuração usada (`top_k`, `usar_rerank`, `llm_model`) e todas as notas;
3. Permite comparar objetivamente se a mudança melhorou ou piorou a busca, o corte de ruído e a qualidade das respostas (para rodar mais rápido sem o Juiz LLM, use `python evaluate.py --sem-juiz`).
