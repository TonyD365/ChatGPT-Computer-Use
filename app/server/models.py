"""Pydantic request/response models for the local API."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class WriteRequest(BaseModel):
    path: str
    content: str = ""
    mode: str = Field(default="overwrite", pattern="^(create|overwrite|append)$")


class CopyRequest(BaseModel):
    src: str
    dst: str


class MoveRequest(BaseModel):
    src: str
    dst: str


class MkdirRequest(BaseModel):
    path: str


class ProcessStopRequest(BaseModel):
    pid: int


class ProcessStartRequest(BaseModel):
    command: List[str]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
