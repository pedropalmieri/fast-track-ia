from contextlib import contextmanager
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

from src.logging_config import obter_logger

TITULO_PADRAO = "Nova conversa"
logger = obter_logger("database")


def _agora_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def _conectar(caminho_banco):
    caminho = Path(caminho_banco)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(caminho))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def inicializar_banco(caminho_banco):
    """Cria as tabelas de conversas e mensagens se ainda não existirem."""
    with _conectar(caminho_banco) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversas (
                id TEXT PRIMARY KEY,
                usuario TEXT NOT NULL,
                titulo TEXT NOT NULL,
                criada_em TEXT NOT NULL,
                atualizada_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversa_id TEXT NOT NULL,
                autor TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                fontes_json TEXT NOT NULL DEFAULT '[]',
                chunks_json TEXT NOT NULL DEFAULT '[]',
                criada_em TEXT NOT NULL,
                FOREIGN KEY (conversa_id) REFERENCES conversas(id) ON DELETE CASCADE
            );
            """
        )


def criar_conversa(caminho_banco, usuario="pedropalmieri", titulo=None):
    """Cria uma nova conversa vazia e retorna seus dados com conversation_id."""
    inicializar_banco(caminho_banco)
    conversation_id = uuid.uuid4().hex[:12]
    titulo_limpo = (titulo or "").strip() or TITULO_PADRAO
    agora = _agora_iso()

    with _conectar(caminho_banco) as conn:
        conn.execute(
            """
            INSERT INTO conversas (id, usuario, titulo, criada_em, atualizada_em)
            VALUES (?, ?, ?, ?, ?)
            """,
            (conversation_id, usuario, titulo_limpo, agora, agora),
        )

    logger.info("Conversa criada | id=%s | usuario=%s", conversation_id, usuario)
    return {
        "conversation_id": conversation_id,
        "usuario": usuario,
        "titulo": titulo_limpo,
        "total_mensagens": 0,
        "criada_em": agora,
        "atualizada_em": agora,
    }


def listar_conversas(caminho_banco, usuario="pedropalmieri"):
    """Lista as conversas salvas para o usuário, da mais recente para a mais antiga."""
    inicializar_banco(caminho_banco)
    with _conectar(caminho_banco) as conn:
        linhas = conn.execute(
            """
            SELECT
                c.id AS conversation_id,
                c.usuario,
                c.titulo,
                c.criada_em,
                c.atualizada_em,
                COUNT(m.id) AS total_mensagens
            FROM conversas c
            LEFT JOIN mensagens m ON m.conversa_id = c.id
            WHERE c.usuario = ?
            GROUP BY c.id
            ORDER BY c.atualizada_em DESC, c.rowid DESC
            """,
            (usuario,),
        ).fetchall()

    return [dict(linha) for linha in linhas]


def obter_conversa(caminho_banco, conversation_id):
    """Retorna os metadados e o histórico completo de mensagens de uma conversa."""
    inicializar_banco(caminho_banco)
    with _conectar(caminho_banco) as conn:
        conversa = conn.execute(
            """
            SELECT id AS conversation_id, usuario, titulo, criada_em, atualizada_em
            FROM conversas
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if conversa is None:
            return None

        linhas_msg = conn.execute(
            """
            SELECT id, autor, conteudo, fontes_json, chunks_json, criada_em
            FROM mensagens
            WHERE conversa_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()

    mensagens = []
    for row in linhas_msg:
        mensagens.append(
            {
                "id": row["id"],
                "autor": row["autor"],
                "conteudo": row["conteudo"],
                "fontes": json.loads(row["fontes_json"]),
                "chunks_rerankeados": json.loads(row["chunks_json"]),
                "criada_em": row["criada_em"],
            }
        )

    return {
        **dict(conversa),
        "total_mensagens": len(mensagens),
        "mensagens": mensagens,
    }


def salvar_mensagem(
    caminho_banco,
    conversation_id,
    autor,
    conteudo,
    fontes=None,
    chunks_rerankeados=None,
):
    """Grava uma mensagem na conversa e atualiza o horário (e título, se for a 1ª pergunta)."""
    inicializar_banco(caminho_banco)
    agora = _agora_iso()
    fontes_lista = fontes or []
    chunks_lista = chunks_rerankeados or []

    with _conectar(caminho_banco) as conn:
        conversa = conn.execute(
            "SELECT titulo FROM conversas WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if conversa is None:
            raise KeyError(f"Conversa não encontrada: {conversation_id}")

        cursor = conn.execute(
            """
            INSERT INTO mensagens (conversa_id, autor, conteudo, fontes_json, chunks_json, criada_em)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                autor,
                conteudo,
                json.dumps(fontes_lista, ensure_ascii=False),
                json.dumps(chunks_lista, ensure_ascii=False),
                agora,
            ),
        )
        msg_id = cursor.lastrowid

        # Se a conversa ainda estiver com o título padrão, usa o início da 1ª pergunta.
        novo_titulo = conversa["titulo"]
        if autor == "usuario" and conversa["titulo"] == TITULO_PADRAO:
            resumo = " ".join(conteudo.strip().split())
            novo_titulo = resumo[:55] + ("..." if len(resumo) > 55 else "")

        conn.execute(
            "UPDATE conversas SET titulo = ?, atualizada_em = ? WHERE id = ?",
            (novo_titulo, agora, conversation_id),
        )

    logger.info(
        "Mensagem salva | conversa=%s | autor=%s | fontes=%s",
        conversation_id,
        autor,
        fontes_lista,
    )
    return {
        "id": msg_id,
        "conversation_id": conversation_id,
        "titulo_conversa": novo_titulo,
        "autor": autor,
        "conteudo": conteudo,
        "fontes": fontes_lista,
        "chunks_rerankeados": chunks_lista,
        "criada_em": agora,
    }


def excluir_conversa(caminho_banco, conversation_id):
    """Exclui uma conversa e todas as mensagens associadas. Retorna True se removeu."""
    inicializar_banco(caminho_banco)
    with _conectar(caminho_banco) as conn:
        cursor = conn.execute("DELETE FROM conversas WHERE id = ?", (conversation_id,))
        removida = cursor.rowcount > 0
    if removida:
        logger.info("Conversa removida | id=%s", conversation_id)
    return removida
