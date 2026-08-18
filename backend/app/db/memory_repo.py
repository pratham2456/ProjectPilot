"""
Structured access to the `memories` table in CockroachDB, including the
distributed vector index similarity search. This is CockroachDB Tool #1:
direct SQL / vector search.
"""
import json
from typing import Optional
from app.db.connection import get_cursor
from app.config import DEFAULT_PROJECT_ID, TOP_K_MEMORIES, SIMILARITY_THRESHOLD


def insert_memory(
    type_: str,
    title: str,
    description: str,
    solution: Optional[str],
    outcome: Optional[str],
    content: str,
    embedding: list[float],
    project_id: str = DEFAULT_PROJECT_ID,
) -> dict:
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO memories
                (project_id, type, title, description, solution, outcome, content, embedding)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, project_id, type, title, description, solution,
                      outcome, content, created_at, updated_at
            """,
            (project_id, type_, title, description, solution, outcome, content,
             json.dumps(embedding)),
        )
        return cur.fetchone()


def list_memories(project_id: str = DEFAULT_PROJECT_ID) -> list[dict]:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, project_id, type, title, description, solution,
                   outcome, content, created_at, updated_at
            FROM memories
            WHERE project_id = %s
            ORDER BY created_at DESC
            """,
            (project_id,),
        )
        return cur.fetchall()


def search_similar_memories(
    embedding: list[float],
    project_id: str = DEFAULT_PROJECT_ID,
    top_k: int = TOP_K_MEMORIES,
    threshold: float = SIMILARITY_THRESHOLD,
) -> list[dict]:
    """
    Uses CockroachDB's native VECTOR type + distributed vector index
    (C-SPANN) via the cosine-distance operator `<->`.
    Cosine similarity = 1 - cosine distance.
    """
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, project_id, type, title, description, solution,
                   outcome, content, created_at, updated_at,
                   1 - (embedding <-> %s) AS similarity
            FROM memories
            WHERE project_id = %s
            ORDER BY embedding <-> %s
            LIMIT %s
            """,
            (json.dumps(embedding), project_id, json.dumps(embedding), top_k),
        )
        rows = cur.fetchall()
        return [r for r in rows if r["similarity"] >= threshold]


def update_outcome(memory_id: str, outcome: str) -> Optional[dict]:
    with get_cursor() as cur:
        cur.execute(
            """
            UPDATE memories
            SET outcome = %s, updated_at = now()
            WHERE id = %s
            RETURNING id, project_id, type, title, description, solution,
                      outcome, content, created_at, updated_at
            """,
            (outcome, memory_id),
        )
        return cur.fetchone()


def memory_counts(project_id: str = DEFAULT_PROJECT_ID) -> dict:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT type, count(*) AS n
            FROM memories
            WHERE project_id = %s
            GROUP BY type
            """,
            (project_id,),
        )
        rows = cur.fetchall()
        counts = {r["type"]: r["n"] for r in rows}
        counts["TOTAL"] = sum(counts.values())
        return counts
