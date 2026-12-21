from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    origins: tuple[str, ...]
    admin_email: str = ""
    admin_password: str = ""

    @classmethod
    def from_env(cls):
        secret = os.environ.get("JWT_SECRET")
        if not secret or len(secret) < 32 or secret.startswith("replace-"):
            raise RuntimeError("Set JWT_SECRET to a randomly generated value of at least 32 characters")
        return cls(
            os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///./krikbuzz.db"),
            secret,
            tuple(s.strip() for s in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip()),
            os.environ.get("ADMIN_EMAIL", ""),
            os.environ.get("ADMIN_PASSWORD", ""),
        )

