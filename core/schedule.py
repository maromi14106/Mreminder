"""Pure local-time rules shared by the editor, list and notification engine."""

from datetime import datetime, time, timedelta

from models.task import DAILY, ONCE, WEEKDAYS, WEEKLY, Task

WEEK = len(WEEKDAYS)
INTERVALS = {DAILY: timedelta(days=1), WEEKLY: timedelta(days=WEEK)}
DEFAULT_TIME = time(9)


def parse_time(value: str | None) -> datetime | None:
    """Read a stored timestamp without letting an invalid row stop the clock."""
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def pending_at(task: Task, now: datetime) -> datetime | None:
    """Return the unsent occurrence, with a snooze taking precedence."""
    if not task.enabled:
        return None
    target = parse_time(task.snoozed_until) or parse_time(task.next_run_at)
    if not target or (target.utcoffset() is None) != (now.utcoffset() is None):
        return None
    sent = parse_time(task.last_notified_at)
    if sent and (sent.utcoffset() is None) == (target.utcoffset() is None):
        if sent >= target:
            return None
    return target


def truncate_to_minute(dt: datetime) -> datetime:
    """Match the editor's minute precision, without rounding quick reminders."""
    return dt.replace(second=0, microsecond=0)


def calculate_initial_next_run(
    now: datetime,
    target_datetime: datetime,
    repeat_type: str,
    weekday: int | None = None,
) -> str:
    """Find the first occurrence of a new wall-clock schedule."""
    target = truncate_to_minute(target_datetime)
    if repeat_type == ONCE:
        return target.isoformat()
    if repeat_type not in INTERVALS:
        raise ValueError(f"Unknown repeat_type: {repeat_type}")
    first = datetime.combine(now.date(), target.timetz())
    if repeat_type == WEEKLY:
        if weekday not in range(WEEK):
            raise ValueError("weekday must be 0-6 for 毎週")
        first += timedelta(days=(weekday - now.weekday()) % WEEK)
    if first <= now:
        first += INTERVALS[repeat_type]
    return first.isoformat()


def calculate_next_run_after_completion(
    now: datetime, current_next_run_str: str, repeat_type: str
) -> str | None:
    """Skip missed periods in one step, anchored to the original start."""
    origin = parse_time(current_next_run_str)
    interval = INTERVALS.get(repeat_type)
    if not origin or not interval:
        return None
    periods = max(1, (now - origin) // interval + 1)
    return (origin + periods * interval).isoformat()


def backfill_migration_next_run(
    now: datetime, remind_at: str, repeat_type: str
) -> tuple[str, int | None]:
    """Recover a pre-date record using the legacy day and 09:00 default."""
    try:
        hour, minute = map(int, remind_at.split(":"))
        clock = time(hour, minute)
    except (AttributeError, ValueError):
        clock = DEFAULT_TIME
    day = now.weekday() if repeat_type == WEEKLY else None
    kind = WEEKLY if day is not None else DAILY
    target = datetime.combine(now.date(), clock)
    return calculate_initial_next_run(now, target, kind, day), day
