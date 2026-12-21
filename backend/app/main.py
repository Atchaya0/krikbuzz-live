from contextlib import asynccontextmanager
import asyncio
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from .auth import router, bootstrap_admin, SlidingLimit, hasher
from .config import Settings
from .models import Base, MatchState
from .live import Hub, router as live_router, seed, simulator
from .predictions import router as predictions_router
from .engagement import router as engagement_router
from .ai import commentary_worker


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
        engine = create_async_engine(settings.database_url, pool_pre_ping=True)
        if settings.database_url.startswith("sqlite"):
            @event.listens_for(engine.sync_engine, "connect")
            def enable_foreign_keys(connection, _):
                connection.execute("PRAGMA foreign_keys=ON")
                connection.execute("PRAGMA journal_mode=WAL")
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        try:
            if initialize_schema:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
            app.state.dummy_hash = await asyncio.to_thread(hasher.hash, "unused-credential")
            await bootstrap_admin(app)
            app.state.hub = Hub()
            app.state.stop_workers = asyncio.Event()
            await seed(app)
            tasks = [asyncio.create_task(supervise(worker, app))
                     for worker in (simulator, commentary_worker)] if start_workers else []
            try:
                yield
            finally:
                app.state.stop_workers.set()
                try:
                    await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=15)
                except asyncio.TimeoutError:
                    logging.getLogger(__name__).warning("Worker shutdown exceeded deadline")
        finally:
            await engine.dispose()

    app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)
    app.state.settings = settings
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

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    @app.get("/api/ready")
    async def ready():
        try:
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

    return app


def factory():
    return create_app(Settings.from_env())



