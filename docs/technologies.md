# Technology explainer

## CockroachDB Cloud Managed MCP Server
CockroachDB Cloud can expose a cluster as a Model Context Protocol (MCP)
server: a standard interface that lets an AI agent call structured tools
(e.g. `sql_query`, `sql_write`) instead of the application hardcoding every
database interaction. In ProjectPilot, `backend/app/agent/mcp_client.py`
connects to this endpoint using the official `mcp` Python SDK's
streamable-HTTP client, so memory reads/writes can be exercised as
agent-callable tools — this is what makes the memory layer "agentic" rather
than just a database the backend happens to use.

## CockroachDB Distributed Vector Indexing (VECTOR / pgvector support)
CockroachDB supports a native `VECTOR` column type and a distributed vector
index (C-SPANN) for approximate nearest-neighbor search at scale. ProjectPilot
stores a 1536-dimension embedding per memory and queries it with:

```sql
SELECT ..., 1 - (embedding <-> $1) AS similarity
FROM memories
ORDER BY embedding <-> $1
LIMIT 3;
```

`<->` is the cosine-distance operator; CockroachDB's vector index makes this
efficient even as the memory table grows across a distributed cluster —
unlike a single-node vector database, it scales with the rest of your
relational data.

## Amazon Bedrock
Bedrock provides managed access to foundation models without hosting them.
ProjectPilot uses two Bedrock models:
- **Titan Embeddings** (`amazon.titan-embed-text-v1`) to turn memory text and
  incoming questions into vectors for CockroachDB's vector index.
- **Claude** (via Bedrock's `InvokeModel` API) to reason over the retrieved
  project memories together with general software-engineering knowledge and
  produce one coherent, labeled answer.

Using Bedrock (rather than calling a model API directly) keeps credentials
and model governance inside AWS IAM, and satisfies the hackathon's AWS
service requirement.
