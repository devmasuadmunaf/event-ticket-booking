"""Application settings, read from environment variables with safe local defaults."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env when running locally. Existing environment variables take priority.
load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    database_path: str = "tickets.db"
    jwt_secret: str = "dev-secret-change-me"
    token_ttl_minutes: int = 120
    cors_origins: tuple = ("http://localhost:5173",)

    @classmethod
    def from_env(cls) -> "Settings":
        origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
        return cls(
            database_path=os.getenv("DATABASE_PATH", "tickets.db"),
            jwt_secret=os.getenv("JWT_SECRET", "dev-secret-change-me"),
            token_ttl_minutes=int(os.getenv("TOKEN_TTL_MINUTES", "120")),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        )
