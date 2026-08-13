"""API token generation and secure storage.

Provides an abstraction over the platform credential store so the backend can
change (macOS Keychain / Windows Credential Manager via `keyring`) without the
rest of the app being rewritten. Falls back to a restricted-permission file in
the per-user app data directory when no OS credential store is available.
"""
from __future__ import annotations

import os
import secrets
import stat
from abc import ABC, abstractmethod
from typing import Optional

from ..utils import paths
from ..utils.logging import get_logger

SERVICE_NAME = "ChatGPT Computer Use"
ACCOUNT_NAME = "api-token"

log = get_logger()


def generate_token(nbytes: int = 32) -> str:
    """Return a cryptographically secure URL-safe token."""
    return secrets.token_urlsafe(nbytes)


class TokenStore(ABC):
    @abstractmethod
    def get(self) -> Optional[str]: ...

    @abstractmethod
    def set(self, token: str) -> None: ...

    @abstractmethod
    def delete(self) -> None: ...


class KeyringTokenStore(TokenStore):
    """Uses the OS credential store (Keychain / Credential Manager)."""

    def __init__(self) -> None:
        import keyring  # imported lazily so tests can avoid the dependency

        self._keyring = keyring

    def get(self) -> Optional[str]:
        return self._keyring.get_password(SERVICE_NAME, ACCOUNT_NAME)

    def set(self, token: str) -> None:
        self._keyring.set_password(SERVICE_NAME, ACCOUNT_NAME, token)

    def delete(self) -> None:
        try:
            self._keyring.delete_password(SERVICE_NAME, ACCOUNT_NAME)
        except Exception:
            pass


class FileTokenStore(TokenStore):
    """Fallback store: a 0600 file in the per-user app data directory.

    Not committed to git, not in the source tree; still avoids plaintext in the
    project. Used only when no OS credential store is available.
    """

    def __init__(self, path=None) -> None:
        self._path = path or (paths.app_data_dir() / ".token")

    def get(self) -> Optional[str]:
        try:
            with open(self._path, "r", encoding="utf-8") as fh:
                value = fh.read().strip()
                return value or None
        except FileNotFoundError:
            return None

    def set(self, token: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as fh:
            fh.write(token)
        try:
            os.chmod(self._path, stat.S_IRUSR | stat.S_IWUSR)
        except Exception:
            pass

    def delete(self) -> None:
        try:
            os.remove(self._path)
        except FileNotFoundError:
            pass


def default_store() -> TokenStore:
    try:
        store = KeyringTokenStore()
        # Probe: some environments have keyring installed but no working backend.
        import keyring

        keyring.get_keyring()
        return store
    except BaseException:  # pyo3 backends can raise PanicException (BaseException)
        log.warning("OS credential store unavailable; using restricted-file token store")
        return FileTokenStore()


class TokenManager:
    def __init__(self, store: Optional[TokenStore] = None) -> None:
        self._store = store or default_store()

    def get_token(self) -> Optional[str]:
        return self._store.get()

    def has_token(self) -> bool:
        return bool(self._store.get())

    def ensure_token(self) -> str:
        token = self._store.get()
        if not token:
            token = generate_token()
            self._store.set(token)
        return token

    def regenerate(self) -> str:
        token = generate_token()
        self._store.set(token)
        return token

    def clear(self) -> None:
        self._store.delete()

    def verify(self, presented: Optional[str]) -> bool:
        stored = self._store.get()
        if not stored or not presented:
            return False
        return secrets.compare_digest(stored, presented)
