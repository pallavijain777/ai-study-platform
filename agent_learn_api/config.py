"""Settings come from environment variables or the git-ignored .env in the project root."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR") or ROOT / "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _secret_key() -> str:
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = DATA_DIR / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip()


class Config:
    SECRET_KEY = _secret_key()
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or f"sqlite:///{(DATA_DIR / 'agent_learn.db').as_posix()}"
    SQLALCHEMY_ENGINE_OPTIONS = (
        {"connect_args": {"timeout": 20}}
        if SQLALCHEMY_DATABASE_URI.startswith("sqlite")
        else {"pool_pre_ping": True}
    )
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024

    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT") or 587)
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv("MAIL_USERNAME") or None
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD") or None

    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY") or None
    ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL") or None
    AI_MODEL = os.getenv("AI_MODEL") or "claude-sonnet-5-5"
    SERPER_API_KEY = os.getenv("SERPER_API_KEY") or None

    DAILY_AI_BUDGET_USD = float(os.getenv("DAILY_AI_BUDGET_USD") or 1.0)
    GUEST_DAILY_AI_CALLS = int(os.getenv("GUEST_DAILY_AI_CALLS") or 25)
    USER_DAILY_AI_CALLS = int(os.getenv("USER_DAILY_AI_CALLS") or 150)
    # USD per million tokens. Empty = the price of AI_MODEL from the table in utils/ai.py
    AI_PRICE_INPUT = float(os.getenv("AI_PRICE_INPUT") or 0) or None
    AI_PRICE_OUTPUT = float(os.getenv("AI_PRICE_OUTPUT") or 0) or None

    TRUST_PROXY = os.getenv("TRUST_PROXY") == "1"
