"""Tests for the Workspace module."""

from mcp_agentic_toolkit.core.workspace import WorkspaceManager


def test_write_and_read_file(tmp_path):
    workspace = WorkspaceManager(base_dir=str(tmp_path))

    write_result = workspace.write_file("notes/info.txt", "hello workspace")
    read_result = workspace.read_file("notes/info.txt")

    assert write_result["success"] is True
    assert read_result["success"] is True
    assert read_result["content"] == "hello workspace"


def test_path_traversal_blocked(tmp_path):
    workspace = WorkspaceManager(base_dir=str(tmp_path))

    write_result = workspace.write_file("../outside.txt", "blocked")
    read_result = workspace.read_file("../outside.txt")
    list_result = workspace.list_files("..")

    assert write_result["success"] is False
    assert read_result["success"] is False
    assert list_result["success"] is False
    assert write_result["error"] == "Path traversal detected"


def test_read_directory_returns_error(tmp_path):
    workspace = WorkspaceManager(base_dir=str(tmp_path))
    workspace.write_file("folder/file.txt", "x")

    result = workspace.read_file("folder")

    assert result["success"] is False
    assert result["error"] == "Not a file: folder"


def test_empty_command_rejected(tmp_path):
    workspace = WorkspaceManager(base_dir=str(tmp_path))

    result = workspace.run_command("   ")

    assert result["success"] is False
    assert result["exit_code"] == -1
    assert result["stderr"] == "Command cannot be empty"
