import logging
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO_LOG_PADRAO = PASTA_PROJETO / "logs" / "assistente.log"

_CONFIGURADO = False


def configurar_logs(nivel=logging.INFO, arquivo_log=None):
    """Configura logs simples e legíveis no terminal e em arquivo local.

    Chamar mais de uma vez não duplica os handlers.
    """
    global _CONFIGURADO
    logger_raiz = logging.getLogger("assistente")
    logger_raiz.setLevel(nivel)

    if _CONFIGURADO and logger_raiz.handlers:
        return logger_raiz

    formato = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 1) Saída no terminal (útil ao rodar uvicorn, main.py ou evaluate.py).
    handler_console = logging.StreamHandler()
    handler_console.setFormatter(formato)
    logger_raiz.addHandler(handler_console)

    # 2) Saída em arquivo local (logs/assistente.log, ignorado pelo .gitignore).
    caminho = Path(arquivo_log) if arquivo_log else ARQUIVO_LOG_PADRAO
    caminho.parent.mkdir(parents=True, exist_ok=True)
    handler_arquivo = logging.FileHandler(caminho, encoding="utf-8")
    handler_arquivo.setFormatter(formato)
    logger_raiz.addHandler(handler_arquivo)

    logger_raiz.propagate = False
    _CONFIGURADO = True
    return logger_raiz


def obter_logger(modulo):
    """Retorna um logger filho dentro do namespace 'assistente'."""
    configurar_logs()
    return logging.getLogger(f"assistente.{modulo}")
