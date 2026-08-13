"""Application data / config path resolution (per-user, cross platform)."""
from __future__ import annotations

import os
from pathlib import Path

from . import platform as plat

APP_DIR_NAME = "ChatGPT Computer Use"


def home_dir() -> Path:
    return Path.home()


def app_data_dir() -> Path:
    """Per-user writable directory for config, logs and state."""
    if plat.is_windows():
        base = os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")
        root = Path(base) / APP_DIR_NAME
    elif plat.is_macos():
        root = Path.home() / "Library" / "Application Support" / APP_DIR_NAME
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
        root = Path(base) / APP_DIR_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root


def config_file() -> Path:
    return app_data_dir() / "config.json"


def log_dir() -> Path:
    d = app_data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def audit_log_file() -> Path:
    return log_dir() / "audit.log"


def app_log_file() -> Path:
    return log_dir() / "app.log"


def bundled_default_config() -> Path:
    """Path to the shipped default_config.json."""
    return Path(__file__).resolve().parents[2] / "config" / "default_config.json"
