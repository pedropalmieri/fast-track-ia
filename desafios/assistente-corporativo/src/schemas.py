from dataclasses import dataclass
from typing import Optional

from pydantic import BaseModel, Field


@dataclass
class Chunk:
    """Representa um trecho da política, com seus metadados e notas de busca."""

    chunk_id: str
    titulo: str
    arquivo: str
    conteudo: str
    similaridade: float = 0.0
    nota_rerank: Optional[float] = None
    motivo_rerank: Optional[str] = None


class AvaliacaoChunk(BaseModel):
    """Nota de relevância (0 a 10) que o modelo dá para cada chunk no reranking."""

    chunk_id: str = Field(description="ID do chunk avaliado, por exemplo: '006'.")
    nota: float = Field(
        ge=0.0,
        le=10.0,
        description="Nota de 0 a 10 indicando se o trecho ajuda a responder a pergunta.",
    )
    motivo: str = Field(
        description="Explicação curta em português do motivo da nota."
    )


class ResultadoRerank(BaseModel):
    """Lista de avaliações retornada pelo Gemini na etapa de reranking."""

    avaliacoes: list[AvaliacaoChunk]
