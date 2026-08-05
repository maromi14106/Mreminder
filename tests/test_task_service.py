"""Tests for TaskService."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from models.task import Task
from services.task_service import TaskService


@pytest.fixture
def mock_repository() -> MagicMock:
    return MagicMock()


@pytest.fixture
def service(mock_repository: MagicMock) -> TaskService:
    return TaskService(mock_repository)


def create_task(
    id: int = 1,
    title: str = "Test Task",
    enabled: bool = True,
    next_run_at: str | None = None,
    snoozed_until: str | None = None,
    last_notified_at: str | None = None,
) -> Task:
    return Task(
        id=id,
        title=title,
        remind_at="10:00",
        repeat_type="一回",
        enabled=enabled,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00",
        last_notified_at=last_notified_at,
        snoozed_until=snoozed_until,
        next_run_at=next_run_at,
        weekday=None,
    )


def test_get_next_notification_at_returns_earliest_next_run(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, next_run_at="2026-07-25T12:00:00")
    t2 = create_task(id=2, next_run_at="2026-07-25T11:00:00")
    mock_repository.find_all.return_value = [t1, t2]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 0, 0)


def test_get_next_notification_at_excludes_disabled(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, enabled=False, next_run_at="2026-07-25T11:00:00")
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_snoozed_until_takes_priority(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T12:00:00",
        snoozed_until="2026-07-25T10:30:00",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 10, 30, 0)


def test_get_next_notification_at_multiple_tasks_earliest(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, next_run_at="2026-07-25T14:00:00")
    t2 = create_task(id=2, next_run_at="2026-07-25T11:30:00")
    t3 = create_task(id=3, next_run_at="2026-07-25T13:00:00")
    mock_repository.find_all.return_value = [t1, t2, t3]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 30, 0)


def test_get_next_notification_at_excludes_already_notified_past(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T09:00:00",
        last_notified_at="2026-07-25T09:00:05",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_due_unnotified_returns_now(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, next_run_at="2026-07-25T09:00:00", last_notified_at=None)
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == now


def test_get_next_notification_at_ignores_invalid_dates(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, next_run_at="invalid-date")
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_no_candidates_returns_none(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    mock_repository.find_all.return_value = []

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_notified_task_snoozed_to_future(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T09:00:00",
        last_notified_at="2026-07-25T09:00:05",
        snoozed_until="2026-07-25T10:15:00",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 10, 15, 0)


def test_get_next_notification_at_snooze_already_notified_excluded(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T09:00:00",
        snoozed_until="2026-07-25T09:30:00",
        last_notified_at="2026-07-25T09:30:05",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_invalid_snoozed_falls_back_to_next_run(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T11:00:00",
        snoozed_until="invalid-snooze-date",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 0, 0)


def test_get_next_notification_at_invalid_last_notified_treated_as_unnotified(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T11:00:00",
        last_notified_at="invalid-notified-date",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 0, 0)


def test_get_next_notification_at_tz_aware_candidate_with_naive_now_ignored(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(id=1, next_run_at="2026-07-25T11:00:00+09:00")
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res is None


def test_get_next_notification_at_naive_candidate_with_tz_aware_last_notified(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1 = create_task(
        id=1,
        next_run_at="2026-07-25T11:00:00",
        last_notified_at="2026-07-25T11:00:00+09:00",
    )
    mock_repository.find_all.return_value = [t1]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 0, 0)


def test_get_next_notification_at_incompatible_and_valid_candidates(
    service: TaskService, mock_repository: MagicMock
) -> None:
    now = datetime(2026, 7, 25, 10, 0, 0)
    t1_incompatible = create_task(id=1, next_run_at="2026-07-25T10:30:00+09:00")
    t2_valid = create_task(id=2, next_run_at="2026-07-25T11:30:00")
    mock_repository.find_all.return_value = [t1_incompatible, t2_valid]

    res = service.get_next_notification_at(now)
    assert res == datetime(2026, 7, 25, 11, 30, 0)
