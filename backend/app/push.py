import asyncio
import base64
import json
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .auth import current_user
from .models import Delivery, PushEvent, PushSubscription, User

router = APIRouter(prefix="/api/push")


def configured():
    return all(os.getenv(key) for key in ("VAPID_PUBLIC_KEY", "VAPID_PRIVATE_KEY", "VAPID_SUBJECT"))


class SubscriptionInput(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2048)
    keys: dict[str, str]


class UnsubscribeInput(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2048)


def valid_subscription(data):
    url = urlsplit(data.endpoint)
    host = url.hostname or ""
    allowed = host in {"fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com"} or host.endswith(".notify.windows.com")
    if url.scheme != "https" or not allowed or url.username or url.password or url.port not in (None, 443) or url.fragment:
        return False
    try:
        if set(data.keys) != {"p256dh", "auth"}:
            return False
        from cryptography.hazmat.primitives.asymmetric import ec
        def decode(value):
            return base64.b64decode(value+"="*(-len(value)%4), altchars=b"-_", validate=True)
        key, auth = decode(data.keys["p256dh"]), decode(data.keys["auth"])
        if len(key) != 65 or key[0] != 4 or len(auth) != 16:
            return False
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), key)
        return True
    except (ValueError, TypeError):
        return False


@router.get("/config")
async def push_config():
    return {"public_key": os.getenv("VAPID_PUBLIC_KEY") if configured() else None}


@router.post("/subscribe", status_code=201)
async def subscribe(data: SubscriptionInput, request: Request, user=Depends(current_user)):
    if not configured():
        raise HTTPException(503, "Wicket notifications are not configured")
    try:
        valid = valid_subscription(data)
    except ValueError:
        valid = False
    if not valid:
        raise HTTPException(422, "Unsupported push subscription")
    async with request.app.state.sessions() as db:
        await db.scalar(select(User).where(User.id == user.id).with_for_update())
        existing = await db.get(PushSubscription, data.endpoint)
        if existing:
            if existing.user_id != user.id:
                raise HTTPException(409, "Subscription is linked to another account")
            existing.keys = data.keys
        else:
            subscriptions = (await db.scalars(select(PushSubscription).where(PushSubscription.user_id == user.id))).all()
            if len(subscriptions) >= 5:
                raise HTTPException(409, "Maximum five notification devices per account")
            db.add(PushSubscription(endpoint=data.endpoint, user_id=user.id, keys=data.keys))
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(409, "Subscription is already registered") from exc
    return {"subscribed": True}


@router.post("/unsubscribe")
async def unsubscribe(data: UnsubscribeInput, request: Request, user=Depends(current_user)):
    async with request.app.state.sessions() as db:
        subscription = await db.get(PushSubscription, data.endpoint)
        if subscription and subscription.user_id == user.id:
            await db.delete(subscription)
            await db.commit()
    return {"subscribed": False}


def deliver_push(subscription, payload):
    from pywebpush import webpush, WebPushException
    import requests

    class NoRedirectSession(requests.Session):
        def request(self, *args, **kwargs):
            kwargs["allow_redirects"] = False
            return super().request(*args, **kwargs)

    try:
        with NoRedirectSession() as session:
            response = webpush(subscription_info={"endpoint": subscription.endpoint, "keys": subscription.keys},
                data=json.dumps(payload), vapid_private_key=os.environ["VAPID_PRIVATE_KEY"],
                vapid_claims={"sub": os.environ["VAPID_SUBJECT"]}, ttl=120, timeout=5, requests_session=session)
            return response.status_code
    except WebPushException as exc:
        return exc.response.status_code if exc.response is not None else 0
    except (ValueError, requests.RequestException):
        return 0


async def push_worker(app):
    while not app.state.stop_workers.is_set():
        if not configured():
            await asyncio.sleep(2)
            continue
        async with app.state.sessions() as db:
            event = await db.scalar(select(PushEvent).order_by(PushEvent.delivery_id).limit(1).with_for_update(skip_locked=True))
            if event:
                delivery = await db.get(Delivery, event.delivery_id)
                timestamp = event.created_at if event.created_at.tzinfo else event.created_at.replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) - timestamp < timedelta(minutes=2):
                    subscribers = (await db.scalars(select(PushSubscription))).all()
                    ball = delivery.payload
                    payload = {"title": "Wicket!", "body": f'{ball["bowler"]} dismisses {ball["batter"]} · {ball["scoreboard"]["runs"]}/{ball["scoreboard"]["wickets"]}', "tag": f'wicket-{delivery.seq}'}
                    for start in range(0, len(subscribers), 10):
                        batch = subscribers[start:start+10]
                        codes = await asyncio.gather(*(asyncio.to_thread(deliver_push, sub, payload) for sub in batch))
                        for sub, code in zip(batch, codes):
                            if code in (404, 410):
                                await db.delete(sub)
                await db.delete(event)
                await db.commit()
        if not event:
            await asyncio.sleep(1)
