"""Update-available dialog and the background check worker."""
from __future__ import annotations

import webbrowser

from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from ..services.update_service import UpdateInfo


class UpdateCheckWorker(QObject):
    """Runs the (blocking) network check off the GUI thread."""

    finished = Signal(object)  # emits UpdateInfo

    def __init__(self, update_service) -> None:
        super().__init__()
        self._svc = update_service

    def run(self) -> None:
        info = self._svc.check()
        self.finished.emit(info)


class _ResultBridge(QObject):
    """Delivers the worker result onto the GUI thread.

    The worker runs in a QThread and emits from there. Connecting that signal to
    a QObject that lives on the main thread (this bridge, created by the
    main-thread caller of run_check_async) makes Qt use a queued connection, so
    the handler — which creates the update dialog — runs on the main thread.
    Creating any QWidget off the main thread aborts the process on macOS.
    """

    def __init__(self, on_result) -> None:
        super().__init__()
        self._on_result = on_result

    @Slot(object)
    def deliver(self, info) -> None:
        self._on_result(info)


def run_check_async(controller, on_result) -> None:
    """Start a background update check; on_result(UpdateInfo) runs on GUI thread."""
    thread = QThread()
    worker = UpdateCheckWorker(controller.ctx.updates)
    worker.moveToThread(thread)
    # Bridge has main-thread affinity (this function is called from the GUI
    # thread), so worker.finished -> bridge.deliver is a queued connection.
    bridge = _ResultBridge(on_result)

    thread.started.connect(worker.run)
    worker.finished.connect(bridge.deliver)
    worker.finished.connect(thread.quit)
    thread.finished.connect(thread.deleteLater)
    # Keep references alive on the controller so they are not GC'd mid-run.
    controller._update_thread = thread
    controller._update_worker = worker
    controller._update_bridge = bridge
    thread.start()


class UpdateDialog(QDialog):
    def __init__(self, controller, info: UpdateInfo, parent=None) -> None:
        super().__init__(parent)
        self._c = controller
        self._info = info
        self.setWindowTitle("Update Available")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("A new version is available")
        title.setObjectName("H1")
        layout.addWidget(title)
        layout.addWidget(QLabel(
            f"Current version: {info.current_version}\n"
            f"Latest version: {info.latest_version}"))

        if info.notes:
            layout.addWidget(QLabel("Release notes:"))
            notes = QPlainTextEdit(info.notes)
            notes.setReadOnly(True)
            notes.setMaximumHeight(200)
            layout.addWidget(notes)

        row = QHBoxLayout()
        page = QPushButton("Open Release Page")
        page.clicked.connect(self._open_page)
        row.addWidget(page)
        if info.asset_url:
            download = QPushButton("Download for this platform")
            download.setObjectName("Ghost")
            download.clicked.connect(self._download)
            row.addWidget(download)
        row.addStretch()
        later = QPushButton("Later")
        later.setObjectName("Ghost")
        later.clicked.connect(self.reject)
        row.addWidget(later)
        layout.addLayout(row)

    def _open_page(self) -> None:
        if self._info.release_url:
            webbrowser.open(self._info.release_url)

    def _download(self) -> None:
        path = self._c.ctx.updates.download_asset(self._info)
        if path:
            QMessageBox.information(
                self, "Download complete",
                f"Downloaded to:\n{path}\n\nOpen it to install the update.")
        else:
            QMessageBox.warning(
                self, "Download failed",
                "Could not download the update. Use 'Open Release Page' instead.")
