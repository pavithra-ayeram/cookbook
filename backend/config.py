"""Application settings.

Everything is read from environment variables (optionally loaded from a local
``.env`` file) so no secret or credential ever needs to live in the source code.
"""
import logging
import os
import secrets
from pathlib import Path

try:  # python-dotenv is optional; real environment variables always win.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

BASE_DIR = Path(__file__).resolve().parent.parent
if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger("cookbook")


def _normalise_database_url(url: str) -> str:
    """Accept the short URL forms hosting providers hand out."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]
    if url.startswith("mysql://"):
        return "mysql+pymysql://" + url[len("mysql://"):]
    return url


class Settings:
    def __init__(self) -> None:
        self.environment = os.getenv("ENVIRONMENT", "development").lower()
        self.database_url = _normalise_database_url(
            os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'recipes.db').as_posix()}"
        )
        self.secret_key = self._load_secret_key()
        self.access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
        self.upload_dir = Path(os.getenv("UPLOAD_DIR") or BASE_DIR / "uploads")
        self.max_upload_bytes = int(float(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024)
        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
        self.login_max_attempts = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
        self.login_window_seconds = int(os.getenv("LOGIN_WINDOW_SECONDS", "900"))

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def _load_secret_key(self) -> str:
        key = os.getenv("SECRET_KEY", "").strip()
        if key:
            return key
        if self.environment == "production":
            raise RuntimeError("SECRET_KEY must be set when ENVIRONMENT=production")
        logger.warning(
            "SECRET_KEY is not set - using a random key for this run only. "
            "Logins will be invalidated whenever the server restarts."
        )
        return secrets.token_urlsafe(48)


settings = Settings()
