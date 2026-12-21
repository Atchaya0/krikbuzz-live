"""Sustained PostgreSQL mixed-load test. Fixture mode exercises I/O without consuming provider quota."""
import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import socket
import statistics
import time

import httpx
import psutil
import uvicorn
from sqlalchemy import event, select, func
from dotenv import load_dotenv
from app import ai
from app.config import Settings
from app.main import create_app
from app.models import ChatMessage, Commentary, Prediction, PredictionScore
from load_sustained import benchmark

ROOT = Path(__file__).resolve().parents[2]


async def fixture_provider(prompt,data,schema,**kwargs):
    # Explicitly a synthetic provider for the mixed-workload test only.
    await asyncio.sleep(.12)
    if schema is ai.Moderation:
        return schema(allowed=True,reason="synthetic benchmark fixture")
    if schema is ai.CommentaryBatch:
        return schema(lines=[{"seq":seq,"commentary":lines[0]} for seq,lines in data["verified_lines"].items()])
    return schema(tool="summarize")


def metrics(values):
    if not values:
        return {}
    ordered=sorted(values)
    return {"count":len(ordered),"p50":statistics.median(ordered),
            "p95":ordered[round((len(ordered)-1)*.95)],"max":max(ordered)}


async def run():
    load_dotenv(ROOT/".env")
    url=os.environ["TEST_DATABASE_URL"]
    assert url.startswith("postgresql+")
    fixture=os.getenv("MIXED_FIXTURE_AI")=="1"
    if fixture:
        ai.structured=fixture_provider
        os.environ["AI_COMMENTARY_BATCH_SIZE"]="4"
        os.environ["AI_COMMENTARY_WAIT_SECONDS"]="5"
        os.environ["AI_API_KEY"]="synthetic-fixture-only"
    elif not os.getenv("AI_API_KEY"):
        raise RuntimeError("Real provider requested but no key is configured")
    app=create_app(Settings(url,secrets.token_urlsafe(48),("http://localhost:5173",)))
    listener=socket.socket()
    listener.bind(("127.0.0.1",0))
    port=listener.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,log_level="warning"))
    serving=asyncio.create_task(server.serve(sockets=[listener]))
    done=asyncio.Event()
    cpu_samples=[]; memory_samples=[]; queries=[]; requests=[]; codes={}
    proc=psutil.Process()
    proc.cpu_percent(None)
    tasks=[]
    failure = None
    try:
        while not server.started:
            if serving.done():
                await serving
                raise RuntimeError("Uvicorn failed to start")
            await asyncio.sleep(.05)
        engine=app.state.sessions.kw["bind"].sync_engine
        @event.listens_for(engine,"before_cursor_execute")
        def before(conn,cursor,statement,parameters,context,executemany):
            context.started=time.perf_counter()
        @event.listens_for(engine,"after_cursor_execute")
        def after(conn,cursor,statement,parameters,context,executemany):
            started=getattr(context,"started",None)
            if started is not None:
                queries.append((time.perf_counter()-started)*1000)
        base=f"http://127.0.0.1:{port}"
        async with httpx.AsyncClient(base_url=base,timeout=10) as http:
            fans=[]
            for i in range(4):
                response=await http.post("/api/auth/signup",json={"email":f"load{i}@example.com","name":f"Load fan {i}","password":secrets.token_urlsafe(18)})
                response.raise_for_status()
                fans.append({"Authorization":"Bearer "+response.json()["token"]})
            async def req(method,path,**kwargs):
                clock=time.perf_counter()
                response=await http.request(method,path,**kwargs)
                requests.append((time.perf_counter()-clock)*1000)
                key=f"{method} {path} {response.status_code}"
                codes[key]=codes.get(key,0)+1
                return response
            async def fan_load(i,headers):
                last_target=None
                tick=0
                while not done.is_set():
                    state=(await req("GET","/api/matches")).json()["matches"][0]["scoreboard"]
                    if state and state["status"]=="live":
                        over=state["legal_balls"]//6+1+int(state["over_started"])
                        target=(state["cycle"],state["innings"],over)
                        if over<=20 and target!=last_target:
                            await req("POST","/api/matches/demo/predictions",headers=headers,
                                json={"cycle":target[0],"innings":target[1],"over":target[2],"bucket":("0-5","6-10","11+")[i%3]})
                            last_target=target
                    if tick%3==0:
                        await req("GET","/api/matches/demo/leaderboard")
                    if tick%6==0:
                        await req("POST","/api/matches/demo/chat",headers=headers,json={"text":"Great batting in this demo!"})
                    tick+=1
                    await asyncio.sleep(1.2)
            async def sample():
                while not done.is_set():
                    cpu_samples.append(proc.cpu_percent(None))
                    memory_samples.append(proc.memory_info().rss/1024**2)
                    await asyncio.sleep(1)
            baseline=(await http.get("/api/matches")).json()["matches"][0]["seq"]
            tasks=[asyncio.create_task(fan_load(i,headers)) for i,headers in enumerate(fans)]
            tasks.append(asyncio.create_task(sample()))
            os.environ["LOAD_REPORT_REVISION"]="phase3-mixed"
            try:
                await benchmark(f"ws://127.0.0.1:{port}/ws",baseline)
            except AssertionError as exc:
                failure=exc
            finally:
                done.set()
                results=await asyncio.gather(*tasks,return_exceptions=True)
                for result in results:
                    if isinstance(result,Exception):
                        failure=result
            async with app.state.sessions() as db:
                counters={}
                for model in (ChatMessage,Commentary,Prediction,PredictionScore):
                    counters[model.__tablename__]=await db.scalar(select(func.count()).select_from(model))
                counters["ai_marked_commentary"]=await db.scalar(select(func.count()).select_from(Commentary).where(Commentary.ai_generated))
            path=ROOT/"sustained-local-report-phase3-mixed.json"
            existing=json.loads(path.read_text()) if path.exists() else {}
            existing.update({"provider_mode":"synthetic fixture, not real Gemini" if fixture else "real configured provider",
                "database":"PostgreSQL", "api_status_counts":codes, "api_latency_ms":metrics(requests),
                "db_query_latency_ms":metrics(queries), "process_cpu_percent":metrics(cpu_samples),
                "process_rss_mib":metrics(memory_samples), "persisted_counts":counters,
                "process_metrics_scope":"Uvicorn server and load clients in same Python process"})
            path.write_text(json.dumps(existing,indent=2))
            print(json.dumps(existing,indent=2),flush=True)
            if failure:
                raise failure
    finally:
        done.set()
        for task in tasks:
            if not task.done():
                task.cancel()
        server.should_exit=True
        await serving


if __name__=="__main__":
    if os.name=="nt" and os.getenv("TEST_DATABASE_URL","").startswith("postgresql+psycopg"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run())
