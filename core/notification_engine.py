"""Notification engine module."""

from datetime import datetime, timedelta
import math

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from core.logger import get_logger
from database.exceptions import TaskRepositoryError
from models.task import Task
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService
from ui.notifications.notification_manager import NotificationManager

FALLBACK_INTERVAL_MS = 60000
RETRY_INTERVAL_MS = 5000
MAX_TIMER_MS = 2147483647
SNOOZE_MINUTES = 5

logger = get_logger()


class NotificationEngine(QObject):
    """Engine that checks for due tasks and manages notifications with high-precision single-shot timer."""

    tasks_changed = Signal()

    def __init__(
        self, task_service: TaskService, sound_service: NotificationSoundService
    ) -> None:
        """Initialize the notification engine."""
        super().__init__()
        self._task_service = task_service
        self._sound_service = sound_service
        self._manager = NotificationManager()

        self._manager.popup_completed.connect(self._on_popup_completed)
        self._manager.popup_snoozed.connect(self._on_popup_snoozed)

        self._is_running = False

        self._precise_timer = QTimer(self)
        self._precise_timer.setSingleShot(True)
        self._precise_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._precise_timer.timeout.connect(self._on_precise_timeout)

        self._fallback_timer = QTimer(self)
        self._fallback_timer.setSingleShot(False)
        self._fallback_timer.setInterval(FALLBACK_INTERVAL_MS)
        self._fallback_timer.timeout.connect(self._on_fallback_timeout)

    def start(self) -> None:
        """Start the notification engine."""
        if self._is_running:
            return
        self._is_running = True
        self._fallback_timer.start()
        self._run_check_cycle()

    def stop(self) -> None:
        """Stop the engine and close all notifications. Safe to call multiple times."""
        self._is_running = False
        if self._precise_timer.isActive():
            self._precise_timer.stop()
        if self._fallback_timer.isActive():
            self._fallback_timer.stop()
        self._manager.close_all()

    def reschedule(self) -> None:
        """Reschedule the precise notification timer based on the next notification time."""
        if not self._is_running:
            return

        if self._precise_timer.isActive():
            self._precise_timer.stop()

        try:
            now = datetime.now()
            next_dt = self._task_service.get_next_notification_at(now)

            if next_dt is None:
                return

            if next_dt <= now:
                delay_ms = 0
            else:
                diff_seconds = (next_dt - now).total_seconds()
                delay_ms = max(1, math.ceil(diff_seconds * 1000))

            delay_ms = min(MAX_TIMER_MS, delay_ms)
            self._precise_timer.start(delay_ms)

        except TaskRepositoryError as e:
            logger.error(f"NotificationEngine Database Error on reschedule: {e}")
            self._schedule_retry()
        except Exception:
            logger.exception("NotificationEngine Unexpected Error on reschedule")
            self._schedule_retry()

    def _on_precise_timeout(self) -> None:
        """Handle precise timer timeout."""
        self._run_check_cycle()

    def _on_fallback_timeout(self) -> None:
        """Handle fallback timer timeout."""
        self._run_check_cycle()

    def _run_check_cycle(self) -> None:
        """Run task check cycle and handle rescheduling or retry."""
        if not self._is_running:
            return

        try:
            success = self._check_tasks()
        except Exception:
            logger.exception("NotificationEngine Unexpected Error on _check_tasks")
            success = False

        if not self._is_running:
            return

        if success:
            self.reschedule()
        else:
            self._schedule_retry()

    def _schedule_retry(self) -> None:
        """Schedule a retry after RETRY_INTERVAL_MS."""
        if not self._is_running:
            return
        if self._precise_timer.isActive():
            self._precise_timer.stop()
        self._precise_timer.start(RETRY_INTERVAL_MS)

    def _check_tasks(self) -> bool:
        """Check for due tasks and show notifications. Return True if successful."""
        newly_shown_any = False
        state_changed_any = False
        had_error = False

        now = datetime.now()
        try:
            due_tasks = self._task_service.get_due_tasks(now)
        except TaskRepositoryError as e:
            logger.error(f"NotificationEngine Database Error on get_due_tasks: {e}")
            return False
        except Exception:
            logger.exception("NotificationEngine Unexpected Error on get_due_tasks")
            return False

        for task in due_tasks:
            if task.id is None:
                logger.error("NotificationEngine encountered task without ID")
                had_error = True
                continue

            already_showing = self._manager.is_showing(task.id)
            newly_shown = False

            if not already_showing:
                try:
                    newly_shown = self._manager.show_task(task)
                    if newly_shown:
                        newly_shown_any = True
                    else:
                        logger.error(
                            f"NotificationEngine show_task returned False for task {task.id}"
                        )
                        had_error = True
                except Exception:
                    logger.exception(
                        f"NotificationEngine Exception on show_task for task {task.id}"
                    )
                    had_error = True
                    continue

            if already_showing or newly_shown:
                try:
                    notified_at = now.isoformat()
                    self._task_service.mark_notified(task.id, now)
                    state_changed_any = True
                    task.last_notified_at = notified_at
                    task.snoozed_until = None
                except TaskRepositoryError as e:
                    logger.error(
                        f"NotificationEngine Database Error on mark_notified for task {task.id}: {e}"
                    )
                    had_error = True
                except Exception:
                    logger.exception(
                        f"NotificationEngine Unexpected Error on mark_notified for task {task.id}"
                    )
                    had_error = True

        if newly_shown_any:
            try:
                self._sound_service.play_notification()
            except Exception:
                logger.exception("NotificationEngine Sound Error")

        if state_changed_any:
            self.tasks_changed.emit()

        return not had_error

    def _on_popup_completed(self, task: Task) -> None:
        """Handle when a user clicks 'Complete' on a popup."""
        try:
            self._task_service.complete_task(task, datetime.now())
            self.tasks_changed.emit()
            self.reschedule()
        except TaskRepositoryError as e:
            logger.error(f"NotificationEngine Database Error on complete: {e}")
        except Exception:
            logger.exception("NotificationEngine Unexpected Error on complete")

    def _on_popup_snoozed(self, task: Task) -> None:
        """Handle when a user clicks 'Snooze' on a popup."""
        if task.id is None:
            return

        try:
            until = datetime.now() + timedelta(minutes=SNOOZE_MINUTES)
            self._task_service.snooze_task(task.id, until)
            self.tasks_changed.emit()
            self.reschedule()
        except TaskRepositoryError as e:
            logger.error(f"NotificationEngine Database Error on snooze: {e}")
        except Exception:
            logger.exception("NotificationEngine Unexpected Error on snooze")
