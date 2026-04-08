"""Memory-related MCP Resources."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.memory import MemoryManager


def register_memory_resources(mcp, memory: "MemoryManager"):
    """Register memory resources on the FastMCP server."""

    @mcp.resource("memory://short-term")
    def short_term_memory() -> str:
        """Recent memories from current context. Returns the 10 most recent memories."""
        recent = memory.get_recent(limit=10)
        return json.dumps(recent, ensure_ascii=False, indent=2)

    @mcp.resource("memory://stats")
    def memory_statistics() -> str:
        """Memory store statistics including total count, importance distribution, and tags."""
        stats = memory.get_stats()
        return json.dumps(stats, ensure_ascii=False, indent=2)
