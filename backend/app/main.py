from contextlib import asynccontextmanager
import asyncio
import logging
from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from .auth import router, bootstrap_admin, SlidingLimit, hasher, admin_user
from .config import Settings
from .models import Base, MatchState
from .live import Hub, router as live_router, seed, simulator
from .predictions import router as predictions_router
from .engagement import router as engagement_router, QuestionCache
from .ai import commentary_worker, metrics_snapshot, quota_settings, token_limit
from .distributed import Distributed, SharedLimit
from .summaries import router as summary_router, summary_worker
from .push import router as push_router, push_worker


async def supervise(worker, app):
    while not app.state.stop_workers.is_set():
        try:
            await worker(app)
        except Exception as exc:
            logging.getLogger(__name__).error("%s failed: %s", worker.__name__, type(exc).__name__)
            await asyncio.sleep(2)


def create_app(settings: Settings, *, initialize_schema=False, start_workers=True):
    @asynccontextmanager
    async def lifespan(app):
        # Keep Postgres connections open (a new one costs several round trips) while
        # staying under the 15-client limit of a small hosted pooler.
        pool = {"pool_size": 10, "max_overflow": 3} if settings.database_url.startswith("postgresql") else {}
        engine = create_async_engine(settings.database_url, pool_pre_ping=True, **pool)
        if settings.database_url.startswith("sqlite"):
            @event.listens_for(engine.sync_engine, "connect")
            def enable_foreign_keys(connection, _):
                connection.execute("PRAGMA foreign_keys=ON")
                connection.execute("PRAGMA journal_mode=WAL")
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        distributed = Distributed(settings.redis_url) if settings.redis_url else None
        try:
            if initialize_schema:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
            app.state.password_work = asyncio.Semaphore(1)
            app.state.dummy_hash = await asyncio.to_thread(hasher.hash, "unused-credential")
            app.state.hub = Hub()
            app.state.stop_workers = asyncio.Event()
            if distributed:
                await distributed.start()
                app.state.hub.distributed = distributed
                for name, count, seconds in (("signup",10,60),("login",10,60),("chat",5,10),("ask",10,60)):
                    setattr(app.state, name+"_limit", SharedLimit(distributed.redis,name,count,seconds))
                async with distributed.redis.lock("krikbuzz:startup", timeout=60, blocking_timeout=60):
                    await bootstrap_admin(app)
                    await seed(app)
            else:
                await bootstrap_admin(app)
                await seed(app)
            tasks = [asyncio.create_task(supervise(worker, app))
                     for worker in (simulator, commentary_worker, summary_worker, push_worker)] if start_workers else []
            if distributed:
                tasks.append(asyncio.create_task(distributed.listen(app)))
            try:
                yield
            finally:
                app.state.stop_workers.set()
                try:
                    await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=15)
                except asyncio.TimeoutError:
                    logging.getLogger(__name__).warning("Worker shutdown exceeded deadline")
        finally:
            if distributed:
                await distributed.redis.aclose()
            await engine.dispose()

    app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)
    app.state.settings = settings
    app.state.question_cache = QuestionCache()
    app.state.signup_limit = SlidingLimit(10, 60)
    app.state.chat_limit = SlidingLimit(5, 10)
    app.state.ask_limit = SlidingLimit(10, 60)
    app.state.login_limit = SlidingLimit(10, 60)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.origins),
                       allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
    app.include_router(router)
    app.include_router(live_router)
    app.include_router(predictions_router)
    app.include_router(engagement_router)
    app.include_router(summary_router)
    app.include_router(push_router)

    @app.get("/api/admin/ai-metrics")
    async def ai_metrics(user=Depends(admin_user)):
        rpm, rpd = quota_settings()
        return {"scope": "current backend process", "requests": metrics_snapshot(), "limits": {"rpm": rpm, "rpd": rpd, "estimated_tpm": token_limit()}}

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    @app.get("/api/ready")
    async def ready():
        try:
            if app.state.hub.distributed:
                await app.state.hub.distributed.redis.ping()
            async with app.state.sessions() as db:
                state = await db.get(MatchState, "demo")
            due = state.next_delivery
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            if state.seq < 1 or (datetime.now(timezone.utc)-due).total_seconds() > 10:
                raise HTTPException(503,"Simulator is not current")
            return {"status":"ready","seq":state.seq}
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503,"Database unavailable")

    static_dir = Path(__file__).resolve().parents[1] / "static"
    if not static_dir.is_dir():
        static_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if static_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")
        for name, url in (("index.html", "/"), ("sw.js", "/sw.js"),
                          ("manifest.webmanifest", "/manifest.webmanifest"),
                          ("icon-192.png", "/icon-192.png"), ("icon-512.png", "/icon-512.png")):
            app.add_api_route(url, lambda file=static_dir / name: FileResponse(file),
                              methods=["GET"], include_in_schema=False)

    return app


def factory():
    return create_app(Settings.from_env())



