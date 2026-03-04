from fastapi import FastAPI
import asyncio
from contextlib import asynccontextmanager
from app.config import get_settings
from app.routers import search
from app.services.advanced import bg_index_trending_topics

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    task = asyncio.create_task(bg_index_trending_topics())
    yield
    # Shutdown
    task.cancel()

app = FastAPI(
    title=settings.app_name,
    description="A concurrent search engine for research papers.",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(search.router)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok", "app_name": settings.app_name, "version": app.version}
