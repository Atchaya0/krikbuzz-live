import asyncio
import logging
import json
from datetime import datetime, timedelta, timezone
from contextlib import suppress

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from sqlalchemy import select, delete, func
from sqlalchemy.exc import SQLAlchemyError

from .auth import admin_user
from .cricket import deliver, new_innings, random_outcome, scoreboard, TEAM_NAMES, TEAMS
from .models import Match, MatchState, MatchCycle, Innings, Player, Delivery, AIJob, Commentary, PushEvent, Prediction, PredictionScore, InningsSummary

router = APIRouter()
DEMO = "demo"
DELIVERY_INTERVAL = 2.3  # leaves room for database time inside the 3 s limit


class Hub:
    def __init__(self):
        self.clients = set()
        self.lock = asyncio.Lock()
        self.distributed = None

    async def send(self, message):
        if self.distributed:
            await self.distributed.send(self, message)
        else:
            self.publish(message)

    def disconnect_all(self):
        for queue in tuple(self.clients):
            self.clients.discard(queue)
            while not queue.empty():
                queue.get_nowait()
            queue.put_nowait(None)

    def publish(self, message):
        event = (message, json.dumps(message, separators=(",", ":")))
        for queue in tuple(self.clients):
            if queue.full():
                self.clients.discard(queue)
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
            else:
                queue.put_nowait(event)


async def prune_old_cycles(db, current_number):
    """Keep the active demo cycle and two completed cycles; sequence stays monotonic."""
    if current_number <= 3:
        return
    cycles = select(MatchCycle.id).where(MatchCycle.match_id == DEMO, MatchCycle.number <= current_number - 3)
    innings = select(Innings.id).where(Innings.cycle_id.in_(cycles))
    deliveries = select(Delivery.id).where(Delivery.innings_id.in_(innings))
    predictions = select(Prediction.id).where(Prediction.innings_id.in_(innings))
    for model, key, ids in (
        (AIJob, AIJob.delivery_id, deliveries),
        (Commentary, Commentary.delivery_id, deliveries),
        (PushEvent, PushEvent.delivery_id, deliveries),
        (PredictionScore, PredictionScore.prediction_id, predictions),
        (Prediction, Prediction.innings_id, innings),
        (InningsSummary, InningsSummary.innings_id, innings),
        (Delivery, Delivery.innings_id, innings),
        (Innings, Innings.cycle_id, cycles),
        (MatchCycle, MatchCycle.id, cycles),
    ):
        await db.execute(delete(model).where(key.in_(ids)))


async def seed(app):
    async with app.state.sessions() as db:
        if not await db.get(Match, DEMO):
            db.add(Match(id=DEMO, home=TEAM_NAMES[0], away=TEAM_NAMES[1]))
            await db.flush()
            db.add(MatchState(match_id=DEMO, snapshot={}))
            db.add_all([Player(match_id=DEMO, name=name, team=team) for team, roster in TEAMS.items() for name in roster])
            await db.commit()


async def turn(app, *, force=False):
    async with app.state.hub.lock:
        async with app.state.sessions() as db:
            row = await db.scalar(select(MatchState).where(MatchState.match_id == DEMO).with_for_update())
            now = datetime.now(timezone.utc)
            due = row.next_delivery
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            if not force and due > now:
                return
            state = row.snapshot
            if not state or state["status"] == "complete":
                previous = state
                if not previous or previous["innings"] == 2:
                    if previous:
                        old_innings = await db.get(Innings, row.innings_id)
                        old_cycle = await db.get(MatchCycle, old_innings.cycle_id)
                        old_cycle.result = previous["result"]
                    cycle = MatchCycle(match_id=DEMO, number=previous.get("cycle",0)+1)
                    db.add(cycle)
                    await db.flush()
                    state = new_innings(cycle.number)
                    cycle_id = cycle.id
                    await prune_old_cycles(db, cycle.number)
                else:
                    first = await db.get(Innings, row.innings_id)
                    cycle_id = first.cycle_id
                    state = new_innings(previous["cycle"], 2, previous["runs"]+1)
                    state["previous_overs"] = previous.get("overs_log", [])
                innings = Innings(cycle_id=cycle_id, number=state["innings"], batting_team=state["batting_team"])
                db.add(innings)
                await db.flush()
                row.innings_id = innings.id
            state, ball = deliver(state, random_outcome())
            row.seq += 1
            row.snapshot = state
            row.next_delivery = now + timedelta(seconds=DELIVERY_INTERVAL)
            payload = {"type": "ball", "seq": row.seq, "timestamp": now.isoformat(), **ball, "scoreboard": scoreboard(state)}
            delivery = Delivery(match_id=DEMO, innings_id=row.innings_id, seq=row.seq,
                                over=ball["over"], legal=ball["legal"], runs=ball["runs"], payload=payload,
                                innings_complete=state["status"] == "complete")
            db.add(delivery)
            await db.flush()
            db.add(AIJob(delivery_id=delivery.id))
            from .push import configured
            if ball["wicket"] and configured():
                db.add(PushEvent(delivery_id=delivery.id))
            from .predictions import score_predictions, ranks
            settled = ball["over_finished"] or state["status"] == "complete"
            if settled:
                await score_predictions(db, row.innings_id, ball["over"], ball["over_total"])
            await db.commit()
            await app.state.hub.send(payload)
    if settled:
        async with app.state.sessions() as db:
            leaders = await ranks(db, DEMO)
        await app.state.hub.send({"type":"leaderboard", "leaderboard":leaders})
    return payload


