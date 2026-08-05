"""Tests for NotificationEngine."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock
from PySide6.QtCore import Qt
import pytest

from core.notification_engine import (
    FALLBACK_INTERVAL_MS,
    MAX_TIMER_MS,
    RETRY_INTERVAL_MS,
    NotificationEngine,
)
from database.exceptions import TaskRepositoryError
from models.task import Task
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService


@pytest.fixture
def mock_task_service() -> MagicMock:
    service = MagicMock(spec=TaskService)
    return service


@pytest.fixture
def mock_sound_service() -> MagicMock:
    service = MagicMock(spec=NotificationSoundService)
    return service


@pytest.fixture
def engine(
    mock_task_service: MagicMock,
    mock_sound_service: MagicMock,
) -> NotificationEngine:
    eng = NotificationEngine(mock_task_service, mock_sound_service)
    eng._manager = MagicMock()
    return eng


def test_timer_properties(engine: NotificationEngine) -> None:
    """Test timer configuration properties."""
    assert engine._precise_timer.isSingleShot() is True
    assert engine._precise_timer.timerType() == Qt.TimerType.PreciseTimer
    assert engine._fallback_timer.isSingleShot() is False
    assert engine._fallback_timer.interval() == FALLBACK_INTERVAL_MS


def test_start_stop_idempotent(engine: NotificationEngine) -> None:
    """Test that start and stop can be called multiple times safely."""
    engine.start()
    assert engine._is_running is True

    # Duplicate start
    engine.start()
    assert engine._is_running is True

    engine.stop()
    assert engine._is_running is False

    # Duplicate stop
    engine.stop()
    assert engine._is_running is False


def test_stop_prevents_reschedule_and_timeout(engine: NotificationEngine) -> None:
    """Test that reschedule and timeout handlers do nothing after stop."""
    engine.start()
    engine.stop()

    engine._precise_timer = MagicMock()

    engine.reschedule()
    engine._precise_timer.start.assert_not_called()

    engine._on_precise_timeout()
    engine._precise_timer.start.assert_not_called()


def test_reschedule_math_ceil_and_boundaries(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test delay_ms calculation with math.ceil and boundary limits."""
    engine.start()
    engine._precise_timer = MagicMock()

    base_now = datetime(2026, 7, 25, 12, 0, 0)
    monkeypatch.setattr(
        "core.notification_engine.datetime",
        MagicMock(now=MagicMock(return_value=base_now)),
    )

    # 1. Next notification in 0.5s -> math.ceil -> 500ms
    mock_task_service.get_next_notification_at.return_value = base_now + timedelta(
        milliseconds=500
    )
    engine.reschedule()
    engine._precise_timer.start.assert_called_with(500)

    # 2. Next notification in 0.1ms -> minimum 1ms
    mock_task_service.get_next_notification_at.return_value = base_now + timedelta(
        microseconds=100
    )
    engine.reschedule()
    engine._precise_timer.start.assert_called_with(1)

    # 3. Next notification in past or now -> 0ms
    mock_task_service.get_next_notification_at.return_value = base_now
    engine.reschedule()
    engine._precise_timer.start.assert_called_with(0)

    # 4. Extremely far in future -> capped at MAX_TIMER_MS
    mock_task_service.get_next_notification_at.return_value = base_now + timedelta(
        days=100
    )
    engine.reschedule()
    engine._precise_timer.start.assert_called_with(MAX_TIMER_MS)


def test_check_tasks_failure_triggers_retry_5000ms(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
) -> None:
    """Test that check failure triggers 5000ms retry."""
    engine.start()
    engine._precise_timer = MagicMock()

    mock_task_service.get_due_tasks.side_effect = TaskRepositoryError("DB read error")

    engine._run_check_cycle()

    engine._precise_timer.start.assert_called_with(RETRY_INTERVAL_MS)


