import secrets

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import func, select

from app.config import Settings
from app.main import create_app
from app.live import turn
from app.models import Delivery, MatchCycle, MatchState


@pytest.mark.asyncio
async def test_old_cycles_pruned_without_resetting_sequence(tmp_path):
    settings = Settings("sqlite+aiosqlite:///" + (tmp_path / "retention.db").as_posix(),
                        secrets.token_urlsafe(40), ("http://localhost:5173",))
    app = create_app(settings, initialize_schema=True, start_workers=False)
    async with app.router.lifespan_context(app):
        sequences = []
        for _ in range(4):
            event = await turn(app, force=True)
            sequences.append(event["seq"])
            async with app.state.sessions() as db:
                state = await db.get(MatchState, "demo")
                snapshot = dict(state.snapshot)
                snapshot["status"] = "complete"
                snapshot["innings"] = 2
                snapshot["result"] = "test cycle finished"
                state.snapshot = snapshot
                await db.commit()
        async with app.state.sessions() as db:
            stored = (await db.scalars(select(Delivery.seq).order_by(Delivery.seq))).all()
            cycles = (await db.scalars(select(MatchCycle.number).order_by(MatchCycle.number))).all()
            assert (await db.get(MatchState, "demo")).seq == sequences[-1]
        assert stored == sequences[1:]
        assert cycles == [2, 3, 4]
        with TestClient(app) as client:
            # Contract clients get the retained balls, never an error.
            assert [ball["seq"] for ball in client.get("/api/matches/demo/balls?since=0").json()["balls"]] == sequences[1:]
            with client.websocket_connect("/ws?matchId=demo&since=0") as ws:
                assert ws.receive_json()["seq"] == sequences[1]
            # The web client asks to be told: the handshake must succeed, or a browser never receives the 4009 code.
            with client.websocket_connect("/ws?matchId=demo&since=0&resync=1") as ws:
                assert ws.receive_json() == {"type": "expired"}
                with pytest.raises(WebSocketDisconnect) as closed:
                    ws.receive_json()
            assert closed.value.code == 4009
            assert [ball["seq"] for ball in client.get("/api/matches/demo/balls?since=1").json()["balls"]] == sequences[1:]
