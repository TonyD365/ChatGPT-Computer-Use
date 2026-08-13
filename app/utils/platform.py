"""Platform detection helpers."""
from __future__ import annotations

import platform
import sys


def os_name() -> str:
    system = platform.system()
    if system == "Darwin":
        return "macOS"
    return system or "Unknown"


def os_version() -> str:
    return platform.version() or platform.release()


def architecture() -> str:
    machine = platform.machine().lower()
    mapping = {
        "x86_64": "x86_64",
        "amd64": "x86_64",
        "arm64": "arm64",
        "aarch64": "arm64",
        "i386": "x86",
        "i686": "x86",
    }
    return mapping.get(machine, platform.machine() or "unknown")


def is_macos() -> bool:
    return platform.system() == "Darwin"


def is_windows() -> bool:
    return platform.system() == "Windows"


def is_linux() -> bool:
    return platform.system() == "Linux"


def python_version() -> str:
    return sys.version.split()[0]
