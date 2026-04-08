"""Scheduler MCP Tools."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.scheduler import TaskScheduler


def register_schedule_tools(mcp, scheduler: "TaskScheduler"):
    """Register scheduler tools on the FastMCP server."""

    @mcp.tool()
    async def schedule_task(
        name: str, cron: str, tool_name: str, arguments: dict | None = None
    ) -> str:
        """Schedule a recurring task with cron syntax.

        Args:
            name: Human-readable name for the task.
            cron: Cron expression (e.g., '0 9 * * *' for daily at 9am).
            tool_name: The MCP tool to invoke on schedule.
            arguments: Arguments to pass to the tool.
        """
        task_id = scheduler.add_task(name, cron, tool_name, arguments or {})
        return f"Task '{name}' scheduled. ID: {task_id}"

    @mcp.tool()
    async def list_tasks() -> str:
        """List all scheduled tasks with their status and run counts."""
        tasks = scheduler.list_tasks()
        if not tasks:
            return "No scheduled tasks."
        return json.dumps(tasks, ensure_ascii=False, indent=2)

    @mcp.tool()
    async def cancel_task(task_id: str) -> str:
        """Cancel a scheduled task by ID.

        Args:
            task_id: The ID of the task to cancel.
        """
        success = scheduler.remove_task(task_id)
        return (
            f"Task {task_id} cancelled."
            if success
            else f"Task {task_id} not found."
        )

    @mcp.tool()
    async def run_task_now(task_id: str) -> str:
        """Manually trigger a scheduled task to run immediately.

        Args:
            task_id: The ID of the task to run.
        """
        task = scheduler.get_task(task_id)
        if not task:
            return f"Task {task_id} not found."

        callback = scheduler._callbacks.get(task["tool_name"])
        if not callback:
            return f"No callback registered for tool '{task['tool_name']}'."

        try:
            result = await callback(**task["arguments"])
            return f"Task {task_id} executed. Result: {result}"
        except Exception as e:
            return f"Task {task_id} failed: {e}"
