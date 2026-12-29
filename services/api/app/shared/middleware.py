"""Middleware de correlação de requisições."""

import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.shared.logging import request_id_ctx

REQUEST_ID_HEADER = "X-Request-ID"


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Propaga ou gera um request_id e o inclui no cabeçalho da resposta."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        provided = request.headers.get(REQUEST_ID_HEADER)
        request_id = provided if provided and len(provided) <= 64 else str(uuid.uuid4())
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response


def register_middlewares(app: FastAPI) -> None:
    app.add_middleware(RequestIdMiddleware)
