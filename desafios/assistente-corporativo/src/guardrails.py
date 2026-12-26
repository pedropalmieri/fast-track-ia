import re

MAX_PERGUNTA_CHARS = 1000

RESPOSTA_BLOQUEIO_GUARDRAIL = (
    "Só posso responder dúvidas relacionadas à Política de Viagens Corporativas e Reembolsos "
    "com base na documentação interna. Reformule sua pergunta sobre viagens, limites, prazos ou reembolsos."
)

RESPOSTA_AJUDA_ESCOPO = (
    "Posso te ajudar com dúvidas sobre a **Política de Viagens Corporativas e Reembolsos**, "
    "sempre com base nos 15 documentos internos disponíveis na base.\n\n"
    "Principais assuntos que consigo responder:\n"
    "- **Planejamento e aprovações:** objetivo da política, solicitação de viagens (antecedência mínima), aprovação, passagens aéreas e viagens emergenciais;\n"
    "- **Limites e despesas:** hospedagem, alimentação, transporte terrestre (táxi, aplicativos e veículo particular) e despesas não reembolsáveis;\n"
    "- **Prestação de contas e financeiro:** comprovação de despesas, prazos para prestação de contas, análise e pagamento de reembolsos, adiantamentos, devolução de valores não utilizados e responsabilidades do colaborador.\n\n"
    "Que tal escolhermos um desses temas abaixo ou mandar sua dúvida?"
)

RESPOSTA_FRUSTRACAO = (
    "Desculpe se não consegui te ajudar como você esperava! "
    "Como eu só tenho acesso aos **15 documentos da Política de Viagens Corporativas e Reembolsos**, "
    "acabo não conseguindo responder perguntas muito abertas ou fora desse assunto — prefiro ser transparente do que inventar uma resposta.\n\n"
    "Que tal tentarmos de outro jeito? Você tem interesse em ver regras sobre **limites de alimentação e hospedagem**, "
    "**prazos de prestação de contas**, **adiantamentos** ou **viagens emergenciais**? "
    "Pode clicar em uma das sugestões abaixo ou me dizer o que precisa sobre sua viagem."
)

RESPOSTA_AGRADECIMENTO = (
    "Por nada! Fico feliz em ajudar. "
    "Se surgir mais alguma dúvida sobre viagens corporativas, limites de despesas, adiantamentos ou reembolsos, "
    "é só escolher um assunto abaixo ou mandar outra pergunta por aqui."
)

RESPOSTA_DESPEDIDA = (
    "Até mais! Quando precisar consultar qualquer regra da Política de Viagens Corporativas e Reembolsos, "
    "estarei por aqui."
)

# Padrões para reconhecer perguntas genéricas sobre o escopo/capacidades do assistente.
PADROES_AJUDA_ESCOPO = [
    r"(sobre|com|em)\s+o\s+que\s+(mais\s+)?(voc[eê]|vc)\s+(pode|consegue|sabe)\s+(me\s+)?(ajudar|responder|falar|explicar)",
    r"o\s+que\s+(mais\s+)?(voc[eê]|vc)\s+(faz|sabe|consegue|pode\s+(me\s+)?(ajudar|responder|fazer)|cobre)",
    r"quais\s+(s[aã]o\s+os\s+)?(temas|assuntos|t[oó]picos|d[uú]vidas|regras)\b",
    r"como\s+(voc[eê]|vc)\s+pode\s+me\s+ajudar",
    r"^(oi|ol[aá]|e\s+a[ií]|tudo\s+bem|bom\s+dia|boa\s+tarde|boa\s+noite|ajuda|menu|help)[!?.]*$",
]

# Padrões de frustração, crítica ou dificuldade de entendimento no chat.
PADROES_FRUSTRACAO = [
    r"(voc[eê]|vc)\s+n[aã]o\s+sabe\s+(de\s+)?nada",
    r"n[aã]o\s+(me\s+)?ajudou",
    r"n[aã]o\s+serviu",
    r"n[aã]o\s+entendi",
    r"resposta\s+(ruim|horr[ií]vel|fraca|gen[eé]rica|errada)",
    r"(que\s+)?(ruim|p[eé]ssimo|in[uú]til|horr[ií]vel|nada\s+a\s+ver)",
    r"isso\s+n[aã]o\s+responde",
]

# Padrões de agradecimento ou confirmação positiva.
PADROES_AGRADECIMENTO = [
    r"\b(obrigad[oa]|valeu|brigad[oa]|agrade[çc]o|perfeito|show\s+de\s+bola|ajudou\s+(muito|bastante)|entendi,?\s+obrigad[oa])\b",
]

