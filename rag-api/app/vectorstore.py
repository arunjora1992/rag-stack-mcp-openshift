import os
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct

QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
DEFAULT_COLLECTION = os.getenv("DEFAULT_COLLECTION", "docs")

_client = QdrantClient(url=QDRANT_URL)

def ensure_collection(name: str, vector_size: int) -> None:
    existing = [c.name for c in _client.get_collections().collections]
    if name not in existing:
        _client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )

def upsert_chunks(collection: str, embeddings: List[List[float]], payloads: List[Dict[str, Any]]) -> int:
    points = [
        PointStruct(id=payloads[i].get("id"), vector=embeddings[i], payload=payloads[i])
        for i in range(len(embeddings))
    ]
    _client.upsert(collection_name=collection, points=points)
    return len(points)

def search(collection: str, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
    res = _client.search(collection_name=collection, query_vector=query_vector, limit=top_k)
    out = []
    for r in res:
        p = r.payload or {}
        p["score"] = float(r.score)
        out.append(p)
    return out
