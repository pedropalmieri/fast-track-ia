from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.guardrails import validar_resposta_saida
from src.indexing import abrir_colecao_chroma, carregar_chunks
from src.logging_config import obter_logger

logger = obter_logger("generation")

RESPOSTA_SEM_CONTEXTO = (
    "A documentação disponibilizada sobre a Política de Viagens Corporativas "
    "não contém informações suficientes para responder a esta pergunta. "
    "Se quiser, posso te ajudar com temas previstos na política interna, como "
    "limites de alimentação e hospedagem, prazos de prestação de contas, adiantamentos ou reembolsos."
)

PROMPT_FORA_DO_ESCOPO = """Você é um assistente interno especializado exclusivamente na Política de Viagens Corporativas e Reembolsos.

Nenhum trecho da base documental indexada respondeu à mensagem atual do usuário.
Responda em português de forma natural, breve (2 a 4 frases), educada e objetiva, seguindo rigorosamente estas regras:

1. NUNCA invente regras, valores, prazos ou respostas usando conhecimento externo.
2. Se o usuário fez uma pergunta factual sobre algo que não está na política (por exemplo: acompanhantes, férias, clima, receitas ou qualquer tema fora da base), diga claramente que a documentação disponibilizada sobre a Política de Viagens Corporativas não contém essa informação.
3. Se o usuário enviou uma crítica ou frustração (ex.: "você não sabe de nada", "não ajudou"), peça desculpas brevemente de forma educada e explique que seu conhecimento está limitado à política interna indexada. Se for saudação, agradecimento ou pergunta aberta sobre o que você faz, responda de forma leve e prestativa sem pedir desculpas à toa.
4. Sempre finalize guiando a conversa de forma leve e natural, sugerindo 2 ou 3 assuntos concretos escolhidos APENAS da lista de temas realmente indexados abaixo que façam mais sentido para o usuário continuar.
5. Não despeje a lista inteira de temas em bullets gigantes e não escreva "Fontes:" no final."""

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


def _listar_temas_indexados(config):
    """Lê os títulos reais dos chunks atualmente indexados no ChromaDB (com fallback para chunks/)."""
    try:
        colecao = abrir_colecao_chroma(config, limpar=False)
        dados = colecao.get(include=["metadatas"])
        metas = dados.get("metadatas") or []
        pares = sorted(
            (str(m.get("chunk_id", "")), str(m.get("titulo", "")))
            for m in metas
            if m and m.get("titulo")
        )
        if pares:
            return [titulo for _, titulo in pares]
    except Exception:
        logger.debug("Não foi possível ler temas do ChromaDB; usando pasta chunks/ como fallback.")

    try:
        return [c.titulo for c in carregar_chunks(config.chunks_dir)]
    except Exception:
        return [
            "Solicitação e aprovação de viagens",
            "Passagens aéreas",
            "Hospedagem e alimentação",
            "Transporte terrestre e despesas não reembolsáveis",
            "Prestação de contas, adiantamentos e reembolsos",
        ]


def gerar_resposta_fora_escopo(pergunta, config):
    """Gera uma resposta natural e guiada quando 0 chunks passam no filtro, usando os temas reais indexados."""
    temas = _listar_temas_indexados(config)
    lista_temas = ", ".join(temas)

    try:
        kwargs_llm = {
            "model": config.llm_model,
            "google_api_key": config.exigir_api_key(),
        }
        if not config.llm_model.startswith("gemini-3"):
            kwargs_llm["temperature"] = 0.2

        llm = ChatGoogleGenerativeAI(**kwargs_llm)
        mensagem_usuario = (
            f"Temas atualmente indexados na base de conhecimento:\n{lista_temas}\n\n"
            f"Mensagem do usuário:\n{pergunta}"
        )
        retorno = llm.invoke(
            [
                SystemMessage(content=PROMPT_FORA_DO_ESCOPO),
                HumanMessage(content=mensagem_usuario),
            ]
        )
        resposta_bruta = _extrair_texto(retorno.content)
        resposta = validar_resposta_saida(resposta_bruta, [], RESPOSTA_SEM_CONTEXTO)
        logger.info("Resposta guiada fora de escopo gerada | tamanho=%d chars", len(resposta))
        return resposta
    except Exception as erro:
        logger.warning("Fallback estático RF07 acionado (erro ao gerar resposta guiada): %s", erro)
        return RESPOSTA_SEM_CONTEXTO


def gerar_resposta(pergunta, chunks, config):
    """Gera a resposta final com o Gemini usando somente os chunks selecionados.

    Retorna (contexto, resposta, fontes).
    """
    # Se nenhum chunk passou no filtro, gera uma resposta natural guiando para os temas indexados (RF07).
    if not chunks:
        logger.info("0 chunks selecionados -> acionando resposta guiada fora de escopo (RF07).")
        resposta_guiada = gerar_resposta_fora_escopo(pergunta, config)
        return "", resposta_guiada, []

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
