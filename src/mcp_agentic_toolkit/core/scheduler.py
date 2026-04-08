"""Task scheduler using APScheduler + SQLite persistence."""

import inspect
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger


class TaskScheduler:
    """Manages scheduled tasks with cron expressions."""

    def __init__(self, db_path: str):
        self._db_path = str(Path(db_path).expanduser())
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)

        self.scheduler = AsyncIOScheduler()
        self._init_db()
        self._callbacks: dict[str, callable] = {}  # tool_name -> async callback

    def _init_db(self):
        """Initialize SQLite for task persistence."""
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                cron TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                arguments TEXT DEFAULT '{}',
                created_at TEXT,
                last_run TEXT,
                run_count INTEGER DEFAULT 0,
                active INTEGER DEFAULT 1
            )
            """
        )
        conn.commit()
        conn.close()

    def register_callback(self, tool_name: str, callback: callable):
        """Register an async callback for a tool name."""
        self._callbacks[tool_name] = callback

    def _parse_arguments(self, raw_arguments: str | dict | None) -> dict:
        if raw_arguments is None:
            return {}
        if isinstance(raw_arguments, dict):
            return raw_arguments
        try:
            parsed = json.loads(raw_arguments)
        except (TypeError, json.JSONDecodeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def _build_trigger(self, cron_expr: str) -> CronTrigger:
        parts = cron_expr.split()
        if len(parts) != 5:
            raise ValueError("Invalid cron expression, expected 5 fields")
        return CronTrigger(
            minute=parts[0],
            hour=parts[1],
            day=parts[2],
            month=parts[3],
            day_of_week=parts[4],
        )

    def _update_run_stats(self, task_id: str):
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "UPDATE tasks SET run_count = run_count + 1, last_run = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), task_id),
        )
        conn.commit()
        conn.close()

    async def _invoke_callback(self, tool_name: str, arguments: dict) -> tuple[bool, object]:
        callback = self._callbacks.get(tool_name)
        if callback is None:
            return False, f"No callback registered for tool '{tool_name}'."
        try:
            result = callback(**arguments)
            if inspect.isawaitable(result):
                result = await result
            return True, result
        except Exception as e:
            return False, e

    def start(self):
        """Start the scheduler and reload persisted tasks."""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute(
            "SELECT id, name, cron, tool_name, arguments FROM tasks WHERE active = 1"
        )
        for row in cursor.fetchall():
            task_id, name, cron, tool_name, arguments = row
            try:
                self._schedule_job(
                    task_id,
                    cron,
                    tool_name,
                    self._parse_arguments(arguments),
                )
            except Exception:
                continue
        conn.close()
        self.scheduler.start()

    def _schedule_job(self, task_id: str, cron_expr: str, tool_name: str, arguments: dict):
        """Internal: add a job to APScheduler."""
        trigger = self._build_trigger(cron_expr)

        async def job_wrapper():
            await self._invoke_callback(tool_name, arguments)
            self._update_run_stats(task_id)

        self.scheduler.add_job(
            job_wrapper,
            trigger=trigger,
            id=task_id,
            name=task_id,
            replace_existing=True,
        )

    def add_task(
        self, name: str, cron: str, tool_name: str, arguments: dict | None = None
    ) -> str:
        """Add a scheduled task, returns task ID."""
        task_id = str(uuid.uuid4())[:8]
        arguments = arguments or {}
        if not isinstance(arguments, dict):
            raise ValueError("arguments must be a dictionary")
        self._build_trigger(cron)

        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO tasks (id, name, cron, tool_name, arguments, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                task_id,
                name,
                cron,
                tool_name,
                json.dumps(arguments, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
        conn.close()

        if self.scheduler.running:
            self._schedule_job(task_id, cron, tool_name, arguments)

        return task_id

    def remove_task(self, task_id: str) -> bool:
        """Remove a scheduled task."""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()

        if deleted and self.scheduler.running:
            try:
                self.scheduler.remove_job(task_id)
            except Exception:
                pass

        return deleted

    def list_tasks(self) -> list[dict]:
        """List all scheduled tasks."""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute(
            "SELECT id, name, cron, tool_name, arguments, created_at, last_run, run_count, active FROM tasks"
        )
        tasks = []
        for row in cursor.fetchall():
            tasks.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "cron": row[2],
                    "tool_name": row[3],
                    "arguments": self._parse_arguments(row[4]),
                    "created_at": row[5],
                    "last_run": row[6],
                    "run_count": row[7],
                    "active": bool(row[8]),
                }
            )
        conn.close()
        return tasks

    def get_task(self, task_id: str) -> dict | None:
        """Get a specific task by ID."""
        tasks = self.list_tasks()
        return next((t for t in tasks if t["id"] == task_id), None)

    async def run_task_now(self, task_id: str) -> dict:
        task = self.get_task(task_id)
        if not task:
            return {"success": False, "error": f"Task {task_id} not found."}
        ok, result = await self._invoke_callback(task["tool_name"], task["arguments"])
        if not ok:
            return {"success": False, "error": str(result)}
        self._update_run_stats(task_id)
        return {"success": True, "result": result}
