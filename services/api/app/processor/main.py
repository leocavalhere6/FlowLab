"""Entry point HTTP do Processing Service (executado em processo separado da API)."""

from fastapi import FastAPI

from app.processor.router import router

app = FastAPI(title="FlowLab Processing Service", version="0.1.0")
app.include_router(router)
