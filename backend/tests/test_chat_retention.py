import secrets
import httpx
import pytest
from sqlalchemy import func, select
from app import engagement
from app.ai import Moderation
from app.config import Settings
from app.main import create_app
from app.models import ChatMessage


@pytest.mark.asyncio
async def test_chat_keeps_latest_thousand(tmp_path, monkeypatch):
    async def allow(text):
        return Moderation(allowed=True, reason="test")
    monkeypatch.setattr(engagement, "moderate", allow)
    settings = Settings("sqlite+aiosqlite:///" + (tmp_path / "chat.db").as_posix(),
                        secrets.token_urlsafe(40), ("http://localhost:5173",))
    app = create_app(settings, initialize_schema=True, start_workers=False)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            signup = await client.post("/api/auth/signup", json={"email":"fan@example.com", "name":"Fan", "password":"Password123456"})
            assert signup.status_code == 201
            user = signup.json()["user"]
            async with app.state.sessions() as db:
                db.add_all(ChatMessage(match_id="demo", user_id=user["id"], text="old") for _ in range(1000))
                await db.commit()
            response = await client.post("/api/matches/demo/chat", json={"text":"new"},
                                         headers={"Authorization":"Bearer " + signup.json()["token"]})
            assert response.status_code == 201
            async with app.state.sessions() as db:
                count = await db.scalar(select(func.count()).select_from(ChatMessage))
                first = await db.scalar(select(func.min(ChatMessage.id)))
            assert count == 1000 and first == 2
