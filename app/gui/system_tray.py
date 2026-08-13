"""System tray / menu-bar icon. Exists only while the app is running."""
from __future__ import annotations

from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon


def _fallback_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor("#2f6feb"))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(6, 6, 52, 52, 14, 14)
    painter.setPen(QColor("white"))
    font = QFont()
    font.setBold(True)
    font.setPointSize(26)
    painter.setFont(font)
    painter.drawText(pix.rect(), Qt.AlignCenter, "C")
    painter.end()
    return QIcon(pix)


class SystemTray:
    def __init__(self, controller) -> None:
        self._c = controller
        self._tray = QSystemTrayIcon(_fallback_icon())
        self._tray.setToolTip("ChatGPT Computer Use")
        menu = QMenu()

        self._status_action = QAction("● Online")
        self._status_action.setEnabled(False)
        menu.addAction(self._status_action)
        menu.addSeparator()

        open_action = QAction("Open")
        open_action.triggered.connect(controller.show_window)
        menu.addAction(open_action)

        copy_action = QAction("Copy Public URL")
        copy_action.triggered.connect(self._copy_url)
        menu.addAction(copy_action)

        restart_action = QAction("Restart Tunnel")
        restart_action.triggered.connect(controller.restart_tunnel)
        menu.addAction(restart_action)

        self._pause_action = QAction("Pause Remote Access")
        self._pause_action.triggered.connect(self._toggle_pause)
        menu.addAction(self._pause_action)

        update_action = QAction("Check for Updates")
        update_action.triggered.connect(
            lambda: controller.check_for_updates(silent=False))
        menu.addAction(update_action)

        menu.addSeparator()
        quit_action = QAction("Quit")
        quit_action.triggered.connect(controller.quit)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.Trigger:
            self._c.show_window()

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
        paused = self._c.ctx.remote_paused
        self._status_action.setText("● Paused" if paused else "● Online")
        self._pause_action.setText(
            "Resume Remote Access" if paused else "Pause Remote Access")
