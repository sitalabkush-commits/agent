"""RAG box — chunk, embed (Bedrock Titan), store, search.

The user's files are uploaded to S3 under users/<sub>/rag/... . We chunk them,
embed via Amazon Titan Embeddings (Bedrock), store in DynamoDB keyed by
USER#<sub> / RAG#<doc>#CHUNK#<n>, and answer questions with sources.

Every vector is scoped to the user's sub so a user can never search another
user's data.
"""
from __future__ import annotations

import json
import math
import os
from typing import Any

import boto3

from common import config, db

_CHUNK_SIZE = 800          # characters per chunk
_CHUNK_OVERLAP = 120
_TOP_K = 5

_bedrock = None
_s3 = None


def _bedrock_client():
    global _bedrock
    if _bedrock is None:
        _bedrock = boto3.client("bedrock-runtime", region_name=config.region())
    return _bedrock


def _s3_client():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3", region_name=config.region())
    return _s3


def embed(text: str) -> list[float]:
    """Call Amazon Titan Text Embeddings v2 via Bedrock."""
    resp = _bedrock_client().invoke_model(
        modelId="amazon.titan-embed-text-v2:0",
        body=json.dumps({"inputText": text[:8000]}),
        contentType="application/json",
        accept="application/json",
    )
    data = json.loads(resp["body"].read())
    return data["embedding"]


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def chunk_text(text: str) -> list[str]:
    """Simple, deterministic chunker with overlap."""
    text = (text or "").strip()
    if not text:
        return []
    chunks = []
    i = 0
    while i < len(text):
        end = min(i + _CHUNK_SIZE, len(text))
        chunks.append(text[i:end])
        if end == len(text):
            break
        i = end - _CHUNK_OVERLAP
    return chunks


def ingest_s3_object(user_sub: str, s3_key: str, doc_id: str, source_name: str) -> dict[str, Any]:
    """Download the object, chunk it, embed each chunk, store in DB."""
    obj = _s3_client().get_object(Bucket=config.bucket_name(), Key=s3_key)
    raw = obj["Body"].read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="ignore")

    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("document is empty after chunking")

    vectors = []
    for idx, chunk in enumerate(chunks):
        vec = embed(chunk)
        vectors.append(vec)
        db.put_rag_chunk(user_sub, doc_id, idx, chunk, vec, source_name)

    db.put_rag_meta(
        user_sub,
        doc_id,
        {
            "source_name": source_name,
            "s3_key": s3_key,
            "chunk_count": len(chunks),
            "created_at": int(__import__("time").time()),
        },
    )
    return {"doc_id": doc_id, "chunk_count": len(chunks), "source_name": source_name}


def search(user_sub: str, query: str, top_k: int = _TOP_K) -> list[dict]:
    """Return top-k chunks with scores and sources. Scoped to user."""
    qvec = embed(query)
    chunks = db.list_rag_chunks(user_sub)
    scored = []
    for c in chunks:
        vec = c.get("vector") or []
        score = _cosine(qvec, vec)
        scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, c in scored[:top_k]:
        results.append(
            {
                "doc_id": c.get("doc_id"),
                "source": c.get("source"),
                "chunk_index": c.get("chunk_index"),
                "text": c.get("text", "")[:1000],
                "score": round(float(score), 4),
            }
        )
    return results
