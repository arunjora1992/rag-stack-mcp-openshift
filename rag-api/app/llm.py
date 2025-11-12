import os
import httpx
from typing import List

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "mistral:7b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

async def embed_texts(texts: List[str]) -> List[List[float]]:
    url = f"{OLLAMA_URL}/api/embeddings"
    vecs = []
    async with httpx.AsyncClient(timeout=180) as client:
        for t in texts:
            r = await client.post(url, json={"model": EMBEDDING_MODEL, "prompt": t})
            r.raise_for_status()
            data = r.json()
            vecs.append(data["embedding"])
    return vecs

async def embedding_dim() -> int:
    v = await embed_texts(["test"])
    return len(v[0])

async def generate_answer(question: str, context: str) -> str:
    url = f"{OLLAMA_URL}/api/generate"
    system = (
        "You are a helpful assistant. Answer using ONLY the provided context. "
        "If the answer isn't in the context, say you don't know. Provide concise, factual answers."
    )
    prompt = (
        f"<SYSTEM>\n{system}\n</SYSTEM>\n"
        f"<CONTEXT>\n{context}\n</CONTEXT>\n"
        f"<QUESTION>\n{question}\n</QUESTION>\n"
        f"<INSTRUCTIONS>\nCite sources as (source:page) when relevant.\n</INSTRUCTIONS>\n"
    )
    async with httpx.AsyncClient(timeout=None) as client:
        r = await client.post(url, json={
            "model": GENERATION_MODEL,
            "prompt": prompt,
            "stream": False
        })
        r.raise_for_status()
        data = r.json()
        return data.get("response", "")
