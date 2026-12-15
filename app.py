"""Mreminder process lifecycle, service composition and shell integration."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from contextlib import ExitStack
from logging import Logger
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtCore import SignalInstance
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication


def run() -> None:
    """Configure diagnostics before loading the Qt libraries."""
    from core.logger import setup_logger
    from core.version import APP_NAME, APP_VERSION

    parser = argparse.ArgumentParser(prog=APP_NAME)
    parser.add_argument(
        "--silent", action="store_true", help="システムトレイに格納した状態で起動"
    )
    args = parser.parse_args()
    log = setup_logger()
    log.info("Starting %s %s, silent=%s", APP_NAME, APP_VERSION, args.silent)
    try:
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QApplication, QMessageBox

        from core.resource_paths import get_resource_path
        from ui.theme import install_theme

        app = QApplication.instance() or QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setOrganizationName(APP_NAME)
        app.setApplicationVersion(APP_VERSION)
        app.setQuitOnLastWindowClosed(False)
        from PySide6.QtCore import QLibraryInfo, QTranslator

        install_theme(app)
        translator = QTranslator(app)
        translations = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if translator.load("qtbase_ja", translations):
            app.installTranslator(translator)
        icon = QIcon(str(get_resource_path("assets/Mreminder.ico")))
        app.setWindowIcon(icon)
        code = _run_app(app, args.silent, log, icon)
    except Exception as exc:
        log.error(f"Application crashed: {exc}")
        log.exception("Startup failed")
        if "app" in locals():
            QMessageBox.critical(None, "Mreminder", f"起動できませんでした。\n{exc}")
        code = 1
    sys.exit(code)


def _run_app(
    app: QApplication, silent_mode: bool, logger: Logger, app_icon: QIcon
) -> int:
    """Return early from a second launch before opening SQLite or starting audio."""
    from PySide6.QtWidgets import QMessageBox

    from core.single_instance import SingleInstance, SingleInstanceError
    from database.legacy_migration import LegacyDatabaseMigrationError

    try:
        with ExitStack() as resources:
            instance = SingleInstance()
            resources.callback(instance.close)
            if not instance.is_primary:
                instance.notify_primary(silent=silent_mode)
                return 0
            return _serve(
                app, silent_mode, logger, app_icon, instance.show_requested, resources
            )
    except (SingleInstanceError, LegacyDatabaseMigrationError) as exc:
        logger.exception("Unable to open profile")
        QMessageBox.critical(None, "起動エラー", str(exc))
        return 1


def _serve(
    app: QApplication,
    silent: bool,
    log: Logger,
    icon: QIcon,
    show_request: SignalInstance,
    resources: ExitStack,
) -> int:
    """Bind commands first, then start timers. Release the profile lock last."""
    from core.app_paths import DATABASE_NAME, get_database_path
    from core.app_settings import AppSettings
    from core.autostart import AutoStartRegistry
    from core.notification_engine import NotificationEngine
    from database.database import Database
    from database.legacy_migration import migrate_legacy_database
    from database.migrations import Migration
    from database.repository import TaskRepository
    from services.autostart_service import AutoStartService
    from services.notification_sound_service import NotificationSoundService
    from services.task_service import TaskService
    from ui.main_window import MainWindow
    from ui.tray.tray_controller import TrayController

    def release(operation: Callable[[], None]) -> None:
        try:
            operation()
        except Exception:
            log.exception("Shutdown operation failed")

    root = (
        Path(sys.executable if getattr(sys, "frozen", False) else __file__)
        .resolve()
        .parent
    )
    if migrate_legacy_database(root / "data" / DATABASE_NAME, get_database_path()):
        log.info("Imported portable database")
    db = Database()
    resources.callback(release, db.close)
    Migration(db).run()
    tasks = TaskService(TaskRepository(db))
    startup = AutoStartService(AutoStartRegistry())
    sound = NotificationSoundService(AppSettings())
    resources.callback(release, sound.stop)
    window = MainWindow(tasks, startup, sound)
    resources.callback(release, window.allow_close)
    show_request.connect(window.show_window)
    tray = TrayController(icon)
    resources.callback(release, lambda: tray.close())
    tray.show_requested.connect(window.show_window)
    tray.quick_add_requested.connect(window.quick_add)
    tray.quit_requested.connect(app.quit)
    engine = NotificationEngine(tasks, sound)
    resources.callback(release, engine.stop)
    window.schedule_changed.connect(engine.reschedule)
    engine.tasks_changed.connect(window.refresh_tasks)
    app.aboutToQuit.connect(resources.close)
    try:
        engine.start()
        if not silent:
            window.show()
        log.info("Entering event loop")
        return app.exec()
    finally:
        app.aboutToQuit.disconnect(resources.close)
        resources.close()
        log.info("Shutdown completed")
