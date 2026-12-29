"""Ponto de entrada da aplicação FastAPI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.router import router as auth_router
from app.campaigns.router import router as campaigns_router
from app.channels.router import router as channels_router
from app.config import settings
from app.contacts.router import router as contacts_router
from app.dashboard.router import router as dashboard_router
from app.routers import health
from app.shared.logging import configure_logging
from app.shared.middleware import register_middlewares
from app.templates.router import router as templates_router
from app.workspaces.router import router as workspaces_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


def create_app() -> FastAPI:
    """Fábrica da aplicação (facilita testes com configurações isoladas)."""
    application = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_middlewares(application)
    application.include_router(health.router)
    application.include_router(auth_router)
    application.include_router(channels_router)
    application.include_router(templates_router)
    application.include_router(campaigns_router)
    application.include_router(contacts_router)
    application.include_router(dashboard_router)
    application.include_router(workspaces_router)
    return application


app = create_app()
