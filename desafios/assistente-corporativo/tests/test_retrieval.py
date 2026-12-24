import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from src.config import carregar_config
from src.indexing import indexar_chunks
from src.retrieval import buscar_chunks


class FakeKeywordEmbeddings:
    """Gera vetores simples baseados em palavras-chave para testar a busca semantica."""

    PALAVRAS = [
        "alimentação",
        "hospedagem",
        "adiantamento",
        "emergencial",
        "reembols",
        "passagens",
        "prestação de contas",
    ]

    def _vetorizar(self, texto):
        texto_min = texto.lower()
        return [1.0 if palavra in texto_min else 0.05 for palavra in self.PALAVRAS]

    def embed_documents(self, textos):
        return [self._vetorizar(texto) for texto in textos]

    def embed_query(self, texto):
        return self._vetorizar(texto)


class TestRetrieval(unittest.TestCase):
    def test_buscar_chunks_retorna_top_k_ordenado_por_similaridade(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )
            fake_emb = FakeKeywordEmbeddings()

            with patch("src.indexing.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.criar_cliente_embeddings", return_value=fake_emb):
                indexar_chunks(cfg, limpar=True)
                resultados = buscar_chunks(
                    "Qual e o limite de reembolso para alimentação?",
                    cfg,
                    top_k=4,
                )

            self.assertEqual(len(resultados), 4)
            self.assertEqual(resultados[0].chunk_id, "006")
            self.assertGreaterEqual(resultados[0].similaridade, resultados[1].similaridade)

    def test_top_k_maior_que_total_limita_aos_15_chunks(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )
            fake_emb = FakeKeywordEmbeddings()

            with patch("src.indexing.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.criar_cliente_embeddings", return_value=fake_emb):
                indexar_chunks(cfg, limpar=True)
                resultados = buscar_chunks("alimentação", cfg, top_k=50)

            self.assertEqual(len(resultados), 15)

    def test_erro_quando_banco_vazio_ou_pergunta_vazia(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_vazio",
                gemini_api_key="chave-fake",
            )

            with self.assertRaises(ValueError):
                buscar_chunks("   ", cfg)

            with self.assertRaises(RuntimeError):
                buscar_chunks("Qual o limite de hospedagem?", cfg)


if __name__ == "__main__":
    unittest.main()
