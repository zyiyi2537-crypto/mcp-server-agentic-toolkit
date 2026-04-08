"""Workspace manager: file sandbox + Git integration + Docker code execution."""

import subprocess
import uuid
from pathlib import Path

import docker


class WorkspaceManager:
    """Manages an isolated workspace directory for file operations and code execution."""

    def __init__(
        self,
        base_dir: str,
        docker_image: str = "python:3.12-slim",
        timeout_seconds: int = 30,
        max_output_bytes: int = 10240,
    ):
        self.base_dir = str(Path(base_dir).expanduser())
        Path(self.base_dir).mkdir(parents=True, exist_ok=True)
        self.docker_image = docker_image
        self.timeout_seconds = timeout_seconds
        self.max_output_bytes = max_output_bytes
        self._docker_client = None

    def _get_docker_client(self):
        if self._docker_client is None:
            self._docker_client = docker.from_env()
        return self._docker_client

    def _get_session_dir(self, session_id: str | None = None) -> Path:
        sid = session_id or "default"
        session_dir = Path(self.base_dir) / sid
        session_dir.mkdir(parents=True, exist_ok=True)
        return session_dir

    def _resolve_in_session(self, session_dir: Path, path: str) -> Path | None:
        target = session_dir / path
        try:
            target.resolve().relative_to(session_dir.resolve())
        except ValueError:
            return None
        return target

    def read_file(self, path: str, session_id: str | None = None) -> dict:
        """Read a file from the workspace."""
        session_dir = self._get_session_dir(session_id)
        file_path = self._resolve_in_session(session_dir, path)
        if file_path is None:
            return {"error": "Path traversal detected", "success": False}

        if not file_path.exists():
            return {"error": f"File not found: {path}", "success": False}
        if not file_path.is_file():
            return {"error": f"Not a file: {path}", "success": False}

        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            return {"content": content, "path": path, "success": True}
        except OSError as e:
            return {"error": str(e), "success": False}

    def write_file(
        self, path: str, content: str, session_id: str | None = None
    ) -> dict:
        """Write content to a file in the workspace."""
        session_dir = self._get_session_dir(session_id)
        file_path = self._resolve_in_session(session_dir, path)
        if file_path is None:
            return {"error": "Path traversal detected", "success": False}

        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")
            return {
                "path": path,
                "bytes_written": len(content.encode("utf-8")),
                "success": True,
            }
        except OSError as e:
            return {"error": str(e), "success": False}

    def run_code(
        self, code: str, language: str = "python", session_id: str | None = None
    ) -> dict:
        """Execute code in an isolated Docker container."""
        try:
            client = self._get_docker_client()
        except Exception as e:
            return {
                "stdout": "",
                "stderr": f"Docker not available: {e}",
                "exit_code": -1,
                "success": False,
            }

        session_dir = self._get_session_dir(session_id)

        if language == "python":
            cmd = ["python", "-c", code]
        elif language == "javascript":
            cmd = ["node", "-e", code]
        elif language == "bash":
            cmd = ["bash", "-c", code]
        else:
            return {
                "stdout": "",
                "stderr": f"Unsupported language: {language}",
                "exit_code": -1,
                "success": False,
            }

        try:
            result = client.containers.run(
                self.docker_image,
                cmd,
                volumes={str(session_dir): {"bind": "/workspace", "mode": "rw"}},
                working_dir="/workspace",
                network_disabled=True,
                mem_limit="256m",
                remove=True,
                timeout=self.timeout_seconds,
            )
            output = result[: self.max_output_bytes].decode("utf-8", errors="replace")
            return {"stdout": output, "stderr": "", "exit_code": 0, "success": True}
        except docker.errors.ContainerError as e:
            stderr = e.stderr[: self.max_output_bytes].decode("utf-8", errors="replace") if e.stderr else str(e)
            return {"stdout": "", "stderr": stderr, "exit_code": e.exit_status, "success": False}
        except Exception as e:
            return {"stdout": "", "stderr": str(e), "exit_code": -1, "success": False}

    def run_command(self, command: str, session_id: str | None = None) -> dict:
        """Execute a shell command in the workspace directory."""
        session_dir = self._get_session_dir(session_id)
        if not command.strip():
            return {
                "stdout": "",
                "stderr": "Command cannot be empty",
                "exit_code": -1,
                "success": False,
            }

        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=str(session_dir),
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            stdout = result.stdout[: self.max_output_bytes]
            stderr = result.stderr[: self.max_output_bytes]
            return {
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": result.returncode,
                "success": result.returncode == 0,
            }
        except subprocess.TimeoutExpired:
            return {
                "stdout": "",
                "stderr": f"Command timed out after {self.timeout_seconds}s",
                "exit_code": -1,
                "success": False,
            }
        except Exception as e:
            return {"stdout": "", "stderr": str(e), "exit_code": -1, "success": False}

    def git_status(self, session_id: str | None = None) -> dict:
        """Get Git status of the workspace."""
        return self.run_command("git status", session_id)

    def list_files(self, path: str = ".", session_id: str | None = None) -> dict:
        """List files in a workspace directory."""
        session_dir = self._get_session_dir(session_id)
        target_dir = self._resolve_in_session(session_dir, path)
        if target_dir is None:
            return {"error": "Path traversal detected", "success": False}

        if not target_dir.is_dir():
            return {"error": f"Directory not found: {path}", "success": False}

        entries = []
        try:
            for p in sorted(target_dir.iterdir()):
                entries.append(
                    {
                        "name": p.name,
                        "type": "directory" if p.is_dir() else "file",
                        "size": p.stat().st_size if p.is_file() else None,
                    }
                )
            return {"path": path, "entries": entries, "success": True}
        except OSError as e:
            return {"error": str(e), "success": False}
