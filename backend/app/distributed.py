import asyncio
import hashlib
import json
from uuid import uuid4

from fastapi import HTTPException
from redis.asyncio import Redis
from redis.exceptions import RedisError


STREAM = "krikbuzz:events:v1"
CHANNEL = "krikbuzz:live:v1"
PUBLISH_SCRIPT = """
local id = redis.call('XADD', KEYS[1], 'MAXLEN', '~', 5000, '*', 'event', ARGV[1])
redis.call('PUBLISH', KEYS[2], id)
return id
"""
LIMIT_SCRIPT = """
local now = redis.call('TIME')
local ms = now[1]*1000 + math.floor(now[2]/1000)
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ms-ARGV[1])
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ms, ARGV[3])
redis.call('PEXPIRE', KEYS[1], ARGV[1])
return 1
"""


class Distributed:
    def __init__(self, url):
        self.redis = Redis.from_url(url, decode_responses=True, socket_connect_timeout=2, socket_timeout=3)
        self.cursor = "0-0"

    async def start(self):
        await self.redis.ping()
        latest = await self.redis.xrevrange(STREAM, count=1)
        self.cursor = latest[0][0] if latest else "0-0"

    async def send(self, hub, message):
        try:
            await self.redis.eval(PUBLISH_SCRIPT, 2, STREAM, CHANNEL, json.dumps(message, separators=(",", ":")))
        except RedisError:
            # Committed state remains available through PostgreSQL replay.
            hub.disconnect_all()

    async def listen(self, app):
        while not app.state.stop_workers.is_set():
            try:
                async with self.redis.pubsub() as pubsub:
                    await pubsub.subscribe(CHANNEL)
                    while not app.state.stop_workers.is_set():
                        # Pub/sub wakes every backend promptly; Stream recovery also covers
                        # a missed notification or a reconnect before the subscription is active.
                        batches = await self.redis.xread({STREAM: self.cursor}, count=128)
                        for _, events in batches:
                            for cursor, fields in events:
                                app.state.hub.publish(json.loads(fields["event"]))
                                self.cursor = cursor
                        if not batches:
                            await pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
            except (RedisError, ValueError, KeyError):
                app.state.hub.disconnect_all()
                await asyncio.sleep(1)


class SharedLimit:
    def __init__(self, redis, namespace, count, seconds):
        self.redis, self.namespace, self.count, self.seconds = redis, namespace, count, seconds

    async def check(self, key):
        digest = hashlib.sha256(str(key).encode()).hexdigest()
        try:
            accepted = await self.redis.eval(LIMIT_SCRIPT, 1, f"krikbuzz:limit:{self.namespace}:{digest}", self.seconds*1000, self.count, uuid4().hex)
        except RedisError as exc:
            raise HTTPException(503, "Rate limiter unavailable") from exc
        if not accepted:
            raise HTTPException(429, "Too many attempts")
