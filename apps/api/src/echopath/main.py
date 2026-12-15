from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from echopath import __version__
from echopath.core.config import get_settings
from echopath.core.db import engine
from echopath.core.errors import register_error_handlers
from echopath.core.events import bus
from echopath.core.health import router as health_router
from echopath.core.logging import configure_logging, request_context_middleware
from echopath.core.redis import redis_client
from echopath.modules.gamification.handlers import register_handlers as register_gamification
from echopath.modules.gamification.router import router as gamification_router
from echopath.modules.identity.router import router as identity_router
from echopath.modules.learning.router import router as learning_router
from echopath.modules.onboarding.router import router as onboarding_router
from echopath.modules.privacy.router import router as privacy_router
from echopath.modules.speech.router import router as speech_router

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield
    await engine.dispose()
    await redis_client.aclose()


def _operation_id(route: APIRoute) -> str:
    """Stable, readable operation ids for the generated TypeScript client."""
    tag = route.tags[0] if route.tags else "default"
    return f"{tag}_{route.name}"


def create_app() -> FastAPI:
    settings = get_settings()
    # Production does not publish the schema; `echopath openapi` still builds it from the app.
    public_docs = not settings.is_production
    app = FastAPI(
        title="EchoPath API",
        version=__version__,
        openapi_url=f"{API_PREFIX}/openapi.json" if public_docs else None,
        docs_url=f"{API_PREFIX}/docs" if public_docs else None,
        redoc_url=None,
        lifespan=lifespan,
        generate_unique_id_function=_operation_id,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.middleware("http")(request_context_middleware)
    register_error_handlers(app)
    register_gamification(bus)

    api = APIRouter(prefix=API_PREFIX)
    api.include_router(health_router)
    api.include_router(identity_router)
    api.include_router(onboarding_router)
    api.include_router(learning_router)
    api.include_router(gamification_router)
    api.include_router(speech_router)
    api.include_router(privacy_router)
    app.include_router(api)
    return app


app = create_app()
