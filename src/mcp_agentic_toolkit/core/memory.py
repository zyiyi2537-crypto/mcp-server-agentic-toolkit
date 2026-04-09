"""Memory management with ChromaDB for vector storage and SQLite for metadata."""

import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import chromadb


@dataclass
class MemoryItem:
    """A single memory unit."""

    id: str
    content: str
    metadata: dict = field(default_factory=dict)

    @staticmethod
    def create(
        content: str,
        importance: int = 5,
        tags: list[str] | None = None,
        source: str = "user",
    ) -> "MemoryItem":
        now = datetime.now(timezone.utc).isoformat()
        return MemoryItem(
            id=str(uuid.uuid4()),
            content=content,
            metadata={
                "importance": importance,
                "tags": json.dumps(tags or [], ensure_ascii=False),
                "source": source,
                "created_at": now,
                "access_count": 0,
                "last_accessed": now,
            },
        )


class MemoryManager:
    """Manages long-term memory using ChromaDB + SQLite."""

    def __init__(self, db_path: str, collection_name: str = "memories"):
        self._db_path = str(Path(db_path).expanduser())
        Path(self._db_path).mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=self._db_path)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        self._meta_db_path = str(Path(self._db_path) / "metadata.db")
        self._init_metadata_db()

    def _init_metadata_db(self):
        """Initialize SQLite for metadata storage."""
        conn = sqlite3.connect(self._meta_db_path)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                importance INTEGER DEFAULT 5,
                tags TEXT DEFAULT '[]',
                source TEXT DEFAULT 'user',
                created_at TEXT,
                access_count INTEGER DEFAULT 0,
                last_accessed TEXT
            )
            """
        )
        conn.commit()
        conn.close()

    def add(
        self,
        content: str,
        importance: int = 5,
        tags: list[str] | None = None,
        source: str = "user",
    ) -> str:
        """Add a memory item, returns memory ID."""
        item = MemoryItem.create(content, importance, tags, source)

        self.collection.add(
            ids=[item.id],
            documents=[content],
            metadatas=[{"importance": importance}],
        )

        conn = sqlite3.connect(self._meta_db_path)
        conn.execute(
            "INSERT INTO memories (id, importance, tags, source, created_at, access_count, last_accessed) VALUES (?, ?, ?, ?, ?, 0, ?)",
            (
                item.id,
                importance,
                json.dumps(tags or [], ensure_ascii=False),
                source,
                item.metadata["created_at"],
                item.metadata["created_at"],
            ),
        )
        conn.commit()
        conn.close()

        return item.id

    def search(
        self, query: str, top_k: int = 5, min_importance: int = 0
    ) -> list[dict]:
        """Search memories by semantic similarity."""
        if self.collection.count() == 0:
            return []

        results = self.collection.query(query_texts=[query], n_results=min(top_k, self.collection.count()))

        if not results["ids"] or not results["ids"][0]:
            return []

        conn = sqlite3.connect(self._meta_db_path)
        memories = []
        for i, mem_id in enumerate(results["ids"][0]):
            cursor = conn.execute(
                "SELECT importance, tags, source, created_at, access_count, last_accessed FROM memories WHERE id = ?",
                (mem_id,),
            )
            row = cursor.fetchone()
            if row and row[0] >= min_importance:
                # Update access count
                conn.execute(
                    "UPDATE memories SET access_count = access_count + 1, last_accessed = ? WHERE id = ?",
                    (datetime.now(timezone.utc).isoformat(), mem_id),
                )
                memories.append(
                    {
                        "id": mem_id,
                        "content": results["documents"][0][i],
                        "importance": row[0],
                        "tags": json.loads(row[1]),
                        "source": row[2],
                        "created_at": row[3],
                        "access_count": row[4] + 1,
                        "last_accessed": datetime.now(timezone.utc).isoformat(),
                        "distance": results["distances"][0][i]
                        if results.get("distances")
                        else None,
                    }
                )
        conn.commit()
        conn.close()

        return memories

    def delete(self, memory_id: str) -> bool:
        """Delete a specific memory by ID."""
        try:
            self.collection.delete(ids=[memory_id])
            conn = sqlite3.connect(self._meta_db_path)
            cursor = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            conn.commit()
            deleted = cursor.rowcount > 0
            conn.close()
            return deleted
        except Exception:
            return False

    def get_stats(self) -> dict:
        """Get memory store statistics."""
        total = self.collection.count()
        conn = sqlite3.connect(self._meta_db_path)

        cursor = conn.execute("SELECT AVG(importance), MIN(importance), MAX(importance) FROM memories")
        row = cursor.fetchone()
        importance_stats = {
            "avg": round(row[0], 2) if row[0] else 0,
            "min": row[1] or 0,
            "max": row[2] or 0,
        }

        cursor = conn.execute("SELECT tags FROM memories")
        tag_counts: dict[str, int] = {}
        for r in cursor.fetchall():
            for tag in json.loads(r[0]):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        cursor = conn.execute("SELECT source, COUNT(*) FROM memories GROUP BY source")
        source_counts = {r[0]: r[1] for r in cursor.fetchall()}

        conn.close()

        return {
            "total_memories": total,
            "importance": importance_stats,
            "tags": tag_counts,
            "sources": source_counts,
        }

    def export_to_markdown(
        self,
        min_importance: int = 0,
        tag_filter: str | None = None,
        limit: int = 0,
    ) -> str:
        """Export memories as a Markdown document."""
        conn = sqlite3.connect(self._meta_db_path)
        cursor = conn.execute(
            "SELECT id, importance, tags, source, created_at, access_count, last_accessed "
            "FROM memories WHERE importance >= ? ORDER BY created_at DESC",
            (min_importance,),
        )
        rows = cursor.fetchall()
        conn.close()

        memories = []
        for row in rows:
            tags = json.loads(row[2])
            if tag_filter and tag_filter not in tags:
                continue
            try:
                result = self.collection.get(ids=[row[0]])
                content = result["documents"][0] if result["documents"] else "[unavailable]"
            except Exception:
                content = "[unavailable]"
            memories.append({
                "id": row[0],
                "content": content,
                "importance": row[1],
                "tags": tags,
                "source": row[3],
                "created_at": row[4],
                "access_count": row[5],
                "last_accessed": row[6],
            })

        if limit > 0:
            memories = memories[:limit]

        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            f"# Memory Export",
            "",
            f"> Exported: {now}  ",
            f"> Total: {len(memories)} memories",
            "",
            "---",
            "",
        ]

        for i, m in enumerate(memories, 1):
            tags_str = ", ".join(f"`{t}`" for t in m["tags"]) if m["tags"] else "_none_"
            lines.extend([
                f"## {i}. {m['content'][:80]}",
                "",
                f"| Field | Value |",
                f"|-------|-------|",
                f"| ID | `{m['id']}` |",
                f"| Importance | {m['importance']}/10 |",
                f"| Tags | {tags_str} |",
                f"| Source | {m['source']} |",
                f"| Created | {m['created_at']} |",
                f"| Access Count | {m['access_count']} |",
                f"| Last Accessed | {m['last_accessed']} |",
                "",
                "**Content:**",
                "",
                m["content"],
                "",
                "---",
                "",
            ])

        return "\n".join(lines)

    def get_recent(self, limit: int = 10) -> list[dict]:
        """Get most recent memories."""
        conn = sqlite3.connect(self._meta_db_path)
        cursor = conn.execute(
            "SELECT id, importance, tags, source, created_at, access_count, last_accessed FROM memories ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        memories = []
        for row in cursor.fetchall():
            # Get content from ChromaDB
            try:
                result = self.collection.get(ids=[row[0]])
                content = result["documents"][0] if result["documents"] else ""
            except Exception:
                content = "[content unavailable]"

            memories.append(
                {
                    "id": row[0],
                    "content": content,
                    "importance": row[1],
                    "tags": json.loads(row[2]),
                    "source": row[3],
                    "created_at": row[4],
                    "access_count": row[5],
                    "last_accessed": row[6],
                }
            )
        conn.close()
        return memories
