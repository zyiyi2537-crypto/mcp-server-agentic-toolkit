"""Memory-related MCP Tools."""

from __future__ import annotations

import json
from dataclasses import asdict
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
