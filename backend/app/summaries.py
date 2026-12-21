import asyncio

import httpx
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from .ai import structured
from .live import require_match
from .models import Delivery, Innings, InningsSummary, MatchCycle

router = APIRouter()


class HighlightSelection(BaseModel):
    indices: list[int] = Field(min_length=3, max_length=3)


def highlights(board):
    batter = max(board["batters"], key=lambda row: row["runs"])
    bowler = max(board["bowlers"], key=lambda row: (row["wickets"], -row["runs"]))
    fours = sum(row["fours"] for row in board["batters"])
    sixes = sum(row["sixes"] for row in board["batters"])
    return [
        f'{board["batting_team"]} finished on {board["runs"]}/{board["wickets"]} in {board["overs"]} overs.',
        f'{batter["name"]} led the batting with {batter["runs"]} runs off {batter["balls"]} balls.',
        f'{bowler["name"]} took {bowler["wickets"]} wickets for {bowler["runs"]} runs.',
        f'The innings included {fours} fours, {sixes} sixes and {board["extras"]} extras.',
        f'The innings run rate was {board["run_rate"]:.2f} runs per over.',
    ] + ([board["result"]] if board["result"] else [])


async def summary_worker(app):
    while not app.state.stop_workers.is_set():
        async with app.state.sessions() as db:
            row = (await db.execute(select(Innings, Delivery).join(Delivery, Delivery.innings_id == Innings.id)
                .outerjoin(InningsSummary, InningsSummary.innings_id == Innings.id)
                .where(InningsSummary.innings_id.is_(None), Delivery.payload["scoreboard"]["status"].as_string() == "complete")
                .order_by(Delivery.seq.desc()).limit(1).with_for_update(of=Innings, skip_locked=True))).first()
            if row:
                innings, delivery = row
                candidates = highlights(delivery.payload["scoreboard"])
                generated = False
                chosen = [0, 1, 2]
                try:
                    result = await structured("Choose three distinct zero-based indices from the supplied verified innings facts; keep the final score first.", {"facts": candidates}, HighlightSelection, purpose="summary")
                    if len(set(result.indices)) == 3 and result.indices[0] == 0 and all(0 <= index < len(candidates) for index in result.indices):
                        chosen, generated = result.indices, True
                except (RuntimeError, ValueError, httpx.HTTPError, KeyError, IndexError, TypeError):
                    pass
                db.add(InningsSummary(innings_id=innings.id, highlights={"lines": [candidates[i] for i in chosen], "ai_generated": generated}))
                await db.commit()
                await app.state.hub.send({"type": "summary"})
        if not row:
            await asyncio.sleep(2)


@router.get("/api/matches/{match_id}/summaries")
async def summaries(match_id: str, request: Request):
    require_match(match_id)
    async with request.app.state.sessions() as db:
        rows = (await db.execute(select(InningsSummary, Innings, MatchCycle)
            .join(Innings, Innings.id == InningsSummary.innings_id).join(MatchCycle, MatchCycle.id == Innings.cycle_id)
            .where(MatchCycle.match_id == match_id).order_by(MatchCycle.number.desc(), Innings.number.desc()).limit(10))).all()
    return {"summaries": [{"cycle": cycle.number, "innings": innings.number, "team": innings.batting_team,
        **(summary.highlights if isinstance(summary.highlights, dict) else {"lines": summary.highlights, "ai_generated": False})}
        for summary, innings, cycle in rows]}
