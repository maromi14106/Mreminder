"""Tests for TaskTable."""

import sys
from PySide6.QtWidgets import QApplication
import pytest

from models.task import Task
from ui.widgets.task_table import TaskTable, COL_TITLE, COL_TIME, COL_REPEAT, COL_STATUS


@pytest.fixture(scope="session")
def app():
    app_inst = QApplication.instance()
    if app_inst is None:
        app_inst = QApplication(sys.argv)
    return app_inst


def create_task(id: int = 1, title: str = "テストタスク", enabled: bool = True) -> Task:
    return Task(
        id=id,
        title=title,
        remind_at="10:00",
        repeat_type="毎日",
        enabled=enabled,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00",
        last_notified_at=None,
        snoozed_until=None,
        next_run_at="2026-07-25T10:00:00",
        weekday=None,
    )


def test_task_table_structure(app) -> None:
    table = TaskTable()
    assert table.columnCount() == 4
    headers = [table.horizontalHeaderItem(i).text() for i in range(4)]
    assert headers == ["タイトル", "時刻", "繰り返し", "状態"]
    assert "✔" not in headers


def test_task_table_displays_values_in_4_columns(app) -> None:
    table = TaskTable()
    task = create_task(id=1, title="買い物", enabled=True)
    table.refresh([task])

    assert table.rowCount() == 1
    assert table.item(0, COL_TITLE).text() == "買い物"
    assert table.item(0, COL_TIME).text() == "10:00"
    assert table.item(0, COL_REPEAT).text() == "毎日"
    assert table.item(0, COL_STATUS).text() == "有効"


def test_task_table_disabled_task_status(app) -> None:
    table = TaskTable()
    task = create_task(id=2, title="無効タスク", enabled=False)
    table.refresh([task])

    assert table.item(0, COL_STATUS).text() == "無効"


def test_task_table_current_task_returns_selected_task(app) -> None:
    table = TaskTable()
    task1 = create_task(id=1, title="Task 1", enabled=True)
    task2 = create_task(id=2, title="Task 2", enabled=False)
    table.refresh([task1, task2])

    table.selectRow(1)
    selected = table.current_task()
    assert selected is not None
    assert selected.id == 2
    assert selected.title == "Task 2"
    assert selected.enabled is False
    assert table.selected_task_id() == 2
