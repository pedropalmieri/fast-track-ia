from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.guardrails import validar_resposta_saida
from src.logging_config import obter_logger

logger = obter_logger("generation")

RESPOSTA_SEM_CONTEXTO = (
    "A documentação disponibilizada sobre a Política de Viagens Corporativas "
    "não contém informações suficientes para responder a esta pergunta.\n\n"
    "Posso ajudar apenas com assuntos previstos na política interna, como: "
    "solicitação e aprovação de viagens, passagens aéreas, limites de hospedagem e alimentação, "
    "transporte terrestre, despesas não reembolsáveis, comprovação de despesas, prazos de prestação "
    "de contas e reembolso, adiantamentos, devolução de valores não utilizados e viagens emergenciais. "
    "Se quiser, mande uma dúvida sobre algum desses temas."
)

PROMPT_GERACAO = """Você é um assistente interno que tira dúvidas sobre a Política de Viagens Corporativas e Reembolsos.

Siga estas regras sem exceção:
1. Responda apenas com base nos trechos da política enviados no contexto abaixo.
2. Não invente valores, prazos, regras ou exceções que não estejam no contexto.
3. Se o contexto não tiver informação suficiente para responder à pergunta, diga claramente que a documentação disponibilizada não traz essa informação e não use conhecimento externo.
4. Inclua todas as condições, restrições, exceções e aprovações relevantes que estiverem no trecho usado (por exemplo: itens não reembolsáveis como bebidas alcoólicas, exigência de aprovação do gestor ou diretoria, e se a condição citada na pergunta por si só libera ou não a exceção).
5. Quando a pergunta envolver contas simples a partir das regras do texto (como percentual de adiantamento, diferença a devolver, soma de prazos sequenciais ou contagem de dias úteis), mostre o passo a passo de forma clara: ao contar dias úteis, liste dia a dia (1º dia útil, 2º dia útil, ...) para garantir a contagem exata, informe o total máximo quando houver etapas sequenciais e cite ressalvas como feriados quando fizer sentido.
6. Ao final da resposta, informe quais chunks foram usados (exemplo: "Fontes: Chunk 005, Chunk 006"). Se não houver informação na base, não cite fontes."""


def montar_contexto(chunks):
    """Junta os chunks selecionados em um texto único mostrando a origem de cada trecho."""
    blocos = []
    for chunk in chunks:
        blocos.append(
            f"[Chunk {chunk.chunk_id} - {chunk.titulo} ({chunk.arquivo})]\n{chunk.conteudo}"
        )
    return "\n\n---\n\n".join(blocos)


def _extrair_texto(conteudo):
    # O retorno do LangChain normalmente é string, mas pode vir como lista de blocos.
    if isinstance(conteudo, str):
        return conteudo.strip()
    if isinstance(conteudo, list):
        partes = []
        for item in conteudo:
            if isinstance(item, str):
                partes.append(item)
            elif isinstance(item, dict) and "text" in item:
                partes.append(str(item["text"]))
        return "\n".join(partes).strip()
    return str(conteudo).strip()


def gerar_resposta(pergunta, chunks, config):
    """Gera a resposta final com o Gemini usando somente os chunks selecionados.

    Retorna (contexto, resposta, fontes).
    """
    # Se nenhum chunk passou no filtro, já devolve a mensagem padrão sem chamar o LLM.
    if not chunks:
        logger.info("Geração pulada (0 chunks selecionados) -> aplicando fallback RF07.")
        return "", RESPOSTA_SEM_CONTEXTO, []

    contexto = montar_contexto(chunks)
    fontes = [chunk.chunk_id for chunk in chunks]

    kwargs_llm = {
        "model": config.llm_model,
        "google_api_key": config.exigir_api_key(),
    }
    # Modelos Gemini 3 usam amostragem fixa e ignoram temperature.
    if not config.llm_model.startswith("gemini-3"):
        kwargs_llm["temperature"] = config.temperature

    llm = ChatGoogleGenerativeAI(**kwargs_llm)

    mensagem_usuario = (
        f"Contexto da política:\n\n{contexto}\n\n"
        f"Pergunta do colaborador:\n{pergunta}\n\n"
        "Responda em português, seguindo somente o contexto acima."
    )

    retorno = llm.invoke(
        [
            SystemMessage(content=PROMPT_GERACAO),
            HumanMessage(content=mensagem_usuario),
        ]
    )
    resposta_bruta = _extrair_texto(retorno.content)
    resposta = validar_resposta_saida(resposta_bruta, fontes, RESPOSTA_SEM_CONTEXTO)
    logger.info("Resposta gerada com sucesso | fontes=%s | tamanho=%d chars", fontes, len(resposta))
    return contexto, resposta, fontes
