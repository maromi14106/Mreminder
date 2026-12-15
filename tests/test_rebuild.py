"""Exercise the new UI, real Qt signals and a disposable SQLite profile together."""

import subprocess
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from time import monotonic
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from core.app_settings import AppSettings
from core.autostart import AutoStartError
from core.notification_engine import NotificationEngine
from core.single_instance import SingleInstance
from database.database import Database
from database.migrations import Migration
from database.repository import TaskRepository
from models.sound_settings import SoundSettings
from models.task import DAILY, ONCE, QUICK_TIMES, WEEKLY, Task
from services.autostart_service import AutoStartService
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService, merge_edit
from ui.dialogs.settings_dialog import SettingsDialog
from ui.dialogs.task_dialog import TaskDialog
from ui.main_window import MainWindow
from ui.theme import install_theme
from ui.tray.tray_controller import TrayController
from ui.widgets.task_table import COL_STATUS


@pytest.fixture(scope="module")
def gui() -> QApplication:
    """Choose the production palette even on the offscreen test platform."""
    application = QApplication.instance() or QApplication([])
    install_theme(application)
    return application


@pytest.fixture
def tasks(tmp_path: Path) -> Iterator[TaskService]:
    """Never touch the installed profile."""
    with Database(tmp_path / "reminders.db") as db:
        Migration(db).run()
        yield TaskService(TaskRepository(db))


def reminder(title: str, at: datetime, kind: str = ONCE) -> Task:
    stamp = at.isoformat()
    return Task(
        None,
        title,
        at.strftime("%H:%M"),
        kind,
        True,
        stamp,
        stamp,
        next_run_at=stamp,
        weekday=at.weekday() if kind == WEEKLY else None,
    )


def test_v1_profile_round_trip(tmp_path: Path) -> None:
    """A profile with pending, delayed and disabled tasks survives two opens."""
    path = tmp_path / "old.db"
    with Database(path) as db:
        db.execute("""CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, remind_at TEXT NOT NULL,
            repeat_type TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, last_notified_at TEXT,
            snoozed_until TEXT, next_run_at TEXT NOT NULL, weekday INTEGER)""")
        db.executemany(
            "INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    2,
                    "読書",
                    "17:00",
                    DAILY,
                    1,
                    "a",
                    "b",
                    "2026-02-02T17:00:00",
                    "2026-02-02T17:05:42",
                    "2026-02-02T17:00:00",
                    None,
                ),
                (
                    4,
                    "<午前>",
                    "09:00",
                    WEEKLY,
                    0,
                    "a",
                    "b",
                    None,
                    None,
                    "2026-02-03T09:00:00",
                    1,
                ),
                (
                    9,
                    "休憩",
                    "23:45",
                    ONCE,
                    1,
                    "a",
                    "b",
                    None,
                    None,
                    "2026-02-03T23:45:12",
                    None,
                ),
            ],
        )
        db.commit()
        prior = [tuple(row) for row in db.execute("SELECT * FROM tasks ORDER BY id")]
    for _ in range(2):
        with Database(path) as db:
            Migration(db).run()
            service = TaskService(TaskRepository(db))
            assert service.get_next_notification_at(
                datetime(2026, 2, 2, 17, 3)
            ) == datetime(2026, 2, 2, 17, 5, 42)
            assert [
                tuple(row) for row in db.execute("SELECT * FROM tasks ORDER BY id")
            ] == prior
            assert db.execute("PRAGMA quick_check").fetchone()[0] == "ok"


