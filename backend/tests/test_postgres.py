"""Integration suite for a dedicated, freshly migrated PostgreSQL database."""
import asyncio
import os
import secrets
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.config import Settings
from app.main import create_app
from app import live, engagement
from app.ai import Moderation
from app.models import MatchState, Delivery, AIJob, Prediction, PredictionScore
from app.predictions import score_predictions

pytestmark = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Dedicated PostgreSQL URL required")

@pytest.mark.asyncio
async def test_postgres_transactions_and_recovery(monkeypatch):
    url = os.environ["TEST_DATABASE_URL"]
    assert url.startswith("postgresql+")
    settings = Settings(url, secrets.token_urlsafe(48), ("http://localhost:5173",))
    a = create_app(settings,start_workers=False)
    b = create_app(settings,start_workers=False)
    monkeypatch.setattr(live, "random_outcome", lambda:"0")

    async def allow(_):
        return Moderation(allowed=True, reason="database integration fixture")
    monkeypatch.setattr(engagement,"moderate",allow)
    async with a.router.lifespan_context(a), b.router.lifespan_context(b):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a),base_url="http://a") as ca, httpx.AsyncClient(transport=httpx.ASGITransport(app=b),base_url="http://b") as cb:
            initial = await ca.get("/api/matches")
            assert initial.json()["matches"][0]["seq"]==0
            first, second = await asyncio.gather(live.turn(a),live.turn(b))
            assert sum(result is not None for result in (first,second))==1
            assert (first or second)["seq"]==1
            fan = (await ca.post("/api/auth/signup",json={"email":"pgfan@example.com","password":"SecurePassword123","name":"PG Fan"})).json()
            headers={"Authorization":"Bearer "+fan["token"]}
            p={"cycle":1,"innings":1,"over":2,"bucket":"0-5"}
            r1,r2=await asyncio.gather(ca.post("/api/matches/demo/predictions",json=p,headers=headers),
                                       cb.post("/api/matches/demo/predictions",json=p,headers=headers))
            assert sorted([r1.status_code,r2.status_code])==[201,409]
            for label,bucket in (("Adjacent","6-10"),("Distant","11+")):
                other=(await cb.post("/api/auth/signup",json={"email":label.lower()+"@example.com",
                    "password":"SecurePassword123","name":label})).json()
                other_headers={"Authorization":"Bearer "+other["token"]}
                response=await cb.post("/api/matches/demo/predictions",json={**p,"bucket":bucket},headers=other_headers)
                assert response.status_code==201
            for _ in range(5):
                await live.turn(a,force=True)
            rival=(await cb.post("/api/auth/signup",json={"email":"rival@example.com","password":"SecurePassword123","name":"Rival"})).json()
            rival_headers={"Authorization":"Bearer "+rival["token"]}
            monkeypatch.setattr(live,"random_outcome",lambda:"Wd")
            race=await asyncio.gather(live.turn(b,force=True),
                ca.post("/api/matches/demo/predictions",json=p,headers=rival_headers))
            assert race[1].status_code in (201,409)
            rival_accepted=race[1].status_code==201
            p1=await ca.post("/api/matches/demo/predictions",json=p,headers=headers)
            assert p1.status_code==409
            assert (await ca.post("/api/matches/demo/predictions",json=p,headers=rival_headers)).status_code==409
            updates=asyncio.Queue(maxsize=64)
            a.state.hub.clients.add(updates)
            monkeypatch.setattr(live,"random_outcome",lambda:"0")
            for _ in range(6):
                await live.turn(a,force=True)
            leaders=(await cb.get("/api/matches/demo/leaderboard")).json()["leaderboard"]
            assert leaders[0]["points"]==10 and leaders[0]["correct"]==1
            assert {entry["name"]:entry["points"] for entry in leaders}["Adjacent"]==3
            assert {entry["name"]:entry["points"] for entry in leaders}["Distant"]==0
            broadcast=[]
            while not updates.empty():
                message,_=updates.get_nowait()
                if message["type"]=="leaderboard":
                    broadcast=message["leaderboard"]
            assert broadcast==leaders
            chat=await ca.post("/api/matches/demo/chat",headers=headers,json={"text":"Great match"})
            assert chat.status_code==201
            assert (await cb.get("/api/matches/demo/chat")).json()["messages"][0]["text"]=="Great match"
            async with a.state.sessions() as db:
                expected_scores=3+int(rival_accepted)
                assert await db.scalar(select(func.count(PredictionScore.prediction_id)))==expected_scores
                row=await db.get(MatchState,"demo")
                await score_predictions(db,row.innings_id,2,1)
                await db.commit()
                assert await db.scalar(select(func.count(PredictionScore.prediction_id)))==expected_scores
                seq=row.seq
                assert await db.scalar(select(func.count(AIJob.delivery_id)))==seq
                saved=await db.scalar(select(Delivery).where(Delivery.seq==1))
                db.add(Delivery(match_id=saved.match_id,innings_id=saved.innings_id,seq=saved.seq,over=saved.over,legal=saved.legal,runs=saved.runs,payload=saved.payload))
                with pytest.raises(IntegrityError):
                    await db.commit()
                await db.rollback()
            # Ten wickets end each innings. First innings runs 1, chase wins on two extras.
            monkeypatch.setattr(live,"random_outcome",lambda:"W")
            for _ in range(10):
                await live.turn(a,force=True)
            monkeypatch.setattr(live,"random_outcome",lambda:"1")
            second_innings=await live.turn(b,force=True)
            assert second_innings["scoreboard"]["innings"]==2
            await live.turn(a,force=True)
            next_cycle=await live.turn(b,force=True)
            assert next_cycle["scoreboard"]["cycle"]==2
            assert next_cycle["seq"]==seq+13
    # Restart with a new app and independent DB connection.
    restarted=create_app(settings,start_workers=False)
    async with restarted.router.lifespan_context(restarted):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=restarted),base_url="http://restarted") as c:
            login=await c.post("/api/auth/login",json={"email":"pgfan@example.com","password":"SecurePassword123"})
            assert login.status_code==200
            snapshot=(await c.get("/api/matches")).json()["matches"][0]
            assert snapshot["seq"]==next_cycle["seq"]
            history=(await c.get("/api/matches/demo/balls?since=0")).json()["balls"]
            assert [ball["seq"] for ball in history]==list(range(1,snapshot["seq"]+1))
            assert history[-1]["scoreboard"]==snapshot["scoreboard"]
            assert (await c.get("/api/matches/demo/chat")).json()["messages"]
            assert (await c.get("/api/matches/demo/leaderboard")).json()["leaderboard"][0]["points"]==10
