"""Tests for the Memory module."""

import shutil
import tempfile
from pathlib import Path

import pytest

from mcp_agentic_toolkit.core.memory import MemoryManager


@pytest.fixture
def memory(tmp_path):
    """Create a temporary MemoryManager for testing."""
    db_path = str(tmp_path / "chromadb")
    mgr = MemoryManager(db_path=db_path)
    yield mgr
    # Cleanup
    shutil.rmtree(db_path, ignore_errors=True)


def test_add_and_recall(memory):
    """Test adding a memory and recalling it."""
    mem_id = memory.add("Python is a programming language", importance=8, tags=["tech"])
    assert mem_id is not None
    assert len(mem_id) > 0

    results = memory.search("programming language", top_k=1)
    assert len(results) == 1
    assert results[0]["id"] == mem_id
    assert "Python" in results[0]["content"]
    assert results[0]["importance"] == 8
    assert "tech" in results[0]["tags"]


def test_recall_empty(memory):
    """Test recalling from empty memory store."""
    results = memory.search("anything")
    assert results == []


def test_delete(memory):
    """Test deleting a memory."""
    mem_id = memory.add("Temporary info")
    assert memory.delete(mem_id) is True
    assert memory.delete(mem_id) is False  # Already deleted


def test_stats(memory):
    """Test memory statistics."""
    memory.add("First memory", importance=3, tags=["test"])
    memory.add("Second memory", importance=7, tags=["test", "important"])
    memory.add("Third memory", importance=5, tags=["other"])

    stats = memory.get_stats()
    assert stats["total_memories"] == 3
    assert stats["importance"]["avg"] == 5.0
    assert stats["tags"]["test"] == 2
    assert stats["tags"]["important"] == 1


def test_get_recent(memory):
    """Test getting recent memories."""
    for i in range(15):
        memory.add(f"Memory {i}")

    recent = memory.get_recent(limit=5)
    assert len(recent) == 5
    assert recent[0]["content"] == "Memory 14"  # Most recent first


def test_search_with_min_importance(memory):
    """Test filtering by minimum importance."""
    memory.add("Low importance", importance=2)
    memory.add("High importance", importance=9)

    results = memory.search("importance", top_k=10, min_importance=5)
    assert len(results) == 1
    assert results[0]["content"] == "High importance"