def test_menu_actions_and_selection(
    gui: QApplication, tasks: TaskService, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Trigger the same real quick commands in the tray and the window."""
    window = MainWindow(tasks, MagicMock(), MagicMock())
    tray = TrayController(QIcon())
    tray.quick_add_requested.connect(window.quick_add)
    changed = []
    window.schedule_changed.connect(lambda: changed.append(True))
    try:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        window.show()
        for menu in (window._quick_menu, tray._menu):
            for minutes, caption in QUICK_TIMES.items():
                start = datetime.now().replace(microsecond=0)
                action = next(a for a in menu.actions() if a.text().endswith(caption))
                action.trigger()
                newest = max(tasks.load_tasks(), key=lambda task: task.id)
                at = datetime.fromisoformat(newest.next_run_at)
                assert (
                    start + timedelta(minutes=minutes)
                    <= at
                    <= datetime.now() + timedelta(minutes=minutes)
                )
        assert len(changed) == 6
        table = window._task_table
        assert table.rowCount() == 6
        table.selectRow(2)
        key = table.selected_task_id()
        window.refresh_tasks()
        assert table.selected_task_id() == key
        row = table.cellWidget(table.currentRow(), COL_STATUS)
        monkeypatch.setattr(
            QMessageBox, "question", lambda *_: QMessageBox.StandardButton.No
        )
        remove = row.findChild(QPushButton, "delete")
        remove.click()
        assert tasks.get_task(key) is not None
        monkeypatch.setattr(
            QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Yes
        )
        remove.click()
        assert tasks.get_task(key) is None
        window.close()
        assert window.isHidden()
        window.show_window()
        assert window.isVisible()
    finally:
        tray.close()
        window.allow_close()


@pytest.mark.parametrize("kind", [ONCE, DAILY, WEEKLY])
def test_real_dialog_and_table(
    gui: QApplication, tasks: TaskService, kind: str
) -> None:
    """Click through repeat modes, edit the selected row and render both sizes."""
    window = MainWindow(tasks, MagicMock(), MagicMock())
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()

    def fill() -> None:
        dialog = window.findChildren(TaskDialog)[-1]
        dialog._title_edit.setText("今週の予定" * 20)
        dialog._repeat.button((ONCE, DAILY, WEEKLY).index(kind)).click()
        dialog._weekday_combo.setCurrentIndex(3)
        dialog.accept()

    try:
        QTimer.singleShot(0, fill)
        window._add_task()
        saved = tasks.load_tasks()[0]
        assert saved.repeat_type == kind
        assert saved.weekday == (3 if kind == WEEKLY else None)
        assert saved.title in window._status_next_notify.accessibleName()
        table = window._task_table
        for size in (window.size(), window.minimumSize()):
            window.resize(size)
            gui.processEvents()
            assert not window.grab().isNull()
            assert table.columnWidth(0) > 150
            assert table.horizontalScrollBar().maximum() == 0

        def rename() -> None:
            editor = window.findChildren(TaskDialog)[-1]
            editor._title_edit.setText("再確認")
            editor._enabled_check.click()
            editor.accept()

        QTimer.singleShot(0, rename)
        table.cellWidget(0, COL_STATUS).findChild(QPushButton, "edit").click()
        updated = tasks.get_task(saved.id)
        assert updated.title == "再確認" and not updated.enabled
        assert window._status_next_notify.text() == "次回通知：なし"
    finally:
        window.allow_close()


def test_snooze_and_completion(
    gui: QApplication, tasks: TaskService, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deliver a batch, advance five minutes, and complete both recurrence types."""
    now = datetime(2026, 12, 15, 23, 58, 45)
    clock = MagicMock()
    clock.now.return_value = now
    monkeypatch.setattr("core.notification_engine.datetime", clock)
    one = tasks.save_task(reminder("読書", now))
    daily = tasks.save_task(reminder("休憩", now, DAILY))
    weekly = tasks.save_task(reminder("週次", now, WEEKLY))
    sound = MagicMock()
    engine = NotificationEngine(tasks, sound)
    try:
        engine.start()
        popups = engine._manager._popups
        assert len(popups) == 3
        assert len({p.task.id for p in popups}) == 3
        sound.play_notification.assert_called_once()
        engine._run_check_cycle()
        sound.play_notification.assert_called_once()
        popups[0]._on_snooze()
        assert tasks.get_task(one).snoozed_until == "2026-12-16T00:03:45"
        popups[0]._on_complete()
        popups[0]._on_complete()
        assert not popups
        assert tasks.get_task(daily).next_run_at == "2026-12-16T23:58:45"
        assert tasks.get_task(weekly).next_run_at == "2026-12-22T23:58:45"
        clock.now.return_value = now + timedelta(minutes=5)
        engine._run_check_cycle()
        assert len(popups) == 1 and sound.play_notification.call_count == 2
        popups[0]._on_complete()
        assert not tasks.get_task(one).enabled
        assert not tasks.get_task(one).snoozed_until
    finally:
        engine.stop()


def test_live_popup_edit_and_delete(gui: QApplication, tasks: TaskService) -> None:
    """A stale popup must not restore a renamed, rescheduled or removed task."""
    now = datetime.now()
    key = tasks.save_task(reminder("old", now))
    engine = NotificationEngine(tasks, MagicMock())
    try:
        engine.start()
        popup = engine._manager._popups[0]
        tasks.save_task(replace(tasks.get_task(key), title="変更後"))
        engine.reschedule()
        assert popup.task.title == "変更後"
        before = popup.task
        later = (now + timedelta(days=1)).isoformat()
        tasks.save_task(replace(tasks.get_task(key), next_run_at=later))
        engine.reschedule()
        assert not engine._manager.is_showing(key)
        engine._on_popup_completed(before)
        engine._on_popup_snoozed(before)
        current = tasks.get_task(key)
        assert (
            current.next_run_at == later
            and current.enabled
            and not current.snoozed_until
        )
        tasks.save_task(replace(current, next_run_at=now.isoformat()))
        engine._run_check_cycle()
        assert engine._manager.is_showing(key)
        tasks.remove_task(key)
        engine.reschedule()
        assert not engine._manager.is_showing(key)
    finally:
        engine.stop()


def test_unanswered_popup_restored_silently(
    gui: QApplication, tasks: TaskService
) -> None:
    """An app restart must not strand a delivered reminder or replay its sound."""
    key = tasks.save_task(reminder("通知", datetime.now()))
    sound = MagicMock()
    engine = NotificationEngine(tasks, sound)
    try:
        engine.start()
        assert engine._manager.is_showing(key)
        engine.stop()
        engine.start()
        assert engine._manager.is_showing(key)
        engine._manager._popups[0]._on_complete()
        engine.stop()
        engine.start()
        assert not engine._manager.is_showing(key)
        sound.play_notification.assert_called_once()
    finally:
        engine.stop()


@pytest.mark.parametrize("kind", [ONCE, DAILY, WEEKLY])
def test_title_edit_during_completion(tasks: TaskService, kind: str) -> None:
    """Finishing a reminder while renaming it cannot revive the old schedule."""
    now = datetime.now()
    key = tasks.save_task(reminder("初期タイトル", now, kind))
    original = tasks.get_task(key)
    tasks.complete_task(original, now)
    latest = tasks.get_task(key)
    tasks.save_task(merge_edit(original, replace(original, title="変更後"), latest))
    assert tasks.get_task(key) == replace(latest, title="変更後")


def test_real_timer(gui: QApplication, tasks: TaskService) -> None:
    """Exercise an actual short deadline through the Qt event loop."""
    start = datetime.now() + timedelta(milliseconds=220)
    key = tasks.save_task(reminder("時計", start))
    sound = MagicMock()
    engine = NotificationEngine(tasks, sound)
    try:
        engine.start()
        until = monotonic() + 2
        while not engine._manager.is_showing(key) and monotonic() < until:
            QTest.qWait(10)
        assert engine._manager.is_showing(key)
        sent = datetime.fromisoformat(tasks.get_task(key).last_notified_at)
        assert sent >= start
        sound.play_notification.assert_called_once()
    finally:
        engine.stop()


def test_ipc_on_windows(
    gui: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Check both launch modes with independent Qt processes, as on Windows."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    original = SingleInstance()
    shown = []
    original.show_requested.connect(lambda: shown.append(True))

    client = """
import sys
from PySide6.QtCore import QCoreApplication
from core.single_instance import SingleInstance

app = QCoreApplication([])
other = SingleInstance()
try:
    assert not other.is_primary
    other.notify_primary(silent=sys.argv[1] == "--silent")
finally:
    other.close()
"""

    try:
        assert original.is_primary
        for mode in ("--silent", "--show"):
            with subprocess.Popen(
                [sys.executable, "-c", client, mode],
                cwd=Path(__file__).resolve().parents[1],
                stderr=subprocess.PIPE,
                text=True,
            ) as child:
                try:
                    until = monotonic() + 8
                    while child.poll() is None and monotonic() < until:
                        QTest.qWait(10)
                    if child.poll() is None:
                        pytest.fail("Secondary launch timed out")
                    _, errors = child.communicate()
                    assert child.returncode == 0, errors
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
            QTest.qWait(60)
            assert len(shown) == int(mode == "--show")
    finally:
        original.close()
    assert not (tmp_path / "Mreminder" / "mreminder.lock").exists()


def test_failed_settings_rollback(
    gui: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simulate a restricted Windows Run key without modifying real startup."""
    path = tmp_path / "ding.wav"
    path.write_bytes(b"fixture")
    store = AppSettings(
        QSettings(str(tmp_path / "test.ini"), QSettings.Format.IniFormat)
    )
    sound = NotificationSoundService(store, MagicMock)
    saved = SoundSettings(True, str(path), 25)
    sound.save_settings(saved)
    monkeypatch.setattr(sound, "get_available_windows_sounds", lambda: [])
    registry = MagicMock()
    registry.get_command.return_value = None
    registry.set_command.side_effect = AutoStartError("Write failed")
    auto = AutoStartService(registry)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "My App" / "Mreminder.exe"))
    assert auto.get_launch_command() == f'"{sys.executable}" --silent'
    monkeypatch.setattr(QMessageBox, "critical", MagicMock())
    dlg = SettingsDialog(None, auto, sound)
    dlg._volume_slider.setValue(83)
    dlg._autostart_checkbox.click()
    dlg._on_accepted()
    registry.set_command.assert_called_once()
    assert sound.get_settings() == saved
    assert not dlg.result()
    dlg.reject()
