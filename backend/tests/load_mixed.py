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
from app import ai, engagement, summaries
from app.config import Settings
from app.main import create_app
from app.models import ChatMessage, Commentary, Prediction, PredictionScore, Delivery
from load_sustained import benchmark

ROOT = Path(__file__).resolve().parents[2]


async def fixture_provider(prompt,data,schema,**kwargs):
    # Explicitly a synthetic provider for the mixed-workload test only.
    await asyncio.sleep(.12)
    if schema is ai.Moderation:
        return schema(allowed=True,reason="synthetic benchmark fixture")
    if schema is ai.CommentaryBatch:
        return schema(lines=[{"seq":seq,"commentary":lines[0]} for seq,lines in data["verified_lines"].items()])
    if schema is summaries.HighlightSelection:
        return schema(indices=[0,1,2])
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
        engagement.structured=fixture_provider
        summaries.structured=fixture_provider
        os.environ["AI_COMMENTARY_BATCH_SIZE"]="4"
        os.environ["AI_COMMENTARY_WAIT_SECONDS"]="5"
        os.environ["AI_API_KEY"]="synthetic-fixture-only"
    elif not os.getenv("AI_API_KEY"):
        raise RuntimeError("Real provider requested but no key is configured")
    distributed = os.getenv("MIXED_DISTRIBUTED") == "1"
    redis_url = os.environ["TEST_REDIS_URL"] if distributed else ""
    os.environ["REDIS_URL"] = redis_url
    os.environ["VAPID_PUBLIC_KEY"] = ""
    settings=Settings(url,secrets.token_urlsafe(48),("http://localhost:5173",),redis_url=redis_url)
    apps=[create_app(settings) for _ in range(2 if distributed else 1)]
    listeners=[socket.socket() for _ in apps]
    for listener in listeners:
        listener.bind(("127.0.0.1",0))
    ports=[listener.getsockname()[1] for listener in listeners]
    servers=[uvicorn.Server(uvicorn.Config(app,log_level="warning")) for app in apps]
    serving=[asyncio.create_task(server.serve(sockets=[listener])) for server,listener in zip(servers,listeners)]
    app=apps[0]
    done=asyncio.Event()
    cpu_samples=[]; memory_samples=[]; queries=[]; requests=[]; codes={}; transport_errors=[]
    proc=psutil.Process()
    proc.cpu_percent(None)
    tasks=[]
    failure = None
    try:
        while not all(server.started for server in servers):
            if any(task.done() for task in serving):
                raise RuntimeError("Uvicorn failed to start")
            await asyncio.sleep(.05)
        engines=[instance.state.sessions.kw["bind"].sync_engine for instance in apps]
        engine=engines[0]
        @event.listens_for(engine,"before_cursor_execute")
        def before(conn,cursor,statement,parameters,context,executemany):
            context.started=time.perf_counter()
        @event.listens_for(engine,"after_cursor_execute")
        def after(conn,cursor,statement,parameters,context,executemany):
            started=getattr(context,"started",None)
            if started is not None:
                queries.append((time.perf_counter()-started)*1000)
        if distributed:
            for other in engines[1:]:
                event.listen(other,"before_cursor_execute",before)
                event.listen(other,"after_cursor_execute",after)
        bases=[f"http://127.0.0.1:{port}" for port in ports]
        base=bases[0]
        redis_start=await app.state.hub.distributed.redis.info() if distributed else {}
        async with httpx.AsyncClient(base_url=base,timeout=10) as http:
            fans=[]
            credentials=[]
            for i in range(4):
                account={"email":f"load{i}@example.com","password":secrets.token_urlsafe(18)}
                credentials.append(account)
                response=await http.post("/api/auth/signup",json={**account,"name":f"Load fan {i}"})
                response.raise_for_status()
                fans.append({"Authorization":"Bearer "+response.json()["token"]})
            async def req(method,path,instance=0,**kwargs):
                clock=time.perf_counter()
                try:
                    response=await http.request(method,bases[instance%len(bases)]+path,**kwargs)
                except httpx.TransportError as exc:
                    transport_errors.append({"method":method,"path":path,"error":type(exc).__name__})
                    if method == "GET":
                        try:
                            response=await http.request(method,bases[instance%len(bases)]+path,**kwargs)
                        except httpx.TransportError as second:
                            transport_errors.append({"method":method,"path":path,"error":type(second).__name__})
                            response=httpx.Response(599)
                    else:
                        response=httpx.Response(599)
                requests.append((time.perf_counter()-clock)*1000)
                key=f"{method} {path} {response.status_code}"
                codes[key]=codes.get(key,0)+1
                return response
            async def fan_load(i,headers):
                last_target=None
                tick=0
                while not done.is_set():
                    instance=i+tick
                    snapshot=await req("GET","/api/matches",instance=instance)
                    if snapshot.status_code != 200:
                        await asyncio.sleep(1.2)
                        continue
                    state=snapshot.json()["matches"][0]["scoreboard"]
                    if state and state["status"]=="live":
                        over=state["legal_balls"]//6+1+int(state["over_started"])
                        target=(state["cycle"],state["innings"],over)
                        if over<=20 and target!=last_target:
                            await req("POST","/api/matches/demo/predictions",headers=headers,instance=instance,
                                json={"cycle":target[0],"innings":target[1],"over":target[2],"bucket":("0-5","6-10","11+")[i%3]})
                            last_target=target
                    if tick%3==0:
                        await req("GET","/api/matches/demo/leaderboard",instance=instance)
                    if tick%6==0:
                        await req("POST","/api/matches/demo/chat",headers=headers,instance=instance,json={"text":"Great batting in this demo!"})
                    if tick%30==0:
                        await req("POST","/api/matches/demo/ask",instance=instance,json={"question":"What is the current run rate?"})
                    if tick%60==10:
                        response=await req("POST","/api/auth/login",instance=instance,json=credentials[i])
                        if response.status_code==200:
                            headers={"Authorization":"Bearer "+response.json()["token"]}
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
            revision=os.getenv("MIXED_REPORT_REVISION", "phase5-distributed-mixed" if distributed else "phase3-mixed")
            os.environ["LOAD_REPORT_REVISION"]=revision
            try:
                endpoints=[f"ws://127.0.0.1:{port}/ws" for port in ports]
                await benchmark(endpoints if distributed else endpoints[0],baseline)
            except AssertionError as exc:
                failure=exc
            finally:
                done.set()
                results=await asyncio.gather(*tasks,return_exceptions=True)
                for result in results:
                    if isinstance(result,Exception):
                        failure=result
            # Count commentary against exactly the benchmark's durable 100 deliveries.
            # The final batch can finish after the final live event, so wait up to 60s.
            coverage = {}
            for _ in range(60):
                async with app.state.sessions() as db:
                    condition=(Delivery.seq > baseline, Delivery.seq <= baseline+100)
                    total=await db.scalar(select(func.count(Commentary.delivery_id)).join(Delivery).where(*condition))
                    assisted=await db.scalar(select(func.count(Commentary.delivery_id)).join(Delivery).where(*condition,Commentary.ai_generated.is_(True)))
                    coverage={"benchmark_deliveries":100,"commentary_persisted":total,"ai_assisted":assisted,"factual_fallback":total-assisted,"pending":100-total}
                if total==100: break
                await asyncio.sleep(1)
            async with app.state.sessions() as db:
                counters={}
                for model in (ChatMessage,Commentary,Prediction,PredictionScore):
                    counters[model.__tablename__]=await db.scalar(select(func.count()).select_from(model))
                counters["ai_marked_commentary"]=await db.scalar(select(func.count()).select_from(Commentary).where(Commentary.ai_generated))
            redis_end=await app.state.hub.distributed.redis.info() if distributed else {}
            path=ROOT/f"sustained-local-report-{revision}.json"
            existing=json.loads(path.read_text()) if path.exists() else {}
            existing.update({"provider_mode":"synthetic fixture, not real Gemini" if fixture else "real configured provider",
                "database":"PostgreSQL", "backend_instances":len(apps), "redis":"real Redis pub/sub and Streams" if distributed else "disabled",
                "redis_commands_delta":redis_end.get("total_commands_processed",0)-redis_start.get("total_commands_processed",0),
                "redis_used_memory_bytes":redis_end.get("used_memory"), "api_status_counts":codes, "api_transport_errors":transport_errors, "api_latency_ms":metrics(requests),
                "commentary_coverage":coverage,
                "db_query_latency_ms":metrics(queries), "process_cpu_percent":metrics(cpu_samples),
                "process_rss_mib":metrics(memory_samples), "persisted_counts":counters, "ai_provider_metrics":ai.metrics_snapshot(),
                "process_metrics_scope":"independent Uvicorn app instances and load clients in same Python process"})
            path.write_text(json.dumps(existing,indent=2))
            print(json.dumps(existing,indent=2),flush=True)
            if failure:
                raise failure
    finally:
        done.set()
        for task in tasks:
            if not task.done():
                task.cancel()
        for server in servers:
            server.should_exit=True
        await asyncio.gather(*serving)


if __name__=="__main__":
    if os.name=="nt" and os.getenv("TEST_DATABASE_URL","").startswith("postgresql+psycopg"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run())
