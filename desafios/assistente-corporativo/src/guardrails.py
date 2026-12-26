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
    "Que tal testar uma pergunta como: \"Qual é o limite diário de alimentação?\", "
    "\"Qual o prazo para prestação de contas?\" ou \"Como funciona o adiantamento de viagem?\"?"
)

# Padrões para reconhecer perguntas genéricas sobre o escopo/capacidades do assistente.
PADROES_AJUDA_ESCOPO = [
    r"(sobre|com|em)\s+o\s+que\s+(mais\s+)?(voc[eê]|vc)\s+(pode|consegue|sabe)\s+(me\s+)?(ajudar|responder|falar|explicar)",
    r"o\s+que\s+(mais\s+)?(voc[eê]|vc)\s+(faz|sabe|consegue|pode\s+(me\s+)?(ajudar|responder|fazer)|cobre)",
    r"quais\s+(s[aã]o\s+os\s+)?(temas|assuntos|t[oó]picos|d[uú]vidas|regras)\b",
    r"como\s+(voc[eê]|vc)\s+pode\s+me\s+ajudar",
    r"^(oi|ol[aá]|bom\s+dia|boa\s+tarde|boa\s+noite|ajuda|menu|help)[!?.]*$",
]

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


def eh_pergunta_ajuda_escopo(pergunta):
    """Detecta perguntas genéricas de ajuda/escopo (ex.: 'sobre o que você pode me ajudar?').

    Retorna False se a pergunta já mencionar um assunto específico para não interceptar consultas do RAG.
    """
    texto_min = " ".join((pergunta or "").strip().lower().split())
    if not texto_min or len(texto_min) > 140:
        return False

    if any(termo in texto_min for termo in TERMOS_ASSUNTO_ESPECIFICO):
        return False

    return any(re.search(padrao, texto_min) for padrao in PADROES_AJUDA_ESCOPO)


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
