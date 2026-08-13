"""Application context: single wiring point for config, security and services."""
from __future__ import annotations

from typing import Optional

from .config import ConfigManager
from .security.audit import AuditLogger
from .security.permissions import PermissionManager
from .security.token import TokenManager
from .services.file_service import FileService
from .services.process_service import ProcessService
from .services.system_service import SystemService
from .services.tunnel_service import TunnelService, cloudflared_version
from .services.update_service import UpdateService


class AppContext:
    def __init__(self, config: Optional[ConfigManager] = None) -> None:
        self.config = config or ConfigManager()
        self.tokens = TokenManager()
        self.audit = AuditLogger()
        self.permissions = PermissionManager(self.config)
        self.files = FileService(self.permissions, self.audit)
        self.processes = ProcessService(self.permissions, self.audit)
        self.tunnel = TunnelService(self.config)
        self.system = SystemService(
            cloudflared_version_getter=lambda: cloudflared_version(
                self.config.get("tunnel.cloudflared_path", "")
            )
        )
        self.updates = UpdateService(self.config)
        # Remote access can be paused independently of tunnel start/stop.
        self.remote_paused = False
