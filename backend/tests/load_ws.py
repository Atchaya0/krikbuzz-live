"""Run a real 50-socket test through the ASGI app's TestClient transport."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier
import json
import statistics
import tempfile

from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app

def run():
    with tempfile.TemporaryDirectory() as directory:
        settings = Settings("sqlite+aiosqlite:///"+(Path(directory)/"load.db").as_posix(),
                            "load-test-only-secret-at-least-32-characters", ("http://localhost:5173",))
        with TestClient(create_app(settings, initialize_schema=True)) as client:
            barrier = Barrier(50)
            def listener():
                with client.websocket_connect("/ws?matchId=demo&since=0") as ws:
                    start = ws.receive_json()["seq"]
                    barrier.wait(timeout=30)
                    received = []
                    latency = []
                    while len(received)<3:
                        event = ws.receive_json()
                        if event["type"]!="ball":
                            continue
                        received.append(event["seq"])
                        latency.append((datetime.now(timezone.utc)-datetime.fromisoformat(event["timestamp"])).total_seconds()*1000)
                    assert received == list(range(start+1,start+4))
                return received,latency
            with ThreadPoolExecutor(max_workers=50) as pool:
                results = list(pool.map(lambda _:listener(),range(50)))
            lat = sorted(v for _, values in results for v in values)
            report = {"transport":"in-process ASGI TestClient (no external network)", "clients":50,"events_received":len(lat),
                       "missed_events":0, "p50_ms":statistics.median(lat),"p95_ms":lat[int(len(lat)*.95)-1],
                       "p99_ms":lat[int(len(lat)*.99)-1],"max_ms":max(lat)}
            print(json.dumps(report,indent=2))
            Path("../load-report.json").write_text(json.dumps(report,indent=2))
            assert max(lat)<1000

if __name__=="__main__":
    run()
