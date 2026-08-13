"""Files page: browse allowed directories (read-only viewer inside the GUI)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..security.permissions import PermissionError_
from . import common


class FilesPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        self._current = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(common.h1("Files"))
        layout.addWidget(common.muted(
            "Browse the directories you have allowed remote access to."))

        row = QHBoxLayout()
        self._root_select = QComboBox()
        self._root_select.currentTextChanged.connect(self._load_root)
        row.addWidget(QLabel("Allowed root:"))
        row.addWidget(self._root_select, 1)
        up = QPushButton("Up")
        up.setObjectName("Ghost")
        up.clicked.connect(self._go_up)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Ghost")
        refresh.clicked.connect(self._reload)
        row.addWidget(up)
        row.addWidget(refresh)
        layout.addLayout(row)

        self._path_label = common.muted("")
        layout.addWidget(self._path_label)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(["Name", "Type", "Size"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setColumnWidth(0, 360)
        self._table.cellDoubleClicked.connect(self._on_double)
        layout.addWidget(self._table)

    def refresh(self) -> None:
        roots = [str(p) for p in self._c.ctx.permissions.allowed_roots()]
        current = self._root_select.currentText()
        self._root_select.blockSignals(True)
        self._root_select.clear()
        self._root_select.addItems(roots)
        if current in roots:
            self._root_select.setCurrentText(current)
        self._root_select.blockSignals(False)
        if roots and self._current is None:
            self._current = roots[0]
        self._reload()

    def _load_root(self, text: str) -> None:
        if text:
            self._current = text
            self._reload()

    def _go_up(self) -> None:
        if not self._current:
            return
        from pathlib import Path

        parent = str(Path(self._current).parent)
        try:
            self._c.ctx.permissions.resolve_and_check(parent, must_exist=True)
            self._current = parent
            self._reload()
        except PermissionError_:
            pass

    def _on_double(self, row: int, _col: int) -> None:
        name_item = self._table.item(row, 0)
        type_item = self._table.item(row, 1)
        if not name_item:
            return
        from pathlib import Path

        if type_item and type_item.text() == "dir":
            self._current = str(Path(self._current) / name_item.text())
            self._reload()

    def _reload(self) -> None:
        self._table.setRowCount(0)
        if not self._current:
            self._path_label.setText("No allowed directories configured.")
            return
        self._path_label.setText(self._current)
        try:
            result = self._c.ctx.files.list_dir(self._current)
        except PermissionError_ as exc:
            self._path_label.setText(f"{self._current}  —  {exc.message}")
            return
        for item in result["items"]:
            r = self._table.rowCount()
            self._table.insertRow(r)
            self._table.setItem(r, 0, QTableWidgetItem(item["name"]))
            self._table.setItem(r, 1, QTableWidgetItem(item["type"]))
            size = common.human_bytes(item["size"]) if item["type"] == "file" else ""
            self._table.setItem(r, 2, QTableWidgetItem(size))
