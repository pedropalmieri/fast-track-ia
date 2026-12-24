import io
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main as cli
from src.schemas import Chunk


class TestMainCLI(unittest.TestCase):
    def test_ler_argumentos_com_ask_e_opcoes(self):
        argv = [
            "main.py",
            "--ask",
            "Qual o limite de alimentação?",
            "--top-k",
            "6",
            "--top-n",
            "2",
            "--no-rerank",
        ]
        with patch.object(sys, "argv", argv):
            args = cli.ler_argumentos()

        self.assertFalse(args.index)
        self.assertEqual(args.ask, "Qual o limite de alimentação?")
        self.assertEqual(args.top_k, 6)
        self.assertEqual(args.top_n, 2)
        self.assertTrue(args.no_rerank)

    def test_main_executa_indexacao(self):
        resumo_fake = {"total_chunks": 15, "dimensao_embedding": 3072}
        saida = io.StringIO()

        with patch.object(sys, "argv", ["main.py", "--index", "--reset"]), \
             patch("main.carregar_config", return_value="cfg-fake"), \
             patch("main.indexar_chunks", return_value=resumo_fake) as mock_index, \
             redirect_stdout(saida):
            cli.main()

        mock_index.assert_called_once_with("cfg-fake", limpar=True)
        self.assertIn("Indexação concluída", saida.getvalue())
        self.assertIn("total_chunks: 15", saida.getvalue())

    def test_main_executa_pergunta_unica_e_exibe_fontes(self):
        chunk_006 = Chunk(
            chunk_id="006",
            titulo="Alimentacao",
            arquivo="006_alimentacao.txt",
            conteudo="Limite de R$ 120,00.",
            similaridade=0.92,
            nota_rerank=9.8,
            motivo_rerank="Responde diretamente ao limite diário.",
        )
        estado_fake = {
            "chunks_recuperados": [chunk_006],
            "chunks_rerankeados": [chunk_006],
            "chunks_selecionados": [chunk_006],
            "resposta": "O limite é R$ 120,00 por dia. Fontes: Chunk 006.",
        }
        saida = io.StringIO()

        with patch.object(sys, "argv", ["main.py", "--ask", "Limite alimentação?", "--top-k", "4"]), \
             patch("main.carregar_config", return_value="cfg-fake"), \
             patch("main.consultar_assistente", return_value=estado_fake) as mock_consulta, \
             redirect_stdout(saida):
            cli.main()

        mock_consulta.assert_called_once_with(
            pergunta="Limite alimentação?",
            config="cfg-fake",
            top_k=4,
            rerank_top_n=None,
            usar_rerank=None,
        )
        texto = saida.getvalue()
        self.assertIn("Chunk 006", texto)
        self.assertIn("9.8/10", texto)
        self.assertIn("R$ 120,00", texto)


if __name__ == "__main__":
    unittest.main()
