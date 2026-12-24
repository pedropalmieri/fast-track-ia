import sys
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

PASTA_PROJETO = Path(__file__).resolve().parent
PASTA_FRONTEND = PASTA_PROJETO / "frontend"
if str(PASTA_PROJETO) not in sys.path:
    sys.path.insert(0, str(PASTA_PROJETO))

from src.config import carregar_config
from src.database import (
    criar_conversa,
    excluir_conversa,
    listar_conversas,
    obter_conversa,
    salvar_mensagem,
)
from src.graph import consultar_assistente
from src.indexing import (
    abrir_colecao_chroma,
    indexar_chunks,
    inspecionar_indice,
    limpar_indice,
)

app = FastAPI(
    title="Assistente Corporativo - Política de Viagens e Reembolsos",
    description=(
        "API REST do sistema RAG com LangGraph, Google Gemini, ChromaDB e histórico de conversas em SQLite. "
        "Use a seção **Indexação** para consultar e indexar os chunks direto pelo Swagger ou Postman."
    ),
    version="1.2.0",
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
    reset: bool = Field(default=False, description="Se true, apaga a coleção antes de indexar do zero.")


class CriarConversaRequest(BaseModel):
    titulo: Optional[str] = Field(default=None, description="Título opcional para a conversa.")
    usuario: Optional[str] = Field(default=None, description="Identificador do usuário (padrão: pedropalmieri).")


@app.get("/health", tags=["Status"], summary="Verificar saúde da API")
def health():
    """Mostra o status da API, modelos configurados, chunks no ChromaDB e conversas salvas."""
    config = carregar_config()
    colecao = abrir_colecao_chroma(config, limpar=False)
    conversas = listar_conversas(config.chat_db_path, usuario=config.default_user)
    return {
        "status": "ok",
        "usuario_padrao": config.default_user,
        "modelo_llm": config.llm_model,
        "modelo_embedding": config.embedding_model,
        "colecao": config.collection_name,
        "chunks_indexados": colecao.count(),
        "conversas_salvas": len(conversas),
    }


@app.get("/index/status", tags=["Indexação"], summary="Consultar estado atual da indexação")
def status_indexacao(
    incluir_texto: bool = Query(
        default=False,
        description="Se true, inclui o texto completo de cada chunk indexado na resposta.",
    )
):
    """Mostra se a base já está indexada no ChromaDB e lista todos os chunks gravados."""
    config = carregar_config()
    return inspecionar_indice(config, incluir_texto=incluir_texto)


@app.post("/index", tags=["Indexação"], summary="Executar indexação dos chunks no ChromaDB")
def indexar(body: IndexacaoRequest = IndexacaoRequest()):
    """Lê os 15 arquivos de chunks/, gera embeddings no Gemini e grava no ChromaDB."""
    config = carregar_config()
    try:
        resumo = indexar_chunks(config, limpar=body.reset)
        return {"status": "ok", **resumo}
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except Exception as erro:
        raise HTTPException(status_code=500, detail=f"Erro ao indexar chunks: {erro}") from erro


@app.delete("/index", tags=["Indexação"], summary="Limpar coleção do ChromaDB")
def zerar_indexacao():
    """Remove os registros do ChromaDB (útil para demonstrar a indexação do zero no Swagger/Postman)."""
    config = carregar_config()
    resumo = limpar_indice(config)
    return {"status": "ok", **resumo}


@app.post("/conversations", status_code=201, tags=["Conversas"], summary="Criar nova conversa")
def nova_conversa(body: CriarConversaRequest = CriarConversaRequest()):
    """Cria uma nova conversa no SQLite e devolve o conversation_id gerado."""
    config = carregar_config()
    usuario = (body.usuario or "").strip() or config.default_user
    return criar_conversa(config.chat_db_path, usuario=usuario, titulo=body.titulo)


@app.get("/conversations", tags=["Conversas"], summary="Listar conversas do usuário")
def listar_conversas_usuario(
    usuario: Optional[str] = Query(default=None, description="Filtra pelo usuário (padrão: pedropalmieri).")
):
    """Lista todas as conversas existentes para o usuário na sessão."""
    config = carregar_config()
    dono = (usuario or "").strip() or config.default_user
    conversas = listar_conversas(config.chat_db_path, usuario=dono)
    return {
        "usuario": dono,
        "total": len(conversas),
        "conversas": conversas,
    }


@app.get("/conversations/{conversation_id}", tags=["Conversas"], summary="Consultar histórico de uma conversa")
def detalhar_conversa(conversation_id: str):
    """Retorna os metadados e todas as mensagens salvas de uma conversa específica."""
    config = carregar_config()
    conversa = obter_conversa(config.chat_db_path, conversation_id)
    if conversa is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return conversa


@app.post("/conversations/{conversation_id}/messages", tags=["Conversas"], summary="Enviar pergunta em uma conversa")
def enviar_mensagem_conversa(conversation_id: str, body: PerguntaRequest):
    """Envia uma pergunta dentro de uma conversa existente, executa o RAG e salva o histórico."""
    pergunta = body.pergunta.strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")

    config = carregar_config()
    if obter_conversa(config.chat_db_path, conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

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

    recuperados = [asdict(c) for c in estado.get("chunks_recuperados", [])]
    rerankeados = [asdict(c) for c in estado.get("chunks_rerankeados", [])]
    selecionados = [asdict(c) for c in estado.get("chunks_selecionados", [])]
    resposta = estado.get("resposta", "")
    fontes = estado.get("fontes", [])

    msg_usuario = salvar_mensagem(
        config.chat_db_path,
        conversation_id=conversation_id,
        autor="usuario",
        conteudo=pergunta,
    )
    msg_assistente = salvar_mensagem(
        config.chat_db_path,
        conversation_id=conversation_id,
        autor="assistente",
        conteudo=resposta,
        fontes=fontes,
        chunks_rerankeados=rerankeados,
    )

    return {
        "conversation_id": conversation_id,
        "titulo": msg_usuario["titulo_conversa"],
        "pergunta": pergunta,
        "resposta": resposta,
        "fontes": fontes,
        "mensagem_usuario": msg_usuario,
        "mensagem_assistente": msg_assistente,
        "chunks_recuperados": recuperados,
        "chunks_rerankeados": rerankeados,
        "chunks_selecionados": selecionados,
    }


@app.delete("/conversations/{conversation_id}", tags=["Conversas"], summary="Excluir conversa")
def remover_conversa(conversation_id: str):
    """Remove uma conversa e todo o seu histórico do SQLite."""
    config = carregar_config()
    removida = excluir_conversa(config.chat_db_path, conversation_id)
    if not removida:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return {"status": "ok", "conversation_id": conversation_id}


@app.post("/ask", tags=["Consultas"], summary="Fazer pergunta avulsa (sem histórico)")
def perguntar(body: PerguntaRequest):
    """Faz uma pergunta avulsa (sem salvar em conversa) e retorna resposta e fontes."""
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
