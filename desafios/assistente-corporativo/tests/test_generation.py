import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from src.config import carregar_config
from src.generation import RESPOSTA_SEM_CONTEXTO, gerar_resposta, montar_contexto
from src.schemas import Chunk


class TestGeneration(unittest.TestCase):
    def test_montar_contexto_inclui_origem_e_conteudo(self):
        chunks = [
            Chunk("005", "Hospedagem", "005_hospedagem.txt", "Limite de R$ 350,00."),
            Chunk("006", "Alimentacao", "006_alimentacao.txt", "Limite de R$ 120,00."),
        ]
        contexto = montar_contexto(chunks)

        self.assertIn("Chunk 005", contexto)
        self.assertIn("005_hospedagem.txt", contexto)
        self.assertIn("R$ 350,00", contexto)
        self.assertIn("Chunk 006", contexto)
        self.assertIn("R$ 120,00", contexto)

    def test_sem_chunks_gera_resposta_guiada_com_temas_indexados(self):
        cfg = replace(carregar_config(carregar_arquivo_env=False), gemini_api_key="chave-fake")
        llm_mock = MagicMock()
        llm_mock.invoke.return_value = MagicMock(
            content=(
                "A documentação disponibilizada sobre a Política de Viagens Corporativas não contém "
                "informações sobre acompanhantes. Posso ajudar com hospedagem ou alimentação."
            )
        )

        with patch("src.generation.ChatGoogleGenerativeAI", return_value=llm_mock):
            contexto, resposta, fontes = gerar_resposta("Posso levar acompanhante?", [], cfg)

        self.assertEqual(contexto, "")
        self.assertIn("não contém", resposta)
        self.assertEqual(fontes, [])
        llm_mock.invoke.assert_called_once()
        # Garante que os temas reais indexados foram enviados ao prompt de redirecionamento.
        mensagens = llm_mock.invoke.call_args[0][0]
        self.assertIn("Alimentacao", mensagens[1].content)
        self.assertIn("Hospedagem", mensagens[1].content)

    def test_sem_chunks_usa_fallback_estatico_se_llm_falhar(self):
        cfg = replace(carregar_config(carregar_arquivo_env=False), gemini_api_key="chave-fake")

        with patch("src.generation.ChatGoogleGenerativeAI", side_effect=RuntimeError("Falha de rede")):
            contexto, resposta, fontes = gerar_resposta("Posso levar acompanhante?", [], cfg)

        self.assertEqual(contexto, "")
        self.assertEqual(resposta, RESPOSTA_SEM_CONTEXTO)
        self.assertEqual(fontes, [])

    def test_gerar_resposta_com_chunks_retorna_texto_e_fontes(self):
        cfg = replace(carregar_config(carregar_arquivo_env=False), gemini_api_key="chave-fake")
        chunks = [
            Chunk("006", "Alimentacao", "006_alimentacao.txt", "Limite de R$ 120,00 por dia."),
        ]

        llm_mock = MagicMock()
        llm_mock.invoke.return_value = MagicMock(
            content="O limite diario e de R$ 120,00. Fontes: Chunk 006."
        )

        with patch("src.generation.ChatGoogleGenerativeAI", return_value=llm_mock):
            contexto, resposta, fontes = gerar_resposta(
                "Qual o limite de alimentacao?",
                chunks,
                cfg,
            )

        self.assertIn("Chunk 006", contexto)
        self.assertIn("R$ 120,00", resposta)
        self.assertEqual(fontes, ["006"])
        llm_mock.invoke.assert_called_once()

    def test_gerar_resposta_trata_retorno_em_lista_de_blocos(self):
        cfg = replace(carregar_config(carregar_arquivo_env=False), gemini_api_key="chave-fake")
        chunks = [Chunk("010", "Prazo", "010_prazo.txt", "Prazo de 5 dias uteis.")]

        llm_mock = MagicMock()
        llm_mock.invoke.return_value = MagicMock(
            content=[{"type": "text", "text": "Prazo de 5 dias uteis."}]
        )

        with patch("src.generation.ChatGoogleGenerativeAI", return_value=llm_mock):
            _, resposta, fontes = gerar_resposta("Qual o prazo?", chunks, cfg)

        self.assertIn("Prazo de 5 dias uteis.", resposta)
        self.assertIn("Fontes: Chunk 010", resposta)
        self.assertEqual(fontes, ["010"])


if __name__ == "__main__":
    unittest.main()
