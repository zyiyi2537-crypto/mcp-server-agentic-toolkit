"""mcp-server-agentic-toolkit: FastMCP Server entry point.

Give your LLM a Brain, Hands, and Memory.
"""

import asyncio
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .setup_wizard import ensure_setup
from .config import load_config
from .core.browser import BrowserManager
from .core.memory import MemoryManager
from .core.notifier import WeChatNotifier
from .core.scheduler import TaskScheduler
from .core.workspace import WorkspaceManager
from .tools.browser_tools import register_browser_tools
from .tools.exec_tools import register_exec_tools
from .tools.memory_tools import register_memory_tools
from .tools.schedule_tools import register_schedule_tools
from .resources.memory_resources import register_memory_resources

# --- Server initialization ---
mcp = FastMCP(
    "agentic-toolkit",
    instructions="An agent capability middleware for LLMs. Provides memory, code execution, web browsing, and task scheduling.",
)

# --- First-run setup + Load configuration ---
_config_path = ensure_setup()
config = load_config(str(_config_path))

# --- Initialize core components ---
memory = MemoryManager(db_path=config.memory.db_path)
browser = BrowserManager(
    headless=config.browser.headless,
    timeout_ms=config.browser.timeout_ms,
)
workspace = WorkspaceManager(
    base_dir=config.workspace.base_dir,
    docker_image=config.workspace.docker_image,
    timeout_seconds=config.workspace.timeout_seconds,
    max_output_bytes=config.workspace.max_output_bytes,
)
scheduler = TaskScheduler(db_path=config.scheduler.db_path)
notifier = WeChatNotifier(
    app_id=config.wechat.app_id,
    app_secret=config.wechat.app_secret,
    template_id=config.wechat.template_id,
    user_openid=config.wechat.user_openid,
)

# --- Register scheduler callbacks (so scheduled tasks can invoke tools) ---
scheduler.register_callback("memorize", lambda content, importance=5, tags=None: memory.add(content, importance, tags or []))
scheduler.register_callback("recall", lambda query, top_k=5: json.dumps(memory.search(query, top_k), ensure_ascii=False))
scheduler.register_callback("memory_stats", lambda: json.dumps(memory.get_stats(), ensure_ascii=False))
scheduler.register_callback("browse", browser.browse)
scheduler.register_callback("search", browser.search)
scheduler.register_callback("notify", notifier.notify)

# --- Register Tools ---
register_memory_tools(mcp, memory)
register_browser_tools(mcp, browser)
register_exec_tools(mcp, workspace)
register_schedule_tools(mcp, scheduler, notifier)

# --- Register Resources ---
register_memory_resources(mcp, memory)

# --- Register Prompts ---

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _load_prompt(name: str) -> str:
    path = _PROMPTS_DIR / f"{name}.md"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"You are a helpful assistant. Task: {{{{topic}}}}"


@mcp.prompt()
def researcher(topic: str) -> str:
    """Activate research assistant mode. Searches the web, reads pages, and saves findings."""
    template = _load_prompt("researcher")
    return f"{template}\n\n## Current Task\nResearch the following topic thoroughly: {topic}"


@mcp.prompt()
def coder(task: str) -> str:
    """Activate code assistant mode. Writes, tests, and iterates on code."""
    template = _load_prompt("coder")
    return f"{template}\n\n## Current Task\n{task}"


@mcp.prompt()
def assistant(task: str) -> str:
    """Activate general assistant mode with all capabilities."""
    template = _load_prompt("assistant")
    return f"{template}\n\n## Current Task\n{task}"


# --- Entry Point ---

def main():
    """Run the MCP server."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_async_main())


async def _async_main():
    """Async entry point: start scheduler then run MCP server."""
    scheduler.start()
    await mcp.run_stdio_async()


if __name__ == "__main__":
    main()
