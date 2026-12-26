import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import carregar_config
from src.generation import RESPOSTA_SEM_CONTEXTO
from src.guardrails import RESPOSTA_AJUDA_ESCOPO, RESPOSTA_FRUSTRACAO
from src.graph import consultar_assistente, criar_grafo_rag
from src.indexing import indexar_chunks
from src.schemas import AvaliacaoChunk, ResultadoRerank


class FakeKeywordEmbeddings:
    PALAVRAS = [
        "alimentação",
        "hospedagem",
        "adiantamento",
        "emergencial",
        "reembols",
        "viagem",
        "acompanhante",
    ]

    def _vetorizar(self, texto):
        texto_min = texto.lower()
        return [1.0 if p in texto_min else 0.05 for p in self.PALAVRAS]

    def embed_documents(self, textos):
        return [self._vetorizar(t) for t in textos]

    def embed_query(self, texto):
        return self._vetorizar(texto)


class TestLangGraphFlow(unittest.TestCase):
    def test_grafo_contem_os_tres_nos_esperados(self):
        cfg = carregar_config(carregar_arquivo_env=False)
        app = criar_grafo_rag(cfg)
        self.assertEqual(list(app.nodes.keys()), ["__start__", "retrieve", "rerank", "generate"])

    def test_fluxo_completo_com_rerank_e_geracao(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )
            fake_emb = FakeKeywordEmbeddings()

            rerank_mock = MagicMock()
            rerank_mock.with_structured_output.return_value.invoke.return_value = ResultadoRerank(
                avaliacoes=[
                    AvaliacaoChunk(
                        chunk_id="006",
                        nota=9.8,
                        motivo="Define limite de R$ 120,00 por dia para alimentacao.",
                    )
                ]
            )

            gen_mock = MagicMock()
            gen_mock.invoke.return_value = MagicMock(
                content="O limite diario de alimentacao e de R$ 120,00. Fontes: Chunk 006."
            )

            with patch("src.indexing.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.ChatGoogleGenerativeAI", return_value=rerank_mock), \
                 patch("src.generation.ChatGoogleGenerativeAI", return_value=gen_mock):
                indexar_chunks(cfg, limpar=True)
                estado = consultar_assistente(
                    "Qual o limite de reembolso para alimentação?",
                    cfg,
                    top_k=5,
                    rerank_top_n=3,
                )

            self.assertEqual(len(estado["chunks_recuperados"]), 5)
            self.assertEqual([c.chunk_id for c in estado["chunks_selecionados"]], ["006"])
            self.assertEqual(estado["fontes"], ["006"])
            self.assertIn("120,00", estado["resposta"])

    def test_fluxo_pergunta_fora_da_base_retorna_sem_contexto(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )
            fake_emb = FakeKeywordEmbeddings()

            rerank_mock = MagicMock()
            rerank_mock.with_structured_output.return_value.invoke.return_value = ResultadoRerank(
                avaliacoes=[]
            )

            with patch("src.indexing.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.ChatGoogleGenerativeAI", return_value=rerank_mock), \
                 patch("src.generation.ChatGoogleGenerativeAI") as gen_cls:
                indexar_chunks(cfg, limpar=True)
                estado = consultar_assistente("Posso levar acompanhante?", cfg)

            self.assertEqual(estado["chunks_selecionados"], [])
            self.assertEqual(estado["resposta"], RESPOSTA_SEM_CONTEXTO)
            self.assertEqual(estado["fontes"], [])
            gen_cls.assert_not_called()

    def test_fluxo_sem_rerank_usa_os_top_n_da_busca_semantica(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )
            fake_emb = FakeKeywordEmbeddings()
            gen_mock = MagicMock()
            gen_mock.invoke.return_value = MagicMock(content="Resposta sem rerank.")

            with patch("src.indexing.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.retrieval.criar_cliente_embeddings", return_value=fake_emb), \
                 patch("src.generation.ChatGoogleGenerativeAI", return_value=gen_mock):
                indexar_chunks(cfg, limpar=True)
                estado = consultar_assistente(
                    "Qual o limite de alimentação?",
                    cfg,
                    top_k=5,
                    rerank_top_n=2,
                    usar_rerank=False,
                )

            self.assertEqual(len(estado["chunks_selecionados"]), 2)
            self.assertIn("Resposta sem rerank.", estado["resposta"])
            self.assertIn("Fontes:", estado["resposta"])

    def test_fluxo_pergunta_generica_de_ajuda_direciona_para_temas_da_base(self):
        cfg = carregar_config(carregar_arquivo_env=False)
        estado = consultar_assistente("Sobre o que mais você pode me ajudar?", cfg)
        self.assertEqual(estado["resposta"], RESPOSTA_AJUDA_ESCOPO)
        self.assertEqual(estado["fontes"], [])
        self.assertGreaterEqual(len(estado["sugestoes"]), 3)
        self.assertFalse(estado["bloqueado_guardrail"])

    def test_fluxo_frustracao_responde_com_empatia_e_sugestoes(self):
        cfg = carregar_config(carregar_arquivo_env=False)
        estado = consultar_assistente("você não sabe de nada", cfg)
        self.assertEqual(estado["resposta"], RESPOSTA_FRUSTRACAO)
        self.assertEqual(estado["fontes"], [])
        self.assertGreaterEqual(len(estado["sugestoes"]), 3)
        self.assertFalse(estado["bloqueado_guardrail"])


if __name__ == "__main__":
    unittest.main()
