"""
Connection layer to CockroachDB.

ProjectPilot talks to CockroachDB in two complementary ways, both required
by the hackathon spec ("meaningfully use at least TWO CockroachDB tools"):

1. Direct SQL over psycopg2 (connection pooled) — used for the structured
   CRUD operations on `memories` (insert, list, update outcome) and for
   running the native `VECTOR` similarity search
   (`ORDER BY embedding <-> $1`) against the distributed vector index.

2. CockroachDB Managed MCP Server — the agent orchestrator (see
   agent/mcp_client.py) calls the MCP server's `run_sql` / `search_memory`
   tools so that memory search/storage is exposed as an *agent tool call*
   rather than being hardcoded application logic. This is what lets an LLM
   agent decide, at run time, when to query or write to memory.
"""
import psycopg2
import psycopg2.extras
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager

from app.config import COCKROACH_DATABASE_URL

_pool: SimpleConnectionPool | None = None


def init_pool(minconn=1, maxconn=5):
    global _pool
    if not COCKROACH_DATABASE_URL:
        raise RuntimeError(
            "COCKROACH_DATABASE_URL is not set. Copy .env.example to .env "
            "and set your CockroachDB Cloud connection string."
        )
    if _pool is None:
        _pool = SimpleConnectionPool(minconn, maxconn, dsn=COCKROACH_DATABASE_URL)
    return _pool


@contextmanager
def get_conn():
    pool = init_pool()
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


@contextmanager
def get_cursor(dict_cursor=True):
    with get_conn() as conn:
        cursor_factory = psycopg2.extras.RealDictCursor if dict_cursor else None
        cur = conn.cursor(cursor_factory=cursor_factory)
        try:
            yield cur
        finally:
            cur.close()
