from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import select, func, case
from sqlalchemy.exc import IntegrityError
from .auth import current_user
from .models import MatchState, Innings, MatchCycle, Prediction, PredictionScore, User
from .live import require_match

router = APIRouter()
BUCKETS = ("0-5", "6-10", "11+")

def bucket_for(runs):
    return BUCKETS[0 if runs <= 5 else 1 if runs <= 10 else 2]

def points_for(predicted, runs):
    distance = abs(BUCKETS.index(predicted)-BUCKETS.index(bucket_for(runs)))
    return (10,3,0)[distance]

async def score_predictions(db, innings_id, over, runs):
    predictions = (await db.scalars(select(Prediction)
        .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .where(Prediction.innings_id == innings_id, Prediction.over == over, PredictionScore.prediction_id.is_(None)))).all()
    db.add_all([PredictionScore(prediction_id=prediction.id, points=points_for(prediction.bucket, runs)) for prediction in predictions])

async def ranks(db, match_id):
    rows = (await db.execute(select(User.id, User.name, func.sum(PredictionScore.points),
                                    func.count(PredictionScore.prediction_id),
                                    func.sum(case((PredictionScore.points == 10, 1), else_=0)))
        .join(Prediction, Prediction.user_id == User.id)
        .join(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .join(Innings, Innings.id == Prediction.innings_id)
        .join(MatchCycle, MatchCycle.id == Innings.cycle_id)
        .where(MatchCycle.match_id == match_id).group_by(User.id, User.name)
        .order_by(func.sum(PredictionScore.points).desc(), User.id))).all()
    return [{"rank": i+1, "user_id": r[0], "name": r[1], "points": r[2], "predictions": r[3],
             "correct": r[4], "accuracy": round(100*r[4]/r[3], 1)} for i,r in enumerate(rows)]

class PredictionInput(BaseModel):
    cycle: int | None = Field(default=None, ge=1)
    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=1, le=20)
    bucket: Literal["0-5", "6-10", "11+"]

@router.post("/api/matches/{match_id}/predictions", status_code=201)
async def submit(match_id: str, data: PredictionInput, request: Request, user=Depends(current_user)):
    require_match(match_id)
    async with request.app.state.hub.lock:
        async with request.app.state.sessions() as db:
            row = await db.scalar(select(MatchState).where(MatchState.match_id == match_id).with_for_update())
            state = row.snapshot
            if not state or state["status"] != "live" or data.innings != state["innings"]:
                raise HTTPException(409, "Innings unavailable")
            if data.cycle is not None and data.cycle != state["cycle"]:
                raise HTTPException(409, "Match cycle has changed")
            target = state["legal_balls"]//6+1 + int(state["over_started"])
            if data.over != target or target > 20:
                raise HTTPException(409, "Prediction window locked")
            prediction = Prediction(user_id=user.id, innings_id=row.innings_id, over=data.over, bucket=data.bucket)
            db.add(prediction)
            try:
                await db.commit()
            except IntegrityError:
                await db.rollback()
                raise HTTPException(409, "Prediction already submitted")
            return {"id": prediction.id, "status": "pending", **data.model_dump(), "cycle": state["cycle"]}

@router.get("/api/matches/{match_id}/leaderboard")
async def leaderboard(match_id: str, request: Request):
    require_match(match_id)
    async with request.app.state.sessions() as db:
        return {"leaderboard": await ranks(db, match_id)}


@router.get("/api/matches/{match_id}/predictions")
async def personal_predictions(match_id: str, request: Request, user=Depends(current_user)):
    require_match(match_id)
    async with request.app.state.sessions() as db:
        rows = (await db.execute(select(Prediction, PredictionScore, Innings.number, MatchCycle.number)
            .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
            .join(Innings, Innings.id == Prediction.innings_id)
            .join(MatchCycle, MatchCycle.id == Innings.cycle_id)
            .where(Prediction.user_id == user.id, MatchCycle.match_id == match_id)
            .order_by(Prediction.id.desc()).limit(100))).all()
        return {"predictions": [{"id": p.id, "cycle": cycle, "innings": innings,
            "over": p.over, "bucket": p.bucket, "points": score.points if score else None,
            "status": "scored" if score else "pending"} for p, score, innings, cycle in rows]}

