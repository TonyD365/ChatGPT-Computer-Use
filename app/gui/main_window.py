"""Main window with side navigation and stacked pages."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from .dashboard import DashboardPage
from .files import FilesPage
from .logs import LogsPage
from .permissions import PermissionsPage
from .processes import ProcessesPage
from .security import SecurityPage
from .settings import SettingsPage
from .tunnel import TunnelPage

NAV_ITEMS = [
    "Dashboard",
    "Files",
    "Processes",
    "Cloudflare Tunnel",
    "Permissions",
    "Security",
    "Logs",
    "Settings",
]


class MainWindow(QMainWindow):
    def __init__(self, controller) -> None:
        super().__init__()
        self._c = controller
        self.setWindowTitle("ChatGPT Computer Use")
        self.resize(940, 680)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._nav = QListWidget()
        self._nav.setObjectName("Nav")
        self._nav.setFixedWidth(190)
        for name in NAV_ITEMS:
            self._nav.addItem(QListWidgetItem(name))
        self._nav.currentRowChanged.connect(self._on_nav)
        layout.addWidget(self._nav)

        self._stack = QStackedWidget()
        self.dashboard = DashboardPage(controller)
        self.files = FilesPage(controller)
        self.processes = ProcessesPage(controller)
        self.tunnel = TunnelPage(controller)
        self.permissions = PermissionsPage(controller)
        self.security = SecurityPage(controller)
        self.logs = LogsPage(controller)
        self.settings = SettingsPage(controller)
        self._pages = [
            self.dashboard, self.files, self.processes, self.tunnel,
            self.permissions, self.security, self.logs, self.settings,
        ]
        for page in self._pages:
            self._stack.addWidget(page)
        layout.addWidget(self._stack, 1)

        self.setCentralWidget(central)
        self._nav.setCurrentRow(0)

    def _on_nav(self, row: int) -> None:
        if 0 <= row < len(self._pages):
            self._stack.setCurrentIndex(row)
            page = self._pages[row]
            if hasattr(page, "refresh"):
                page.refresh()

    def refresh_current(self) -> None:
        page = self._pages[self._stack.currentIndex()]
        if hasattr(page, "refresh"):
            page.refresh()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        # Closing the window quits the app and tears down services cleanly.
        self._c.quit()
        event.accept()
