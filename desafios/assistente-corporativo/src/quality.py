from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from src.logging_config import obter_logger

logger = obter_logger("quality")

PROMPT_JUIZ_RAG = """Você é um avaliador imparcial de qualidade para um sistema RAG de política interna de viagens corporativas.

Compare a pergunta, os trechos usados como contexto, a resposta gerada pelo assistente e a referência esperada.
Atribua três notas de 0 a 10:
- fidelidade: tudo que o assistente afirmou está sustentado pelo contexto (sem inventar regras, valores ou exceções)? Se a pergunta estiver fora da base e o assistente recusou responder sem inventar nada, dê 10.
- coerencia: a resposta respondeu diretamente ao que o usuário perguntou, de forma clara e sem contradições?
- completude: a resposta cobriu os pontos principais da referência esperada (valores, prazos, restrições, aprovações ou aviso de ausência de informação)?

Escreva também uma justificativa curta (1 a 2 frases em português) explicando as notas ou apontando o que poderia melhorar."""


class NotaQualidade(BaseModel):
    """Avaliação estruturada (0 a 10) de uma resposta gerada pelo RAG."""

    fidelidade: float = Field(ge=0.0, le=10.0, description="Nota de fidelidade ao contexto (anti-alucinação).")
    coerencia: float = Field(ge=0.0, le=10.0, description="Nota de clareza e coerência com a pergunta.")
    completude: float = Field(ge=0.0, le=10.0, description="Nota de completude frente à referência esperada.")
    justificativa: str = Field(description="Resumo curto da avaliação em português.")


def verificar_fatos_resposta(resposta, fatos_esperados):
    """Confere de forma determinística quais fatos obrigatórios aparecem na resposta.

    Cada item de fatos_esperados pode ser uma string (ex.: '120,00') ou uma
    lista de sinônimos aceitos (ex.: ['não contém', 'não traz', 'não informa']).
    """
    if not fatos_esperados:
        return {"total": 0, "encontrados": 0, "taxa_pct": 100.0, "faltantes": []}

    texto_min = (resposta or "").lower()
    encontrados = 0
    faltantes = []

    for fato in fatos_esperados:
        if isinstance(fato, (list, tuple)):
            presente = any(opcao.lower() in texto_min for opcao in fato)
            rotulo = " / ".join(fato)
        else:
            presente = fato.lower() in texto_min
            rotulo = str(fato)

        if presente:
            encontrados += 1
        else:
            faltantes.append(rotulo)

    taxa = round((encontrados / len(fatos_esperados)) * 100.0, 1)
    return {
        "total": len(fatos_esperados),
        "encontrados": encontrados,
        "taxa_pct": taxa,
        "faltantes": faltantes,
    }


def avaliar_resposta_juiz(pergunta, resposta, chunks_selecionados, resposta_esperada, config):
    """Usa o Gemini como juiz (LLM-as-a-Judge) para pontuar fidelidade, coerência e completude."""
    kwargs_llm = {
        "model": config.llm_model,
        "google_api_key": config.exigir_api_key(),
    }
    if not config.llm_model.startswith("gemini-3"):
        kwargs_llm["temperature"] = 0.0

    llm = ChatGoogleGenerativeAI(**kwargs_llm)
    juiz = llm.with_structured_output(NotaQualidade)

    if chunks_selecionados:
        contexto_str = "\n\n".join(
            f"[Chunk {c['chunk_id']} - {c['titulo']}]\n{c['conteudo']}"
            for c in chunks_selecionados
        )
    else:
        contexto_str = "(Nenhum chunk selecionado pelo filtro de relevância.)"

    mensagem = (
        f"Pergunta:\n{pergunta}\n\n"
        f"Contexto enviado ao assistente:\n{contexto_str}\n\n"
        f"Resposta gerada pelo assistente:\n{resposta}\n\n"
        f"Referência esperada (enunciado):\n{resposta_esperada}"
    )

    nota = juiz.invoke(
        [
            SystemMessage(content=PROMPT_JUIZ_RAG),
            HumanMessage(content=mensagem),
        ]
    )
    resultado = {
        "fidelidade": round(float(nota.fidelidade), 1),
        "coerencia": round(float(nota.coerencia), 1),
        "completude": round(float(nota.completude), 1),
        "media": round((nota.fidelidade + nota.coerencia + nota.completude) / 3.0, 2),
        "justificativa": nota.justificativa.strip(),
    }
    logger.info(
        "Juiz RAG -> fidelidade=%.1f | coerencia=%.1f | completude=%.1f",
        resultado["fidelidade"],
        resultado["coerencia"],
        resultado["completude"],
    )
    return resultado


