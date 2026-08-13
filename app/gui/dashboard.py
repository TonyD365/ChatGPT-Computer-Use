"""Dashboard page: status overview, public URL, tunnel + remote-access controls."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QApplication,
)

from ..utils import platform as plat
from . import common, styles


class DashboardPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        layout.addWidget(common.h1("ChatGPT Computer Use"))
        layout.addWidget(common.muted("Secure local computer-control API"))

        # --- status card ---
        status_card = common.card("Computer")
        sc_layout = status_card.layout()

        self._platform_val = QLabel(f"{plat.os_name()}  ·  {plat.architecture()}")
        self._platform_val.setObjectName("Value")
        sc_layout.addWidget(common.status_row("Platform", common.dot("#3fb950"),
                                              self._platform_val))

        self._agent_dot = common.dot()
        self._agent_val = QLabel("Stopped")
        self._agent_val.setObjectName("Value")
        sc_layout.addWidget(common.status_row("Agent", self._agent_dot, self._agent_val))

        self._api_dot = common.dot()
        self._api_val = QLabel("Stopped")
        self._api_val.setObjectName("Value")
        sc_layout.addWidget(common.status_row("API Server", self._api_dot, self._api_val))

        self._tunnel_dot = common.dot()
        self._tunnel_val = QLabel("Disconnected")
        self._tunnel_val.setObjectName("Value")
        sc_layout.addWidget(common.status_row("Cloudflare Tunnel", self._tunnel_dot,
                                              self._tunnel_val))
        layout.addWidget(status_card)

        # --- public URL card ---
        url_card = common.card("Public URL")
        self._url_label = QLabel("—")
        self._url_label.setObjectName("Value")
        self._url_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._url_label.setWordWrap(True)
        url_card.layout().addWidget(self._url_label)

        btn_row = QHBoxLayout()
        self._copy_btn = QPushButton("Copy URL")
        self._copy_btn.clicked.connect(self._copy_url)
        self._restart_btn = QPushButton("Restart Tunnel")
        self._restart_btn.setObjectName("Ghost")
        self._restart_btn.clicked.connect(self._c.restart_tunnel)
        self._stop_btn = QPushButton("Stop Tunnel")
        self._stop_btn.setObjectName("Ghost")
        self._stop_btn.clicked.connect(self._c.stop_tunnel)
        for b in (self._copy_btn, self._restart_btn, self._stop_btn):
            btn_row.addWidget(b)
        btn_row.addStretch()
        url_card.layout().addLayout(btn_row)
        layout.addWidget(url_card)

        # --- remote access card ---
        remote_card = common.card("Remote Access")
        self._remote_status = QLabel("● ACTIVE")
        self._remote_status.setObjectName("Value")
        remote_card.layout().addWidget(self._remote_status)
        self._pause_btn = QPushButton("Pause Remote Access")
        self._pause_btn.setObjectName("Danger")
        self._pause_btn.clicked.connect(self._toggle_pause)
        remote_card.layout().addWidget(self._pause_btn)
        layout.addWidget(remote_card)

        layout.addStretch()

    # -----------------------------------------------------------------
    def _copy_url(self) -> None:
        url = self._c.ctx.tunnel.public_url
        if url:
            QApplication.clipboard().setText(url)

    def _toggle_pause(self) -> None:
        if self._c.ctx.remote_paused:
            self._c.resume_remote()
        else:
            self._c.pause_remote()
        self.refresh()

    def refresh(self) -> None:
        ctx = self._c.ctx
        api_running = self._c.api_running()
        self._api_dot.setStyleSheet(
            f"color: {styles.status_color(api_running)}; font-size: 14px;")
        self._api_val.setText("Running" if api_running else "Stopped")
        self._agent_dot.setStyleSheet(
            f"color: {styles.status_color(api_running)}; font-size: 14px;")
        self._agent_val.setText("Running" if api_running else "Stopped")

        tunnel_up = ctx.tunnel.is_running() and bool(ctx.tunnel.public_url)
        self._tunnel_dot.setStyleSheet(
            f"color: {styles.status_color(tunnel_up)}; font-size: 14px;")
        self._tunnel_val.setText("Connected" if tunnel_up else "Disconnected")

        self._url_label.setText(ctx.tunnel.public_url or "—")

        paused = ctx.remote_paused
        self._remote_status.setText("● PAUSED" if paused else "● ACTIVE")
        self._remote_status.setStyleSheet(
            f"color: {'#d9534f' if paused else '#3fb950'};")
        self._pause_btn.setText("Resume Remote Access" if paused else
                                "Pause Remote Access")
        self._pause_btn.setObjectName("" if paused else "Danger")
        self._copy_btn.setEnabled(bool(ctx.tunnel.public_url))
