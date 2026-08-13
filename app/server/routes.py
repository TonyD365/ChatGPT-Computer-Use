"""API route definitions. All routes require authentication."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from ..security.permissions import PermissionError_
from .auth import require_auth
from .models import (
    CopyRequest,
    MkdirRequest,
    MoveRequest,
    ProcessStartRequest,
    ProcessStopRequest,
    WriteRequest,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])


def _ctx(request: Request):
    return request.app.state.ctx


@router.get("/status")
async def status(request: Request):
    ctx = _ctx(request)
    return {
        "success": True,
        "agent": "running",
        "api_server": "running",
        "tunnel": "connected" if ctx.tunnel.is_running() else "stopped",
        "public_url": ctx.tunnel.public_url,
        "remote_paused": ctx.remote_paused,
    }


@router.get("/system/info")
async def system_info(request: Request):
    return _ctx(request).system.info()


# ---- files --------------------------------------------------------------
@router.get("/files/list")
async def files_list(request: Request, path: str = Query(...)):
    return _ctx(request).files.list_dir(path)


@router.get("/files/read")
async def files_read(request: Request, path: str = Query(...)):
    return _ctx(request).files.read_file(path)


@router.post("/files/write")
async def files_write(request: Request, body: WriteRequest):
    return _ctx(request).files.write_file(body.path, body.content, body.mode)


@router.post("/files/copy")
async def files_copy(request: Request, body: CopyRequest):
    return _ctx(request).files.copy(body.src, body.dst)


@router.post("/files/move")
async def files_move(request: Request, body: MoveRequest):
    return _ctx(request).files.move(body.src, body.dst)


@router.post("/files/mkdir")
async def files_mkdir(request: Request, body: MkdirRequest):
    return _ctx(request).files.mkdir(body.path)


@router.delete("/files/delete")
async def files_delete(request: Request, path: str = Query(...)):
    return _ctx(request).files.delete(path)


# ---- processes ----------------------------------------------------------
@router.get("/processes")
async def processes(request: Request):
    return _ctx(request).processes.list_processes()


@router.post("/processes/start")
async def processes_start(request: Request, body: ProcessStartRequest):
    return _ctx(request).processes.start_process(body.command)


@router.post("/processes/stop")
async def processes_stop(request: Request, body: ProcessStopRequest):
    return _ctx(request).processes.stop_process(body.pid)
