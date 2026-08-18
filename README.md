# ProjectPilot

**An agentic AI engineering assistant with persistent, project-specific memory.**

Built for the CockroachDB × AWS Hackathon.

ProjectPilot combines Amazon Bedrock's general AI reasoning with a persistent
memory layer in CockroachDB. It remembers your project's bugs, incidents,
decisions, solutions, and lessons — and retrieves them semantically (via
CockroachDB's distributed vector index) whenever a new question looks
related, so your team stops re-solving the same problems.

## Why this matters

Software teams solve the same problems repeatedly because the reasoning
behind past bugs, incidents, and decisions is scattered across Slack, issue
trackers, and people's memory. ProjectPilot gives that knowledge a permanent,
searchable home, and puts an AI agent in front of it.

## The killer demo

1. Tell ProjectPilot: *"We previously had a slow users API because the query
   filtering by user_id did not have an index. Adding the index reduced
   response time from 3.2 seconds to 40 milliseconds."* → it's embedded via
   Bedrock and stored in CockroachDB.
2. Start a fresh chat and ask: *"Our users API is suddenly very slow. What
   should I investigate?"*
3. Watch the Agent Activity trace: question analyzed → CockroachDB vector
   search → memory found (with similarity %) → Bedrock reasoning → the
   answer explicitly cites the past incident **and** adds general advice
   (connection-pool exhaustion, external latency, etc.).

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the full diagram.

```
Frontend (static HTML/JS)
   ↓
Backend API (FastAPI)
   ↓
Agent Orchestrator
   ↓
Amazon Bedrock (Claude for reasoning, Titan for embeddings)
   ↓
CockroachDB Managed MCP Server  +  Direct SQL / native VECTOR search
   ↓
CockroachDB Cloud
   ├── Structured project memory (memories table)
   └── Distributed vector index (C-SPANN) over embeddings
```

### CockroachDB — used in two meaningfully different ways
1. **Direct SQL + native `VECTOR` type / distributed vector index** for
   semantic similarity search (`ORDER BY embedding <-> $1`) — see
   `backend/app/db/memory_repo.py`.
2. **CockroachDB Cloud Managed MCP Server** — the same cluster's data is also
   exposed as callable agent tools over MCP — see
   `backend/app/agent/mcp_client.py`.

### Amazon Bedrock
- `amazon.titan-embed-text-v1` — embeddings for both stored memories and
  incoming questions.
- Claude on Bedrock (`anthropic.claude-3-5-sonnet-...`) — combines retrieved
  project memory with general engineering knowledge into one answer.

## Project structure

```
projectpilot/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── orchestrator.py      # core agent workflow
│   │   │   ├── bedrock_client.py    # Bedrock text + embeddings
│   │   │   └── mcp_client.py        # CockroachDB Managed MCP Server
│   │   ├── db/
│   │   │   ├── connection.py        # CockroachDB connection pool
│   │   │   └── memory_repo.py       # SQL + vector search
│   │   ├── models/schemas.py        # Pydantic request/response models
│   │   ├── routes/api.py            # FastAPI routes
│   │   ├── config.py
│   │   └── main.py
│   ├── seed.py                      # loads 12 demo memories
│   └── requirements.txt
├── db/schema.sql                    # CockroachDB schema + vector index
├── frontend/                        # plain HTML/CSS/JS, no build step
├── docs/architecture.md
├── .env.example
└── LICENSE
```

## Setup

### 1. CockroachDB Cloud
1. Create a free CockroachDB Cloud Serverless cluster.
2. Grab the connection string (Connect → General connection string) →
   `COCKROACH_DATABASE_URL`.
3. Enable/copy the Managed MCP Server endpoint (Connect → MCP Server) →
   `COCKROACH_MCP_SERVER_URL` and API key.
4. Run the schema:
   ```bash
   psql "$COCKROACH_DATABASE_URL" -f db/schema.sql
   ```

### 2. AWS Bedrock
1. In the AWS Console, enable model access for Titan Embeddings and a
   Claude model in Bedrock (Model access page), in your chosen region.
2. Create an IAM user/role with `bedrock:InvokeModel` permission and put the
   credentials in `.env`.

### 3. Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env   # then fill in real values
python seed.py                # loads 12 demo memories (uses Bedrock + CockroachDB)
uvicorn app.main:app --reload --port 8000
```

The frontend is plain static HTML/JS served by FastAPI itself — open
`http://localhost:8000` and you're done. No `npm install` required.

### 4. Try the killer demo
1. Go to **AI Agent**, tell it about the users-API/index story above.
   (Or just rely on the seeded memory — it's already in there.)
2. Ask: *"Our users API is suddenly very slow. What should I investigate?"*
3. Watch the trace panel and the "Memories Used" card show the retrieved
   memory with its similarity score, then read the hybrid answer.
4. Go to **Search Memory** and try *"database index performance issue"* to
   see ranked similarity results directly.

## Environment variables

See [`.env.example`](.env.example). Never commit real credentials — the
`.env` file is gitignored.

## Deployment notes

- Backend: any container platform (AWS App Runner / ECS Fargate / Fly.io /
  Render) — it's a single FastAPI process serving both API and static
  frontend.
- Database: CockroachDB Cloud (already managed/serverless).
- Secrets: pass as environment variables in your platform of choice; never
  bake into the image.

## License

MIT — see [`LICENSE`](LICENSE).
