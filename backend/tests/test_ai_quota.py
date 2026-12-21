from datetime import date
import asyncio
import secrets
import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import select
from app import ai
from app.config import Settings
from app.main import create_app
from app.models import Commentary, Delivery
from app.live import turn


def test_quota_reserves_interactive_and_resets_at_day_boundary():
    gate=ai.QuotaGate()
    day=date(2026,12,21)
    for i in range(3):
        gate.reserve("commentary",4,12,now=i,day=day)
    with pytest.raises(ai.QuotaExceeded):
        gate.reserve("commentary",4,12,now=4,day=day)
    gate.reserve("interactive",4,12,now=4,day=day)
    with pytest.raises(ai.QuotaExceeded):
        gate.reserve("interactive",4,12,now=5,day=day)
    gate.reserve("interactive",4,12,now=61,day=day)
    assert gate.daily==5
    gate.reserve("interactive",4,12,now=120,day=date(2026,12,22))
    assert gate.daily==1


@pytest.mark.asyncio
@pytest.mark.parametrize("mode",["timeout","rate_limit","invalid"])
async def test_provider_failure_and_strict_validation(monkeypatch, mode):
    monkeypatch.setenv("AI_API_KEY","test-only-not-real")
    monkeypatch.setenv("AI_MODEL","unit-test-model")
    monkeypatch.setattr(ai,"quota",ai.QuotaGate())
    def handler(request):
        if mode=="timeout":
            raise httpx.ReadTimeout("fixture timeout",request=request)
        if mode=="rate_limit":
            return httpx.Response(429,json={"error":"fixture quota"})
        return httpx.Response(200,json={"candidates":[{"content":{"parts":[{"text":'{"allowed":"yes","reason":"bad type"}'}]}}]})
    original=httpx.AsyncClient
    monkeypatch.setattr(ai.httpx,"AsyncClient",lambda **kwargs:original(transport=httpx.MockTransport(handler),**kwargs))
    expected={"timeout":httpx.ReadTimeout,"rate_limit":httpx.HTTPStatusError,"invalid":ValidationError}[mode]
    with pytest.raises(expected):
        await ai.moderate("Test cricket discussion")
    if mode=="rate_limit":
        with pytest.raises(ai.QuotaExceeded):
            await ai.moderate("another message")


@pytest.mark.asyncio
async def test_commentary_fallback_persists_and_broadcasts_without_blocking(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_API_KEY","unit-fixture")
    monkeypatch.setenv("AI_MODEL","unit-fixture")
    monkeypatch.setenv("AI_COMMENTARY_BATCH_SIZE","1")
    monkeypatch.setenv("AI_COMMENTARY_WAIT_SECONDS","0")
    async def bad_provider(*args,**kwargs):
        await asyncio.sleep(.3)
        raise ValueError("fixture invalid response")
    monkeypatch.setattr(ai,"structured",bad_provider)
    app=create_app(Settings("sqlite+aiosqlite:///"+(tmp_path/"fallback.db").as_posix(),
                            secrets.token_urlsafe(40),("http://localhost:5173",)),initialize_schema=True)
    async with app.router.lifespan_context(app):
        queue=asyncio.Queue(maxsize=128)
        app.state.hub.clients.add(queue)
        first=await turn(app,force=True)
        second=await turn(app,force=True)
        assert second["seq"]==first["seq"]+1
        for _ in range(30):
            event,_=await asyncio.wait_for(queue.get(),timeout=5)
            if event["type"]=="commentary" and event["seq"]==first["seq"]:
                assert event["ai_generated"] is False
                async with app.state.sessions() as db:
                    persisted=await db.scalar(select(Commentary).join(Delivery).where(Delivery.seq==first["seq"]))
                    assert persisted.text==event["text"]
                break
        else:
            pytest.fail("Persisted fallback update not broadcast")
