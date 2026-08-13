"""Audit logger for remote operations.

Records timestamp, operation, path, request source, result and error code.
Never records tokens or credentials.
"""
from __future__ import annotations

import json
import threading
from collections import deque
from datetime import datetime
from typing import Deque, Dict, List, Optional

from ..utils import paths

_MAX = 2000


class AuditLogger:
    def __init__(self, path=None) -> None:
        self._path = path or paths.audit_log_file()
        self._lock = threading.Lock()
        self._recent: Deque[Dict[str, str]] = deque(maxlen=_MAX)

    def record(
        self,
        operation: str,
        path: str,
        result: str,
        *,
        source: str = "local",
        error_code: Optional[str] = None,
    ) -> None:
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "operation": operation,
            "path": path or "",
            "source": source,
            "result": result,
            "error_code": error_code or "",
        }
        with self._lock:
            self._recent.append(entry)
            try:
                with open(self._path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry) + "\n")
            except Exception:
                pass

    def recent(self, limit: int = 200) -> List[Dict[str, str]]:
        with self._lock:
            items = list(self._recent)
        return items[-limit:]

    def clear(self) -> None:
        with self._lock:
            self._recent.clear()
            try:
                open(self._path, "w").close()
            except Exception:
                pass
