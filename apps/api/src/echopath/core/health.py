from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from echopath import __version__
from echopath.core.db import SessionDep
from echopath.core.redis import RedisDep

router = APIRouter(tags=["system"])

Check = Literal["ok", "error"]


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    database: Check
    redis: Check


@router.get("/health", response_model=HealthOut, summary="Service health")
async def health(session: SessionDep, redis: RedisDep) -> HealthOut:
    database: Check = "ok"
    cache: Check = "ok"
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        database = "error"
    try:
        await redis.ping()
    except Exception:
        cache = "error"
    status = "ok" if database == cache == "ok" else "degraded"
    return HealthOut(status=status, version=__version__, database=database, redis=cache)
