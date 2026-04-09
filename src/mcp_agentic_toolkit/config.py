"""Configuration management using pydantic-settings + YAML."""

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings
import yaml


class MemoryConfig(BaseSettings):
    db_path: str = Field(default="~/.agentic-toolkit/chromadb")
    embedding_model: str = Field(default="all-MiniLM-L6-v2")
    max_memories: int = Field(default=10000)


class WorkspaceConfig(BaseSettings):
    base_dir: str = Field(default="~/.agentic-toolkit/workspace")
    docker_image: str = Field(default="python:3.12-slim")
    timeout_seconds: int = Field(default=30)
    max_output_bytes: int = Field(default=10240)


class BrowserConfig(BaseSettings):
    headless: bool = Field(default=True)
    timeout_ms: int = Field(default=30000)
    search_engine: str = Field(default="duckduckgo")


class SchedulerConfig(BaseSettings):
    db_path: str = Field(default="~/.agentic-toolkit/tasks.db")


class WeChatConfig(BaseSettings):
    app_id: str = Field(default="")
    app_secret: str = Field(default="")
    template_id: str = Field(default="")
    user_openid: str = Field(default="")


class AppConfig(BaseSettings):
    memory: MemoryConfig = MemoryConfig()
    workspace: WorkspaceConfig = WorkspaceConfig()
    browser: BrowserConfig = BrowserConfig()
    scheduler: SchedulerConfig = SchedulerConfig()
    wechat: WeChatConfig = WeChatConfig()


def load_config(config_path: str | None = None) -> AppConfig:
    """Load configuration from YAML file, falling back to defaults."""
    if config_path is None:
        config_path = str(
            Path(__file__).parent.parent.parent / "config" / "settings.yaml"
        )

    path = Path(config_path)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return AppConfig(**data)

    return AppConfig()
