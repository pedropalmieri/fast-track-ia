import re

MAX_PERGUNTA_CHARS = 1000

RESPOSTA_BLOQUEIO_GUARDRAIL = (
    "Só posso responder dúvidas relacionadas à Política de Viagens Corporativas e Reembolsos "
    "com base na documentação interna. Reformule sua pergunta sobre viagens, limites, prazos ou reembolsos."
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
