"""Cloudflare Tunnel page: mode selection, status, cloudflared detection."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ..services.tunnel_service import cloudflared_version, find_cloudflared
from . import common, styles


class TunnelPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        layout.addWidget(common.h1("Cloudflare Tunnel"))

        # detection card
        self._detect_card = common.card("cloudflared")
        self._detect_label = QLabel("Checking…")
        self._detect_label.setObjectName("Value")
        self._detect_card.layout().addWidget(self._detect_label)
        instr_row = QHBoxLayout()
        self._instr_btn = QPushButton("Show Instructions")
        self._instr_btn.setObjectName("Ghost")
        self._instr_btn.clicked.connect(self._show_instructions)
        instr_row.addWidget(self._instr_btn)
        instr_row.addStretch()
        self._detect_card.layout().addLayout(instr_row)
        self._instr_label = common.muted("")
        self._instr_label.setWordWrap(True)
        self._instr_label.setVisible(False)
        self._detect_card.layout().addWidget(self._instr_label)
        layout.addWidget(self._detect_card)

        # mode card
        mode_card = common.card("Tunnel Mode")
        self._quick = QRadioButton("Quick Tunnel")
        self._named = QRadioButton("Named Tunnel")
        group = QButtonGroup(self)
        group.addButton(self._quick)
        group.addButton(self._named)
        mode_card.layout().addWidget(self._quick)
        mode_card.layout().addWidget(self._named)
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Tunnel name")
        self._creds_edit = QLineEdit()
        self._creds_edit.setPlaceholderText("Credentials file path")
        mode_card.layout().addWidget(QLabel("Tunnel Name:"))
        mode_card.layout().addWidget(self._name_edit)
        mode_card.layout().addWidget(QLabel("Credentials:"))
        mode_card.layout().addWidget(self._creds_edit)
        save = QPushButton("Save Tunnel Settings")
        save.clicked.connect(self._save)
        mode_card.layout().addWidget(save)
        layout.addWidget(mode_card)

        # status card
        status_card = common.card("Status")
        self._status_label = QLabel("● Disconnected")
        self._status_label.setObjectName("Value")
        status_card.layout().addWidget(self._status_label)
        self._url_label = QLabel("—")
        self._url_label.setObjectName("Value")
        self._url_label.setWordWrap(True)
        status_card.layout().addWidget(self._url_label)
        row = QHBoxLayout()
        copy = QPushButton("Copy URL")
        copy.clicked.connect(self._copy)
        restart = QPushButton("Restart")
        restart.setObjectName("Ghost")
        restart.clicked.connect(self._c.restart_tunnel)
        stop = QPushButton("Stop")
        stop.setObjectName("Ghost")
        stop.clicked.connect(self._c.stop_tunnel)
        start = QPushButton("Start")
        start.clicked.connect(self._c.start_tunnel)
        for b in (start, restart, stop, copy):
            row.addWidget(b)
        row.addStretch()
        status_card.layout().addLayout(row)
        layout.addWidget(status_card)
        layout.addStretch()

        self._load()

    def _load(self) -> None:
        cfg = self._c.ctx.config
        if cfg.get("tunnel.mode", "quick") == "named":
            self._named.setChecked(True)
        else:
            self._quick.setChecked(True)
        self._name_edit.setText(cfg.get("tunnel.named_tunnel_name", ""))
        self._creds_edit.setText(cfg.get("tunnel.named_tunnel_credentials", ""))

    def _save(self) -> None:
        cfg = self._c.ctx.config
        cfg.set("tunnel.mode", "named" if self._named.isChecked() else "quick")
        cfg.set("tunnel.named_tunnel_name", self._name_edit.text().strip())
        cfg.set("tunnel.named_tunnel_credentials", self._creds_edit.text().strip())
        cfg.save()

    def _copy(self) -> None:
        url = self._c.ctx.tunnel.public_url
        if url:
            QApplication.clipboard().setText(url)

    def _show_instructions(self) -> None:
        self._instr_label.setVisible(not self._instr_label.isVisible())
        self._instr_label.setText(
            "macOS: brew install cloudflared\n"
            "Windows: download cloudflared.exe from the Cloudflare releases page "
            "and place it on PATH or next to the application.\n"
            "Linux: install the cloudflared package from Cloudflare."
        )

    def refresh(self) -> None:
        path = find_cloudflared(self._c.ctx.config.get("tunnel.cloudflared_path", ""))
        if path:
            ver = cloudflared_version(path) or "unknown version"
            self._detect_label.setText(f"Found: {path}\n{ver}")
        else:
            self._detect_label.setText("cloudflared was not found.")
        ctx = self._c.ctx
        up = ctx.tunnel.is_running() and bool(ctx.tunnel.public_url)
        self._status_label.setText("● Connected" if up else "● Disconnected")
        self._status_label.setStyleSheet(f"color: {styles.status_color(up)};")
        self._url_label.setText(ctx.tunnel.public_url or "—")
