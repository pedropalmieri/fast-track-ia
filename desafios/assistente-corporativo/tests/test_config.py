import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from src.config import carregar_config
from src.schemas import AvaliacaoChunk, Chunk


class TestConfig(unittest.TestCase):
    def test_carrega_valores_padrao(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = carregar_config(carregar_arquivo_env=False)

        self.assertEqual(cfg.llm_model, "gemini-3.5-flash-lite")
        self.assertEqual(cfg.embedding_model, "gemini-embedding-001")
        self.assertEqual(cfg.top_k, 5)
        self.assertEqual(cfg.rerank_top_n, 3)
        self.assertTrue(cfg.use_rerank)
        self.assertEqual(cfg.collection_name, "politica_viagens_corporativas")

    def test_le_variaveis_personalizadas(self):
        env_fake = {
            "GEMINI_API_KEY": "chave-teste-123",
            "RETRIEVAL_TOP_K": "8",
            "RERANK_TOP_N": "4",
            "ENABLE_RERANK": "false",
            "GEMINI_TEMPERATURE": "0.2",
        }
        with patch.dict(os.environ, env_fake, clear=True):
            cfg = carregar_config(carregar_arquivo_env=False)

        self.assertEqual(cfg.exigir_api_key(), "chave-teste-123")
        self.assertEqual(cfg.top_k, 8)
        self.assertEqual(cfg.rerank_top_n, 4)
        self.assertFalse(cfg.use_rerank)
        self.assertAlmostEqual(cfg.temperature, 0.2)

    def test_aceita_google_api_key_como_alternativa(self):
        with patch.dict(os.environ, {"GOOGLE_API_KEY": "chave-google"}, clear=True):
            cfg = carregar_config(carregar_arquivo_env=False)
        self.assertEqual(cfg.exigir_api_key(), "chave-google")

    def test_erro_quando_api_key_ausente_ou_placeholder(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = carregar_config(carregar_arquivo_env=False)
            with self.assertRaises(ValueError):
                cfg.exigir_api_key()

        with patch.dict(os.environ, {"GEMINI_API_KEY": "sua_chave_aqui"}, clear=True):
            cfg = carregar_config(carregar_arquivo_env=False)
            with self.assertRaises(ValueError):
                cfg.exigir_api_key()

    def test_erro_quando_top_k_invalido(self):
        with patch.dict(os.environ, {"RETRIEVAL_TOP_K": "0"}, clear=True):
            with self.assertRaises(ValueError):
                carregar_config(carregar_arquivo_env=False)


class TestSchemas(unittest.TestCase):
    def test_criacao_de_chunk(self):
        chunk = Chunk(
            chunk_id="006",
            titulo="Alimentacao",
            arquivo="006_alimentacao.txt",
            conteudo="Limite de R$ 120,00 por dia.",
        )
        self.assertEqual(chunk.chunk_id, "006")
        self.assertEqual(chunk.similaridade, 0.0)
        self.assertIsNone(chunk.nota_rerank)

    def test_validacao_nota_rerank_entre_0_e_10(self):
        ok = AvaliacaoChunk(chunk_id="006", nota=9.5, motivo="Responde direto.")
        self.assertEqual(ok.nota, 9.5)

        with self.assertRaises(ValidationError):
            AvaliacaoChunk(chunk_id="006", nota=12.0, motivo="Fora do limite.")


if __name__ == "__main__":
    unittest.main()
