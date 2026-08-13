"""Process listing (always allowed, read-only) and gated process control."""
from __future__ import annotations

from typing import Dict, List

import psutil

from ..security.permissions import PermissionError_, PermissionManager
from ..security.audit import AuditLogger

# Never allow termination of these critical / system-level processes.
PROTECTED_NAMES = {
    "system", "systemd", "init", "kernel_task", "launchd", "wininit.exe",
    "csrss.exe", "smss.exe", "services.exe", "lsass.exe", "winlogon.exe",
    "svchost.exe", "explorer.exe",
}


class ProcessService:
    def __init__(self, permissions: PermissionManager, audit: AuditLogger) -> None:
        self._perms = permissions
        self._audit = audit

    def list_processes(self) -> Dict:
        procs: List[Dict] = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "status"]):
            try:
                info = proc.info
                mem = proc.memory_info().rss
                procs.append(
                    {
                        "pid": info["pid"],
                        "name": info.get("name") or "",
                        "cpu": round(info.get("cpu_percent") or 0.0, 1),
                        "memory": mem,
                        "status": info.get("status") or "",
                    }
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        procs.sort(key=lambda p: p["memory"], reverse=True)
        return {"success": True, "processes": procs}

    def stop_process(self, pid: int) -> Dict:
        self._perms.check_operation("process")
        try:
            proc = psutil.Process(pid)
            name = (proc.name() or "").lower()
        except psutil.NoSuchProcess:
            raise PermissionError_("NOT_FOUND", "No such process.")
        if name in PROTECTED_NAMES:
            self._audit.record("PROCESS_STOP", str(pid), "DENIED",
                               source="remote", error_code="PROTECTED_PROCESS")
            raise PermissionError_(
                "PROTECTED_PROCESS", "This is a protected system process."
            )
        proc.terminate()
        self._audit.record("PROCESS_STOP", f"{pid} ({name})", "SUCCESS", source="remote")
        return {"success": True, "pid": pid}

    def start_process(self, command: List[str]) -> Dict:
        self._perms.check_operation("process")
        if not command or not isinstance(command, list):
            raise PermissionError_("INVALID_COMMAND", "A command list is required.")
        # Never use shell=True; execute the argv vector directly.
        import subprocess

        proc = subprocess.Popen(command)  # noqa: S603 - argv list, no shell
        self._audit.record("PROCESS_START", " ".join(command), "SUCCESS", source="remote")
        return {"success": True, "pid": proc.pid}