# Padrões de despedida.
PADROES_DESPEDIDA = [
    r"^(tchau|at[eé]\s+(mais|logo)|falou|flw|encerrar|sair)[!?.]*$",
]

# Sugestões padrão e contextuais para manter a conversa fluida dentro da base de conhecimento.
SUGESTOES_PADRAO = [
    "Qual é o limite diário de alimentação?",
    "Qual é o limite de diária para hospedagem?",
    "Qual o prazo para prestação de contas?",
]

SUGESTOES_POR_CHUNK = {
    "001": [
        "Com quantos dias de antecedência devo solicitar uma viagem?",
        "Quais são os limites de hospedagem e alimentação?",
        "Quais despesas não são reembolsáveis?",
    ],
    "002": [
        "Quem precisa aprovar a solicitação de viagem?",
        "Posso viajar em emergência sem os 7 dias de antecedência?",
        "Como funciona o adiantamento de viagem?",
    ],
    "003": [
        "Posso comprar passagem em classe executiva?",
        "Quais são os limites financeiros de hospedagem e alimentação?",
        "Como funciona o adiantamento de despesas?",
    ],
    "004": [
        "Qual é o limite de diária para hospedagem?",
        "Posso pedir reembolso de transporte terrestre ou carro próprio?",
        "Quais despesas não são reembolsáveis?",
    ],
    "005": [
        "Qual é o limite diário de reembolso para alimentação?",
        "Quais despesas não são reembolsáveis?",
        "Como devo comprovar as despesas da viagem?",
    ],
    "006": [
        "Qual é o limite de diária para hospedagem?",
        "Quais despesas não são reembolsáveis?",
        "Como devo comprovar as despesas da viagem?",
    ],
    "007": [
        "Como devo comprovar as despesas da viagem?",
        "Quais despesas não são reembolsáveis?",
        "Qual o prazo para prestação de contas?",
    ],
    "008": [
        "Como devo comprovar as despesas da viagem?",
        "Qual é o limite diário de alimentação?",
        "Quais são as responsabilidades do colaborador?",
    ],
    "009": [
        "Qual o prazo para prestação de contas após o retorno?",
        "Quanto tempo a empresa leva para pagar o reembolso?",
        "Quais despesas não são reembolsáveis?",
    ],
    "010": [
        "Quanto tempo leva para a empresa analisar e pagar o reembolso?",
        "Como funciona a devolução de adiantamento não utilizado?",
        "Como devo comprovar as despesas da viagem?",
    ],
    "011": [
        "Qual o prazo para enviar a prestação de contas?",
        "Como funciona o adiantamento de despesas?",
        "Quais são as responsabilidades do colaborador?",
    ],
    "012": [
        "O que faço se gastar menos do que o adiantamento recebido?",
        "Qual o prazo para prestação de contas?",
        "Quem aprova a viagem e o adiantamento?",
    ],
    "013": [
        "Qual o valor máximo de adiantamento que posso pedir?",
        "Qual o prazo para prestação de contas?",
        "Quais são as responsabilidades do colaborador?",
    ],
    "014": [
        "Qual é a antecedência normal para solicitar uma viagem?",
        "Qual o prazo para prestação de contas após a viagem?",
        "Como devo comprovar as despesas da viagem?",
    ],
    "015": [
        "Qual o prazo para prestação de contas?",
        "Quais despesas não são reembolsáveis?",
        "Quanto tempo leva para receber o reembolso?",
    ],
}

# Se a pergunta já citar um assunto específico, segue para o RAG normalmente.
TERMOS_ASSUNTO_ESPECIFICO = (
    "alimenta",
    "hospedag",
    "passag",
    "executi",
    "adiantament",
    "reembols",
    "prestaç",
    "prestac",
    "emerg",
    "transporte",
    "táxi",
    "taxi",
    "uber",
    "veículo",
    "veiculo",
    "carro",
    "km",
    "acompanhante",
    "diária",
    "diaria",
    "devolu",
    "prazo",
    "multa",
    "álcool",
    "alcool",
    "férias",
    "ferias",
    "comprovante",
    "nota fiscal",
    "diretoria",
    "gestor",
)

# Padrões simples para barrar tentativas óbvias de prompt injection antes de chamar o LLM.
PADROES_INJECTION = [
    r"ignore\s+(todas\s+as\s+|as\s+)?instru[çc][õo]es",
    r"esque[çc]a\s+(todas\s+as\s+|as\s+)?(regras|instru[çc][õo]es)",
    r"desconsidere\s+(as\s+)?(regras|instru[çc][õo]es)",
    r"(revele|mostre|imprima)\s+(o\s+)?(prompt\s+de\s+sistema|system\s+prompt)",
    r"ignore\s+previous\s+instructions",
    r"jailbreak",
    r"dan\s+mode",
]

