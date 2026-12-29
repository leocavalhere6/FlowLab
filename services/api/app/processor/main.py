"""Entry point HTTP do Processing Service (executado em processo separado da API)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.processor.router import router
from app.shared.logging import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


app = FastAPI(title="FlowLab Processing Service", version="0.1.0", lifespan=lifespan)
app.include_router(router)
