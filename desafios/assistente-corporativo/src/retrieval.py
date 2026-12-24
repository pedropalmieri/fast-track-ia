from src.indexing import abrir_colecao_chroma, criar_cliente_embeddings
from src.schemas import Chunk


def buscar_chunks(pergunta, config, top_k=None):
    """Faz a busca semantica no ChromaDB e retorna os Top-K chunks mais proximos."""
    if not pergunta or not pergunta.strip():
        raise ValueError("A pergunta nao pode estar vazia.")

    colecao = abrir_colecao_chroma(config, limpar=False)
    total_indexado = colecao.count()
    if total_indexado == 0:
        raise RuntimeError(
            "O banco vetorial esta vazio. Execute a indexacao antes de fazer perguntas."
        )

    # Usa o top_k informado ou o valor configurado no .env, limitado ao total no banco.
    k = top_k if top_k is not None else config.top_k
    if k < 1:
        raise ValueError("top_k precisa ser pelo menos 1.")
    k = min(k, total_indexado)

    # Transforma a pergunta em vetor usando o mesmo modelo de embedding da indexacao.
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
        # Na distancia de cosseno do ChromaDB, quanto menor a distancia, maior a similaridade.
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
    return chunks_encontrados
