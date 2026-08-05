"""Tests for MainWindow."""

from datetime import datetime
import sys
from unittest.mock import MagicMock
from PySide6.QtWidgets import QApplication
import pytest

from models.task import Task
from services.autostart_service import AutoStartService
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService
from ui.main_window import MainWindow


@pytest.fixture(scope="session")
def app():
    app_inst = QApplication.instance()
    if app_inst is None:
        app_inst = QApplication(sys.argv)
    return app_inst


@pytest.fixture
def mock_services():
    task_service = MagicMock(spec=TaskService)
    autostart_service = MagicMock(spec=AutoStartService)
    sound_service = MagicMock(spec=NotificationSoundService)
    return task_service, autostart_service, sound_service


def create_task(id: int = 1, title: str = "Test", enabled: bool = True) -> Task:
    return Task(
        id=id,
        title=title,
        remind_at="10:00",
        repeat_type="一回",
        enabled=enabled,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00",
        last_notified_at=None,
        snoozed_until=None,
        next_run_at="2026-07-25T12:00:00",
        weekday=None,
    )


def test_main_window_status_no_next_notification(app, mock_services) -> None:
    task_service, autostart_service, sound_service = mock_services
    task_service.load_tasks.return_value = []
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    assert window._status_next_notify.text() == "次回通知：なし"


def test_main_window_status_future_notification(app, mock_services) -> None:
    task_service, autostart_service, sound_service = mock_services
    task_service.load_tasks.return_value = [create_task()]
    future_dt = datetime(2099, 1, 1, 12, 0)
    task_service.get_next_notification_at.return_value = future_dt

    window = MainWindow(task_service, autostart_service, sound_service)
    assert window._status_next_notify.text() == "次回通知：2099/01/01 12:00"


def test_main_window_status_due_notification_mamonaku(app, mock_services) -> None:
    task_service, autostart_service, sound_service = mock_services
    task_service.load_tasks.return_value = [create_task()]
    past_or_now_dt = datetime(2026, 7, 25, 10, 0)
    task_service.get_next_notification_at.return_value = past_or_now_dt

    window = MainWindow(task_service, autostart_service, sound_service)
    assert window._status_next_notify.text() == "次回通知：まもなく"


def test_main_window_edit_task_refetches_latest_from_service(
    app, mock_services, monkeypatch
) -> None:
    task_service, autostart_service, sound_service = mock_services
    task = create_task(id=1, title="Old Title")
    task_service.load_tasks.return_value = [task]
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    window._task_table.selectRow(0)

    updated_task = create_task(id=1, title="Latest Title")
    task_service.get_task.return_value = updated_task

    mock_dialog_class = MagicMock()
    mock_dialog_instance = MagicMock()
    mock_dialog_instance.exec.return_value = 0  # Cancel
    mock_dialog_class.return_value = mock_dialog_instance
    monkeypatch.setattr("ui.main_window.TaskDialog", mock_dialog_class)

    window._edit_task()

    task_service.get_task.assert_called_once_with(1)
    mock_dialog_class.assert_called_once_with(window, updated_task)


def test_main_window_edit_task_deleted_in_db_shows_info(
    app, mock_services, monkeypatch
) -> None:
    task_service, autostart_service, sound_service = mock_services
    task = create_task(id=1)
    task_service.load_tasks.return_value = [task]
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    window._task_table.selectRow(0)

    task_service.get_task.return_value = None  # Deleted in DB

    mock_info = MagicMock()
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.information", mock_info)

    window._edit_task()

    task_service.get_task.assert_called_once_with(1)
    mock_info.assert_called_once_with(
        window, "情報", "選択されたタスクは削除されています。"
    )


def test_main_window_show_window_reloads_tasks(app, mock_services) -> None:
    task_service, autostart_service, sound_service = mock_services
    task_service.load_tasks.return_value = []
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    task_service.load_tasks.reset_mock()

    window.show_window()

    task_service.load_tasks.assert_called_once()


def test_main_window_edit_task_repository_error_shows_critical_and_no_dialog(
    app, mock_services, monkeypatch
) -> None:
    from database.exceptions import TaskRepositoryError

    task_service, autostart_service, sound_service = mock_services
    old_task = create_task(id=1, title="Old Task")
    task_service.load_tasks.return_value = [old_task]
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    window._task_table.selectRow(0)

    task_service.get_task.side_effect = TaskRepositoryError("DB read error")

    mock_critical = MagicMock()
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.critical", mock_critical)
    mock_dialog_class = MagicMock()
    monkeypatch.setattr("ui.main_window.TaskDialog", mock_dialog_class)

    window._edit_task()

    mock_critical.assert_called_once_with(window, "データベースエラー", "DB read error")
    mock_dialog_class.assert_not_called()


