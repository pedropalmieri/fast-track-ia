# Testes Automatizados (`tests/`)

Esta pasta contém **62 testes automatizados** escritos com `unittest` (biblioteca padrão do Python). Todos rodam **offline**, usando mocks para simular as respostas do Gemini e diretórios temporários para testar o ChromaDB e o SQLite reais sem alterar os bancos principais nem consumir cota da API.

## O que cada arquivo de teste valida

| Arquivo | Quantidade | O que testa |
|---|---:|---|
| [test_config.py](test_config.py) | 7 | Valores padrão do `.env`, leitura de variáveis customizadas, fallback para `GOOGLE_API_KEY`, erro em chave vazia ou placeholder, validação de `top_k >= 1` e faixa de nota `0–10` no Pydantic |
| [test_indexing.py](test_indexing.py) | 4 | Extração de `chunk_id` e `titulo`, leitura dos 15 arquivos reais em `chunks/`, gravação idempotente no ChromaDB, inspeção de status e limpeza do índice |
| [test_retrieval.py](test_retrieval.py) | 6 | Busca semântica `Top-K` ordenada por similaridade, limite quando `top_k` excede o total no banco, erro em banco vazio/pergunta vazia, reranking com normalização de ID e descarte total em perguntas fora da base |
| [test_generation.py](test_generation.py) | 4 | Montagem do contexto com origem do chunk, resposta padrão sem chamar o LLM quando não há chunks (RF07), retorno de texto + fontes e tratamento de resposta em lista de blocos |
| [test_graph.py](test_graph.py) | 6 | Estrutura dos nós do LangGraph (`retrieve`, `rerank`, `generate`), fluxo integrado completo com ChromaDB real, fluxo fora da base, router conversacional (ajuda e frustração com sugestões) e execução com `--no-rerank` |
| [test_main.py](test_main.py) | 3 | Leitura dos argumentos da CLI (`--ask`, `--top-k`, `--top-n`, `--no-rerank`), execução de `--index --reset` e exibição das fontes/notas na consulta única |
| [test_evaluate.py](test_evaluate.py) | 4 | Presença das 9 perguntas oficiais, validação de casos multi-chunk, validação do caso fora da base e geração do relatório Markdown |
| [test_database.py](test_database.py) | 2 | Criação, listagem, histórico separado por `conversation_id`, atualização automática de título e exclusão no SQLite |
| [test_guardrails.py](test_guardrails.py) | 8 | Normalização de pergunta, rejeição vazia/acima de 1000 chars, bloqueio de *prompt injection*, router conversacional (ajuda, frustração, agradecimento, despedida), sugestões contextuais, proteção contra vazamento de chaves e garantia de fontes |
| [test_quality.py](test_quality.py) | 4 | Detecção de drift em chunk alterado (`precisa_reindexar`), checklist determinístico de fatos, Juiz LLM mockado e cálculo do scorecard (`SAUDÁVEL` / `ATENÇÃO`) |
| [test_api.py](test_api.py) | 13 | Rotas FastAPI (`/health`, `/index/*`, `/ask`, `/conversations/*`, `/evaluation/latest`, `/debug/retrieval`, `/`), header `X-Request-ID`, bloqueio de guardrail e validação de tamanho (`422`) |
| [test_inspecionar_bancos.py](test_inspecionar_bancos.py) | 1 | Utilitário `inspecionar_bancos.py` lendo ChromaDB (chunks + dimensão do vetor) e SQLite (conversas + mensagens) |

## Quando e como executar

Execute sempre que alterar algum arquivo do projeto ou antes de fazer um commit. A partir de `desafios/assistente-corporativo/`:

```bash
# Rodar todos os 62 testes
python -m unittest discover -s tests -v

# Rodar apenas um arquivo de teste específico (exemplo: grafo)
python -m unittest tests/test_graph.py -v
```
