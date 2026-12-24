import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import carregar_config
from src.indexing import indexar_chunks
from src.retrieval import buscar_chunks, reordenar_chunks
from src.schemas import AvaliacaoChunk, Chunk, ResultadoRerank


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


class TestReranking(unittest.TestCase):
    def _criar_candidatos(self):
        return [
            Chunk("001", "Objetivo", "001_objetivo.txt", "Regras gerais.", similaridade=0.80),
            Chunk("005", "Hospedagem", "005_hospedagem.txt", "Limite de R$ 350,00.", similaridade=0.72),
            Chunk("006", "Alimentacao", "006_alimentacao.txt", "Limite de R$ 120,00.", similaridade=0.70),
        ]

    def test_reordenar_chunks_prioriza_notas_maiores_e_normaliza_id(self):
        cfg = replace(
            carregar_config(carregar_arquivo_env=False),
            gemini_api_key="chave-fake",
            rerank_min_score=3.0,
        )
        candidatos = self._criar_candidatos()

        # Mesmo com ID formatado como "Chunk 6", o normalizador casa com "006".
        saida_fake = ResultadoRerank(
            avaliacoes=[
                AvaliacaoChunk(chunk_id="001", nota=1.5, motivo="Muito generico."),
                AvaliacaoChunk(chunk_id="005", nota=9.0, motivo="Traz limite de hospedagem."),
                AvaliacaoChunk(chunk_id="Chunk 6", nota=9.8, motivo="Traz limite de alimentacao."),
            ]
        )
        llm_mock = MagicMock()
        llm_mock.with_structured_output.return_value.invoke.return_value = saida_fake

        with patch("src.retrieval.ChatGoogleGenerativeAI", return_value=llm_mock):
            avaliados, selecionados = reordenar_chunks(
                "Quais os limites de hospedagem e alimentacao?",
                candidatos,
                cfg,
                top_n=2,
            )

        self.assertEqual([c.chunk_id for c in avaliados], ["006", "005", "001"])
        self.assertEqual([c.chunk_id for c in selecionados], ["006", "005"])

    def test_reordenar_descarta_todos_quando_pergunta_fora_da_base(self):
        cfg = replace(
            carregar_config(carregar_arquivo_env=False),
            gemini_api_key="chave-fake",
            rerank_min_score=3.0,
        )
        candidatos = self._criar_candidatos()

        saida_fake = ResultadoRerank(
            avaliacoes=[
                AvaliacaoChunk(chunk_id="001", nota=1.0, motivo="Nao fala de acompanhante."),
                AvaliacaoChunk(chunk_id="005", nota=0.5, motivo="Nao fala de acompanhante."),
                AvaliacaoChunk(chunk_id="006", nota=0.0, motivo="Nao fala de acompanhante."),
            ]
        )
        llm_mock = MagicMock()
        llm_mock.with_structured_output.return_value.invoke.return_value = saida_fake

        with patch("src.retrieval.ChatGoogleGenerativeAI", return_value=llm_mock):
            avaliados, selecionados = reordenar_chunks(
                "Posso levar acompanhante?",
                candidatos,
                cfg,
            )

        self.assertEqual(len(avaliados), 3)
        self.assertEqual(selecionados, [])

    def test_reordenar_lista_vazia(self):
        cfg = carregar_config(carregar_arquivo_env=False)
        self.assertEqual(reordenar_chunks("Pergunta", [], cfg), ([], []))


if __name__ == "__main__":
    unittest.main()
