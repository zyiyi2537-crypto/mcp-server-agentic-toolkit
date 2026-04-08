# mcp-server-agentic-toolkit

> Give your LLM a **Brain**, **Hands**, and **Memory**.

An MCP Server that turns any compatible LLM client into a full-featured AI agent — with persistent memory, code execution, web browsing, and task scheduling.

## Architecture

```
┌──────────────────────────────────────────────────┐
│           LLM Client (Claude / Cursor)            │
│                    MCP Protocol                   │
├──────────────────────────────────────────────────┤
│  MCP Layer                                        │
│  ├── Tools: memorize, recall, browse, exec, ...   │
│  ├── Resources: memory://short-term, memory://stats│
│  └── Prompts: researcher, coder, assistant        │
├──────────────────────────────────────────────────┤
│  Core Layer                                       │
│  ├── MemoryManager   (ChromaDB + SQLite)          │
│  ├── WorkspaceManager (Docker sandbox + Git)      │
│  ├── BrowserManager   (Playwright)                │
│  └── TaskScheduler    (APScheduler)               │
├──────────────────────────────────────────────────┤
│  Storage                                          │
│  ├── ChromaDB   (vector embeddings)               │
│  ├── SQLite     (metadata + tasks)                │
│  └── Filesystem (workspace sandbox)               │
└──────────────────────────────────────────────────┘
```

## Quick Start

### Install

```bash
pip install mcp-server-agentic-toolkit
```

### Configure Claude Desktop

Add to your Claude Desktop MCP config (`~/.claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "agentic-toolkit": {
      "command": "python",
      "args": ["-m", "mcp_agentic_toolkit"]
    }
  }
}
```

On first run, the server auto-creates `~/.agentic-toolkit/` with default configuration.

### Verify

```bash
# Test with MCP Inspector
npx @modelcontextprotocol/inspector python -m mcp_agentic_toolkit
```

## Tools (17)

### Memory Tools

| Tool | Description |
|------|-------------|
| `memorize(content, importance, tags)` | Save information to long-term memory |
| `recall(query, top_k)` | Semantic search across stored memories |
| `forget(memory_id)` | Delete a specific memory |
| `memory_stats()` | Get memory store statistics |

### Browser Tools

| Tool | Description |
|------|-------------|
| `browse(url)` | Fetch and extract readable content from a URL |
| `screenshot(url)` | Take a screenshot (returns base64 PNG) |
| `search(query, engine)` | Search the web (DuckDuckGo) |

### Execution Tools

| Tool | Description |
|------|-------------|
| `run_code(code, language)` | Execute code in an isolated Docker sandbox |
| `run_command(command)` | Run a shell command in the workspace |
| `read_file(path)` | Read a file from the workspace |
| `write_file(path, content)` | Write content to a workspace file |
| `git_status()` | Check workspace Git status |
| `list_files(path)` | List files in a workspace directory |

### Scheduler Tools

| Tool | Description |
|------|-------------|
| `schedule_task(name, cron, tool_name, arguments)` | Schedule a recurring task |
| `list_tasks()` | List all scheduled tasks |
| `cancel_task(task_id)` | Cancel a scheduled task |
| `run_task_now(task_id)` | Trigger a task immediately |

## Resources (2)

| Resource | Description |
|----------|-------------|
| `memory://short-term` | Recent 10 memories as JSON |
| `memory://stats` | Memory store statistics |

## Prompts (3)

| Prompt | Description |
|--------|-------------|
| `researcher(topic)` | Research mode: search, browse, memorize, report |
| `coder(task)` | Code mode: write, test, iterate in sandbox |
| `assistant(task)` | General assistant with all capabilities |

## Preset Workflows

The `examples/` directory contains YAML workflow templates:

- **Research Assistant** — auto search, read, memorize, and compile reports
- **Code Reviewer** — write code, run tests, commit with Git
- **News Analyzer** — browse news, summarize, schedule daily digests

## Configuration

Default config location: `~/.agentic-toolkit/config.yaml`

```yaml
memory:
  db_path: "~/.agentic-toolkit/chromadb"
  embedding_model: "all-MiniLM-L6-v2"
  max_memories: 10000

workspace:
  base_dir: "~/.agentic-toolkit/workspace"
  docker_image: "python:3.12-slim"
  timeout_seconds: 30
  max_output_bytes: 10240

browser:
  headless: true
  timeout_ms: 30000
  search_engine: "duckduckgo"

scheduler:
  db_path: "~/.agentic-toolkit/tasks.db"
```

## Development

```bash
# Clone and install
git clone https://github.com/EDY2026/mcp-server-agentic-toolkit.git
cd mcp-server-agentic-toolkit
pip install -e .

# Run tests
pytest tests/ -v

# Run server
python -m mcp_agentic_toolkit
```

## License

[MIT](LICENSE)
