from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import get_settings
from .database import create_db_and_tables
from .dependencies import get_db
from .routers import books, dashboard, loans, members
from .schemas import HealthCheck

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        create_db_and_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="REST API for managing books, members, and lending operations.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthCheck, tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> HealthCheck:
    db.execute(text("SELECT 1"))
    return HealthCheck(status="ok", database="reachable")


app.include_router(books.router, prefix=settings.api_prefix)
app.include_router(members.router, prefix=settings.api_prefix)
app.include_router(loans.router, prefix=settings.api_prefix)
app.include_router(dashboard.router, prefix=settings.api_prefix)
