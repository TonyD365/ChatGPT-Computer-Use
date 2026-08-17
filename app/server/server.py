"""FastAPI app factory + a threaded uvicorn server wrapper for GUI embedding."""
from __future__ import annotations

import threading
from typing import Optional

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..security.permissions import PermissionError_
from ..utils.logging import get_logger
from .routes import router

log = get_logger()


def create_app(ctx) -> FastAPI:
    app = FastAPI(
        title="ChatGPT Computer Use",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    app.state.ctx = ctx

    @app.exception_handler(PermissionError_)
    async def permission_error_handler(request: Request, exc: PermissionError_):
        status_map = {
            "PATH_NOT_ALLOWED": 403,
            "OPERATION_NOT_ALLOWED": 403,
            "NO_ALLOWED_DIRECTORIES": 403,
            "PROTECTED_PROCESS": 403,
            "NOT_FOUND": 404,
            "FILE_TOO_LARGE": 413,
        }
        status = status_map.get(exc.code, 400)
        return JSONResponse(
            status_code=status,
            content={
                "success": False,
                "error": {"code": exc.code, "message": exc.message},
            },
        )

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        # Never leak tracebacks through the API; they go to local logs only.
        log.exception("Unhandled API error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred.",
                },
            },
        )

    app.include_router(router)

    # Advertise the current public tunnel URL in the OpenAPI `servers` block so
    # ChatGPT (Custom GPT Actions) knows where to send requests when it imports
    # the schema. Regenerated per request since the tunnel URL can change.
    from fastapi.openapi.utils import get_openapi

    def custom_openapi():
        schema = get_openapi(
            title=app.title, version=app.version, routes=app.routes
        )
        url = ctx.tunnel.public_url
        if url:
            schema["servers"] = [{"url": url}]
        # Declare the bearer scheme so Actions offers an API-key/Bearer field.
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[
            "bearerAuth"
        ] = {"type": "http", "scheme": "bearer"}
        schema["security"] = [{"bearerAuth": []}]
        return schema

    app.openapi = custom_openapi
    return app


class APIServer:
    """Runs uvicorn in a background thread so the GUI stays responsive."""

    def __init__(self, ctx) -> None:
        self._ctx = ctx
        self._server: Optional[uvicorn.Server] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        host = self._ctx.config.get("server.host", "127.0.0.1")
        port = int(self._ctx.config.get("server.port", 8765))
        app = create_app(self._ctx)
        config = uvicorn.Config(app, host=host, port=port, log_level="warning")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        log.info("API server starting on %s:%s", host, port)

    def stop(self) -> None:
        if self._server:
            self._server.should_exit = True
            log.info("API server stopping")
        if self._thread:
            self._thread.join(timeout=5)
        self._server = None
        self._thread = None

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())