def test_mark_notified_retry_and_sound(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
    mock_sound_service: MagicMock,
) -> None:
    """Test mark_notified retry behavior, sound playing, and tasks_changed signal."""
    task = Task(
        id=1,
        title="Test",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )
    mock_task_service.get_due_tasks.return_value = [task]

    engine._is_running = True
    # First attempt: manager says newly shown, but mark_notified fails
    engine._manager.is_showing.return_value = False
    engine._manager.show_task.return_value = True
    mock_task_service.mark_notified.side_effect = TaskRepositoryError("DB write error")

    assert engine._check_tasks() is False
    mock_sound_service.play_notification.assert_called_once()  # Sound played on first show

    # Second attempt (Retry): popup is already showing
    mock_sound_service.play_notification.reset_mock()
    engine._manager.is_showing.return_value = True
    mock_task_service.mark_notified.side_effect = None  # Success on retry

    emitted = False

    def on_changed() -> None:
        nonlocal emitted
        emitted = True

    engine.tasks_changed.connect(on_changed)

    assert engine._check_tasks() is True
    mock_task_service.mark_notified.assert_called()
    engine._manager.show_task.assert_called_once()  # show_task was NOT called again on retry
    mock_sound_service.play_notification.assert_not_called()  # Sound was NOT played again on retry
    assert emitted is True


def test_partial_failure_continues_other_tasks(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
    mock_sound_service: MagicMock,
) -> None:
    """Test that failure on one task's mark_notified does not stop processing other tasks."""
    task1 = Task(
        id=1,
        title="T1",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )
    task2 = Task(
        id=2,
        title="T2",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )
    mock_task_service.get_due_tasks.return_value = [task1, task2]
    engine._manager.is_showing.return_value = False
    engine._manager.show_task.return_value = True

    def mark_side_effect(task_id: int, now: datetime) -> None:
        if task_id == 1:
            raise TaskRepositoryError("Task 1 DB error")

    mock_task_service.mark_notified.side_effect = mark_side_effect

    engine._is_running = True
    success = engine._check_tasks()

    assert success is False  # Had error on task 1
    # Both tasks were processed for mark_notified
    assert mock_task_service.mark_notified.call_count == 2
    # Sound played once
    mock_sound_service.play_notification.assert_called_once()


def test_invalid_tasks_handling(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
) -> None:
    """Test handling of invalid tasks (no ID or show_task failure)."""
    task_no_id = Task(
        id=None,
        title="No ID",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )
    mock_task_service.get_due_tasks.return_value = [task_no_id]

    assert engine._check_tasks() is False

    task_valid = Task(
        id=1,
        title="Valid",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )
    mock_task_service.get_due_tasks.return_value = [task_valid]
    engine._manager.is_showing.return_value = False
    engine._manager.show_task.return_value = False  # Unexpected return

    assert engine._check_tasks() is False


def test_unexpected_exception_safety(
    engine: NotificationEngine,
    mock_task_service: MagicMock,
) -> None:
    """Test that unexpected exceptions in _check_tasks, reschedule, complete, or snooze do not raise."""
    engine.start()
    engine._precise_timer = MagicMock()

    mock_task_service.get_due_tasks.side_effect = RuntimeError("Unexpected UI error")

    engine._run_check_cycle()
    engine._precise_timer.start.assert_called_with(RETRY_INTERVAL_MS)

    mock_task_service.get_due_tasks.side_effect = None
    mock_task_service.get_next_notification_at.side_effect = RuntimeError(
        "Unexpected error in reschedule"
    )

    engine.reschedule()
    engine._precise_timer.start.assert_called_with(RETRY_INTERVAL_MS)

    task = Task(
        id=1,
        title="Test",
        remind_at="10:00",
        repeat_type="一回",
        enabled=True,
        created_at="",
        updated_at="",
    )

    # Unexpected exception in complete
    mock_task_service.complete_task.side_effect = RuntimeError("Complete error")
    engine._on_popup_completed(task)

    # Unexpected exception in snooze
    mock_task_service.snooze_task.side_effect = RuntimeError("Snooze error")
    engine._on_popup_snoozed(task)
