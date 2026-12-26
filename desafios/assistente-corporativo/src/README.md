# Módulos do Assistente (`src/`)

Esta pasta separa cada responsabilidade do sistema RAG em um arquivo pequeno para facilitar o estudo, a manutenção e os testes unitários.

## Visão geral dos arquivos

| Arquivo | Responsabilidade | Principais funções / classes |
|---|---|---|
| [config.py](config.py) | Lê variáveis de ambiente do `.env` (ou padrões) e valida configurações antes de chamar a API | `Config`, `carregar_config()`, `Config.exigir_api_key()` |
| [schemas.py](schemas.py) | Define as estruturas de dados trocadas entre os módulos e o formato JSON esperado do reranker | `Chunk`, `AvaliacaoChunk`, `ResultadoRerank` |
| [indexing.py](indexing.py) | Lê os 15 arquivos de `chunks/`, extrai `chunk_id` e `titulo`, gera embeddings no ChromaDB e detecta quando há arquivos novos/alterados que precisam de reindexação | `extrair_metadados_arquivo()`, `carregar_chunks()`, `abrir_colecao_chroma()`, `inspecionar_indice()`, `indexar_chunks()` |
| [retrieval.py](retrieval.py) | Executa busca semântica `Top-K` no ChromaDB e aplica o reranking com notas `0–10` via Gemini | `buscar_chunks()`, `reordenar_chunks()` |
| [generation.py](generation.py) | Monta o contexto rastreável por chunk, aplica o prompt estrito (RF06) e devolve a resposta padrão quando não há contexto (RF07) | `montar_contexto()`, `gerar_resposta()`, `RESPOSTA_SEM_CONTEXTO` |
| [graph.py](graph.py) | Organiza o fluxo completo em um `StateGraph` do LangGraph (`START -> retrieve -> rerank -> generate -> END`) | `EstadoRAG`, `criar_grafo_rag()`, `consultar_assistente()` |
| [database.py](database.py) | Grava e consulta conversas e mensagens por `conversation_id` em SQLite local (`chat_history.db`) | `inicializar_banco()`, `criar_conversa()`, `listar_conversas()`, `obter_conversa()`, `salvar_mensagem()`, `excluir_conversa()` |
| [guardrails.py](guardrails.py) | Valida perguntas na entrada (tamanho máximo e *prompt injection*), aplica o router conversacional empático (ajuda, frustração, agradecimento e despedida), gera sugestões contextuais de continuidade e revisa respostas na saída (sem vazamento de chaves e com fontes garantidas) | `validar_pergunta_entrada()`, `classificar_intencao_conversacional()`, `sugerir_proximas_perguntas()`, `validar_resposta_saida()` |
| [logging_config.py](logging_config.py) | Configura logs estruturados no terminal e em `logs/assistente.log` | `configurar_logs()`, `obter_logger()` |
| [quality.py](quality.py) | Avalia a qualidade das respostas do RAG: confere fatos esperados, aplica o Juiz LLM (`fidelidade`, `coerencia`, `completude`) e gera o scorecard (`SAUDÁVEL` / `ATENÇÃO` / `CRÍTICO`) com recomendações | `verificar_fatos_resposta()`, `avaliar_resposta_juiz()`, `calcular_scorecard_rag()`, `NotaQualidade` |

## Ordem de chamada em uma consulta

1. `main.py` ou `evaluate.py` chama `carregar_config()` em `config.py`.
2. Para indexar os documentos, chama `indexar_chunks(config)` em `indexing.py`.
3. Para responder uma pergunta, chama `consultar_assistente(pergunta, config)` em `graph.py`.
4. O grafo do LangGraph executa os 3 nós em sequência:
   - `retrieve` → chama `buscar_chunks()` em `retrieval.py`
   - `rerank` → chama `reordenar_chunks()` em `retrieval.py` (ou pula se `usar_rerank=False`)
   - `generate` → chama `gerar_resposta()` em `generation.py`
5. Ao final, o grafo devolve o dicionário `EstadoRAG` completo contendo os chunks recuperados, as notas de reranking, os chunks selecionados, a resposta e a lista de fontes.
