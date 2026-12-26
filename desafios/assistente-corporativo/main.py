import argparse
import sys
from pathlib import Path

# Garante que os imports de src/ funcionem mesmo rodando a partir da raiz do repositório.
PASTA_PROJETO = Path(__file__).resolve().parent
if str(PASTA_PROJETO) not in sys.path:
    sys.path.insert(0, str(PASTA_PROJETO))

from src.config import carregar_config
from src.graph import consultar_assistente
from src.indexing import indexar_chunks


def exibir_resultado(estado):
    print("\n--- Chunks encontrados na busca semântica ---")
    for i, chunk in enumerate(estado.get("chunks_recuperados", []), start=1):
        print(f"  {i}. Chunk {chunk.chunk_id} ({chunk.titulo}) | similaridade: {chunk.similaridade:.4f}")

    rerankeados = estado.get("chunks_rerankeados", [])
    if rerankeados and rerankeados[0].nota_rerank is not None:
        print("\n--- Chunks após reranking ---")
        for i, chunk in enumerate(rerankeados, start=1):
            print(
                f"  {i}. Chunk {chunk.chunk_id} ({chunk.titulo}) "
                f"| nota: {chunk.nota_rerank:.1f}/10 | {chunk.motivo_rerank}"
            )

    selecionados = [c.chunk_id for c in estado.get("chunks_selecionados", [])]
    print(f"\nChunks usados na resposta: {selecionados or 'nenhum'}")

    print("\n=== Resposta ===")
    print(estado.get("resposta", ""))
    print()


def iniciar_chat(config, top_k, top_n, usar_rerank):
    print("Assistente Corporativo - Política de Viagens e Reembolsos")
    print("Digite sua pergunta (ou 'sair' para encerrar).\n")

    while True:
        try:
            pergunta = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAté mais!")
            break

        if not pergunta:
            continue
        if pergunta.lower() in ("sair", "exit", "quit"):
            print("Até mais!")
            break

        try:
            estado = consultar_assistente(
                pergunta=pergunta,
                config=config,
                top_k=top_k,
                rerank_top_n=top_n,
                usar_rerank=usar_rerank,
            )
            exibir_resultado(estado)
        except (ValueError, RuntimeError) as erro:
            print(f"\nAviso: {erro}\n")


def ler_argumentos():
    parser = argparse.ArgumentParser(
        description="Assistente corporativo com RAG, LangGraph, Gemini e ChromaDB."
    )
    parser.add_argument(
        "--index",
        action="store_true",
        help="Indexa os chunks da pasta chunks/ no ChromaDB.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Apaga a coleção anterior antes de indexar (usar junto com --index).",
    )
    parser.add_argument(
        "--ask",
        type=str,
        default=None,
        help="Faz uma pergunta única e imprime a resposta.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Quantidade de chunks retornados na busca semântica (Top-K).",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=None,
        help="Quantidade máxima de chunks enviados ao LLM após o reranking.",
    )
    parser.add_argument(
        "--no-rerank",
        action="store_true",
        help="Desliga o reranking para comparar o resultado.",
    )
    return parser.parse_args()


def main():
    args = ler_argumentos()
    config = carregar_config()

    if args.index:
        resumo = indexar_chunks(config, limpar=args.reset)
        print("Indexação concluída:")
        for chave, valor in resumo.items():
            print(f"  - {chave}: {valor}")
        if not args.ask:
            return

    usar_rerank = False if args.no_rerank else None

    if args.ask:
        estado = consultar_assistente(
            pergunta=args.ask,
            config=config,
            top_k=args.top_k,
            rerank_top_n=args.top_n,
            usar_rerank=usar_rerank,
        )
        exibir_resultado(estado)
        return

    iniciar_chat(config, args.top_k, args.top_n, usar_rerank)


if __name__ == "__main__":
    main()