def test_main_window_add_task_success_reloads_tasks(
    app, mock_services, monkeypatch
) -> None:
    from PySide6.QtWidgets import QDialog

    task_service, autostart_service, sound_service = mock_services
    task_service.load_tasks.return_value = []
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)

    new_task = create_task(id=None, title="New Task")
    mock_dialog_instance = MagicMock()
    mock_dialog_instance.exec.return_value = QDialog.DialogCode.Accepted
    mock_dialog_instance.get_task.return_value = new_task
    mock_dialog_class = MagicMock(return_value=mock_dialog_instance)
    monkeypatch.setattr("ui.main_window.TaskDialog", mock_dialog_class)

    task_service.load_tasks.reset_mock()

    window._add_task()

    task_service.save_task.assert_called_once_with(new_task)
    task_service.load_tasks.assert_called_once()


def test_main_window_edit_task_success_reloads_tasks(
    app, mock_services, monkeypatch
) -> None:
    from PySide6.QtWidgets import QDialog

    task_service, autostart_service, sound_service = mock_services
    old_task = create_task(id=1, title="Old Task")
    task_service.load_tasks.return_value = [old_task]
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    window._task_table.selectRow(0)

    latest_task = create_task(id=1, title="Latest Task")
    task_service.get_task.return_value = latest_task

    mock_dialog_instance = MagicMock()
    mock_dialog_instance.exec.return_value = QDialog.DialogCode.Accepted
    mock_dialog_instance.get_task.return_value = latest_task
    mock_dialog_class = MagicMock(return_value=mock_dialog_instance)
    monkeypatch.setattr("ui.main_window.TaskDialog", mock_dialog_class)

    task_service.load_tasks.reset_mock()

    window._edit_task()

    task_service.save_task.assert_called_once_with(latest_task)
    task_service.load_tasks.assert_called_once()


def test_main_window_edit_task_deleted_reloads_tasks(
    app, mock_services, monkeypatch
) -> None:
    task_service, autostart_service, sound_service = mock_services
    old_task = create_task(id=1, title="Old Task")
    task_service.load_tasks.return_value = [old_task]
    task_service.get_next_notification_at.return_value = None

    window = MainWindow(task_service, autostart_service, sound_service)
    window._task_table.selectRow(0)

    task_service.get_task.return_value = None
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.information", MagicMock())

    task_service.load_tasks.reset_mock()

    window._edit_task()

    task_service.load_tasks.assert_called_once()


def test_main_window_schedule_changed_emitted_on_add_edit_delete(
    app, mock_services, monkeypatch
) -> None:
    from PySide6.QtWidgets import QDialog, QMessageBox

    task_service, autostart_service, sound_service = mock_services
    task = create_task(id=1, title="Task 1")
    task_service.load_tasks.return_value = [task]
    task_service.get_task.return_value = task
    task_service.get_next_notification_at.return_value = None

    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.information", MagicMock())
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.critical", MagicMock())
    monkeypatch.setattr(
        "PySide6.QtWidgets.QMessageBox.question",
        MagicMock(return_value=QMessageBox.StandardButton.Yes),
    )

    window = MainWindow(task_service, autostart_service, sound_service)
    emitted_count = 0

    def on_schedule_changed() -> None:
        nonlocal emitted_count
        emitted_count += 1

    window.schedule_changed.connect(on_schedule_changed)

    # 1. Add Task
    mock_dialog_instance = MagicMock()
    mock_dialog_instance.exec.return_value = QDialog.DialogCode.Accepted
    mock_dialog_instance.get_task.return_value = task
    monkeypatch.setattr(
        "ui.main_window.TaskDialog", MagicMock(return_value=mock_dialog_instance)
    )

    window._add_task()
    assert emitted_count == 1

    # 2. Edit Task
    window._task_table.setCurrentCell(0, 0)
    window._edit_task()
    assert emitted_count == 2

    # 3. Delete Task
    window._task_table.setCurrentCell(0, 0)
    window._delete_task()
    assert emitted_count == 3
