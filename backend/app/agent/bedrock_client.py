"""
Amazon Bedrock wrapper: text generation (Claude via Bedrock) and embeddings
(Titan Embeddings) used to build/query CockroachDB's VECTOR column.
"""
import json
import boto3

from app.config import (
    AWS_REGION,
    AWS_ACCESS_KEY_ID,
    AWS_SECRET_ACCESS_KEY,
    BEDROCK_TEXT_MODEL_ID,
    BEDROCK_EMBEDDING_MODEL_ID,
)

_kwargs = {"region_name": AWS_REGION}
if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
    _kwargs.update(
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    )

_bedrock = boto3.client("bedrock-runtime", **_kwargs)


def embed_text(text: str) -> list[float]:
    body = json.dumps({"inputText": text[:8000]})
    resp = _bedrock.invoke_model(
        modelId=BEDROCK_EMBEDDING_MODEL_ID,
        body=body,
        contentType="application/json",
        accept="application/json",
    )
    payload = json.loads(resp["body"].read())
    return payload["embedding"]


def generate_answer(system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
    body = json.dumps(
        {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
    )
    resp = _bedrock.invoke_model(
        modelId=BEDROCK_TEXT_MODEL_ID,
        body=body,
        contentType="application/json",
        accept="application/json",
    )
    payload = json.loads(resp["body"].read())
    return "".join(block.get("text", "") for block in payload.get("content", []))