async def simulator(app):
    while not app.state.stop_workers.is_set():
        try:
            event = await turn(app)
            if event is None:
                async with app.state.sessions() as db:
                    due = await db.scalar(select(MatchState.next_delivery).where(MatchState.match_id == DEMO))
                if due.tzinfo is None:
                    due = due.replace(tzinfo=timezone.utc)
            else:
                due = datetime.fromisoformat(event["timestamp"]) + timedelta(seconds=DELIVERY_INTERVAL)
            delay = max(.025, (due - datetime.now(timezone.utc)).total_seconds())
        except SQLAlchemyError as exc:
            logging.getLogger(__name__).warning("Simulator database operation failed: %s", type(exc).__name__)
            delay = 1
        try:
            await asyncio.wait_for(app.state.stop_workers.wait(), timeout=delay)
        except asyncio.TimeoutError:
            pass


async def replay(app, since, boundary=None, limit=None):
    async with app.state.sessions() as db:
        query = select(Delivery, Commentary).outerjoin(Commentary, Commentary.delivery_id == Delivery.id).where(Delivery.match_id == DEMO, Delivery.seq > since)
        if boundary is not None:
            query = query.where(Delivery.seq <= boundary)
        query = query.order_by(Delivery.seq)
        if limit is not None:
            query = query.limit(limit)
        rows = (await db.execute(query)).all()
        results = []
        for row, comment in rows:
            results.append({**row.payload, **({"commentary":comment.text, "ai_generated":comment.ai_generated} if comment else {})})
        return results


def require_match(match_id):
    if match_id != DEMO:
        raise HTTPException(404, "Match not found")


@router.get("/api/matches")
async def matches(request: Request):
    async with request.app.state.sessions() as db:
        row = await db.get(MatchState, DEMO)
        return {"matches": [{"id": DEMO, "teams": TEAM_NAMES, "seq": row.seq,
                             "scoreboard": scoreboard(row.snapshot) if row.snapshot else None}]}


@router.get("/api/matches/{match_id}/balls")
async def balls(match_id: str, request: Request, since: int = Query(0, ge=0)):
    require_match(match_id)
    # Balls older than the retained cycles are gone; return every retained ball after since.
    return {"balls": await replay(request.app, since)}


@router.post("/api/matches/{match_id}/simulate")
async def simulate(match_id: str, request: Request, user=Depends(admin_user)):
    require_match(match_id)
    return await turn(request.app, force=True)


@router.websocket("/ws")
async def websocket(ws: WebSocket, matchId: str, since: int = 0, resync: int = 0):
    origin = ws.headers.get("origin")
    if matchId != DEMO or since < 0 or (origin and origin not in ws.app.state.settings.origins):
        await ws.close(code=1008)
        return
    hub = ws.app.state.hub
    queue = asyncio.Queue(maxsize=128)
    # Register first, then read: a ball committed before the read is replayed, a later
    # one arrives on the queue, and duplicates are skipped by sequence. No hub lock, so
    # viewers connect in parallel and never delay the simulator.
    hub.clients.add(queue)
    try:
        async with ws.app.state.sessions() as db:
            oldest_seq = select(func.min(Delivery.seq)).where(Delivery.match_id == DEMO).scalar_subquery()
            boundary, oldest = (await db.execute(
                select(MatchState.seq, oldest_seq).where(MatchState.match_id == DEMO))).one()
    except SQLAlchemyError:
        hub.clients.discard(queue)
        await ws.close(code=1013)
        return
    expired = oldest is not None and since < oldest - 1
    if since > boundary or (expired and resync):
        hub.clients.discard(queue)
        if expired:
            # Accept first: a browser sees only 1006 when the handshake is refused,
            # and the client needs 4009 to drop its expired cursor.
            await ws.accept()
            # A hosting proxy may not pass the close frame on promptly, so say it in a message too.
            await ws.send_json({"type": "expired"})
            await ws.close(code=4009)
        else:
            await ws.close(code=1008)
        return
    await ws.accept()
    async def receive():
        while True:
            await ws.receive_text()
    receiver = asyncio.create_task(receive())
    # Contract clients with an expired cursor get every retained ball.
    if expired:
        since = oldest - 1
    last = since
    try:
        while last < boundary:
            page = await replay(ws.app, last, boundary, limit=128)
            if not page or page[0]["seq"] != last + 1:
                await ws.close(code=1012)
                return
            for ball in page:
                await asyncio.wait_for(ws.send_json({**ball, "replay": True}), timeout=1)
                last = ball["seq"]
        while True:
            task = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait({receiver, task}, timeout=15, return_when=asyncio.FIRST_COMPLETED)
            if receiver in done:
                task.cancel()
                break
            if task not in done:
                task.cancel()
                async with ws.app.state.sessions() as db:
                    current = (await db.get(MatchState, DEMO)).seq
                if current > last:
                    await ws.close(code=1012)
                    break
                await asyncio.wait_for(ws.send_json({"type": "heartbeat"}), timeout=1)
                continue
            event = task.result()
            if event is None:
                await ws.close(code=1013)
                break
            message, encoded = event
            if message["type"] == "ball":
                if message["seq"] <= last:
                    continue
                if message["seq"] != last + 1:
                    await ws.close(code=1012)
                    break
                last = message["seq"]
            await asyncio.wait_for(ws.send_text(encoded), timeout=1)
    except SQLAlchemyError:
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.close(code=1012)
    except (WebSocketDisconnect, asyncio.TimeoutError, RuntimeError):
        pass
    finally:
        hub.clients.discard(queue)
        receiver.cancel()
        with suppress(asyncio.CancelledError, WebSocketDisconnect):
            await receiver



