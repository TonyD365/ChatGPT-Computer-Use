"""Processes page: read-only process table (PID, name, CPU, memory, status)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import common


class ProcessesPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(common.h1("Processes"))
        layout.addWidget(common.muted(
            "Running processes. Remote process control is disabled by default."))

        row = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Ghost")
        refresh.clicked.connect(self.refresh)
        row.addWidget(refresh)
        row.addStretch()
        layout.addLayout(row)

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(
            ["PID", "Name", "CPU %", "Memory", "Status"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setColumnWidth(1, 300)
        layout.addWidget(self._table)

    def refresh(self) -> None:
        self._table.setRowCount(0)
        try:
            procs = self._c.ctx.processes.list_processes()["processes"]
        except Exception:
            return
        for p in procs[:300]:
            r = self._table.rowCount()
            self._table.insertRow(r)
            self._table.setItem(r, 0, QTableWidgetItem(str(p["pid"])))
            self._table.setItem(r, 1, QTableWidgetItem(p["name"]))
            self._table.setItem(r, 2, QTableWidgetItem(f'{p["cpu"]:.1f}'))
            self._table.setItem(r, 3, QTableWidgetItem(common.human_bytes(p["memory"])))
            self._table.setItem(r, 4, QTableWidgetItem(p["status"]))
