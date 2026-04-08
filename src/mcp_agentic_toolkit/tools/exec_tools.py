"""Code execution and workspace MCP Tools."""

from __future__ import annotations

import asyncio
import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.workspace import WorkspaceManager


def register_exec_tools(mcp, workspace: "WorkspaceManager"):
    """Register execution and workspace tools on the FastMCP server."""

    @mcp.tool()
    async def run_code(code: str, language: str = "python") -> str:
        """Execute code in an isolated Docker sandbox. Supports python, javascript, and bash.

        Args:
            code: The code to execute.
            language: Programming language (python, javascript, bash). Default: python.
        """
        result = await asyncio.to_thread(workspace.run_code, code, language)
        return json.dumps(result, ensure_ascii=False)

    @mcp.tool()
    async def run_command(command: str) -> str:
        """Execute a shell command in the workspace directory.

        Args:
            command: The shell command to execute.
        """
        result = await asyncio.to_thread(workspace.run_command, command)
        return json.dumps(result, ensure_ascii=False)

    @mcp.tool()
    async def read_file(path: str) -> str:
        """Read a file from the workspace.

        Args:
            path: Relative path to the file within the workspace.
        """
        result = await asyncio.to_thread(workspace.read_file, path)
        return json.dumps(result, ensure_ascii=False)

    @mcp.tool()
    async def write_file(path: str, content: str) -> str:
        """Write content to a file in the workspace.

        Args:
            path: Relative path to the file within the workspace.
            content: The content to write.
        """
        result = await asyncio.to_thread(workspace.write_file, path, content)
        return json.dumps(result, ensure_ascii=False)

    @mcp.tool()
    async def git_status() -> str:
        """Get the Git status of the workspace directory."""
        result = await asyncio.to_thread(workspace.git_status)
        return json.dumps(result, ensure_ascii=False)

    @mcp.tool()
    async def list_files(path: str = ".") -> str:
        """List files in a workspace directory.

        Args:
            path: Relative path to the directory. Default: workspace root.
        """
        result = await asyncio.to_thread(workspace.list_files, path)
        return json.dumps(result, ensure_ascii=False)
