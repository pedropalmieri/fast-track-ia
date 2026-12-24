import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import carregar_config
from src.indexing import indexar_chunks, inspecionar_indice
from src.quality import (
    NotaQualidade,
    avaliar_resposta_juiz,
    calcular_scorecard_rag,
    verificar_fatos_resposta,
)


class FakeEmb:
    def embed_documents(self, textos):
        return [[float(len(t)), 1.0] for t in textos]


class TestQuality(unittest.TestCase):
    def test_detecta_chunk_alterado_que_precisa_reindexar(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            chunks_tmp = Path(tmpdir) / "chunks"
            chunks_tmp.mkdir()
            arq = chunks_tmp / "001_teste.txt"
            arq.write_text("Regra original de viagem.", encoding="utf-8")

            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chunks_dir=chunks_tmp,
                chroma_dir=Path(tmpdir) / "chroma_drift",
                gemini_api_key="chave-fake",
            )

            with patch("src.indexing.criar_cliente_embeddings", return_value=FakeEmb()):
                indexar_chunks(cfg, limpar=True)

            status_ok = inspecionar_indice(cfg)
            self.assertFalse(status_ok["precisa_reindexar"])
            self.assertEqual(status_ok["chunks_alterados"], [])

            # Modifica o arquivo em disco sem reindexar -> diagnóstico deve acusar drift!
            arq.write_text("Regra NOVA alterada sem reindexar.", encoding="utf-8")
            status_drift = inspecionar_indice(cfg)
            self.assertTrue(status_drift["precisa_reindexar"])
            self.assertEqual(status_drift["chunks_alterados"], ["001"])

    def test_verificar_fatos_resposta(self):
        fatos = ["120,00", "café da manhã", ["bebidas alcoólicas", "álcool"]]
        ok = verificar_fatos_resposta(
            "O limite é R$ 120,00 com café da manhã. Bebidas alcoólicas não entram.",
            fatos,
        )
        self.assertEqual(ok["taxa_pct"], 100.0)
        self.assertEqual(ok["faltantes"], [])

        parcial = verificar_fatos_resposta("O limite é R$ 120,00.", fatos)
        self.assertEqual(parcial["encontrados"], 1)
        self.assertEqual(len(parcial["faltantes"]), 2)

    def test_avaliar_resposta_juiz_mockado(self):
        cfg = replace(carregar_config(carregar_arquivo_env=False), gemini_api_key="chave-fake")
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value.invoke.return_value = NotaQualidade(
            fidelidade=10.0,
            coerencia=9.5,
            completude=9.5,
            justificativa="Resposta fiel e completa.",
        )

        with patch("src.quality.ChatGoogleGenerativeAI", return_value=mock_llm):
            nota = avaliar_resposta_juiz(
                "Qual o limite?",
                "R$ 120,00.",
                [{"chunk_id": "006", "titulo": "Alimentacao", "conteudo": "Limite R$ 120,00."}],
                "Limite de R$ 120,00.",
                cfg,
            )

        self.assertEqual(nota["fidelidade"], 10.0)
        self.assertGreater(nota["media"], 9.5)

    def test_calcular_scorecard_saudavel_e_com_alerta(self):
        resultados_ok = [
            {
                "chunks_esperados": ["006"],
                "chunks_recuperados": [{"chunk_id": "006"}, {"chunk_id": "005"}],
                "chunks_selecionados": [{"chunk_id": "006"}],
                "busca_ok": True,
                "selecao_ok": True,
                "fatos": {"taxa_pct": 100.0},
                "juiz": {"fidelidade": 10.0, "coerencia": 10.0, "completude": 10.0},
            },
            {
                "chunks_esperados": [],
                "chunks_recuperados": [{"chunk_id": "001"}, {"chunk_id": "002"}],
                "chunks_selecionados": [],
                "busca_ok": True,
                "selecao_ok": True,
                "fatos": {"taxa_pct": 100.0},
                "juiz": {"fidelidade": 10.0, "coerencia": 10.0, "completude": 10.0},
            },
        ]
        card = calcular_scorecard_rag(resultados_ok, {"indexado": True, "precisa_reindexar": False})
        self.assertEqual(card["status_geral"], "SAUDÁVEL")
        self.assertEqual(card["retrieval"]["recall_at_k_pct"], 100.0)
        self.assertEqual(card["retrieval"]["top1_hit_rate_pct"], 100.0)
        self.assertEqual(card["reranking"]["reducao_ruido_pct"], 75.0)

        card_alerta = calcular_scorecard_rag(resultados_ok, {"indexado": True, "precisa_reindexar": True})
        self.assertEqual(card_alerta["status_geral"], "ATENÇÃO")


if __name__ == "__main__":
    unittest.main()
