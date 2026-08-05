from unittest.mock import MagicMock
import sys
import pytest

from PySide6.QtWidgets import QApplication
from app import run
from core.single_instance import SingleInstance


@pytest.fixture(scope="session")
def app():
    """Ensure QApplication exists."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


@pytest.fixture
def mock_app_paths(monkeypatch, tmp_path) -> None:
    app_dir = tmp_path / "Mreminder"
    db_path = app_dir / "mreminder.db"

    monkeypatch.setattr(
        "core.app_paths.get_app_data_dir",
        lambda: app_dir,
    )
    monkeypatch.setattr(
        "core.app_paths.get_database_path",
        lambda: db_path,
    )


def test_app_second_instance_early_return(monkeypatch, app, mock_app_paths):
    """Test that second instance returns early and does not initialize DB etc."""
    monkeypatch.setattr(sys, "argv", ["main.py"])

    # (No need to monkeypatch QApplication because app.py checks QApplication.instance())

    # Mock setup_logger
    mock_logger = MagicMock()
    monkeypatch.setattr("core.logger.setup_logger", lambda: mock_logger)

    # Mock SingleInstance to pretend it is not primary
    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = False

    def mock_single_instance_init(*args, **kwargs):
        return mock_single_instance

    monkeypatch.setattr(
        "core.single_instance.SingleInstance", mock_single_instance_init
    )

    # Mock Database, MainWindow to track if they were instantiated
    db_mock = MagicMock()
    monkeypatch.setattr("database.database.Database", db_mock)
    main_window_mock = MagicMock()
    monkeypatch.setattr("ui.main_window.MainWindow", main_window_mock)

    mock_exec = MagicMock(return_value=0)
    monkeypatch.setattr(app, "exec", mock_exec)

    mock_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_exit)

    # Run app logic
    run()

    # Verify SingleInstance check was performed
    mock_single_instance.notify_primary.assert_called_once_with(silent=False)

    # Verify that heavy components were NOT created
    db_mock.assert_not_called()
    main_window_mock.assert_not_called()

    # Verify that event loop was not entered
    mock_exec.assert_not_called()
    mock_exit.assert_called_once_with(0)


def test_app_second_instance_silent(monkeypatch, app, mock_app_paths):
    """Test that silent second instance sends PING."""
    monkeypatch.setattr(sys, "argv", ["main.py", "--silent"])

    # No need to monkeypatch QApplication

    mock_logger = MagicMock()
    monkeypatch.setattr("core.logger.setup_logger", lambda: mock_logger)

    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = False

    def mock_single_instance_init(*args, **kwargs):
        return mock_single_instance

    monkeypatch.setattr(
        "core.single_instance.SingleInstance", mock_single_instance_init
    )

    mock_exec = MagicMock(return_value=0)
    monkeypatch.setattr(app, "exec", mock_exec)
    mock_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_exit)

    run()

    # Verify silent flag was passed
    mock_single_instance.notify_primary.assert_called_once_with(silent=True)
    mock_exec.assert_not_called()
    mock_exit.assert_called_once_with(0)


def test_app_sets_name_and_version(monkeypatch, app, mock_app_paths):
    """Test that application name, version, and organization name are set correctly."""
    monkeypatch.setattr(sys, "argv", ["main.py", "--silent"])

    mock_logger = MagicMock()
    monkeypatch.setattr("core.logger.setup_logger", lambda: mock_logger)

    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = False

    def mock_single_instance_init(*args, **kwargs):
        return mock_single_instance

    monkeypatch.setattr(
        "core.single_instance.SingleInstance", mock_single_instance_init
    )
    mock_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_exit)

    run()

    from core.version import APP_NAME, APP_VERSION

    assert app.applicationName() == APP_NAME
    assert app.applicationVersion() == APP_VERSION
    assert app.organizationName() == APP_NAME


def test_app_startup_exception_logs_and_shows_messagebox(
    monkeypatch, app, mock_app_paths
):
    """Test that startup exception is logged and a message box is shown."""
    monkeypatch.setattr(sys, "argv", ["main.py"])
    # No need to monkeypatch QApplication

    mock_logger = MagicMock()
    monkeypatch.setattr("core.logger.setup_logger", lambda: mock_logger)

    # Mock SingleInstance to raise an unexpected Exception
    def mock_single_instance_init(*args, **kwargs):
        raise ValueError("Unexpected Initialization Error")

    monkeypatch.setattr(
        "core.single_instance.SingleInstance", mock_single_instance_init
    )

    mock_msg_box = MagicMock()
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.critical", mock_msg_box)

    mock_sys_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_sys_exit)

    run()

    mock_logger.error.assert_any_call(
        "Application crashed: Unexpected Initialization Error"
    )
    mock_msg_box.assert_called_once()
    mock_sys_exit.assert_called_once_with(1)


def test_shutdown_order_and_idempotency(monkeypatch, app, mock_app_paths):
    """Test shutdown execution order, idempotency, and that Engine closes before DB."""
    monkeypatch.setattr(sys, "argv", ["main.py", "--silent"])

    mock_logger = MagicMock()
    monkeypatch.setattr("core.logger.setup_logger", lambda: mock_logger)

    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = True

    def mock_single_instance_init(*args, **kwargs):
        return mock_single_instance

    monkeypatch.setattr(
        "core.single_instance.SingleInstance", mock_single_instance_init
    )

    monkeypatch.setattr(
        "database.legacy_migration.migrate_legacy_database",
        MagicMock(return_value=False),
    )

    mock_db = MagicMock()
    monkeypatch.setattr("database.database.Database", MagicMock(return_value=mock_db))
    monkeypatch.setattr("database.migrations.Migration", MagicMock())
    monkeypatch.setattr("database.repository.TaskRepository", MagicMock())
    monkeypatch.setattr("services.task_service.TaskService", MagicMock())
    monkeypatch.setattr("core.autostart.AutoStartRegistry", MagicMock())
    monkeypatch.setattr("services.autostart_service.AutoStartService", MagicMock())
    monkeypatch.setattr("core.app_settings.AppSettings", MagicMock())

    mock_sound = MagicMock()
    monkeypatch.setattr(
        "services.notification_sound_service.NotificationSoundService",
        MagicMock(return_value=mock_sound),
    )

    mock_window = MagicMock()
    monkeypatch.setattr(
        "ui.main_window.MainWindow", MagicMock(return_value=mock_window)
    )

    mock_engine = MagicMock()
    monkeypatch.setattr(
        "core.notification_engine.NotificationEngine",
        MagicMock(return_value=mock_engine),
    )

    mock_tray = MagicMock()
    monkeypatch.setattr(
        "ui.tray.tray_controller.TrayController", MagicMock(return_value=mock_tray)
    )

    monkeypatch.setattr(app, "exec", MagicMock(return_value=0))

    call_order_manager = MagicMock()
    call_order_manager.attach_mock(mock_engine.stop, "engine_stop")
    call_order_manager.attach_mock(mock_sound.stop, "sound_stop")
    call_order_manager.attach_mock(mock_tray.close, "tray_close")
    call_order_manager.attach_mock(mock_window.allow_close, "window_allow_close")
    call_order_manager.attach_mock(mock_single_instance.close, "single_instance_close")
    call_order_manager.attach_mock(mock_db.close, "db_close")
    mock_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_exit)

    from app import run

    run()

    # Double call using the real signal
    app.aboutToQuit.emit()
    app.aboutToQuit.emit()

    # Verify idempotency
    assert mock_engine.stop.call_count == 1
    assert mock_db.close.call_count == 1

    # Verify order
    calls = call_order_manager.mock_calls
    expected_order = [
        "engine_stop",
        "sound_stop",
        "tray_close",
        "window_allow_close",
        "single_instance_close",
        "db_close",
    ]
    actual_order = [c[0] for c in calls if c[0] in expected_order]

    # Engine must be stopped before DB is closed
    engine_idx = actual_order.index("engine_stop")
    db_idx = actual_order.index("db_close")
    assert engine_idx < db_idx


def test_tray_quit_calls_app_quit(monkeypatch, app, mock_app_paths):
    """Test that tray quit signal triggers app.quit()."""
    monkeypatch.setattr(sys, "argv", ["main.py", "--silent"])
    monkeypatch.setattr("core.logger.setup_logger", MagicMock())

    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = True
    monkeypatch.setattr(
        "core.single_instance.SingleInstance",
        MagicMock(return_value=mock_single_instance),
    )
    monkeypatch.setattr(
        "database.legacy_migration.migrate_legacy_database",
        MagicMock(return_value=False),
    )

    monkeypatch.setattr("database.database.Database", MagicMock())
    monkeypatch.setattr("database.migrations.Migration", MagicMock())
    monkeypatch.setattr("database.repository.TaskRepository", MagicMock())
    monkeypatch.setattr("services.task_service.TaskService", MagicMock())
    monkeypatch.setattr("services.autostart_service.AutoStartService", MagicMock())
    monkeypatch.setattr(
        "services.notification_sound_service.NotificationSoundService", MagicMock()
    )
    monkeypatch.setattr("ui.main_window.MainWindow", MagicMock())
    monkeypatch.setattr("core.notification_engine.NotificationEngine", MagicMock())

    # We will trigger the signal manually
    from PySide6.QtCore import Signal, QObject

    class MockTray(QObject):
        quit_requested = Signal()
        quick_add_requested = Signal(int)
        show_requested = Signal()

    mock_tray = MockTray()
    monkeypatch.setattr(
        "ui.tray.tray_controller.TrayController", MagicMock(return_value=mock_tray)
    )

    mock_app_quit = MagicMock()
    monkeypatch.setattr(app, "quit", mock_app_quit)
    monkeypatch.setattr(app, "exec", MagicMock(return_value=0))
    mock_exit = MagicMock()
    monkeypatch.setattr("sys.exit", mock_exit)

    from app import run

    run()

    mock_tray.quit_requested.emit()
    mock_app_quit.assert_called_once()


def test_run_app_exit_code_primary_success(monkeypatch, app, mock_app_paths):
    """Test that _run_app returns the exit code of app.exec() for primary instance."""
    from app import _run_app
    from core.single_instance import SingleInstance

    mock_logger = MagicMock()
    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = True
    monkeypatch.setattr(
        "core.single_instance.SingleInstance",
        MagicMock(return_value=mock_single_instance),
    )
    monkeypatch.setattr(
        "database.legacy_migration.migrate_legacy_database",
        MagicMock(return_value=False),
    )
    monkeypatch.setattr("database.database.Database", MagicMock())
    monkeypatch.setattr("database.migrations.Migration", MagicMock())
    monkeypatch.setattr("database.repository.TaskRepository", MagicMock())
    monkeypatch.setattr("services.task_service.TaskService", MagicMock())
    monkeypatch.setattr("services.autostart_service.AutoStartService", MagicMock())
    monkeypatch.setattr(
        "services.notification_sound_service.NotificationSoundService", MagicMock()
    )
    monkeypatch.setattr("ui.main_window.MainWindow", MagicMock())
    monkeypatch.setattr("core.notification_engine.NotificationEngine", MagicMock())
    monkeypatch.setattr("ui.tray.tray_controller.TrayController", MagicMock())

    # Mock app.exec() to return a specific code (e.g. 42)
    monkeypatch.setattr(app, "exec", MagicMock(return_value=42))

    code = _run_app(app, silent_mode=False, logger=mock_logger, app_icon=None)
    assert code == 42


def test_run_app_exit_code_secondary_success(monkeypatch, app, mock_app_paths):
    """Test that _run_app returns 0 for secondary instance when notify_primary succeeds."""
    from app import _run_app
    from core.single_instance import SingleInstance

    mock_logger = MagicMock()
    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = False
    monkeypatch.setattr(
        "core.single_instance.SingleInstance",
        MagicMock(return_value=mock_single_instance),
    )

    code = _run_app(app, silent_mode=False, logger=mock_logger, app_icon=None)
    assert code == 0
    mock_single_instance.notify_primary.assert_called_once_with(silent=False)
    mock_single_instance.close.assert_called_once()


def test_run_app_exit_code_single_instance_error(monkeypatch, app, mock_app_paths):
    """Test that _run_app returns 1 when SingleInstance initialization raises SingleInstanceError."""
    from app import _run_app
    from core.single_instance import SingleInstanceError

    mock_logger = MagicMock()

    def mock_init():
        raise SingleInstanceError("Mock IPC error")

    monkeypatch.setattr("core.single_instance.SingleInstance", mock_init)
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.critical", MagicMock())

    code = _run_app(app, silent_mode=False, logger=mock_logger, app_icon=None)
    assert code == 1


def test_run_app_exit_code_notify_primary_error(monkeypatch, app, mock_app_paths):
    """Test that _run_app returns 1 when notify_primary raises SingleInstanceError."""
    from app import _run_app
    from core.single_instance import SingleInstance, SingleInstanceError

    mock_logger = MagicMock()
    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = False
    mock_single_instance.notify_primary.side_effect = SingleInstanceError(
        "Mock send error"
    )
    monkeypatch.setattr(
        "core.single_instance.SingleInstance",
        MagicMock(return_value=mock_single_instance),
    )
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.critical", MagicMock())

    code = _run_app(app, silent_mode=False, logger=mock_logger, app_icon=None)
    assert code == 1
    mock_single_instance.close.assert_called_once()


def test_run_app_connects_tasks_changed_before_engine_start(
    monkeypatch, app, mock_app_paths
):
    """Test that engine.tasks_changed is connected to window.refresh_tasks before engine.start is called."""
    from app import _run_app
    from core.single_instance import SingleInstance

    mock_logger = MagicMock()
    mock_single_instance = MagicMock(spec=SingleInstance)
    mock_single_instance.is_primary = True
    monkeypatch.setattr(
        "core.single_instance.SingleInstance",
        MagicMock(return_value=mock_single_instance),
    )
    monkeypatch.setattr(
        "database.legacy_migration.migrate_legacy_database",
        MagicMock(return_value=False),
    )
    monkeypatch.setattr("database.database.Database", MagicMock())
    monkeypatch.setattr("database.migrations.Migration", MagicMock())
    monkeypatch.setattr("database.repository.TaskRepository", MagicMock())
    monkeypatch.setattr("services.task_service.TaskService", MagicMock())
    monkeypatch.setattr("services.autostart_service.AutoStartService", MagicMock())
    monkeypatch.setattr(
        "services.notification_sound_service.NotificationSoundService", MagicMock()
    )

    mock_window = MagicMock()
    monkeypatch.setattr(
        "ui.main_window.MainWindow", MagicMock(return_value=mock_window)
    )

    mock_engine = MagicMock()
    monkeypatch.setattr(
        "core.notification_engine.NotificationEngine",
        MagicMock(return_value=mock_engine),
    )
    monkeypatch.setattr("ui.tray.tray_controller.TrayController", MagicMock())
    monkeypatch.setattr(app, "exec", MagicMock(return_value=0))

    call_order = []

    def mock_connect(slot):
        assert slot == mock_window.refresh_tasks
        call_order.append("connect")

    def mock_start():
        call_order.append("start")

    mock_engine.tasks_changed.connect.side_effect = mock_connect
    mock_engine.start.side_effect = mock_start

    _run_app(app, silent_mode=False, logger=mock_logger, app_icon=None)

    assert call_order == ["connect", "start"]
