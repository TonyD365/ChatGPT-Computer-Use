"""System information provider."""
from __future__ import annotations

import platform as _platform
import socket
from typing import Dict, Optional

import psutil

from ..utils import platform as plat
from ..version import APP_VERSION


class SystemService:
    def __init__(self, cloudflared_version_getter=None) -> None:
        self._cf_version_getter = cloudflared_version_getter

    def info(self) -> Dict:
        vm = psutil.virtual_memory()
        try:
            disk = psutil.disk_usage("/")
        except Exception:
            disk = None
        cf_version: Optional[str] = None
        if self._cf_version_getter:
            try:
                cf_version = self._cf_version_getter()
            except Exception:
                cf_version = None
        return {
            "success": True,
            "os": plat.os_name(),
            "os_version": plat.os_version(),
            "architecture": plat.architecture(),
            "cpu": _platform.processor() or _platform.machine(),
            "cpu_count": psutil.cpu_count(logical=True),
            "ram_total": vm.total,
            "ram_available": vm.available,
            "disk_total": disk.total if disk else 0,
            "disk_used": disk.used if disk else 0,
            "hostname": socket.gethostname(),
            "python_version": plat.python_version(),
            "app_version": APP_VERSION,
            "cloudflared_version": cf_version,
        }
