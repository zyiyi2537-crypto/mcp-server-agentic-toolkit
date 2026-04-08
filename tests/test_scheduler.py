"""Tests for the Scheduler module."""

import asyncio

import pytest

from mcp_agentic_toolkit.core.scheduler import TaskScheduler


@pytest.fixture
def scheduler(tmp_path):
    db_path = str(tmp_path / "tasks.db")
    return TaskScheduler(db_path=db_path)


def test_run_task_now_with_sync_callback(scheduler):
    called = {"value": None}

    def remember(content: str):
        called["value"] = content
        return f"ok:{content}"

    scheduler.register_callback("memorize", remember)
    task_id = scheduler.add_task(
        name="sync-task",
        cron="0 9 * * *",
        tool_name="memorize",
        arguments={"content": "hello"},
    )

    result = asyncio.run(scheduler.run_task_now(task_id))

    assert result["success"] is True
    assert result["result"] == "ok:hello"
    assert called["value"] == "hello"
    task = scheduler.get_task(task_id)
    assert task is not None
    assert task["run_count"] == 1


def test_run_task_now_with_async_callback(scheduler):
    async def search(query: str):
        return f"found:{query}"

    scheduler.register_callback("search", search)
    task_id = scheduler.add_task(
        name="async-task",
        cron="15 8 * * 1",
        tool_name="search",
        arguments={"query": "agent"},
    )

    result = asyncio.run(scheduler.run_task_now(task_id))

    assert result["success"] is True
    assert result["result"] == "found:agent"


def test_add_task_invalid_cron_raises(scheduler):
    with pytest.raises(ValueError):
        scheduler.add_task(
            name="bad-cron",
            cron="* * *",
            tool_name="memorize",
            arguments={"content": "x"},
        )


def test_run_task_now_without_callback(scheduler):
    task_id = scheduler.add_task(
        name="no-callback",
        cron="0 0 * * *",
        tool_name="missing_tool",
        arguments={},
    )

    result = asyncio.run(scheduler.run_task_now(task_id))

    assert result["success"] is False
    assert "No callback registered" in result["error"]
