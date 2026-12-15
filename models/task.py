"""SQLite-compatible task records and recurrence vocabulary."""

from dataclasses import dataclass

ONCE, DAILY, WEEKLY = REPEATS = ("一回", "毎日", "毎週")
WEEKDAYS = tuple(day + "曜日" for day in "月火水木金土日")
QUICK_TIMES = {15: "15分後", 30: "30分後", 60: "1時間後"}


@dataclass(slots=True)
class Task:
    """A local wall-clock schedule and its delivery state."""

    id: int | None
    title: str
    remind_at: str
    repeat_type: str
    enabled: bool
    created_at: str
    updated_at: str
    last_notified_at: str | None = None
    snoozed_until: str | None = None
    next_run_at: str | None = None
    weekday: int | None = None

    @property
    def schedule(self) -> tuple[str, str, int | None, str | None]:
        """Identify the occurrence independently of title and delivery state."""
        return self.remind_at, self.repeat_type, self.weekday, self.next_run_at
