import os
from dotenv import load_dotenv

load_dotenv()

# --- CockroachDB ---
COCKROACH_DATABASE_URL = os.getenv("COCKROACH_DATABASE_URL", "")
# CockroachDB Managed MCP Server endpoint (used by the agent's memory tools)
COCKROACH_MCP_SERVER_URL = os.getenv("COCKROACH_MCP_SERVER_URL", "")
COCKROACH_MCP_API_KEY = os.getenv("COCKROACH_MCP_API_KEY", "")

# --- AWS Bedrock ---
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
BEDROCK_TEXT_MODEL_ID = os.getenv("BEDROCK_TEXT_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
BEDROCK_EMBEDDING_MODEL_ID = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v1")

DEFAULT_PROJECT_ID = os.getenv("DEFAULT_PROJECT_ID", "00000000-0000-0000-0000-000000000001")

SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.55"))
TOP_K_MEMORIES = int(os.getenv("TOP_K_MEMORIES", "3"))
