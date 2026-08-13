"""Cloudflare Tunnel manager.

Starts / stops cloudflared, captures output, detects the public URL, and cleans
up the child process so nothing is left orphaned when the app exits.
"""
from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import threading
from typing import Callable, List, Optional

from ..utils import platform as plat
from ..utils.logging import get_logger

log = get_logger()

_URL_RE = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")

# Common install locations to probe in addition to PATH.
_MAC_PATHS = ["/opt/homebrew/bin/cloudflared", "/usr/local/bin/cloudflared"]


def find_cloudflared(configured_path: str = "") -> Optional[str]:
    if configured_path and os.path.exists(configured_path):
        return configured_path
    found = shutil.which("cloudflared")
    if found:
        return found
    if plat.is_macos():
        for path in _MAC_PATHS:
            if os.path.exists(path):
                return path
    if plat.is_windows():
        # Alongside the packaged app / current directory.
        candidate = os.path.join(os.path.dirname(os.sys.executable), "cloudflared.exe")
        if os.path.exists(candidate):
            return candidate
    return None


def cloudflared_version(path: Optional[str] = None) -> Optional[str]:
    binary = path or find_cloudflared()
    if not binary:
        return None
    try:
        out = subprocess.run(
            [binary, "--version"], capture_output=True, text=True, timeout=10
        )
        return (out.stdout or out.stderr).strip() or None
    except Exception:
        return None


class TunnelService:
    def __init__(self, config) -> None:
        self._config = config
        self._proc: Optional[subprocess.Popen] = None
        self._public_url: Optional[str] = None
        self._reader: Optional[threading.Thread] = None
        self._on_url: Optional[Callable[[str], None]] = None
        self._on_status: Optional[Callable[[str], None]] = None
        self._lock = threading.Lock()

    # ---- callbacks -------------------------------------------------------
    def set_callbacks(self, on_url=None, on_status=None) -> None:
        self._on_url = on_url
        self._on_status = on_status

    # ---- state -----------------------------------------------------------
    @property
    def public_url(self) -> Optional[str]:
        return self._public_url

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _binary(self) -> Optional[str]:
        return find_cloudflared(self._config.get("tunnel.cloudflared_path", ""))

    def _build_command(self, binary: str) -> List[str]:
        host = self._config.get("server.host", "127.0.0.1")
        port = self._config.get("server.port", 8765)
        url = f"http://{host}:{port}"
        mode = self._config.get("tunnel.mode", "quick")
        if mode == "named":
            name = self._config.get("tunnel.named_tunnel_name", "")
            cmd = [binary, "tunnel", "run"]
            if name:
                cmd.append(name)
            return cmd
        return [binary, "tunnel", "--url", url]

    # ---- lifecycle -------------------------------------------------------
    def start(self) -> bool:
        with self._lock:
            if self.is_running():
                return True
            binary = self._binary()
            if not binary:
                log.error("cloudflared not found")
                if self._on_status:
                    self._on_status("not_found")
                return False
            cmd = self._build_command(binary)
            log.info("Starting cloudflared: %s", " ".join(cmd))
            self._public_url = None
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self._reader = threading.Thread(target=self._read_output, daemon=True)
            self._reader.start()
            if self._on_status:
                self._on_status("starting")
            return True

    def _read_output(self) -> None:
        assert self._proc is not None
        stream = self._proc.stdout
        if stream is None:
            return
        for line in stream:
            log.debug("cloudflared: %s", line.rstrip())
            if self._public_url is None:
                match = _URL_RE.search(line)
                if match:
                    self._public_url = match.group(0)
                    log.info("Public URL detected: %s", self._public_url)
                    if self._on_url:
                        self._on_url(self._public_url)
                    if self._on_status:
                        self._on_status("connected")
        # stream ended -> process exited
        if self._on_status:
            self._on_status("disconnected")

    def stop(self) -> None:
        with self._lock:
            proc = self._proc
            self._proc = None
            self._public_url = None
        if proc and proc.poll() is None:
            log.info("Stopping cloudflared")
            try:
                if plat.is_windows():
                    proc.terminate()
                else:
                    proc.send_signal(signal.SIGTERM)
                proc.wait(timeout=10)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if self._on_status:
            self._on_status("stopped")

    def restart(self) -> bool:
        self.stop()
        return self.start()
