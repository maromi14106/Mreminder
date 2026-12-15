"""Application operations on reminders, independent of Qt."""

from dataclasses import replace
from datetime import datetime, timedelta

from core.schedule import calculate_next_run_after_completion, parse_time, pending_at
from database.exceptions import TaskRepositoryError
from database.repository import TaskRepository
from models.task import ONCE, REPEATS, WEEKDAYS, WEEKLY, Task


def merge_edit(original: Task, draft: Task, latest: Task) -> Task:
    """Keep a popup decision made while a title editor was open."""
    if draft.schedule != original.schedule or original == latest:
        return draft
    return replace(
        latest,
        title=draft.title,
        updated_at=draft.updated_at,
        enabled=latest.enabled if draft.enabled == original.enabled else draft.enabled,
    )


class TaskService:
    """Keep delivery, editing and quick-add rules consistent across all views."""

    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def load_tasks(self) -> list[Task]:
        """Load tasks in stable clock order."""
        return self._repository.find_all()

    def get_task(self, task_id: int) -> Task | None:
        """Re-read a row before acting on a snapshot."""
        return self._repository.find_by_id(task_id)

    def save_task(self, task: Task) -> int:
        """Validate an edit and carry forward concurrent delivery changes."""
        if not task.title.strip():
            raise ValueError("タイトルを入力してください。")
        if task.repeat_type not in REPEATS:
            raise ValueError(f"invalid repeat_type: {task.repeat_type}")
        if task.repeat_type != WEEKLY:
            task.weekday = None
        elif task.weekday not in range(len(WEEKDAYS)):
            raise ValueError("weekday must be 0-6 for 毎週")
        if parse_time(task.next_run_at) is None:
            raise ValueError("invalid next_run_at format")
        if task.id is None:
            return self._repository.create(task)

        saved = self.get_task(task.id)
        if saved is None:
            raise TaskRepositoryError("このタスクはすでに削除されています。")
        if task.schedule != saved.schedule:
            task.last_notified_at = task.snoozed_until = None
        else:
            task.last_notified_at = saved.last_notified_at
            task.snoozed_until = saved.snoozed_until
        self._repository.update(task)
        return task.id

    def remove_task(self, task_id: int) -> None:
        """Remove an existing reminder."""
        self._repository.delete(task_id)

    def quick_add(self, minutes: int, title: str = "クイックリマインダー") -> int:
        """Create a one-off reminder, preserving seconds across midnight."""
        now = datetime.now().replace(microsecond=0)
        at = now + timedelta(minutes=minutes)
        return self.save_task(
            Task(
                id=None,
                title=title,
                remind_at=at.strftime("%H:%M"),
                repeat_type=ONCE,
                enabled=True,
                created_at=now.isoformat(),
                updated_at=now.isoformat(),
                next_run_at=at.isoformat(),
            )
        )

    def get_due_tasks(self, now: datetime) -> list[Task]:
        """Return only outstanding occurrences already due."""
        return [
            task
            for task in self.load_tasks()
            if (when := pending_at(task, now)) is not None and when <= now
        ]

    def interrupted_notifications(self, now: datetime) -> list[Task]:
        """Find delivered occurrences still awaiting a decision after shutdown."""
        pending = []
        for task in self.load_tasks():
            if not task.enabled or task.snoozed_until:
                continue
            occurrence = parse_time(task.next_run_at)
            sent = parse_time(task.last_notified_at)
            if (
                occurrence
                and sent
                and all(value.utcoffset() is None for value in (occurrence, sent, now))
                and occurrence <= sent <= now
            ):
                pending.append(task)
        return pending

    def get_next_notification_at(
        self, now: datetime, tasks: list[Task] | None = None
    ) -> datetime | None:
        """Clamp overdue work to now for a zero-delay timer."""
        return min(
            (
                max(when, now)
                for task in (self.load_tasks() if tasks is None else tasks)
                if (when := pending_at(task, now)) is not None
            ),
            default=None,
        )

    def mark_notified(self, task_id: int, notified_at: datetime) -> None:
        """Acknowledge a visible notification."""
        self._repository.mark_notified(task_id, notified_at.isoformat())

    def snooze_task(self, task_id: int, until: datetime) -> None:
        """Delay just this occurrence."""
        self._repository.snooze(task_id, until.isoformat())

    def complete_task(self, task: Task, completed_at: datetime) -> None:
        """Advance the original schedule without applying stale popup edits."""
        if task.id is None:
            return
        latest = self.get_task(task.id)
        if latest is None or latest.schedule != task.schedule or not latest.enabled:
            return
        following = calculate_next_run_after_completion(
            completed_at, latest.next_run_at or "", latest.repeat_type
        )
        self._repository.update(
            replace(
                latest,
                enabled=following is not None,
                next_run_at=following or latest.next_run_at,
                snoozed_until=None,
                updated_at=completed_at.isoformat(),
                last_notified_at=None if following else latest.last_notified_at,
            )
        )
