"""Tests for NotificationPopup."""

import sys
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from models.task import Task
from ui.notifications.notification_popup import NotificationPopup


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
        title="テストタスク",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="2026-01-01 00:00:00",
        updated_at="2026-01-01 00:00:00",
    )


def test_notification_popup_flags_and_attributes(app, sample_task):
    popup = NotificationPopup(sample_task)

    flags = popup.windowFlags()
    assert bool(flags & Qt.WindowType.FramelessWindowHint)
    assert bool(flags & Qt.WindowType.WindowStaysOnTopHint)
    assert bool(flags & Qt.WindowType.WindowDoesNotAcceptFocus)

    assert popup.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    assert popup.parent() is None
    assert popup.isWindow()


def test_notification_popup_signals(app, sample_task):
    popup = NotificationPopup(sample_task)

    completed_tasks = []
    snoozed_tasks = []

    popup.completed.connect(lambda t: completed_tasks.append(t))
    popup.snoozed.connect(lambda t: snoozed_tasks.append(t))

    popup._on_complete()
    assert len(completed_tasks) == 1
    assert completed_tasks[0].id == sample_task.id

    popup._on_snooze()
    assert len(snoozed_tasks) == 1
    assert snoozed_tasks[0].id == sample_task.id
