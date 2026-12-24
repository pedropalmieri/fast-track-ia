import argparse
import json
import sqlite3
import sys
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent
if str(PASTA_PROJETO) not in sys.path:
    sys.path.insert(0, str(PASTA_PROJETO))

from src.config import carregar_config
from src.indexing import abrir_colecao_chroma, inspecionar_indice


def inspecionar_chromadb(config, mostrar_vetores=True):
    """Mostra o que está gravado no ChromaDB (chunks, metadados e amostra dos embeddings)."""
    status = inspecionar_indice(config, incluir_texto=False)
    print("=" * 72)
    print("1) CHROMADB (BANCO VETORIAL)")
    print("=" * 72)
    print(f"Pasta local:        {status['pasta_chroma']}")
    print(f"Coleção:            {status['colecao']}")
    print(f"Modelo embedding:   {status['modelo_embedding']}")
    print(f"Chunks indexados:   {status['total_chunks_indexados']}/{status['total_arquivos_chunks']}")
    print(f"Sincronizado:       {'Sim' if status['sincronizado'] else 'Não (precisa reindexar)'}")

    if status["total_chunks_indexados"] == 0:
        print("\nNenhum chunk encontrado no ChromaDB. Rode 'python main.py --index --reset' ou POST /index.")
        return

    colecao = abrir_colecao_chroma(config, limpar=False)
    include = ["documents", "metadatas", "embeddings"] if mostrar_vetores else ["documents", "metadatas"]
    dados = colecao.get(include=include)

    ids = dados.get("ids", [])
    docs = dados.get("documents", [])
    metas = dados.get("metadatas", [])
    embs = dados.get("embeddings")

    dimensao = len(embs[0]) if embs is not None and len(embs) > 0 else 0
    if dimensao:
        print(f"Dimensão do vetor:  {dimensao} números por chunk")

    registros = []
    for idx, cid in enumerate(ids):
        meta = metas[idx] if idx < len(metas) and metas[idx] else {}
        doc = docs[idx] if idx < len(docs) and docs[idx] else ""
        amostra = ""
        if embs is not None and idx < len(embs) and len(embs[idx]) > 0:
            primeiros = [f"{float(v):.4f}" for v in embs[idx][:4]]
            amostra = f"[{', '.join(primeiros)}, ...]"
        registros.append((str(cid), meta.get("titulo", "-"), len(doc), amostra))

    registros.sort(key=lambda item: item[0])
    print("\nChunks gravados:")
    print(f"{'ID':<5} | {'Título':<36} | {'Chars':>5} | Amostra do vetor")
    print("-" * 72)
    for cid, titulo, chars, amostra in registros:
        print(f"{cid:<5} | {titulo[:36]:<36} | {chars:>5} | {amostra}")


def inspecionar_sqlite(config, conversation_id=None):
    """Mostra as tabelas, conversas e mensagens gravadas no SQLite."""
    caminho_db = Path(config.chat_db_path)
    print("\n" + "=" * 72)
    print("2) SQLITE (HISTÓRICO DE CONVERSAS)")
    print("=" * 72)
    print(f"Arquivo do banco:   {caminho_db}")

    if not caminho_db.exists():
        print("\nArquivo ainda não foi criado. Ele é gerado automaticamente na primeira conversa pela API ou chat React.")
        return

    conn = sqlite3.connect(caminho_db)
    conn.row_factory = sqlite3.Row
    try:
        tabelas = [
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        print(f"Tabelas encontradas: {', '.join(tabelas) if tabelas else 'nenhuma'}")
        if "conversas" not in tabelas or "mensagens" not in tabelas:
            print("As tabelas 'conversas' e 'mensagens' ainda não foram criadas.")
            return

        total_conv = conn.execute("SELECT COUNT(*) FROM conversas").fetchone()[0]
        total_msgs = conn.execute("SELECT COUNT(*) FROM mensagens").fetchone()[0]
        print(f"Total de conversas:  {total_conv}")
        print(f"Total de mensagens:  {total_msgs}")

        if conversation_id:
            conv = conn.execute(
                "SELECT id, usuario, titulo, criada_em, atualizada_em FROM conversas WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if not conv:
                print(f"\nConversa '{conversation_id}' não encontrada no SQLite.")
                return
            print(f"\nDetalhes da conversa #{conv['id']} ({conv['usuario']}) — {conv['titulo']}")
            msgs = conn.execute(
                "SELECT id, autor, conteudo, fontes_json, criada_em FROM mensagens WHERE conversa_id = ? ORDER BY id ASC",
                (conversation_id,),
            ).fetchall()
            for m in msgs:
                fontes = json.loads(m["fontes_json"] or "[]")
                tag_fontes = f" | Fontes: {', '.join(fontes)}" if fontes else ""
                trecho = " ".join(m["conteudo"].split())
                print(f"  [{m['criada_em']}] {m['autor'].upper()}{tag_fontes}")
                print(f"    {trecho[:180]}{'...' if len(trecho) > 180 else ''}")
            return

        conversas = conn.execute(
            """
            SELECT c.id, c.usuario, c.titulo, c.atualizada_em, COUNT(m.id) AS total_msgs
            FROM conversas c
            LEFT JOIN mensagens m ON m.conversa_id = c.id
            GROUP BY c.id
            ORDER BY c.atualizada_em DESC
            LIMIT 10
            """
        ).fetchall()

        if not conversas:
            print("\nNenhuma conversa gravada ainda.")
            return

        print("\nÚltimas conversas gravadas:")
        print(f"{'ID':<13} | {'Usuário':<14} | {'Msgs':>4} | {'Atualizada em':<19} | Título")
        print("-" * 72)
        for c in conversas:
            print(
                f"{c['id']:<13} | {c['usuario'][:14]:<14} | {c['total_msgs']:>4} | "
                f"{c['atualizada_em']:<19} | {c['titulo'][:36]}"
            )
    finally:
        conn.close()


def criar_parser():
    parser = argparse.ArgumentParser(
        description="Inspeciona rapidamente os dados gravados no ChromaDB e no SQLite."
    )
    parser.add_argument("--chroma", action="store_true", help="Mostra apenas os dados do ChromaDB.")
    parser.add_argument("--sqlite", action="store_true", help="Mostra apenas os dados do SQLite.")
    parser.add_argument(
        "--conversa",
        type=str,
        default=None,
        help="Mostra todas as mensagens de um conversation_id específico no SQLite.",
    )
    return parser


def main(argv=None):
    args = criar_parser().parse_args(argv)
    config = carregar_config()

    mostrar_todos = not args.chroma and not args.sqlite
    if mostrar_todos or args.chroma:
        inspecionar_chromadb(config)
    if mostrar_todos or args.sqlite or args.conversa:
        inspecionar_sqlite(config, conversation_id=args.conversa)


if __name__ == "__main__":
    main()
