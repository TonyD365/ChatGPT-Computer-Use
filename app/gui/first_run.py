"""First-run welcome dialog: shows the freshly generated token once."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


class FirstRunDialog(QDialog):
    def __init__(self, token: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Welcome to ChatGPT Computer Use")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Welcome to ChatGPT Computer Use")
        title.setObjectName("H1")
        layout.addWidget(title)
        layout.addWidget(QLabel(
            "This application provides a secure local computer-control API.\n\n"
            "Before remote access can be enabled, configure:\n"
            "  1. API authentication\n"
            "  2. Allowed directories\n"
            "  3. Remote operation permissions\n"
            "  4. Cloudflare Tunnel"))

        layout.addWidget(QLabel("Your API token (shown once — copy it now):"))
        self._token_edit = QLineEdit(token)
        self._token_edit.setReadOnly(True)
        layout.addWidget(self._token_edit)

        row = QHBoxLayout()
        copy = QPushButton("Copy Token")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(token))
        row.addWidget(copy)
        row.addStretch()
        done = QPushButton("Continue")
        done.clicked.connect(self.accept)
        row.addWidget(done)
        layout.addLayout(row)
