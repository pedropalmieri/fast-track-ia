import sys
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

PASTA_PROJETO = Path(__file__).resolve().parent
PASTA_FRONTEND = PASTA_PROJETO / "frontend"
if str(PASTA_PROJETO) not in sys.path:
    sys.path.insert(0, str(PASTA_PROJETO))

from src.config import carregar_config
from src.graph import consultar_assistente
from src.indexing import abrir_colecao_chroma, indexar_chunks

app = FastAPI(
    title="Assistente Corporativo - Política de Viagens e Reembolsos",
    description="API REST do sistema RAG com LangGraph, Google Gemini e ChromaDB.",
    version="1.0.0",
)

# Libera CORS para facilitar testes locais via front-end ou ferramentas externas.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if PASTA_FRONTEND.exists():
    app.mount("/static", StaticFiles(directory=str(PASTA_FRONTEND)), name="static")


@app.get("/", include_in_schema=False)
def frontend_chat():
    """Serve o front-end simples de chat em React."""
    return FileResponse(PASTA_FRONTEND / "index.html")


class PerguntaRequest(BaseModel):
    pergunta: str = Field(..., min_length=1, description="Pergunta do colaborador em linguagem natural.")
    top_k: Optional[int] = Field(default=None, ge=1, le=15, description="Quantidade de chunks na busca semântica.")
    top_n: Optional[int] = Field(default=None, ge=1, le=15, description="Máximo de chunks após o reranking.")
    usar_rerank: Optional[bool] = Field(default=None, description="Liga ou desliga o reranking nesta consulta.")


class IndexacaoRequest(BaseModel):
    reset: bool = Field(default=False, description="Se true, apaga a coleção antes de indexar.")


@app.get("/health")
def health():
    """Mostra o status da API, modelos configurados e quantos chunks estão no ChromaDB."""
    config = carregar_config()
    colecao = abrir_colecao_chroma(config, limpar=False)
    return {
        "status": "ok",
        "modelo_llm": config.llm_model,
        "modelo_embedding": config.embedding_model,
        "colecao": config.collection_name,
        "chunks_indexados": colecao.count(),
    }


@app.post("/index")
def indexar(body: IndexacaoRequest = IndexacaoRequest()):
    """Executa a indexação (ou reindexação) dos 15 chunks no ChromaDB."""
    config = carregar_config()
    try:
        resumo = indexar_chunks(config, limpar=body.reset)
        return {"status": "ok", **resumo}
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except Exception as erro:
        raise HTTPException(status_code=500, detail=f"Erro ao indexar chunks: {erro}") from erro


@app.post("/ask")
def perguntar(body: PerguntaRequest):
    """Recebe uma pergunta, executa o grafo LangGraph e retorna resposta e fontes."""
    pergunta = body.pergunta.strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")

    config = carregar_config()
    try:
        estado = consultar_assistente(
            pergunta=pergunta,
            config=config,
            top_k=body.top_k,
            rerank_top_n=body.top_n,
            usar_rerank=body.usar_rerank,
        )
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except RuntimeError as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    except Exception as erro:
        raise HTTPException(status_code=500, detail=f"Erro ao processar a pergunta: {erro}") from erro

    return {
        "pergunta": pergunta,
        "resposta": estado.get("resposta", ""),
        "fontes": estado.get("fontes", []),
        "chunks_recuperados": [asdict(c) for c in estado.get("chunks_recuperados", [])],
        "chunks_rerankeados": [asdict(c) for c in estado.get("chunks_rerankeados", [])],
        "chunks_selecionados": [asdict(c) for c in estado.get("chunks_selecionados", [])],
    }
