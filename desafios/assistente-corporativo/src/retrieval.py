from dataclasses import replace

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.indexing import abrir_colecao_chroma, criar_cliente_embeddings
from src.logging_config import obter_logger
from src.schemas import Chunk, ResultadoRerank

logger = obter_logger("retrieval")

PROMPT_RERANK = """Você avalia a relevância de trechos da política de viagens corporativas para responder a uma pergunta.

Dê uma nota de 0 a 10 para cada trecho:
- 8 a 10: responde diretamente à pergunta ou a uma parte importante dela (regras, valores, prazos ou exceções).
- 5 a 7: traz contexto útil que complementa a resposta.
- 3 a 4: tem pouca relação com o que foi perguntado.
- 0 a 2: não trata do assunto da pergunta.

Regras:
1. Se a pergunta pedir dois assuntos (ex.: hospedagem e alimentação), dê nota alta para todos os trechos que respondam a cada parte.
2. Avalie todos os trechos usando o mesmo chunk_id informado.
3. Se o assunto da pergunta não existir no trecho, dê nota baixa (0 a 2)."""


def buscar_chunks(pergunta, config, top_k=None):
    """Faz a busca semântica no ChromaDB e retorna os Top-K chunks mais próximos."""
    if not pergunta or not pergunta.strip():
        raise ValueError("A pergunta não pode estar vazia.")

    colecao = abrir_colecao_chroma(config, limpar=False)
    total_indexado = colecao.count()
    if total_indexado == 0:
        raise RuntimeError(
            "O banco vetorial está vazio. Execute a indexação antes de fazer perguntas."
        )

    # Usa o top_k informado ou o valor configurado no .env, limitado ao total no banco.
    k = top_k if top_k is not None else config.top_k
    if k < 1:
        raise ValueError("top_k precisa ser pelo menos 1.")
    k = min(k, total_indexado)

    # Transforma a pergunta em vetor usando o mesmo modelo de embedding da indexação.
    embeddings = criar_cliente_embeddings(config)
    vetor_pergunta = embeddings.embed_query(pergunta)

    resultado = colecao.query(
        query_embeddings=[vetor_pergunta],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    documentos = resultado.get("documents", [[]])[0]
    metadados = resultado.get("metadatas", [[]])[0]
    distancias = resultado.get("distances", [[]])[0]

    chunks_encontrados = []
    for texto, meta, distancia in zip(documentos, metadados, distancias):
        # Na distância de cosseno do ChromaDB, quanto menor a distância, maior a similaridade.
        similaridade = max(0.0, 1.0 - float(distancia))
        chunks_encontrados.append(
            Chunk(
                chunk_id=str(meta["chunk_id"]),
                titulo=str(meta["titulo"]),
                arquivo=str(meta["arquivo"]),
                conteudo=str(texto),
                similaridade=similaridade,
            )
        )

    chunks_encontrados.sort(key=lambda item: item.similaridade, reverse=True)
    logger.info(
        "Busca semântica Top-%d -> %s",
        k,
        [(c.chunk_id, round(c.similaridade, 3)) for c in chunks_encontrados],
    )
    return chunks_encontrados


def _normalizar_id(texto_id):
    # Ajuda a casar o ID mesmo se o modelo devolver "Chunk 6" em vez de "006".
    limpo = texto_id.strip().lower().replace("chunk", "").strip(" #:-")
    if limpo.isdigit():
        return limpo.zfill(3)
    return limpo


def reordenar_chunks(pergunta, chunks, config, top_n=None):
    """Reordena os chunks recuperados por relevância usando o Gemini (RF04).

    Retorna (todos_avaliados, selecionados):
    - todos_avaliados: todos os chunks candidatos com nota e motivo, ordenados da maior nota para a menor.
    - selecionados: apenas os chunks com nota >= rerank_min_score, limitados a top_n.
    """
    if not chunks:
        return [], []

    limite = top_n if top_n is not None else config.rerank_top_n
    if limite < 1:
        raise ValueError("top_n precisa ser pelo menos 1.")

    kwargs_llm = {
        "model": config.llm_model,
        "google_api_key": config.exigir_api_key(),
    }
    # Modelos Gemini 3 usam amostragem fixa e ignoram temperature.
    if not config.llm_model.startswith("gemini-3"):
        kwargs_llm["temperature"] = 0.0

    llm = ChatGoogleGenerativeAI(**kwargs_llm)
    llm_estruturado = llm.with_structured_output(ResultadoRerank)

    trechos_texto = "\n\n".join(
        f"[Chunk {c.chunk_id} - {c.titulo}]\n{c.conteudo}"
        for c in chunks
    )
    mensagem_usuario = (
        f"Pergunta do colaborador:\n{pergunta}\n\n"
        f"Trechos recuperados:\n{trechos_texto}"
    )

    resposta = llm_estruturado.invoke(
        [
            SystemMessage(content=PROMPT_RERANK),
            HumanMessage(content=mensagem_usuario),
        ]
    )

    avaliacoes_por_id = {
        _normalizar_id(item.chunk_id): item for item in resposta.avaliacoes
    }

    chunks_avaliados = []
    for chunk in chunks:
        avaliacao = avaliacoes_por_id.get(_normalizar_id(chunk.chunk_id))
        if avaliacao is not None:
            chunks_avaliados.append(
                replace(
                    chunk,
                    nota_rerank=float(avaliacao.nota),
                    motivo_rerank=avaliacao.motivo.strip(),
                )
            )
        else:
            chunks_avaliados.append(
                replace(
                    chunk,
                    nota_rerank=0.0,
                    motivo_rerank="Não avaliado pelo reranker.",
                )
            )

    # Ordena pela nota do reranking e usa a similaridade vetorial como desempate.
    chunks_avaliados.sort(
        key=lambda item: (item.nota_rerank or 0.0, item.similaridade),
        reverse=True,
    )

    selecionados = [
        chunk
        for chunk in chunks_avaliados
        if (chunk.nota_rerank or 0.0) >= config.rerank_min_score
    ][:limite]

    logger.info(
        "Reranking -> notas=%s | selecionados(min=%.1f, top_n=%d)=%s",
        [(c.chunk_id, c.nota_rerank) for c in chunks_avaliados],
        config.rerank_min_score,
        limite,
        [c.chunk_id for c in selecionados],
    )
    return chunks_avaliados, selecionados
