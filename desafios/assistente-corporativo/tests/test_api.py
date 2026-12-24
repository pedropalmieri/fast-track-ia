import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
from src.config import carregar_config
from src.schemas import Chunk


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_health_retorna_status_e_contagem(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_api",
            )
            with patch("api.carregar_config", return_value=cfg):
                resp = self.client.get("/health")

        self.assertEqual(resp.status_code, 200)
        dados = resp.json()
        self.assertEqual(dados["status"], "ok")
        self.assertEqual(dados["chunks_indexados"], 0)
        self.assertEqual(dados["modelo_llm"], cfg.llm_model)

    def test_index_executa_indexacao(self):
        resumo_fake = {"total_chunks": 15, "dimensao_embedding": 3072}
        with patch("api.carregar_config", return_value="cfg-fake"), \
             patch("api.indexar_chunks", return_value=resumo_fake) as mock_idx:
            resp = self.client.post("/index", json={"reset": True})

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["total_chunks"], 15)
        mock_idx.assert_called_once_with("cfg-fake", limpar=True)

    def test_ask_retorna_resposta_e_fontes(self):
        chunk_006 = Chunk(
            chunk_id="006",
            titulo="Alimentacao",
            arquivo="006_alimentacao.txt",
            conteudo="Limite de R$ 120,00.",
            similaridade=0.88,
            nota_rerank=10.0,
            motivo_rerank="Responde diretamente.",
        )
        estado_fake = {
            "resposta": "O limite diário é de R$ 120,00. Fontes: Chunk 006",
            "fontes": ["006"],
            "chunks_recuperados": [chunk_006],
            "chunks_rerankeados": [chunk_006],
            "chunks_selecionados": [chunk_006],
        }

        with patch("api.carregar_config", return_value="cfg-fake"), \
             patch("api.consultar_assistente", return_value=estado_fake) as mock_ask:
            resp = self.client.post(
                "/ask",
                json={"pergunta": "Qual o limite de alimentação?", "top_k": 5, "usar_rerank": True},
            )

        self.assertEqual(resp.status_code, 200)
        dados = resp.json()
        self.assertEqual(dados["fontes"], ["006"])
        self.assertIn("120,00", dados["resposta"])
        self.assertEqual(len(dados["chunks_selecionados"]), 1)
        mock_ask.assert_called_once_with(
            pergunta="Qual o limite de alimentação?",
            config="cfg-fake",
            top_k=5,
            rerank_top_n=None,
            usar_rerank=True,
        )

    def test_ask_rejeita_pergunta_em_branco(self):
        resp = self.client.post("/ask", json={"pergunta": "   "})
        self.assertEqual(resp.status_code, 400)

    def test_ask_retorna_409_quando_banco_vazio(self):
        with patch("api.carregar_config", return_value="cfg-fake"), \
             patch("api.consultar_assistente", side_effect=RuntimeError("Banco vazio")):
            resp = self.client.post("/ask", json={"pergunta": "Teste"})

        self.assertEqual(resp.status_code, 409)

    def test_rota_raiz_serve_chat_react(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Assistente Corporativo", resp.text)
        self.assertIn("/static/app.js", resp.text)


if __name__ == "__main__":
    unittest.main()
