from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from time import monotonic
import asyncio

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from .models import User, MatchState

router = APIRouter(prefix="/api/auth")
hasher = PasswordHasher(parallelism=2)
bearer = HTTPBearer(auto_error=False)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    model_config = ConfigDict(extra="forbid")


class Signup(Login):
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=80)


class SlidingLimit:
    def __init__(self, count, seconds):
        self.count, self.seconds = count, seconds
        self.events = defaultdict(deque)
        self.next_cleanup = 0

    async def check(self, key):
        now = monotonic()
        if now >= self.next_cleanup:
            self.events = defaultdict(deque, {k: v for k, v in self.events.items()
                                              if v and v[-1] > now - self.seconds})
            self.next_cleanup = now + self.seconds
        entries = self.events[key]
        while entries and entries[0] <= now - self.seconds:
            entries.popleft()
        if len(entries) >= self.count:
            raise HTTPException(429, "Too many attempts")
        entries.append(now)


def issue_token(user, secret):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=8),
                       "iss": "krikbuzz-live"}, secret, algorithm="HS256")


def decode_token(token, secret):
    try:
        data = jwt.decode(token, secret, algorithms=["HS256"], issuer="krikbuzz-live",
                          options={"require": ["exp", "iat", "sub", "iss"]})
        user_id = int(data["sub"])
        if not 0 < user_id <= 2147483647:
            raise ValueError("Invalid user ID")
        return user_id
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})


def auth_response(user, secret):
    return {"token": issue_token(user, secret), "user": {
        "id": user.id, "email": user.email, "name": user.name, "role": user.role}}


async def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not credentials:
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    user_id = decode_token(credentials.credentials, request.app.state.settings.jwt_secret)
    async with request.app.state.sessions() as session:
        user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Invalid account")
    return user


async def admin_user(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


MAX_USERS = 100000


@router.post("/signup", status_code=201)
async def signup(data: Signup, request: Request):
    await request.app.state.signup_limit.check(request.client.host)
    async with request.app.state.password_work:
        password_hash = await asyncio.to_thread(hasher.hash, data.password)
    async with request.app.state.sessions() as session:
        user = User(email=str(data.email).lower(), name=data.name.strip(),
                    password_hash=password_hash, role="fan")
        if not user.name:
            raise HTTPException(422, "Name cannot be blank")
        await session.scalar(select(MatchState).where(MatchState.match_id == "demo").with_for_update())
        count = await session.scalar(select(func.count()).select_from(User))
        if count >= MAX_USERS:
            raise HTTPException(503, "Registration capacity reached")
        session.add(user)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(409, "Email already registered")
        return auth_response(user, request.app.state.settings.jwt_secret)


@router.post("/login")
async def login(data: Login, request: Request):
    await request.app.state.login_limit.check(request.client.host)
    async with request.app.state.sessions() as session:
        user = await session.scalar(select(User).where(User.email == str(data.email).lower()))
    try:
        async with request.app.state.password_work:
            valid = await asyncio.to_thread(hasher.verify, user.password_hash if user else request.app.state.dummy_hash, data.password)
    except (VerifyMismatchError, VerificationError):
        valid = False
    if not user or not valid:
        raise HTTPException(401, "Invalid credentials")
    return auth_response(user, request.app.state.settings.jwt_secret)


async def bootstrap_admin(app):
    settings = app.state.settings
    if not settings.admin_email and not settings.admin_password:
        return
    if not settings.admin_email or len(settings.admin_password) < 16:
        raise RuntimeError("Admin bootstrap requires email and a password of at least 16 characters")
    async with app.state.sessions() as session:
        existing = await session.scalar(select(User).where(User.email == settings.admin_email.lower()))
        if existing:
            if existing.role != "admin":
                raise RuntimeError("Admin bootstrap email belongs to a fan")
            return
        session.add(User(email=settings.admin_email.lower(), name="Administrator", role="admin",
                         password_hash=await asyncio.to_thread(hasher.hash, settings.admin_password)))
        await session.commit()

