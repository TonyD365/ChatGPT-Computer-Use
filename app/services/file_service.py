"""Filesystem operations, all gated by the PermissionManager and audited."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List

from ..security.permissions import PermissionError_, PermissionManager
from ..security.audit import AuditLogger


class FileService:
    def __init__(self, permissions: PermissionManager, audit: AuditLogger) -> None:
        self._perms = permissions
        self._audit = audit

    # ---- helpers ---------------------------------------------------------
    def _ok(self, op: str, path: str) -> None:
        self._audit.record(op, path, "SUCCESS", source="remote")

    def _deny(self, op: str, path: str, code: str) -> None:
        self._audit.record(op, path, "DENIED", source="remote", error_code=code)

    # ---- operations ------------------------------------------------------
    def list_dir(self, path: str) -> Dict:
        self._perms.check_operation("read")
        target = self._perms.resolve_and_check(path, must_exist=True)
        if not target.is_dir():
            raise PermissionError_("NOT_A_DIRECTORY", "Path is not a directory.")
        items: List[Dict] = []
        for child in sorted(target.iterdir(), key=lambda p: p.name.lower()):
            try:
                is_dir = child.is_dir()
                size = child.stat().st_size if child.is_file() else 0
            except OSError:
                continue
            items.append(
                {"name": child.name, "type": "dir" if is_dir else "file", "size": size}
            )
        self._ok("LIST", str(target))
        return {"success": True, "path": str(target), "items": items}

    def read_file(self, path: str) -> Dict:
        self._perms.check_operation("read")
        target = self._perms.resolve_and_check(path, must_exist=True)
        if not target.is_file():
            raise PermissionError_("NOT_A_FILE", "Path is not a file.")
        max_bytes = self._perms.max_read_bytes
        size = target.stat().st_size
        if size > max_bytes:
            self._deny("READ", str(target), "FILE_TOO_LARGE")
            raise PermissionError_(
                "FILE_TOO_LARGE",
                f"File exceeds the maximum read size of {max_bytes} bytes.",
            )
        try:
            content = target.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            self._deny("READ", str(target), "NOT_TEXT")
            raise PermissionError_(
                "NOT_TEXT", "Only UTF-8 text files can be read in this version."
            )
        self._ok("READ", str(target))
        return {"success": True, "path": str(target), "size": size, "content": content}

    def write_file(self, path: str, content: str, mode: str = "overwrite") -> Dict:
        self._perms.check_operation("write")
        target = self._perms.resolve_and_check(path)
        if mode not in ("create", "overwrite", "append"):
            raise PermissionError_("INVALID_MODE", "Unknown write mode.")
        if mode == "create" and target.exists():
            self._deny("WRITE", str(target), "ALREADY_EXISTS")
            raise PermissionError_("ALREADY_EXISTS", "File already exists.")
        target.parent.mkdir(parents=True, exist_ok=True)
        file_mode = "a" if mode == "append" else "w"
        with open(target, file_mode, encoding="utf-8") as fh:
            fh.write(content)
        self._ok("WRITE", str(target))
        return {"success": True, "path": str(target), "bytes": len(content.encode())}

    def copy(self, src: str, dst: str) -> Dict:
        self._perms.check_operation("write")
        s = self._perms.resolve_and_check(src, must_exist=True)
        d = self._perms.resolve_and_check(dst)
        if s.is_dir():
            shutil.copytree(s, d)
        else:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)
        self._ok("COPY", f"{s} -> {d}")
        return {"success": True, "src": str(s), "dst": str(d)}

    def move(self, src: str, dst: str) -> Dict:
        self._perms.check_operation("write")
        s = self._perms.resolve_and_check(src, must_exist=True)
        d = self._perms.resolve_and_check(dst)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
        self._ok("MOVE", f"{s} -> {d}")
        return {"success": True, "src": str(s), "dst": str(d)}

    def mkdir(self, path: str) -> Dict:
        self._perms.check_operation("write")
        target = self._perms.resolve_and_check(path)
        target.mkdir(parents=True, exist_ok=True)
        self._ok("MKDIR", str(target))
        return {"success": True, "path": str(target)}

    def delete(self, path: str) -> Dict:
        self._perms.check_operation("delete")
        target = self._perms.resolve_and_check(path, must_exist=True)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        self._ok("DELETE", str(target))
        return {"success": True, "path": str(target)}
