import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Pasta raiz deste desafio (desafios/assistente-corporativo)
BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent.parent


def _carregar_env():
    # Carrega o .env da pasta do desafio; se não existir, tenta o da raiz do repo.
    for caminho in (BASE_DIR / ".env", REPO_ROOT / ".env"):
        if caminho.exists():
            load_dotenv(caminho, override=False)


def _ler_bool(valor, padrao=True):
    if valor is None:
        return padrao
    return valor.strip().lower() in ("1", "true", "sim", "yes")


@dataclass
class Config:
    """Configurações gerais do assistente lidas das variáveis de ambiente."""

    chunks_dir: Path
    chroma_dir: Path
    chat_db_path: Path
    default_user: str
    collection_name: str
    gemini_api_key: str
    llm_model: str
    embedding_model: str
    top_k: int
    rerank_top_n: int
    rerank_min_score: float
    use_rerank: bool
    temperature: float

    def exigir_api_key(self):
        # Garante que o usuário configurou uma chave válida antes de chamar a API.
        chave = self.gemini_api_key.strip()
        if not chave or chave == "sua_chave_aqui":
            raise ValueError(
                "Chave da API do Gemini não encontrada. "
                "Copie .env.example para .env e informe sua GEMINI_API_KEY."
            )
        return chave


def carregar_config(carregar_arquivo_env=True):
    """Monta o objeto de configuração com valores do ambiente ou padrões."""
    if carregar_arquivo_env:
        _carregar_env()

    chroma_env = os.getenv("CHROMA_DIR", "chroma_db")
    chroma_dir = Path(chroma_env)
    if not chroma_dir.is_absolute():
        chroma_dir = (BASE_DIR / chroma_dir).resolve()

    chat_db_env = os.getenv("CHAT_DB_PATH", "chat_history.db")
    chat_db_path = Path(chat_db_env)
    if not chat_db_path.is_absolute():
        chat_db_path = (BASE_DIR / chat_db_path).resolve()

    # Aceita GEMINI_API_KEY (principal) ou GOOGLE_API_KEY (nome usado pela lib).
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""

    top_k = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    rerank_top_n = int(os.getenv("RERANK_TOP_N", "3"))

    if top_k < 1:
        raise ValueError("RETRIEVAL_TOP_K precisa ser pelo menos 1.")
    if rerank_top_n < 1:
        raise ValueError("RERANK_TOP_N precisa ser pelo menos 1.")

    return Config(
        chunks_dir=BASE_DIR / "chunks",
        chroma_dir=chroma_dir,
        chat_db_path=chat_db_path,
        default_user=os.getenv("DEFAULT_USER", "pedropalmieri"),
        collection_name=os.getenv("CHROMA_COLLECTION", "politica_viagens_corporativas"),
        gemini_api_key=api_key.strip(),
        llm_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        embedding_model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
        top_k=top_k,
        rerank_top_n=rerank_top_n,
        rerank_min_score=float(os.getenv("RERANK_MIN_SCORE", "3.0")),
        use_rerank=_ler_bool(os.getenv("ENABLE_RERANK"), padrao=True),
        temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.0")),
    )
