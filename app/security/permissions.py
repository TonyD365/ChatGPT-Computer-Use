"""Permission manager: allowed directories + operation flags + path security.

Path validation uses fully-resolved real paths (symlinks followed) compared
against resolved allowed roots. It never relies on string prefix checks, which
are vulnerable to sibling-name and traversal bypasses.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional


class PermissionError_(Exception):
    """Raised when an operation or path is not permitted."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class PermissionManager:
    def __init__(self, config) -> None:
        self._config = config

    # ---- operation flags -------------------------------------------------
    @property
    def allow_file_read(self) -> bool:
        return bool(self._config.get("security.allow_file_read", True))

    @property
    def allow_file_write(self) -> bool:
        return bool(self._config.get("security.allow_file_write", True))

    @property
    def allow_file_delete(self) -> bool:
        return bool(self._config.get("security.allow_file_delete", False))

    @property
    def allow_process_control(self) -> bool:
        return bool(self._config.get("security.allow_process_control", False))

    @property
    def allow_shell(self) -> bool:
        # Hard off in V1 regardless of config.
        return False

    @property
    def max_read_bytes(self) -> int:
        return int(self._config.get("security.max_read_bytes", 10 * 1024 * 1024))

    # ---- allowed directories --------------------------------------------
    def allowed_roots(self) -> List[Path]:
        raw = self._config.get("permissions.allowed_directories", []) or []
        roots: List[Path] = []
        for entry in raw:
            try:
                roots.append(Path(entry).expanduser().resolve(strict=False))
            except Exception:
                continue
        return roots

    def add_allowed_directory(self, path: str) -> None:
        resolved = str(Path(path).expanduser().resolve(strict=False))
        current = self._config.get("permissions.allowed_directories", []) or []
        if resolved not in current:
            current = list(current) + [resolved]
            self._config.set("permissions.allowed_directories", current)
            self._config.save()

    def remove_allowed_directory(self, path: str) -> None:
        resolved = str(Path(path).expanduser().resolve(strict=False))
        current = self._config.get("permissions.allowed_directories", []) or []
        current = [p for p in current if p != resolved and p != path]
        self._config.set("permissions.allowed_directories", current)
        self._config.save()

    # ---- path security ---------------------------------------------------
    def _is_within(self, candidate: Path, root: Path) -> bool:
        try:
            candidate.relative_to(root)
            return True
        except ValueError:
            return False

    def resolve_and_check(self, raw_path: str, *, must_exist: bool = False) -> Path:
        """Validate a request path against allowed roots.

        Returns the fully-resolved Path if permitted; raises PermissionError_
        otherwise. For non-existent targets (e.g. a file to be written) the
        nearest existing parent is resolved so a symlinked parent cannot be
        used to escape the sandbox.
        """
        if raw_path is None or str(raw_path).strip() == "":
            raise PermissionError_("INVALID_PATH", "A path is required.")

        roots = self.allowed_roots()
        if not roots:
            raise PermissionError_(
                "NO_ALLOWED_DIRECTORIES",
                "No allowed directories have been configured.",
            )

        candidate = Path(raw_path).expanduser()

        # Resolve the deepest existing ancestor with symlinks followed, then
        # re-attach the remaining (non-existent) tail. This blocks symlink
        # escapes even when the final target does not yet exist.
        existing = candidate
        tail_parts: List[str] = []
        while not existing.exists():
            tail_parts.insert(0, existing.name)
            parent = existing.parent
            if parent == existing:  # reached filesystem root
                break
            existing = parent

        try:
            real_base = existing.resolve(strict=False)
        except Exception:
            raise PermissionError_("INVALID_PATH", "The path could not be resolved.")

        resolved = real_base.joinpath(*tail_parts) if tail_parts else real_base
        # Normalise any residual .. in the tail.
        resolved = Path(os.path.normpath(str(resolved)))

        if must_exist and not resolved.exists():
            raise PermissionError_("NOT_FOUND", "The requested path does not exist.")

        for root in roots:
            if resolved == root or self._is_within(resolved, root):
                return resolved

        raise PermissionError_(
            "PATH_NOT_ALLOWED",
            "The requested path is outside the allowed directories.",
        )

    def check_operation(self, operation: str) -> None:
        mapping = {
            "read": self.allow_file_read,
            "write": self.allow_file_write,
            "delete": self.allow_file_delete,
            "process": self.allow_process_control,
            "shell": self.allow_shell,
        }
        allowed = mapping.get(operation, False)
        if not allowed:
            raise PermissionError_(
                "OPERATION_NOT_ALLOWED",
                f"The '{operation}' operation is disabled in settings.",
            )
