"""Sustained TCP verification. Local uses a disposable database; remote uses TEST_WS_URL."""
import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import random
import secrets
import socket
import statistics
import tempfile
import time

import httpx
import uvicorn
import websockets
from app.config import Settings
from app.main import create_app


async def benchmark(uri, baseline, count=100):
    rng = random.Random(2026)
    distributed = isinstance(uri, (tuple, list))
    endpoints = uri if distributed else [uri]
    pauses = {i: [(rng.randrange(12, 40), rng.uniform(7, 11)), (rng.randrange(55, 75), rng.uniform(7, 11))] if distributed else [(rng.randrange(12, 75), rng.uniform(7, 11))] for i in range(0, 50, 3)}
    expected = baseline + count
    latencies, replay_latencies, delivery_times = [], [], {}
    reconnect_attempts = reconnect_successes = duplicates = out_of_order = 0

    async def fan(i):
        nonlocal reconnect_attempts, reconnect_successes, duplicates, out_of_order
        last = baseline
        pending_pauses = pauses.get(i, [])
        connection_number = 0
        while last < expected:
            reconnecting = last > baseline
            if reconnecting:
                reconnect_attempts += 1
            endpoint = endpoints[(i+connection_number)%len(endpoints)]
            connection_number += 1
            async with websockets.connect(f"{endpoint}?matchId=demo&since={last}", open_timeout=15) as ws:
                first = True
                while last < expected:
                    event = json.loads(await asyncio.wait_for(ws.recv(), 15))
                    if event["type"] != "ball":
                        continue
                    seq = event["seq"]
                    if seq <= last:
                        duplicates += 1
                        raise AssertionError(f"Duplicate {seq} for fan {i}")
                    if seq != last + 1:
                        out_of_order += 1
                        raise AssertionError(f"Expected {last+1}, got {seq} for fan {i}")
                    if reconnecting and first:
                        reconnect_successes += 1
                        first = False
                    last = seq
                    timestamp = datetime.fromisoformat(event["timestamp"])
                    delivery_times[seq] = timestamp
                    elapsed = (datetime.now(timezone.utc) - timestamp).total_seconds() * 1000
                    if event.get("replay"):
                        replay_latencies.append(elapsed)
                    else:
                        latencies.append(elapsed)
                    if pending_pauses and last == baseline + pending_pauses[0][0]:
                        _, seconds = pending_pauses.pop(0)
                        await ws.close()
                        await asyncio.sleep(seconds)
                        break
        return last

    started = time.monotonic()
    results = await asyncio.gather(*(fan(i) for i in range(50)))
    latencies.sort()
    intervals = [(delivery_times[i]-delivery_times[i-1]).total_seconds()
                 for i in sorted(delivery_times) if i-1 in delivery_times]
    report = {"clients":50, "deliveries_per_client":count, "expected_events":50*count,
              "received_events":len(latencies)+len(replay_latencies), "missed_events":50*count-len(latencies)-len(replay_latencies),
              "duplicate_events":duplicates, "out_of_order_events":out_of_order,
              "reconnect_attempts":reconnect_attempts, "reconnect_successes":reconnect_successes,
              "replayed_events":len(replay_latencies), "live_p50_ms":statistics.median(latencies),
              "live_p95_ms":latencies[round((len(latencies)-1)*.95)], "live_p99_ms":latencies[round((len(latencies)-1)*.99)],
              "live_max_ms":max(latencies), "max_delivery_interval_seconds":max(intervals),
              "duration_seconds":time.monotonic()-started}
    assert all(v == expected for v in results)
    print(json.dumps(report,indent=2), flush=True)
    suffix = "public" if os.getenv("TEST_WS_URL") else "local"
    revision = os.getenv("LOAD_REPORT_REVISION", "v3")
    Path(f"../sustained-{suffix}-report-{revision}.json").write_text(json.dumps(report,indent=2))
    assert report["missed_events"] == duplicates == out_of_order == 0
    assert reconnect_attempts == reconnect_successes
    assert report["live_max_ms"] < 1000
    assert report["max_delivery_interval_seconds"] <= 3
    return report


async def run():
    remote = os.getenv("TEST_WS_URL")
    if remote:
        async with httpx.AsyncClient() as http:
            response = await http.get(os.environ["TEST_API_URL"].rstrip("/")+"/api/matches")
            response.raise_for_status()
            baseline = response.json()["matches"][0]["seq"]
        await benchmark(remote,baseline)
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        settings = Settings("sqlite+aiosqlite:///"+(Path(directory)/"load.db").as_posix(),
                            secrets.token_urlsafe(48), ("http://localhost:5173",))
        app = create_app(settings, initialize_schema=True)
        listener = socket.socket()
        listener.bind(("127.0.0.1",0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app,log_level="warning"))
        serving = asyncio.create_task(server.serve(sockets=[listener]))
        try:
            while not server.started:
                if serving.done():
                    await serving
                    raise RuntimeError("Uvicorn did not start")
                await asyncio.sleep(.05)
            async with httpx.AsyncClient() as http:
                response = await http.get(f"http://127.0.0.1:{port}/api/matches")
                baseline = response.json()["matches"][0]["seq"]
            await benchmark(f"ws://127.0.0.1:{port}/ws",baseline)
        finally:
            server.should_exit=True
            await serving


if __name__ == "__main__":
    asyncio.run(run())
