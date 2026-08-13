"""Security page: operation permission toggles + API token management."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import common


class SecurityPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        layout.addWidget(common.h1("Security"))

        toggles = common.card("Remote Operation Permissions")
        self._require_token = self._toggle(toggles, "Require API Token",
                                           "security.require_token")
        self._read = self._toggle(toggles, "Allow Remote File Read",
                                  "security.allow_file_read")
        self._write = self._toggle(toggles, "Allow Remote File Write",
                                   "security.allow_file_write")
        self._delete = self._toggle(toggles, "Allow Remote File Delete",
                                    "security.allow_file_delete")
        self._proc = self._toggle(toggles, "Allow Remote Process Control",
                                  "security.allow_process_control")
        shell = QCheckBox("Allow Remote Shell (disabled — not available in V1)")
        shell.setChecked(False)
        shell.setEnabled(False)
        toggles.layout().addWidget(shell)
        layout.addWidget(toggles)

        token_card = common.card("API Token")
        token_card.layout().addWidget(common.muted(
            "The token is stored in the OS credential store, never in the project."))
        self._token_status = QLabel("")
        self._token_status.setObjectName("Value")
        token_card.layout().addWidget(self._token_status)
        row = QHBoxLayout()
        copy = QPushButton("Copy Token")
        copy.clicked.connect(self._copy_token)
        regen = QPushButton("Regenerate Token")
        regen.setObjectName("Danger")
        regen.clicked.connect(self._regen)
        row.addWidget(copy)
        row.addWidget(regen)
        row.addStretch()
        token_card.layout().addLayout(row)
        layout.addWidget(token_card)
        layout.addStretch()

    def _toggle(self, card, label: str, key: str) -> QCheckBox:
        cb = QCheckBox(label)
        cb.setChecked(bool(self._c.ctx.config.get(key, False)))
        cb.toggled.connect(lambda v, k=key: self._set(k, v))
        card.layout().addWidget(cb)
        return cb

    def _set(self, key: str, value: bool) -> None:
        self._c.ctx.config.set(key, value)
        self._c.ctx.config.save()

    def _copy_token(self) -> None:
        token = self._c.ctx.tokens.get_token()
        if token:
            QApplication.clipboard().setText(token)

    def _regen(self) -> None:
        self._c.ctx.tokens.regenerate()
        self.refresh()

    def refresh(self) -> None:
        has = self._c.ctx.tokens.has_token()
        self._token_status.setText("● Token configured" if has else "● No token set")
