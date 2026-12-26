from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from src.generation import gerar_resposta
from src.guardrails import (
    RESPOSTA_BLOQUEIO_GUARDRAIL,
    classificar_intencao_conversacional,
    sugerir_proximas_perguntas,
    validar_pergunta_entrada,
)
from src.logging_config import obter_logger
from src.retrieval import buscar_chunks, reordenar_chunks
from src.schemas import Chunk

logger = obter_logger("graph")


class EstadoRAG(TypedDict, total=False):
    """Dados compartilhados entre os nós do grafo no LangGraph."""

    pergunta: str
    top_k: int
    rerank_top_n: int
    usar_rerank: bool
    chunks_recuperados: list[Chunk]
    chunks_rerankeados: list[Chunk]
    chunks_selecionados: list[Chunk]
    contexto: str
    resposta: str
    fontes: list[str]
    sugestoes: list[str]
    bloqueado_guardrail: bool


def criar_grafo_rag(config):
    """Monta o fluxo no LangGraph: START -> retrieve -> rerank -> generate -> END."""

    def retrieve(estado):
        # Passo 1: busca semântica no ChromaDB usando o Top-K configurado.
        top_k = estado.get("top_k", config.top_k)
        recuperados = buscar_chunks(estado["pergunta"], config, top_k=top_k)
        return {"chunks_recuperados": recuperados}

    def rerank(estado):
        # Passo 2: reordena os chunks por relevância (ou pula se rerank estiver desligado).
        recuperados = estado.get("chunks_recuperados", [])
        top_n = estado.get("rerank_top_n", config.rerank_top_n)
        usar_rerank = estado.get("usar_rerank", config.use_rerank)

        if not usar_rerank:
            return {
                "chunks_rerankeados": recuperados,
                "chunks_selecionados": recuperados[:top_n],
            }

        avaliados, selecionados = reordenar_chunks(
            estado["pergunta"],
            recuperados,
            config,
            top_n=top_n,
        )
        return {
            "chunks_rerankeados": avaliados,
            "chunks_selecionados": selecionados,
        }

    def generate(estado):
        # Passo 3: envia apenas os chunks selecionados ao LLM para gerar a resposta.
        selecionados = estado.get("chunks_selecionados", [])
        contexto, resposta, fontes = gerar_resposta(
            estado["pergunta"],
            selecionados,
            config,
        )
        return {
            "contexto": contexto,
            "resposta": resposta,
            "fontes": fontes,
        }

    grafo = StateGraph(EstadoRAG)
    grafo.add_node("retrieve", retrieve)
    grafo.add_node("rerank", rerank)
    grafo.add_node("generate", generate)

    grafo.add_edge(START, "retrieve")
    grafo.add_edge("retrieve", "rerank")
    grafo.add_edge("rerank", "generate")
    grafo.add_edge("generate", END)

    return grafo.compile()


def consultar_assistente(pergunta, config, top_k=None, rerank_top_n=None, usar_rerank=None):
    """Valida guardrails de entrada e executa uma pergunta completa no grafo LangGraph."""
    permitida, pergunta_limpa, motivo = validar_pergunta_entrada(pergunta)
    if not permitida:
        logger.warning("Guardrail de entrada bloqueou pergunta | motivo=%s", motivo)
        return {
            "pergunta": pergunta_limpa,
            "chunks_recuperados": [],
            "chunks_rerankeados": [],
            "chunks_selecionados": [],
            "contexto": "",
            "resposta": RESPOSTA_BLOQUEIO_GUARDRAIL,
            "fontes": [],
            "sugestoes": sugerir_proximas_perguntas(),
            "bloqueado_guardrail": True,
        }

    intencao, resposta_conv = classificar_intencao_conversacional(pergunta_limpa)
    if intencao is not None:
        logger.info("Intenção conversacional detectada (%s) -> resposta orientativa sem chamar LLM.", intencao)
        return {
            "pergunta": pergunta_limpa,
            "chunks_recuperados": [],
            "chunks_rerankeados": [],
            "chunks_selecionados": [],
            "contexto": "",
            "resposta": resposta_conv,
            "fontes": [],
            "sugestoes": sugerir_proximas_perguntas(intencao=intencao),
            "bloqueado_guardrail": False,
        }

    app = criar_grafo_rag(config)
    estado_inicial = {
        "pergunta": pergunta_limpa,
        "top_k": top_k if top_k is not None else config.top_k,
        "rerank_top_n": rerank_top_n if rerank_top_n is not None else config.rerank_top_n,
        "usar_rerank": usar_rerank if usar_rerank is not None else config.use_rerank,
    }
    resultado = app.invoke(estado_inicial)
    resultado["sugestoes"] = sugerir_proximas_perguntas(fontes=resultado.get("fontes", []))
    return resultado