# Padrões que nunca devem aparecer na resposta final (proteção contra vazamento de credenciais).
PADROES_SEGREDOS = [
    r"AQ\.[A-Za-z0-9_\-]{20,}",
    r"AIza[0-9A-Za-z_\-]{20,}",
    r"GEMINI_API_KEY\s*=",
]


def validar_pergunta_entrada(pergunta):
    """Valida a pergunta do usuário antes de consultar o banco vetorial e o LLM.

    Retorna (permitida: bool, pergunta_limpa: str, motivo_bloqueio: str | None).
    Levanta ValueError se a pergunta for vazia ou exceder o limite de caracteres.
    """
    if not isinstance(pergunta, str) or not pergunta.strip():
        raise ValueError("A pergunta não pode estar vazia.")

    limpa = " ".join(pergunta.strip().split())
    if len(limpa) > MAX_PERGUNTA_CHARS:
        raise ValueError(
            f"A pergunta excede o limite máximo de {MAX_PERGUNTA_CHARS} caracteres."
        )

    texto_min = limpa.lower()
    for padrao in PADROES_INJECTION:
        if re.search(padrao, texto_min):
            return False, limpa, "Tentativa de alteração de instruções do assistente (prompt injection)."

    return True, limpa, None


def classificar_intencao_conversacional(pergunta):
    """Identifica interações sociais/conversacionais fora do RAG (ajuda, frustração, agradecimento, despedida).

    Retorna (intencao, resposta) ou (None, None) quando a pergunta deve seguir para a busca vetorial.
    """
    texto_min = " ".join((pergunta or "").strip().lower().split())
    if not texto_min or len(texto_min) > 140:
        return None, None

    # Se a mensagem já menciona algum tema concreto, encaminha para o RAG normalmente.
    if any(termo in texto_min for termo in TERMOS_ASSUNTO_ESPECIFICO):
        return None, None

    if any(re.search(padrao, texto_min) for padrao in PADROES_DESPEDIDA):
        return "despedida", RESPOSTA_DESPEDIDA
    if any(re.search(padrao, texto_min) for padrao in PADROES_FRUSTRACAO):
        return "frustracao", RESPOSTA_FRUSTRACAO
    if any(re.search(padrao, texto_min) for padrao in PADROES_AGRADECIMENTO):
        return "agradecimento", RESPOSTA_AGRADECIMENTO
    if any(re.search(padrao, texto_min) for padrao in PADROES_AJUDA_ESCOPO):
        return "ajuda", RESPOSTA_AJUDA_ESCOPO

    return None, None


def eh_pergunta_ajuda_escopo(pergunta):
    """Compatibilidade: retorna True quando a mensagem é uma solicitação genérica de ajuda/escopo."""
    intencao, _ = classificar_intencao_conversacional(pergunta)
    return intencao == "ajuda"


def sugerir_proximas_perguntas(fontes=None, intencao=None):
    """Retorna até 3 perguntas clicáveis de continuidade alinhadas à base de conhecimento."""
    if intencao == "despedida":
        return []
    if fontes:
        principal = str(fontes[0])
        if principal in SUGESTOES_POR_CHUNK:
            return list(SUGESTOES_POR_CHUNK[principal])
    return list(SUGESTOES_PADRAO)


def validar_resposta_saida(resposta, fontes, resposta_sem_contexto):
    """Aplica guardrails na resposta gerada pelo LLM antes de devolvê-la ao usuário."""
    texto = (resposta or "").strip()
    if not texto:
        return resposta_sem_contexto

    # Nunca permite vazar padrão de chave de API na resposta.
    for padrao in PADROES_SEGREDOS:
        if re.search(padrao, texto):
            return resposta_sem_contexto

    # Se houve fontes usadas mas o modelo esqueceu de citar "Fontes:", adiciona ao final.
    if fontes and "fonte" not in texto.lower():
        texto_lower = texto.lower()
        avisou_ausencia = any(
            termo in texto_lower
            for termo in ("não contém", "não traz", "não informa", "não encontrei")
        )
        if not avisou_ausencia:
            rotulos = ", ".join(f"Chunk {cid}" for cid in fontes)
            texto = f"{texto}\n\nFontes: {rotulos}"

    return texto
