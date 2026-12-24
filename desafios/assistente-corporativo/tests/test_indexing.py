import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from src.config import carregar_config
from src.indexing import (
    abrir_colecao_chroma,
    carregar_chunks,
    extrair_metadados_arquivo,
    indexar_chunks,
)


class FakeEmbeddings:
    """Simula embeddings simples para testar o ChromaDB sem chamar a API real."""

    def embed_documents(self, textos):
        return [[float(len(texto)), float(idx + 1), 1.0] for idx, texto in enumerate(textos)]


class TestIndexing(unittest.TestCase):
    def test_extrair_metadados_arquivo(self):
        chunk_id, titulo = extrair_metadados_arquivo(Path("006_alimentacao.txt"))
        self.assertEqual(chunk_id, "006")
        self.assertEqual(titulo, "Alimentacao")

        chunk_id2, titulo2 = extrair_metadados_arquivo(Path("001_objetivo_e_abrangencia.txt"))
        self.assertEqual(chunk_id2, "001")
        self.assertEqual(titulo2, "Objetivo e abrangencia")

    def test_carregar_todos_os_15_chunks_originais(self):
        cfg = carregar_config(carregar_arquivo_env=False)
        chunks = carregar_chunks(cfg.chunks_dir)

        self.assertEqual(len(chunks), 15)
        self.assertEqual(chunks[0].chunk_id, "001")
        self.assertEqual(chunks[-1].chunk_id, "015")

        chunk_006 = next(c for c in chunks if c.chunk_id == "006")
        self.assertIn("R$ 120,00", chunk_006.conteudo)
        self.assertEqual(chunk_006.arquivo, "006_alimentacao.txt")

    def test_indexar_chunks_no_chromadb_sem_duplicar(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = replace(
                carregar_config(carregar_arquivo_env=False),
                chroma_dir=Path(tmpdir) / "chroma_teste",
                gemini_api_key="chave-fake",
            )

            with patch("src.indexing.criar_cliente_embeddings", return_value=FakeEmbeddings()):
                resumo1 = indexar_chunks(cfg, limpar=True)
                # Rodar uma segunda vez nao pode duplicar os 15 registros.
                resumo2 = indexar_chunks(cfg, limpar=False)

            self.assertEqual(resumo1["total_chunks"], 15)
            self.assertEqual(resumo1["dimensao_embedding"], 3)
            self.assertEqual(resumo2["total_chunks"], 15)

            colecao = abrir_colecao_chroma(cfg, limpar=False)
            self.assertEqual(colecao.count(), 15)

            registro = colecao.get(ids=["006"], include=["documents", "metadatas"])
            self.assertEqual(registro["metadatas"][0]["chunk_id"], "006")
            self.assertEqual(registro["metadatas"][0]["titulo"], "Alimentacao")
            self.assertIn("R$ 120,00", registro["documents"][0])


if __name__ == "__main__":
    unittest.main()
