"""Logs page: application log viewer + audit log, with clear / export."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..utils import logging as app_logging
from . import common


class LogsPage(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(common.h1("Logs"))

        self._tabs = QTabWidget()
        self._app_view = QPlainTextEdit()
        self._app_view.setReadOnly(True)
        self._audit_view = QPlainTextEdit()
        self._audit_view.setReadOnly(True)
        self._tabs.addTab(self._app_view, "Application")
        self._tabs.addTab(self._audit_view, "Audit")
        layout.addWidget(self._tabs)

        row = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Ghost")
        refresh.clicked.connect(self.refresh)
        clear = QPushButton("Clear Logs")
        clear.setObjectName("Ghost")
        clear.clicked.connect(self._clear)
        export = QPushButton("Export Logs")
        export.clicked.connect(self._export)
        row.addWidget(refresh)
        row.addWidget(clear)
        row.addWidget(export)
        row.addStretch()
        layout.addLayout(row)

    def _clear(self) -> None:
        app_logging.clear_records()
        self._c.ctx.audit.clear()
        self.refresh()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export logs", "logs.txt")
        if not path:
            return
        # Export never includes secrets: only sanitized log/audit records.
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("=== Application Log ===\n")
            fh.write(self._app_view.toPlainText())
            fh.write("\n\n=== Audit Log ===\n")
            fh.write(self._audit_view.toPlainText())

    def refresh(self) -> None:
        lines = [
            f"[{r['level']}] {r['time']}  {r['message']}"
            for r in app_logging.get_records()
        ]
        self._app_view.setPlainText("\n".join(lines))
        audit_lines = [
            f"{e['timestamp']}  {e['operation']}  {e['path']}  "
            f"{e['result']}  {e['error_code']}".rstrip()
            for e in self._c.ctx.audit.recent()
        ]
        self._audit_view.setPlainText("\n".join(audit_lines))
