from pathlib import Path

import chromadb
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import Config
from src.schemas import Chunk


def extrair_metadados_arquivo(caminho):
    """Pega o ID e o titulo a partir do nome do arquivo.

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
    """Le todos os arquivos .txt da pasta chunks/ sem alterar o texto original."""
    pasta = Path(pasta_chunks)
    if not pasta.exists():
        raise FileNotFoundError(f"Pasta de chunks nao encontrada: {pasta}")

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
    """Abre (ou recria) a colecao local no ChromaDB usando distancia de cosseno."""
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

    # Gera um vetor numerico para o texto original de cada chunk.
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

    return {
        "total_chunks": len(chunks),
        "dimensao_embedding": len(vetores[0]) if vetores else 0,
        "modelo_embedding": config.embedding_model,
        "colecao": config.collection_name,
        "pasta_chroma": str(config.chroma_dir),
    }
