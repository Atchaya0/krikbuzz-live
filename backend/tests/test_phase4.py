import asyncio
import base64
import os
import secrets

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app import live, summaries
from app.config import Settings
from app.main import create_app
from app.models import InningsSummary, MatchState
from app.push import SubscriptionInput, valid_subscription


@pytest.mark.asyncio
async def test_innings_highlights_persist_from_completed_delivery(tmp_path, monkeypatch):
    async def select_highlights(*args, **kwargs):
        return summaries.HighlightSelection(indices=[0,3,4])
    monkeypatch.setattr(summaries, 'structured', select_highlights)
    monkeypatch.setattr(live, 'random_outcome', lambda: '0')
    settings = Settings('sqlite+aiosqlite:///'+(tmp_path/'summary.db').as_posix(), secrets.token_urlsafe(40), ('http://localhost:5173',))
    app = create_app(settings, initialize_schema=True, start_workers=False)
    async with app.router.lifespan_context(app):
        await live.turn(app, force=True)
        async with app.state.sessions() as db:
            state = await db.get(MatchState, 'demo')
            state.snapshot = {**state.snapshot, 'legal_balls': 119}
            await db.commit()
        await live.turn(app, force=True)
        task = asyncio.create_task(summaries.summary_worker(app))
        try:
            async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
                for _ in range(30):
                    response = (await client.get('/api/matches/demo/summaries')).json()['summaries']
                    if response:
                        break
                    await asyncio.sleep(.1)
                assert response[0]['ai_generated'] is True
                assert '0/0 in 20.0 overs' in response[0]['lines'][0]
                assert len(response[0]['lines']) == 3
            async with app.state.sessions() as db:
                rows = (await db.scalars(select(InningsSummary))).all()
                assert len(rows) == 1
        finally:
            app.state.stop_workers.set()
            await task


def test_push_rejects_untrusted_hosts_and_invalid_keys():
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    public_key = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    keys = {'p256dh': base64.urlsafe_b64encode(public_key).decode().rstrip('='),
            'auth': base64.urlsafe_b64encode(b'x'*16).decode().rstrip('=')}
    assert valid_subscription(SubscriptionInput(endpoint='https://fcm.googleapis.com/fcm/send/test', keys=keys))
    for target in ['http://fcm.googleapis.com/fcm/send/test', 'https://127.0.0.1/', 'https://fcm.googleapis.com.evil.com/', 'https://fcm.googleapis.com:8443/']:
        assert not valid_subscription(SubscriptionInput(endpoint=target, keys=keys))
    assert not valid_subscription(SubscriptionInput(endpoint='https://fcm.googleapis.com/fcm/send/test', keys={'auth':'bad'}))


@pytest.mark.asyncio
@pytest.mark.skipif(not os.getenv('TEST_REDIS_URL'), reason='Dedicated Redis server required')
async def test_redis_cross_instance_and_rate_limit():
    from app.distributed import Distributed, SharedLimit
    from fastapi import HTTPException
    url = os.environ['TEST_REDIS_URL']
    left, right = Distributed(url), Distributed(url)
    from types import SimpleNamespace
    hub = live.Hub()
    queue = asyncio.Queue(maxsize=128)
    hub.clients.add(queue)
    app = SimpleNamespace(state=SimpleNamespace(hub=hub, stop_workers=asyncio.Event()))
    await left.start()
    await right.start()
    task = asyncio.create_task(right.listen(app))
    try:
        message = {'type': 'test', 'id': secrets.token_hex(12)}
        await left.send(hub, message)
        while True:
            event, _ = await asyncio.wait_for(queue.get(), timeout=5)
            if event == message:
                break
        namespace = secrets.token_hex(12)
        a, b = SharedLimit(left.redis, namespace, 1, 60), SharedLimit(right.redis, namespace, 1, 60)
        await a.check('fan')
        with pytest.raises(HTTPException) as exc:
            await b.check('fan')
        assert exc.value.status_code == 429
    finally:
        app.state.stop_workers.set()
        await task
        await left.redis.aclose()
        await right.redis.aclose()


def test_push_payload_uses_vapid_and_encryption(monkeypatch):
    import requests
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from types import SimpleNamespace
    from app.push import deliver_push

    encode = lambda raw: base64.urlsafe_b64encode(raw).decode().rstrip('=')
    vapid = ec.generate_private_key(ec.SECP256R1())
    browser = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setenv('VAPID_PRIVATE_KEY', encode(vapid.private_numbers().private_value.to_bytes(32, 'big')))
    monkeypatch.setenv('VAPID_SUBJECT', 'mailto:review-admin@example.com')
    captured = {}

    def fake_request(self, method, url, **kwargs):
        captured.update(kwargs)
        response = requests.Response()
        response.status_code = 201
        return response

    monkeypatch.setattr(requests.Session, 'request', fake_request)
    sub = SimpleNamespace(endpoint='https://fcm.googleapis.com/fcm/send/fixture', keys={
        'p256dh': encode(browser.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)),
        'auth': encode(secrets.token_bytes(16)),
    })
    assert deliver_push(sub, {'title': 'Wicket!', 'body': 'Fixture delivery', 'tag': 'wicket-1'}) == 201
    assert captured['allow_redirects'] is False
    headers = {key.lower(): value for key, value in captured['headers'].items()}
    assert headers['authorization'].lower().startswith('vapid ')
    assert headers['content-encoding'] == 'aes128gcm'
    assert b'Fixture delivery' not in captured['data']
