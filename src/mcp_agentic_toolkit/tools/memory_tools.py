"""Memory-related MCP Tools."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.memory import MemoryManager


def register_memory_tools(mcp, memory: "MemoryManager"):
    """Register memory tools on the FastMCP server."""

    @mcp.tool()
    async def memorize(
        content: str, importance: int = 5, tags: list[str] | None = None
    ) -> str:
        """Save important information to long-term memory. Use this when you learn
        something important about the user or task.

        Args:
            content: The information to remember.
            importance: Importance rating 1-10 (default 5).
            tags: Optional tags for categorization.
        """
        mem_id = memory.add(content, importance, tags or [])
        return f"Memory saved successfully. ID: {mem_id}"

    @mcp.tool()
    async def recall(query: str, top_k: int = 5) -> str:
        """Search memories by semantic similarity. Use this to retrieve relevant
        past information.

        Args:
            query: What to search for in memory.
            top_k: Number of results to return (default 5).
        """
        results = memory.search(query, top_k)
        if not results:
            return "No relevant memories found."
        return json.dumps(results, ensure_ascii=False, indent=2)

    @mcp.tool()
    async def forget(memory_id: str) -> str:
        """Delete a specific memory by ID.

        Args:
            memory_id: The ID of the memory to delete.
        """
        success = memory.delete(memory_id)
        return (
            f"Memory {memory_id} deleted."
            if success
            else f"Memory {memory_id} not found."
        )

    @mcp.tool()
    async def memory_stats() -> str:
        """Get statistics about the memory store including total count,
        importance distribution, and tag breakdown."""
        stats = memory.get_stats()
        return json.dumps(stats, ensure_ascii=False, indent=2)

    @mcp.tool()
    async def export_memories(
        min_importance: int = 0,
        tag: str | None = None,
        limit: int = 0,
    ) -> str:
        """Export all memories as a readable Markdown file.

        Args:
            min_importance: Only export memories with importance >= this value (0 = all).
            tag: Only export memories that contain this tag (optional).
            limit: Max number of memories to export (0 = all).
        """
        md_content = memory.export_to_markdown(
            min_importance=min_importance,
            tag_filter=tag,
            limit=limit,
        )

        export_dir = Path(memory._db_path).parent / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"memories_export_{timestamp}.md"
        filepath = export_dir / filename
        filepath.write_text(md_content, encoding="utf-8")

        return f"Exported {md_content.count('## ') } memories to {filepath}"
