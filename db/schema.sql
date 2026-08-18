-- ProjectPilot schema for CockroachDB
-- Requires CockroachDB v23.2+ (VECTOR type / pgvector support)

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name STRING NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TYPE IF NOT EXISTS memory_type AS ENUM (
    'BUG', 'INCIDENT', 'DECISION', 'SOLUTION', 'LESSON', 'ARCHITECTURE'
);

CREATE TABLE IF NOT EXISTS memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    type memory_type NOT NULL,
    title STRING NOT NULL,
    description STRING NOT NULL,
    solution STRING,
    outcome STRING,
    content STRING NOT NULL,             -- concatenated text used to build the embedding
    embedding VECTOR(1536) NOT NULL,      -- Titan Embeddings G1 - Text dimension
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- CockroachDB distributed vector index (C-SPANN) for fast ANN search
CREATE VECTOR INDEX IF NOT EXISTS memories_embedding_idx
    ON memories (embedding)
    WITH (metric = 'cosine');

CREATE TABLE IF NOT EXISTS chat_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    role STRING NOT NULL,                 -- 'user' | 'assistant'
    message STRING NOT NULL,
    used_memory_ids UUID[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO projects (id, name)
VALUES ('00000000-0000-0000-0000-000000000001', 'ProjectPilot Demo')
ON CONFLICT (id) DO NOTHING;
