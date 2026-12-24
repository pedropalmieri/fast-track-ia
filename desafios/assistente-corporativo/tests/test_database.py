import tempfile
import unittest
from pathlib import Path

from src.database import (
    criar_conversa,
    excluir_conversa,
    listar_conversas,
    obter_conversa,
    salvar_mensagem,
)


class TestDatabase(unittest.TestCase):
    def test_criar_listar_e_obter_conversas_separadas(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "chat_teste.db"

            conv1 = criar_conversa(db_path, usuario="pedropalmieri")
            conv2 = criar_conversa(db_path, usuario="pedropalmieri", titulo="Dúvidas de hospedagem")

            lista = listar_conversas(db_path, usuario="pedropalmieri")
            self.assertEqual(len(lista), 2)
            self.assertEqual(lista[0]["conversation_id"], conv2["conversation_id"])
            self.assertEqual(lista[1]["conversation_id"], conv1["conversation_id"])

            # A primeira pergunta do usuário atualiza o título padrão automaticamente.
            salvar_mensagem(db_path, conv1["conversation_id"], "usuario", "Qual o limite de alimentação?")
            salvar_mensagem(
                db_path,
                conv1["conversation_id"],
                "assistente",
                "R$ 120,00 por dia.",
                fontes=["006"],
                chunks_rerankeados=[{"chunk_id": "006", "nota_rerank": 10.0}],
            )

            detalhe1 = obter_conversa(db_path, conv1["conversation_id"])
            detalhe2 = obter_conversa(db_path, conv2["conversation_id"])

            self.assertEqual(detalhe1["titulo"], "Qual o limite de alimentação?")
            self.assertEqual(detalhe1["total_mensagens"], 2)
            self.assertEqual(detalhe1["mensagens"][1]["fontes"], ["006"])
            self.assertEqual(detalhe2["total_mensagens"], 0)

    def test_excluir_conversa_e_conversa_inexistente(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "chat_teste.db"
            conv = criar_conversa(db_path)
            salvar_mensagem(db_path, conv["conversation_id"], "usuario", "Olá")

            self.assertTrue(excluir_conversa(db_path, conv["conversation_id"]))
            self.assertFalse(excluir_conversa(db_path, conv["conversation_id"]))
            self.assertIsNone(obter_conversa(db_path, conv["conversation_id"]))

            with self.assertRaises(KeyError):
                salvar_mensagem(db_path, "id-inexistente", "usuario", "Teste")


if __name__ == "__main__":
    unittest.main()
