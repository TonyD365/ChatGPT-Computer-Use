"""Settings page: general, server, tunnel and theme. No boot-startup option."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from . import common


class SettingsPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        cfg = controller.ctx.config
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        layout.addWidget(common.h1("Settings"))

        general = common.card("General")
        self._start_api = QCheckBox("Start API when application launches")
        self._start_api.setChecked(bool(cfg.get("server.start_on_launch", True)))
        self._start_tunnel = QCheckBox("Start Cloudflare Tunnel when application launches")
        self._start_tunnel.setChecked(bool(cfg.get("tunnel.auto_start", True)))
        general.layout().addWidget(self._start_api)
        general.layout().addWidget(self._start_tunnel)
        general.layout().addWidget(common.muted(
            "Note: this application never starts at system boot or login."))
        layout.addWidget(general)

        server = common.card("Server")
        server.layout().addWidget(QLabel("Host"))
        self._host = QLineEdit(cfg.get("server.host", "127.0.0.1"))
        server.layout().addWidget(self._host)
        server.layout().addWidget(QLabel("Port"))
        self._port = QSpinBox()
        self._port.setRange(1, 65535)
        self._port.setValue(int(cfg.get("server.port", 8765)))
        server.layout().addWidget(self._port)
        layout.addWidget(server)

        appearance = common.card("Appearance")
        appearance.layout().addWidget(QLabel("Theme"))
        self._theme = QComboBox()
        self._theme.addItems(["system", "light", "dark"])
        self._theme.setCurrentText(cfg.get("ui.theme", "system"))
        appearance.layout().addWidget(self._theme)
        layout.addWidget(appearance)

        save = QPushButton("Save Settings")
        save.clicked.connect(self._save)
        layout.addWidget(save)
        layout.addStretch()

    def _save(self) -> None:
        cfg = self._c.ctx.config
        cfg.set("server.start_on_launch", self._start_api.isChecked())
        cfg.set("tunnel.auto_start", self._start_tunnel.isChecked())
        cfg.set("server.host", self._host.text().strip() or "127.0.0.1")
        cfg.set("server.port", int(self._port.value()))
        cfg.set("ui.theme", self._theme.currentText())
        cfg.save()
        self._c.apply_theme()

    def refresh(self) -> None:
        pass
