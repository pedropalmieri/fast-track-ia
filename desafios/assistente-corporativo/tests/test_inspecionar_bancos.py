import io
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import inspecionar_bancos
from src.config import carregar_config
from src.database import criar_conversa, salvar_mensagem
from src.indexing import indexar_chunks


class _EmbeddingsFake:
    def embed_documents(self, textos):
        return [[0.1, 0.2, 0.3, 0.4] for _ in textos]


class TestInspecionarBancos(unittest.TestCase):
    def test_inspeciona_chromadb_e_sqlite_com_dados_reais_em_pasta_temporaria(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=base / "chroma_tmp",
                chat_db_path=base / "chat_tmp.db",
            )

            with patch("src.indexing.criar_cliente_embeddings", return_value=_EmbeddingsFake()):
                indexar_chunks(cfg, limpar=True)

            conv = criar_conversa(cfg.chat_db_path, usuario="pedropalmieri")
            salvar_mensagem(cfg.chat_db_path, conv["conversation_id"], "usuario", "Qual o limite de alimentação?")
            salvar_mensagem(
                cfg.chat_db_path,
                conv["conversation_id"],
                "assistente",
                "O limite é R$ 120,00 por dia.",
                fontes=["006"],
            )

            saida = io.StringIO()
            with (
                patch("inspecionar_bancos.carregar_config", return_value=cfg),
                redirect_stdout(saida),
            ):
                inspecionar_bancos.main([])

            texto = saida.getvalue()
            self.assertIn("1) CHROMADB", texto)
            self.assertIn("15/15", texto)
            self.assertIn("Dimensão do vetor:  4 números por chunk", texto)
            self.assertIn("2) SQLITE", texto)
            self.assertIn("Total de conversas:  1", texto)
            self.assertIn("Total de mensagens:  2", texto)
            self.assertIn(conv["conversation_id"], texto)


if __name__ == "__main__":
    unittest.main()
