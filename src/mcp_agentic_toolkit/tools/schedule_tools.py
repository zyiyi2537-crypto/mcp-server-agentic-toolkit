"""Scheduler MCP Tools."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.scheduler import TaskScheduler
    from ..core.notifier import WeChatNotifier


def register_schedule_tools(mcp, scheduler: "TaskScheduler", notifier: "WeChatNotifier" = None):
    """Register scheduler tools on the FastMCP server."""

    @mcp.tool()
    async def schedule_task(
        name: str, cron: str, tool_name: str, arguments: dict | None = None
    ) -> str:
        """Schedule a recurring task with cron syntax.

        Args:
            name: Human-readable name for the task.
            cron: Cron expression (e.g., '0 9 * * *' for daily at 9am).
            tool_name: The MCP tool to invoke on schedule (memorize, recall, memory_stats, browse, search, notify).
            arguments: Arguments to pass to the tool.
        """
        try:
            task_id = scheduler.add_task(name, cron, tool_name, arguments or {})
            return f"Task '{name}' scheduled. ID: {task_id}"
        except Exception as e:
            return f"Failed to schedule task '{name}': {e}"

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
        result = await scheduler.run_task_now(task_id)
        if not result["success"]:
            return result["error"]
        return f"Task {task_id} executed. Result: {result['result']}"

    if notifier:
        @mcp.tool()
        async def notify(title: str, content: str) -> str:
            """Send a notification via WeChat Official Account template message.

            Requires wechat.app_id, app_secret, template_id, user_openid in config.

            Args:
                title: The notification title (maps to {{first.DATA}} in template).
                content: The notification body (maps to {{remark.DATA}} in template).
            """
            return await notifier.notify(title, content)
