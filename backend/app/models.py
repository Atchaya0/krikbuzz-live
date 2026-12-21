from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, ForeignKey, JSON, String, Text, UniqueConstraint, DateTime, Index, false
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col


def utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = col(primary_key=True)
    email: Mapped[str] = col(String(320), unique=True)
    name: Mapped[str] = col(String(80))
    password_hash: Mapped[str] = col(Text)
    role: Mapped[str] = col(String(5), default="fan")
    created_at: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)
    __table_args__ = (CheckConstraint("role IN ('fan','admin')"),)


class Match(Base):
    __tablename__ = "matches"
    id: Mapped[str] = col(String(64), primary_key=True)
    home: Mapped[str] = col(String(80))
    away: Mapped[str] = col(String(80))


class MatchCycle(Base):
    __tablename__ = "match_cycles"
    id: Mapped[int] = col(primary_key=True)
    match_id: Mapped[str] = col(ForeignKey("matches.id"), index=True)
    number: Mapped[int]
    result: Mapped[str | None] = col(String(120))
    __table_args__ = (UniqueConstraint("match_id", "number"),)


class Innings(Base):
    __tablename__ = "innings"
    id: Mapped[int] = col(primary_key=True)
    cycle_id: Mapped[int] = col(ForeignKey("match_cycles.id"))
    number: Mapped[int]
    batting_team: Mapped[str] = col(String(80))
    __table_args__ = (UniqueConstraint("cycle_id", "number"), CheckConstraint("number IN (1,2)"))


class Player(Base):
    __tablename__ = "players"
    id: Mapped[int] = col(primary_key=True)
    match_id: Mapped[str] = col(ForeignKey("matches.id"), index=True)
    name: Mapped[str] = col(String(80))
    team: Mapped[str] = col(String(80))
    __table_args__ = (UniqueConstraint("match_id", "team", "name"),)


class MatchState(Base):
    __tablename__ = "match_state"
    match_id: Mapped[str] = col(ForeignKey("matches.id"), primary_key=True)
    innings_id: Mapped[int | None] = col(ForeignKey("innings.id"))
    seq: Mapped[int] = col(default=0)
    snapshot: Mapped[dict] = col(JSON, default=dict)
    next_delivery: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)


class Delivery(Base):
    __tablename__ = "deliveries"
    id: Mapped[int] = col(primary_key=True)
    match_id: Mapped[str] = col(ForeignKey("matches.id"))
    innings_id: Mapped[int] = col(ForeignKey("innings.id"), index=True)
    seq: Mapped[int]
    over: Mapped[int]
    legal: Mapped[bool]
    runs: Mapped[int]
    payload: Mapped[dict] = col(JSON)
    innings_complete: Mapped[bool] = col(default=False, server_default=false())
    created_at: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("match_id", "seq"), CheckConstraint("seq > 0 AND runs >= 0"),
                      Index("ix_deliveries_completed_seq", "seq", postgresql_where=innings_complete.is_(True), sqlite_where=innings_complete.is_(True)))


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = col(primary_key=True)
    user_id: Mapped[int] = col(ForeignKey("users.id"))
    innings_id: Mapped[int] = col(ForeignKey("innings.id"))
    over: Mapped[int]
    bucket: Mapped[str] = col(String(5))
    __table_args__ = (UniqueConstraint("user_id", "innings_id", "over"),
                      CheckConstraint("over BETWEEN 1 AND 20"),
                      CheckConstraint("bucket IN ('0-5','6-10','11+')"), Index("ix_predictions_innings_over", "innings_id", "over"))


class PredictionScore(Base):
    __tablename__ = "prediction_scores"
    prediction_id: Mapped[int] = col(ForeignKey("predictions.id"), primary_key=True)
    points: Mapped[int]
    __table_args__ = (CheckConstraint("points IN (0,3,10)"),)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = col(primary_key=True)
    match_id: Mapped[str] = col(ForeignKey("matches.id"), index=True)
    user_id: Mapped[int] = col(ForeignKey("users.id"))
    text: Mapped[str] = col(String(500))
    created_at: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)


class Commentary(Base):
    __tablename__ = "commentary"
    delivery_id: Mapped[int] = col(ForeignKey("deliveries.id"), primary_key=True)
    text: Mapped[str] = col(Text)
    ai_generated: Mapped[bool]


class AIJob(Base):
    __tablename__ = "ai_jobs"
    delivery_id: Mapped[int] = col(ForeignKey("deliveries.id"), primary_key=True)
    status: Mapped[str] = col(String(16), default="pending", index=True)
    attempts: Mapped[int] = col(default=0)
    available_at: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)
    __table_args__ = (Index("ix_ai_jobs_status_delivery", "status", "delivery_id"),)


class InningsSummary(Base):
    __tablename__ = "innings_summaries"
    innings_id: Mapped[int] = col(ForeignKey("innings.id"), primary_key=True)
    highlights: Mapped[list | dict] = col(JSON)


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"
    endpoint: Mapped[str] = col(Text, primary_key=True)
    user_id: Mapped[int] = col(ForeignKey("users.id"), index=True)
    keys: Mapped[dict] = col(JSON)


class PushEvent(Base):
    __tablename__ = "push_events"
    delivery_id: Mapped[int] = col(ForeignKey("deliveries.id"), primary_key=True)
    created_at: Mapped[datetime] = col(DateTime(timezone=True), default=utcnow)
