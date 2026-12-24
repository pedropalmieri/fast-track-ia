from pathlib import Path

import chromadb
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import Config
from src.logging_config import obter_logger
from src.schemas import Chunk

logger = obter_logger("indexing")


def extrair_metadados_arquivo(caminho):
    """Pega o ID e o título a partir do nome do arquivo.

    Exemplo: '006_alimentacao.txt' -> ('006', 'Alimentacao')
    """
    nome_sem_extensao = caminho.stem
    partes = nome_sem_extensao.split("_", 1)

    if len(partes) == 2:
        chunk_id, titulo_bruto = partes
    else:
        chunk_id, titulo_bruto = nome_sem_extensao, nome_sem_extensao

    titulo = titulo_bruto.replace("_", " ").strip().capitalize()
    return chunk_id, titulo


def carregar_chunks(pasta_chunks):
    """Lê todos os arquivos .txt da pasta chunks/ sem alterar o texto original."""
    pasta = Path(pasta_chunks)
    if not pasta.exists():
        raise FileNotFoundError(f"Pasta de chunks não encontrada: {pasta}")

    arquivos = sorted(pasta.glob("*.txt"))
    if not arquivos:
        raise ValueError(f"Nenhum arquivo .txt encontrado em: {pasta}")

    chunks = []
    for arquivo in arquivos:
        chunk_id, titulo = extrair_metadados_arquivo(arquivo)
        conteudo = arquivo.read_text(encoding="utf-8").strip()
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                titulo=titulo,
                arquivo=arquivo.name,
                conteudo=conteudo,
            )
        )

    return chunks


def criar_cliente_embeddings(config):
    """Cria o cliente de embeddings do Google Gemini."""
    return GoogleGenerativeAIEmbeddings(
        model=config.embedding_model,
        google_api_key=config.exigir_api_key(),
    )


def abrir_colecao_chroma(config, limpar=False):
    """Abre (ou recria) a coleção local no ChromaDB usando distância de cosseno."""
    config.chroma_dir.mkdir(parents=True, exist_ok=True)
    cliente = chromadb.PersistentClient(path=str(config.chroma_dir))

    if limpar:
        colecoes_existentes = [col.name for col in cliente.list_collections()]
        if config.collection_name in colecoes_existentes:
            cliente.delete_collection(name=config.collection_name)

    return cliente.get_or_create_collection(
        name=config.collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def indexar_chunks(config, limpar=False):
    """Gera embeddings dos chunks e salva textos, vetores e metadados no ChromaDB."""
    chunks = carregar_chunks(config.chunks_dir)
    embeddings = criar_cliente_embeddings(config)

    # Gera um vetor numérico para o texto original de cada chunk.
    textos = [chunk.conteudo for chunk in chunks]
    vetores = embeddings.embed_documents(textos)

    # Salva tudo no ChromaDB usando o chunk_id como ID fixo (evita duplicatas).
    colecao = abrir_colecao_chroma(config, limpar=limpar)
    colecao.upsert(
        ids=[chunk.chunk_id for chunk in chunks],
        embeddings=vetores,
        documents=textos,
        metadatas=[
            {
                "chunk_id": chunk.chunk_id,
                "titulo": chunk.titulo,
                "arquivo": chunk.arquivo,
            }
            for chunk in chunks
        ],
    )

    resumo = {
        "total_chunks": len(chunks),
        "dimensao_embedding": len(vetores[0]) if vetores else 0,
        "modelo_embedding": config.embedding_model,
        "colecao": config.collection_name,
        "pasta_chroma": str(config.chroma_dir),
    }
    logger.info(
        "Indexação concluída: %d chunks (%d dimensões) | coleção=%s | reset=%s",
        resumo["total_chunks"],
        resumo["dimensao_embedding"],
        resumo["colecao"],
        limpar,
    )
    return resumo


def inspecionar_indice(config, incluir_texto=False):
    """Consulta o estado atual do ChromaDB, lista os chunks e verifica se precisa reindexar."""
    arquivos_disco = carregar_chunks(config.chunks_dir) if config.chunks_dir.exists() else []
    conteudo_disco_por_id = {c.chunk_id: c.conteudo for c in arquivos_disco}

    colecao = abrir_colecao_chroma(config, limpar=False)
    total_indexado = colecao.count()

    itens = []
    conteudo_banco_por_id = {}
    if total_indexado > 0:
        dados = colecao.get(include=["documents", "metadatas"])
        ids = dados.get("ids", [])
        docs = dados.get("documents", [])
        metas = dados.get("metadatas", [])

        for chunk_id, texto, meta in zip(ids, docs, metas):
            cid = str(meta.get("chunk_id", chunk_id))
            texto_str = str(texto)
            conteudo_banco_por_id[cid] = texto_str
            item = {
                "chunk_id": cid,
                "titulo": str(meta.get("titulo", "")),
                "arquivo": str(meta.get("arquivo", "")),
                "tamanho_caracteres": len(texto_str),
                "previa": texto_str[:110] + ("..." if len(texto_str) > 110 else ""),
            }
            if incluir_texto:
                item["conteudo"] = texto_str
            itens.append(item)

        itens.sort(key=lambda c: c["chunk_id"])

    # Compara os arquivos em chunks/ com o que está gravado no ChromaDB para detectar drift.
    chunks_faltantes = sorted(set(conteudo_disco_por_id) - set(conteudo_banco_por_id))
    chunks_sobrando = sorted(set(conteudo_banco_por_id) - set(conteudo_disco_por_id))
    chunks_alterados = sorted(
        cid
        for cid in set(conteudo_disco_por_id) & set(conteudo_banco_por_id)
        if conteudo_disco_por_id[cid] != conteudo_banco_por_id[cid]
    )
    precisa_reindexar = bool(chunks_faltantes or chunks_sobrando or chunks_alterados or total_indexado == 0)

    return {
        "indexado": total_indexado > 0,
        "sincronizado": not precisa_reindexar,
        "precisa_reindexar": precisa_reindexar,
        "chunks_faltantes": chunks_faltantes,
        "chunks_alterados": chunks_alterados,
        "chunks_sobrando": chunks_sobrando,
        "total_arquivos_chunks": len(arquivos_disco),
        "total_chunks_indexados": total_indexado,
        "modelo_embedding": config.embedding_model,
        "colecao": config.collection_name,
        "pasta_chroma": str(config.chroma_dir),
        "chunks": itens,
    }


def limpar_indice(config):
    """Remove todos os registros da coleção do ChromaDB para permitir reindexação do zero."""
    colecao = abrir_colecao_chroma(config, limpar=True)
    logger.info("Coleção '%s' limpa no ChromaDB.", config.collection_name)
    return {
        "colecao": config.collection_name,
        "total_chunks_indexados": colecao.count(),
    }
