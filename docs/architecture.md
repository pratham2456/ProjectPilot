# ProjectPilot Architecture

```mermaid
flowchart TD
    U[Developer] --> FE[Frontend<br/>static HTML/JS]
    FE --> API[Backend API<br/>FastAPI]
    API --> ORCH[Agent Orchestrator]

    ORCH -->|1. embed question| BR_EMBED[Amazon Bedrock<br/>Titan Embeddings]
    ORCH -->|2. vector search| SQL[CockroachDB<br/>Direct SQL + VECTOR index]
    ORCH -->|2b. tool call| MCP[CockroachDB<br/>Managed MCP Server]
    ORCH -->|3. reasoning with<br/>memory + question| BR_CHAT[Amazon Bedrock<br/>Claude on Bedrock]

    SQL --> CRDB[(CockroachDB Cloud<br/>memories table<br/>distributed vector index)]
    MCP --> CRDB

    BR_CHAT -->|final answer| ORCH
    ORCH -->|answer + trace + memories used| API
    API --> FE
```

## Two CockroachDB integration paths (hackathon requirement: 2+ tools)

1. **Direct SQL + native VECTOR search** (`backend/app/db/memory_repo.py`) —
   the agent issues `ORDER BY embedding <-> $1` queries against CockroachDB's
   distributed vector index (C-SPANN) to retrieve the most semantically
   similar project memories in real time.

2. **CockroachDB Managed MCP Server** (`backend/app/agent/mcp_client.py`) —
   the same cluster is also exposed as a set of callable tools over the
   Model Context Protocol, so the agent orchestration layer can invoke
   `sql_query` / `sql_write` as agent tool calls (rather than hardcoded
   application code), which is how an LLM-driven agent decides at runtime
   whether to read or write project memory.

## Amazon Bedrock usage

- **Titan Embeddings (`amazon.titan-embed-text-v1`)** — turns memory text and
  incoming questions into 1536-dim vectors stored in CockroachDB.
- **Claude on Bedrock** — reasons over the retrieved project memories plus
  general engineering knowledge to produce the final, hybrid answer.
