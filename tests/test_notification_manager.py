"""Tests for NotificationManager."""

import sys
from unittest.mock import MagicMock
import pytest

from PySide6.QtWidgets import QApplication

from models.task import Task
from ui.notifications.notification_manager import NotificationManager


@pytest.fixture(scope="session")
def app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


@pytest.fixture
def sample_task():
    return Task(
        id=1,
        title="Test",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="2026-01-01 00:00:00",
        updated_at="2026-01-01 00:00:00",
    )


def test_close_all_closes_popups_and_clears_list(app, monkeypatch):
    manager = NotificationManager()

    mock_popup1 = MagicMock()
    mock_popup2 = MagicMock()

    manager._popups = [mock_popup1, mock_popup2]

    manager.close_all()

    mock_popup1.close.assert_called_once()
    mock_popup1.deleteLater.assert_called_once()
    mock_popup2.close.assert_called_once()
    mock_popup2.deleteLater.assert_called_once()

    assert len(manager._popups) == 0


def test_show_task_calls_show_and_raise_without_activate(app, sample_task, monkeypatch):
    manager = NotificationManager()

    mock_popup = MagicMock()
    monkeypatch.setattr(
        "ui.notifications.notification_manager.NotificationPopup",
        lambda t: mock_popup,
    )

    result = manager.show_task(sample_task)

    assert result is True
    mock_popup.show.assert_called_once()
    mock_popup.raise_.assert_called_once()
    assert not mock_popup.activateWindow.called


def test_notification_manager_signals(app, sample_task):
    manager = NotificationManager()

    completed_emitted = []
    snoozed_emitted = []

    manager.popup_completed.connect(lambda t: completed_emitted.append(t))
    manager.popup_snoozed.connect(lambda t: snoozed_emitted.append(t))

    manager.show_task(sample_task)
    assert len(manager._popups) == 1

    popup = manager._popups[0]
    popup.completed.emit(sample_task)
    assert len(completed_emitted) == 1
    assert completed_emitted[0].id == sample_task.id
    assert len(manager._popups) == 0

    task2 = Task(
        id=2,
        title="Test 2",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="2026-01-01 00:00:00",
        updated_at="2026-01-01 00:00:00",
    )
    manager.show_task(task2)
    assert len(manager._popups) == 1

    popup2 = manager._popups[0]
    popup2.snoozed.emit(task2)
    assert len(snoozed_emitted) == 1
    assert snoozed_emitted[0].id == task2.id
    assert len(manager._popups) == 0


def test_is_showing_lifecycle(app, sample_task, monkeypatch):
    manager = NotificationManager()

    # 1. 表示前
    assert manager.is_showing(sample_task.id) is False
    assert manager.is_showing(None) is False

    mock_popup = MagicMock()
    mock_popup.task = sample_task
    monkeypatch.setattr(
        "ui.notifications.notification_manager.NotificationPopup",
        lambda t: mock_popup,
    )

    # 2. 表示後
    manager.show_task(sample_task)
    assert manager.is_showing(sample_task.id) is True

    # 3. 完了後
    manager._on_popup_completed(sample_task)
    assert manager.is_showing(sample_task.id) is False

    # 4. スヌーズ後
    manager.show_task(sample_task)
    assert manager.is_showing(sample_task.id) is True
    manager._on_popup_snoozed(sample_task)
    assert manager.is_showing(sample_task.id) is False

    # 5. close_all後
    manager.show_task(sample_task)
    assert manager.is_showing(sample_task.id) is True
    manager.close_all()
    assert manager.is_showing(sample_task.id) is False
