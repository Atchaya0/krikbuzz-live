from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    origins: tuple[str, ...]
    admin_email: str = ""
    admin_password: str = ""
    redis_url: str = ""

    @classmethod
    def from_env(cls):
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
        secret = os.environ.get("JWT_SECRET")
        if not secret or len(secret) < 32 or secret.startswith("replace-"):
            raise RuntimeError("Set JWT_SECRET to a randomly generated value of at least 32 characters")
        origins = tuple(s.strip() for s in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip())
        if not origins or "*" in origins:
            raise RuntimeError("CORS_ORIGINS must contain specific frontend origins")
        return cls(
            os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///./krikbuzz.db"),
            secret,
            origins,
            os.environ.get("ADMIN_EMAIL", ""),
            os.environ.get("ADMIN_PASSWORD", ""),
            os.environ.get("REDIS_URL", ""),
        )

