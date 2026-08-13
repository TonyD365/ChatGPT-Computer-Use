"""Application entry point and lifecycle controller.

Manually launched only. On start: GUI -> config -> API -> tunnel. On quit:
tunnel -> API -> services -> exit. Never registers any boot/login startup.
"""
from __future__ import annotations

import sys

from .context import AppContext
from .server.server import APIServer
from .utils import logging as app_logging
from .utils.logging import get_logger

log = get_logger()


class AppController:
    def __init__(self) -> None:
        app_logging.setup_logging()
        self.ctx = AppContext()
        self.api = APIServer(self.ctx)
        self._app = None
        self._window = None
        self._tray = None
        self._timer = None

    # ---- service lifecycle ----------------------------------------------
    def api_running(self) -> bool:
        return self.api.is_running()

    def start_api(self) -> None:
        # Ensure a token exists before the API can authenticate requests.
        self.ctx.tokens.ensure_token()
        self.api.start()

    def start_tunnel(self) -> None:
        self.ctx.tunnel.set_callbacks(
            on_url=lambda url: self._refresh_all(),
            on_status=lambda status: self._refresh_all(),
        )
        self.ctx.tunnel.start()

    def stop_tunnel(self) -> None:
        self.ctx.tunnel.stop()
        self._refresh_all()

    def restart_tunnel(self) -> None:
        self.ctx.tunnel.restart()
        self._refresh_all()

    def pause_remote(self) -> None:
        self.ctx.remote_paused = True
        self.ctx.tunnel.stop()
        log.info("Remote access paused; tunnel stopped, local API still available")
        self._refresh_all()

    def resume_remote(self) -> None:
        self.ctx.remote_paused = False
        log.info("Remote access resumed")
        if self.ctx.config.get("tunnel.auto_start", True):
            self.start_tunnel()
        self._refresh_all()

    # ---- GUI plumbing ----------------------------------------------------
    def apply_theme(self) -> None:
        from .gui import styles

        if self._app:
            theme = self.ctx.config.get("ui.theme", "system")
            self._app.setStyleSheet(styles.stylesheet(theme))

    def show_window(self) -> None:
        if self._window:
            self._window.showNormal()
            self._window.raise_()
            self._window.activateWindow()

    def _refresh_all(self) -> None:
        if self._window:
            self._window.dashboard.refresh()
            self._window.tunnel.refresh()
        if self._tray:
            self._tray.refresh()

    def quit(self) -> None:
        log.info("Shutting down: tunnel -> API -> services")
        try:
            self.ctx.tunnel.stop()
        except Exception:
            pass
        try:
            self.api.stop()
        except Exception:
            pass
        if self._tray:
            self._tray.hide()
        if self._app:
            self._app.quit()

    # ---- run -------------------------------------------------------------
    def run(self) -> int:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication

        from .gui.first_run import FirstRunDialog
        from .gui.main_window import MainWindow
        from .gui.system_tray import SystemTray

        self._app = QApplication.instance() or QApplication(sys.argv)
        self._app.setQuitOnLastWindowClosed(False)
        self.apply_theme()

        first_run = self.ctx.config.is_first_run()
        token = self.ctx.tokens.ensure_token()

        self._window = MainWindow(self)
        self._tray = SystemTray(self)
        self._tray.show()

        if first_run:
            self.ctx.config.save()  # persist so next launch isn't "first run"
            dialog = FirstRunDialog(token, self._window)
            dialog.exec()

        # Start services after GUI is up.
        if self.ctx.config.get("server.start_on_launch", True):
            self.start_api()
        if self.ctx.config.get("tunnel.auto_start", True):
            self.start_tunnel()

        self._window.show()
        self._refresh_all()

        # Periodic refresh so status dots stay live.
        self._timer = QTimer()
        self._timer.timeout.connect(self._refresh_all)
        self._timer.start(3000)

        return self._app.exec()


def main() -> int:
    controller = AppController()
    return controller.run()


if __name__ == "__main__":
    sys.exit(main())
