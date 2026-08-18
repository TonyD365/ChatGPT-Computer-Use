"""Bearer-token authentication dependency."""
from __future__ import annotations

from fastapi import Header, HTTPException, Request
from typing import Optional


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail={"code": "UNAUTHORIZED", "message": "Missing or invalid API token."},
    )


async def require_auth(
    request: Request,
    # include_in_schema=False keeps this out of the OpenAPI operation parameters:
    # auth is advertised via the bearerAuth security scheme, so exposing the raw
    # header here only produces "parameter authorization ... ignoring" warnings
    # in ChatGPT's Action importer.
    authorization: Optional[str] = Header(default=None, include_in_schema=False),
) -> None:
    ctx = request.app.state.ctx

    if ctx.remote_paused and not _is_local(request):
        raise HTTPException(
            status_code=503,
            detail={"code": "REMOTE_PAUSED", "message": "Remote access is paused."},
        )

    if not ctx.config.get("security.require_token", True):
        return

    if not authorization or not authorization.lower().startswith("bearer "):
        raise _unauthorized()
    token = authorization.split(" ", 1)[1].strip()
    if not ctx.tokens.verify(token):
        raise _unauthorized()


def _is_local(request: Request) -> bool:
    client = request.client
    if not client:
        return False
    return client.host in ("127.0.0.1", "::1", "localhost")
