import unittest

import evaluate


class TestEvaluate(unittest.TestCase):
    def test_possui_todas_as_9_perguntas_do_enunciado(self):
        self.assertEqual(len(evaluate.PERGUNTAS_TESTE), 9)
        self.assertEqual([p["id"] for p in evaluate.PERGUNTAS_TESTE], list(range(1, 10)))

    def test_avaliar_caso_com_multiplos_chunks(self):
        caso_3 = evaluate.PERGUNTAS_TESTE[2]
        recuperados = [{"chunk_id": "005"}, {"chunk_id": "006"}, {"chunk_id": "001"}]
        selecionados = [{"chunk_id": "005"}, {"chunk_id": "006"}]

        busca_ok, selecao_ok = evaluate.avaliar_resultado_caso(
            caso_3, recuperados, selecionados, "Limites de 350 e 120."
        )
        self.assertTrue(busca_ok)
        self.assertTrue(selecao_ok)

    def test_avaliar_caso_fora_da_base(self):
        caso_7 = evaluate.PERGUNTAS_TESTE[6]
        busca_ok, selecao_ok = evaluate.avaliar_resultado_caso(
            caso_7,
            [{"chunk_id": "001"}],
            [],
            "A documentacao nao contem informacoes sobre acompanhante.",
        )
        self.assertTrue(busca_ok)
        self.assertTrue(selecao_ok)

    def test_gerar_relatorio_markdown(self):
        registro_exemplo = {
            **evaluate.PERGUNTAS_TESTE[0],
            "chunks_recuperados": [
                {"chunk_id": "006", "titulo": "Alimentacao", "similaridade": 0.91}
            ],
            "chunks_rerankeados": [
                {"chunk_id": "006", "nota_rerank": 9.8, "motivo_rerank": "Fala do limite."}
            ],
            "chunks_selecionados": [{"chunk_id": "006"}],
            "resposta_gerada": "O limite e R$ 120,00.",
            "busca_ok": True,
            "selecao_ok": True,
        }
        info = {
            "executado_em": "2026-12-24 14:40:00",
            "llm_model": "gemini-3.5-flash-lite",
            "embedding_model": "gemini-embedding-001",
            "temperature": 0.0,
            "collection_name": "politica_viagens_corporativas",
            "top_k": 5,
            "top_n": 3,
            "usar_rerank": True,
        }
        md = evaluate.gerar_relatorio_markdown([registro_exemplo], info)
        self.assertIn("Evidências de Testes", md)
        self.assertIn("Pergunta 1", md)
        self.assertIn("R$ 120,00", md)


if __name__ == "__main__":
    unittest.main()