def calcular_scorecard_rag(resultados, status_indice=None):
    """Consolida métricas de indexação, busca vetorial, reranking e qualidade das respostas."""
    total = len(resultados)
    if total == 0:
        return {"status_geral": "SEM_DADOS", "recomendacoes": ["Execute evaluate.py primeiro."]}

    casos_com_esperado = [r for r in resultados if r.get("chunks_esperados")]
    casos_fora_base = [r for r in resultados if not r.get("chunks_esperados")]

    # 1) Métricas de busca vetorial (Retrieval)
    acertos_recall = sum(1 for r in resultados if r.get("busca_ok"))
    recall_at_k_pct = round((acertos_recall / total) * 100.0, 1)

    acertos_top1 = 0
    for r in casos_com_esperado:
        recuperados = r.get("chunks_recuperados", [])
        if recuperados and recuperados[0]["chunk_id"] in r["chunks_esperados"]:
            acertos_top1 += 1
    top1_pct = round((acertos_top1 / len(casos_com_esperado)) * 100.0, 1) if casos_com_esperado else 100.0

    # 2) Métricas de Reranking (corte de ruído + proteção fora da base)
    acertos_pos_rerank = sum(1 for r in resultados if r.get("selecao_ok"))
    precisao_pos_rerank_pct = round((acertos_pos_rerank / total) * 100.0, 1)

    total_recuperados = sum(len(r.get("chunks_recuperados", [])) for r in resultados)
    total_selecionados = sum(len(r.get("chunks_selecionados", [])) for r in resultados)
    reducao_ruido_pct = (
        round(((total_recuperados - total_selecionados) / total_recuperados) * 100.0, 1)
        if total_recuperados > 0
        else 0.0
    )

    fora_base_ok = sum(1 for r in casos_fora_base if r.get("selecao_ok"))
    protecao_fora_base_pct = (
        round((fora_base_ok / len(casos_fora_base)) * 100.0, 1) if casos_fora_base else 100.0
    )

    # 3) Cobertura determinística de fatos obrigatórios
    taxas_fatos = [r["fatos"]["taxa_pct"] for r in resultados if r.get("fatos")]
    cobertura_fatos_pct = round(sum(taxas_fatos) / len(taxas_fatos), 1) if taxas_fatos else None

    # 4) Médias do Juiz LLM (quando habilitado)
    notas_juiz = [r["juiz"] for r in resultados if r.get("juiz")]
    if notas_juiz:
        media_fidelidade = round(sum(n["fidelidade"] for n in notas_juiz) / len(notas_juiz), 2)
        media_coerencia = round(sum(n["coerencia"] for n in notas_juiz) / len(notas_juiz), 2)
        media_completude = round(sum(n["completude"] for n in notas_juiz) / len(notas_juiz), 2)
        media_geral_juiz = round((media_fidelidade + media_coerencia + media_completude) / 3.0, 2)
    else:
        media_fidelidade = media_coerencia = media_completude = media_geral_juiz = None

    # 5) Diagnóstico automático e recomendações práticas
    recomendacoes = []
    if status_indice and status_indice.get("precisa_reindexar"):
        recomendacoes.append(
            "Índice vetorial desatualizado ou vazio: execute POST /index (reset=true) ou python main.py --index --reset."
        )
    if recall_at_k_pct < 100.0:
        recomendacoes.append(
            "Recall@K abaixo de 100%: considere aumentar RETRIEVAL_TOP_K ou revisar os embeddings/chunks."
        )
    if top1_pct < 85.0:
        recomendacoes.append(
            "Top-1 abaixo de 85%: mantenha o reranking ativo para compensar a ordenação inicial da busca vetorial."
        )
    if protecao_fora_base_pct < 100.0:
        recomendacoes.append(
            "Pergunta fora da base não foi bloqueada corretamente: revise RERANK_MIN_SCORE e PROMPT_GERACAO."
        )
    if cobertura_fatos_pct is not None and cobertura_fatos_pct < 90.0:
        recomendacoes.append(
            "Alguns fatos esperados ficaram de fora das respostas: revise PROMPT_GERACAO e os chunks faltantes no relatório."
        )
    if media_fidelidade is not None and media_fidelidade < 9.0:
        recomendacoes.append(
            "Fidelidade abaixo de 9.0/10: reforce no prompt que o modelo não deve inferir regras fora do contexto."
        )

    if not recomendacoes:
        status_geral = "SAUDÁVEL"
        recomendacoes.append(
            "Base vetorial sincronizada, recuperação e reranking precisos e respostas consistentes. Nenhuma correção urgente necessária."
        )
    elif (
        (status_indice and not status_indice.get("indexado"))
        or recall_at_k_pct < 70.0
        or protecao_fora_base_pct < 100.0
    ):
        status_geral = "CRÍTICO"
    else:
        status_geral = "ATENÇÃO"

    return {
        "status_geral": status_geral,
        "total_perguntas": total,
        "retrieval": {
            "recall_at_k_pct": recall_at_k_pct,
            "top1_hit_rate_pct": top1_pct,
            "acertos_recall": acertos_recall,
            "acertos_top1": acertos_top1,
            "total_com_chunk_esperado": len(casos_com_esperado),
        },
        "reranking": {
            "acerto_pos_rerank_pct": precisao_pos_rerank_pct,
            "reducao_ruido_pct": reducao_ruido_pct,
            "protecao_fora_base_pct": protecao_fora_base_pct,
            "chunks_recuperados_total": total_recuperados,
            "chunks_selecionados_total": total_selecionados,
        },
        "respostas": {
            "cobertura_fatos_pct": cobertura_fatos_pct,
            "fidelidade_media": media_fidelidade,
            "coerencia_media": media_coerencia,
            "completude_media": media_completude,
            "nota_geral_media": media_geral_juiz,
        },
        "recomendacoes": recomendacoes,
    }
