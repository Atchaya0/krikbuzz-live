"""50 TCP WebSocket clients against an actual Uvicorn listener."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import json
import statistics
import tempfile
import socket
import uvicorn
import websockets
from app.main import create_app
from app.config import Settings

async def run():
    with tempfile.TemporaryDirectory() as directory:
        settings = Settings("sqlite+aiosqlite:///"+(Path(directory)/"tcp.db").as_posix(),
                            "test-only-long-secret-with-no-production-use", ("http://localhost:5173",))
        app = create_app(settings, initialize_schema=True)
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, lifespan="on", log_level="warning"))
        serving = asyncio.create_task(server.serve(sockets=[listener]))
        while not server.started:
            await asyncio.sleep(.05)
        uri = f"ws://127.0.0.1:{port}/ws?matchId=demo"
        async def collect(ws, since, count):
            latencies = []
            last = since
            while len(latencies) < count:
                obj = json.loads(await asyncio.wait_for(ws.recv(), 10))
                if obj["type"] != "ball":
                    continue
                assert obj["seq"] == last+1
                last = obj["seq"]
                latencies.append((datetime.now(timezone.utc)-datetime.fromisoformat(obj["timestamp"])).total_seconds()*1000)
            return last,latencies
        async def fan():
            async with websockets.connect(uri+"&since=0") as ws:
                last,_ = await collect(ws,0,1)
                last, lat = await collect(ws,last,3)
            return last,lat
        try:
            results = await asyncio.gather(*(fan() for _ in range(50)))
            lat = sorted(v for _, values in results for v in values)
            assert len({last for last,_ in results})==1
            since=results[0][0]
            await asyncio.sleep(6)
            async with websockets.connect(uri+f"&since={since}") as ws:
                final,_=await collect(ws,since,3)
                assert final==since+3
            report={"transport":"TCP/Uvicorn localhost", "clients":50,"live_events":150,"missed_events":0,
                    "reconnect_ordered_events":3,"p50_ms":statistics.median(lat),
                    "p95_ms":lat[int(len(lat)*.95)-1],"p99_ms":lat[int(len(lat)*.99)-1],"max_ms":max(lat)}
            print(json.dumps(report,indent=2))
            Path("../tcp-load-report.json").write_text(json.dumps(report,indent=2))
            assert max(lat)<1000
        finally:
            server.should_exit=True
            await serving

if __name__=="__main__":
    asyncio.run(run())
