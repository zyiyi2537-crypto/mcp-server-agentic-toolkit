"""Browser-related MCP Tools."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.browser import BrowserManager


def register_browser_tools(mcp, browser: "BrowserManager"):
    """Register browser tools on the FastMCP server."""

    @mcp.tool()
    async def browse(url: str) -> str:
        """Fetch and extract readable content from a URL. Returns clean text content
        in a readable format.

        Args:
            url: The URL to fetch and read.
        """
        content = await browser.browse(url)
        return content

    @mcp.tool()
    async def screenshot(url: str) -> str:
        """Take a screenshot of a webpage and return the base64-encoded PNG image.

        Args:
            url: The URL to capture.
        """
        try:
            b64 = await browser.screenshot_base64(url)
            return f"data:image/png;base64,{b64}"
        except Exception as e:
            return f"Screenshot failed: {e}"

    @mcp.tool()
    async def search(query: str, engine: str = "duckduckgo") -> str:
        """Search the web and return results with titles, URLs, and snippets.

        Args:
            query: The search query.
            engine: Search engine to use. Currently supports: duckduckgo.
        """
        results = await browser.search(query, engine)
        return json.dumps(results, ensure_ascii=False, indent=2)
