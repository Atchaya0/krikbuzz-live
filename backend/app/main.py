from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from .auth import router, bootstrap_admin, SlidingLimit, hasher
from .config import Settings
from .models import Base


def create_app(settings: Settings, *, initialize_schema=False):
    @asynccontextmanager
    async def lifespan(app):
        engine = create_async_engine(settings.database_url, pool_pre_ping=True)
        if settings.database_url.startswith("sqlite"):
            @event.listens_for(engine.sync_engine, "connect")
            def enable_foreign_keys(connection, _):
                connection.execute("PRAGMA foreign_keys=ON")
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        try:
            if initialize_schema:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
            app.state.dummy_hash = await asyncio.to_thread(hasher.hash, "unused-credential")
            await bootstrap_admin(app)
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)
    app.state.settings = settings
    app.state.signup_limit = SlidingLimit(10, 60)
    app.state.login_limit = SlidingLimit(10, 60)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.origins),
                       allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
    app.include_router(router)

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    return app


def factory():
    return create_app(Settings.from_env())
