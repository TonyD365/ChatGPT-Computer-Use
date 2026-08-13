"""Configuration / settings manager.

Loads the shipped defaults, merges the user's persisted config, and provides
typed access plus deep-merge saving. Never stores the API token here — the
token lives in the platform credential store (see app.security.token).
"""
from __future__ import annotations

import copy
import json
import threading
from typing import Any, Dict

from .utils import paths


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


class ConfigManager:
    def __init__(self, config_path=None, defaults_path=None) -> None:
        self._path = config_path or paths.config_file()
        self._defaults_path = defaults_path or paths.bundled_default_config()
        self._lock = threading.RLock()
        self._data: Dict[str, Any] = {}
        self.load()

    def _load_defaults(self) -> Dict[str, Any]:
        try:
            with open(self._defaults_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def load(self) -> Dict[str, Any]:
        with self._lock:
            defaults = self._load_defaults()
            user: Dict[str, Any] = {}
            try:
                with open(self._path, "r", encoding="utf-8") as fh:
                    user = json.load(fh)
            except FileNotFoundError:
                user = {}
            except Exception:
                user = {}
            self._data = _deep_merge(defaults, user)
            return self._data

    def save(self) -> None:
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, indent=2)
            tmp.replace(self._path)

    @property
    def data(self) -> Dict[str, Any]:
        return self._data

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self._data
        for part in dotted.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def set(self, dotted: str, value: Any) -> None:
        with self._lock:
            node = self._data
            parts = dotted.split(".")
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = value

    def update(self, patch: Dict[str, Any]) -> None:
        with self._lock:
            self._data = _deep_merge(self._data, patch)

    # first-run detection: no persisted config file yet
    def is_first_run(self) -> bool:
        return not self._path.exists()
