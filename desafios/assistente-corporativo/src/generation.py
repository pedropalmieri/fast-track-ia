from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

RESPOSTA_SEM_CONTEXTO = (
    "A documentacao disponibilizada sobre a Politica de Viagens Corporativas "
    "nao contem informacoes suficientes para responder a esta pergunta."
)

PROMPT_GERACAO = """Voce e um assistente interno que tira duvidas sobre a Politica de Viagens Corporativas e Reembolsos.

Siga estas regras sem excecao:
1. Responda apenas com base nos trechos da politica enviados no contexto abaixo.
2. Nao invente valores, prazos, regras ou excecoes que nao estejam no contexto.
3. Se o contexto nao tiver informacao suficiente para responder a pergunta, diga claramente que a documentacao disponibilizada nao traz essa informacao e nao use conhecimento externo.
4. Quando a pergunta pedir uma conta simples a partir de uma regra do texto (como percentual de adiantamento, diferenca a devolver ou contagem de dias uteis), mostre a conta de forma clara e cite ressalvas como feriados quando fizer sentido.
5. Ao final da resposta, informe quais chunks foram usados (exemplo: "Fontes: Chunk 005, Chunk 006"). Se nao houver informacao na base, nao cite fontes."""


def montar_contexto(chunks):
    """Junta os chunks selecionados em um texto unico mostrando a origem de cada trecho."""
    blocos = []
    for chunk in chunks:
        blocos.append(
            f"[Chunk {chunk.chunk_id} - {chunk.titulo} ({chunk.arquivo})]\n{chunk.conteudo}"
        )
    return "\n\n---\n\n".join(blocos)


def _extrair_texto(conteudo):
    # O retorno do LangChain normalmente e string, mas pode vir como lista de blocos.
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
    # Se nenhum chunk passou no filtro, ja devolve a mensagem padrao sem chamar o LLM.
    if not chunks:
        return "", RESPOSTA_SEM_CONTEXTO, []

    contexto = montar_contexto(chunks)
    fontes = [chunk.chunk_id for chunk in chunks]

    llm = ChatGoogleGenerativeAI(
        model=config.llm_model,
        temperature=config.temperature,
        google_api_key=config.exigir_api_key(),
    )

    mensagem_usuario = (
        f"Contexto da politica:\n\n{contexto}\n\n"
        f"Pergunta do colaborador:\n{pergunta}\n\n"
        "Responda em portugues, seguindo somente o contexto acima."
    )

    retorno = llm.invoke(
        [
            SystemMessage(content=PROMPT_GERACAO),
            HumanMessage(content=mensagem_usuario),
        ]
    )
    resposta = _extrair_texto(retorno.content)
    return contexto, resposta, fontes
