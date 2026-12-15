"""Coordinate precise wakeups, persisted delivery state and popup actions."""

from datetime import datetime, timedelta
from math import ceil

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from core.logger import get_logger
from models.task import Task
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService
from ui.notifications.notification_manager import NotificationManager

FALLBACK_INTERVAL_MS = 60_000
RETRY_INTERVAL_MS = 5_000
MAX_TIMER_MS = (1 << 31) - 1
SNOOZE_MINUTES = 5
MS_PER_SECOND = 1_000
logger = get_logger()


class NotificationEngine(QObject):
    """Run one exact timer plus a watchdog for clock changes and resume."""

    tasks_changed = Signal()

    def __init__(
        self, task_service: TaskService, sound_service: NotificationSoundService
    ) -> None:
        super().__init__()
        self._task_service = task_service
        self._sound_service = sound_service
        self._manager = NotificationManager()
        self._manager.popup_completed.connect(self._on_popup_completed)
        self._manager.popup_snoozed.connect(self._on_popup_snoozed)
        self._is_running = False
        self._precise_timer = QTimer(self)
        self._precise_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._precise_timer.setSingleShot(True)
        self._precise_timer.timeout.connect(self._on_precise_timeout)
        self._fallback_timer = QTimer(self)
        self._fallback_timer.setInterval(FALLBACK_INTERVAL_MS)
        self._fallback_timer.timeout.connect(self._run_check_cycle)

    def start(self) -> None:
        """Check overdue tasks immediately, including during silent launch."""
        if not self._is_running:
            self._is_running = True
            self._fallback_timer.start()
            try:
                for task in self._task_service.interrupted_notifications(
                    datetime.now()
                ):
                    self._manager.show_task(task)
            except Exception:
                logger.exception("Could not restore outstanding notifications")
            self._run_check_cycle()

    def stop(self) -> None:
        """Disarm both timers before disposing of windows."""
        self._is_running = False
        self._precise_timer.stop()
        self._fallback_timer.stop()
        self._manager.close_all()

    def reschedule(self) -> None:
        """Reconcile open popups and arm the next occurrence."""
        if not self._is_running:
            return
        self._precise_timer.stop()
        try:
            self._manager.reconcile(self._task_service.get_task)
            now = datetime.now()
            target = self._task_service.get_next_notification_at(now)
            if target is not None:
                delay = ceil((target - now).total_seconds() * MS_PER_SECOND)
                self._precise_timer.start(min(MAX_TIMER_MS, max(0, delay)))
        except Exception:
            logger.exception("Could not schedule next notification")
            self._schedule_retry()

    def _on_precise_timeout(self) -> None:
        self._run_check_cycle()

    def _schedule_retry(self) -> None:
        if self._is_running:
            self._precise_timer.start(RETRY_INTERVAL_MS)

    def _run_check_cycle(self) -> None:
        if not self._is_running:
            return
        try:
            if self._check_tasks():
                self.reschedule()
                return
        except Exception:
            logger.exception("Delivery cycle failed")
        self._schedule_retry()

    def _check_tasks(self) -> bool:
        """Show each reminder once, retry failed writes and play one sound."""
        now = datetime.now()
        try:
            due = self._task_service.get_due_tasks(now)
        except Exception:
            logger.exception("Could not fetch due reminders")
            return False
        audible = changed = False
        success = True
        for task in due:
            if task.id is None:
                success = False
                continue
            try:
                if not self._manager.is_showing(task.id):
                    if not self._manager.show_task(task):
                        success = False
                        continue
                    audible = True
                self._task_service.mark_notified(task.id, now)
                task.last_notified_at = now.isoformat()
                task.snoozed_until = None
                changed = True
            except Exception:
                logger.exception("Could not deliver reminder %s", task.id)
                success = False
        if audible:
            try:
                self._sound_service.play_notification()
            except Exception:
                logger.exception("Notification playback failed")
        if changed:
            self.tasks_changed.emit()
        return success

    def _on_popup_completed(self, task: Task) -> None:
        self._act(task, snooze=False)

    def _on_popup_snoozed(self, task: Task) -> None:
        self._act(task, snooze=True)

    def _act(self, task: Task, *, snooze: bool) -> None:
        if not self._is_running or task.id is None:
            return
        try:
            now = datetime.now()
            if snooze:
                current = self._task_service.get_task(task.id)
                if current and current.enabled and current.schedule == task.schedule:
                    self._task_service.snooze_task(
                        task.id, now + timedelta(minutes=SNOOZE_MINUTES)
                    )
            else:
                self._task_service.complete_task(task, now)
        except Exception:
            logger.exception("Could not apply action for %s", task.id)
            self._manager.show_task(task)
            self._schedule_retry()
            return
        self.tasks_changed.emit()
        self.reschedule()
