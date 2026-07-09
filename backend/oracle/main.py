from contextlib import asynccontextmanager

from fastapi import FastAPI

from oracle.api.claims import router as claims_router
from oracle.api.reports import router as reports_router
from oracle.api.research import router as research_router
from oracle.api.sessions import router as sessions_router
from oracle.config import get_settings
from oracle.db.session import async_engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: We could run migrations here or just verify DB connection
    yield
    # Shutdown: Close DB connections
    await async_engine.dispose()


app = FastAPI(
    title="ORACLE V3.0 API",
    description="Personal AI Research Operating System",
    version="3.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "ok", "version": "3.0.0"}


app.include_router(sessions_router)
app.include_router(research_router)
app.include_router(claims_router)
app.include_router(reports_router)
