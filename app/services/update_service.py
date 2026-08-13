"""Auto-update: checks GitHub Releases for a newer version.

Design choice (security): the app never silently replaces its own signed
binary. It checks the latest published Release, compares semantic versions, and
— if newer — surfaces the release notes plus the download for the current
platform. The user stays in control of installing. Optionally the matching
asset can be downloaded to the user's Downloads folder and revealed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

import httpx

from ..utils import platform as plat
from ..utils.logging import get_logger
from ..version import APP_VERSION, UPDATE_REPO

log = get_logger()

_SEMVER_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def parse_version(text: str) -> Optional[Tuple[int, int, int]]:
    """Extract a (major, minor, patch) tuple from a tag like 'v1.2.3'."""
    if not text:
        return None
    match = _SEMVER_RE.search(text)
    if not match:
        return None
    return tuple(int(g) for g in match.groups())  # type: ignore[return-value]


def is_newer(candidate: str, current: str) -> bool:
    c = parse_version(candidate)
    cur = parse_version(current)
    if c is None or cur is None:
        return False
    return c > cur


def _platform_asset_hint() -> str:
    """Substring expected in the asset name for this platform/arch."""
    if plat.is_macos():
        return "macos"
    if plat.is_windows():
        return "x86" if plat.architecture() == "x86" else "x64"
    return "linux"


@dataclass
class UpdateInfo:
    available: bool
    current_version: str
    latest_version: Optional[str] = None
    release_url: Optional[str] = None
    notes: str = ""
    asset_name: Optional[str] = None
    asset_url: Optional[str] = None
    error: Optional[str] = None
    assets: List[dict] = field(default_factory=list)


class UpdateService:
    def __init__(self, config, repo: Optional[str] = None) -> None:
        self._config = config
        self._repo = repo or config.get("updates.repo", UPDATE_REPO)

    def _api_url(self) -> str:
        return f"https://api.github.com/repos/{self._repo}/releases/latest"

    def check(self, timeout: float = 10.0) -> UpdateInfo:
        try:
            resp = httpx.get(
                self._api_url(),
                headers={"Accept": "application/vnd.github+json"},
                timeout=timeout,
                follow_redirects=True,
            )
            if resp.status_code == 404:
                return UpdateInfo(False, APP_VERSION,
                                  error="No published releases found.")
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:  # network / parse failures are non-fatal
            log.warning("Update check failed: %s", exc)
            return UpdateInfo(False, APP_VERSION, error=str(exc))

        tag = data.get("tag_name") or data.get("name") or ""
        assets = data.get("assets", []) or []
        info = UpdateInfo(
            available=is_newer(tag, APP_VERSION),
            current_version=APP_VERSION,
            latest_version=(parse_and_format(tag) or tag),
            release_url=data.get("html_url"),
            notes=(data.get("body") or "").strip(),
            assets=assets,
        )
        # Pick the asset matching this platform/arch.
        hint = _platform_asset_hint()
        for asset in assets:
            name = (asset.get("name") or "").lower()
            if hint in name:
                info.asset_name = asset.get("name")
                info.asset_url = asset.get("browser_download_url")
                break
        return info

    def download_asset(self, info: UpdateInfo, dest_dir: Optional[Path] = None,
                       timeout: float = 120.0) -> Optional[Path]:
        """Download the platform asset to the Downloads folder. Never installs."""
        if not info.asset_url or not info.asset_name:
            return None
        dest_dir = dest_dir or (Path.home() / "Downloads")
        dest_dir.mkdir(parents=True, exist_ok=True)
        target = dest_dir / info.asset_name
        try:
            with httpx.stream("GET", info.asset_url, timeout=timeout,
                              follow_redirects=True) as resp:
                resp.raise_for_status()
                with open(target, "wb") as fh:
                    for chunk in resp.iter_bytes():
                        fh.write(chunk)
        except Exception as exc:
            log.warning("Update download failed: %s", exc)
            return None
        log.info("Downloaded update asset to %s", target)
        return target


def parse_and_format(tag: str) -> Optional[str]:
    v = parse_version(tag)
    if not v:
        return None
    return ".".join(str(x) for x in v)
