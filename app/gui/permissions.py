"""Permissions page: manage the list of allowed directories."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import common


class PermissionsPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(common.h1("Permissions"))
        layout.addWidget(common.muted(
            "The remote client can only access directories listed here. "
            "Nothing outside these roots is ever reachable."))

        self._list = QListWidget()
        layout.addWidget(self._list)

        row = QHBoxLayout()
        add = QPushButton("Add Directory…")
        add.clicked.connect(self._add)
        remove = QPushButton("Remove Selected")
        remove.setObjectName("Ghost")
        remove.clicked.connect(self._remove)
        row.addWidget(add)
        row.addWidget(remove)
        row.addStretch()
        layout.addLayout(row)

    def _add(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Select allowed directory")
        if directory:
            self._c.ctx.permissions.add_allowed_directory(directory)
            self.refresh()

    def _remove(self) -> None:
        item = self._list.currentItem()
        if item:
            self._c.ctx.permissions.remove_allowed_directory(item.text())
            self.refresh()

    def refresh(self) -> None:
        self._list.clear()
        for path in self._c.ctx.permissions.allowed_roots():
            self._list.addItem(str(path))
