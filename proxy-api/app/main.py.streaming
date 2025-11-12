from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse
import aiohttp
import asyncio
import json
import os
import logging

app = FastAPI(title="RAG Proxy")

# -------------------------
# Environment / Config
# -------------------------
OLLAMA_URL = os.getenv("OLLAMA_UPSTREAM", "http://ollama:11434").rstrip("/")
RAG_API = os.getenv("RAG_API", "http://rag-api:8000/query").rstrip("/")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("rag-proxy")

HTTP_TIMEOUT = aiohttp.ClientTimeout(total=600)

# -------------------------
# Utilities
# -------------------------
async def get_rag_context(question: str) -> str:
    """Call RAG API and extract relevant context."""
    try:
        async with aiohttp.ClientSession(timeout=HTTP_TIMEOUT) as session:
            async with session.post(
                RAG_API,
                json={"question": question},
                headers={"Content-Type": "application/json"},
            ) as resp:
                ctype = resp.headers.get("Content-Type", "")
                text = await resp.text()

                if resp.status != 200:
                    logger.warning(f"[RAG] Non-200 status: {resp.status} | ctype={ctype}")
                    return ""

                try:
                    data = json.loads(text)
                except json.JSONDecodeError:
                    logger.warning(f"[RAG] JSON decode failed | body_preview={text[:300]!r}")
                    return ""

                context = ""
                if data.get("context"):
                    context = data["context"]
                elif data.get("answer"):
                    context = data["answer"]
                elif isinstance(data.get("sources"), list):
                    context = "\n".join(
                        s.get("text", "") for s in data["sources"] if s.get("text")
                    )

                logger.info(f"[RAG] Context length: {len(context)}")
                if DEBUG and context:
                    logger.debug(f"[RAG] Context preview:\n{context[:500]}")
                return context
    except asyncio.TimeoutError:
        logger.warning("[RAG] lookup failed: timeout")
    except Exception as e:
        logger.warning(f"[RAG] lookup failed: {e}")
    return ""


# -------------------------
# Ollama forwarder (with streaming support)
# -------------------------
async def forward_ollama_chat(payload: dict, stream: bool):
    """Forward chat to Ollama and return its response."""
    url = f"{OLLAMA_URL}/api/chat"
    timeout = aiohttp.ClientTimeout(total=None if stream else 600)
    
    # --- STREAMING MODE ---
    if stream:
        async def ollama_stream():
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(url, json=payload) as resp:
                    try:
                        async for chunk in resp.content:
                            if not chunk:
                                continue
                            data = chunk.decode("utf-8").strip()
                            if not data:
                                continue
                            
                            # Ollama sends NDJSON, just forward it
                            try:
                                j = json.loads(data)
                                yield (json.dumps(j) + "\n").encode("utf-8")
                                
                                if j.get("done"):
                                    break
                            except json.JSONDecodeError:
                                logger.debug(f"[OLLAMA] skip bad json: {data!r}")
                                continue
                                
                    except (aiohttp.ClientConnectionError, asyncio.CancelledError) as e:
                        logger.info(f"[OLLAMA] stream interrupted: {type(e).__name__}")
                    except Exception as e:
                        logger.error(f"[OLLAMA] stream error: {e}")
                        error_msg = {"error": str(e), "done": True}
                        yield (json.dumps(error_msg) + "\n").encode("utf-8")
        
        return StreamingResponse(ollama_stream(), media_type="application/x-ndjson")
    
    # --- NON-STREAMING MODE ---
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload) as resp:
            ctype = resp.headers.get("Content-Type", "")
            text = await resp.text()

            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                logger.warning(f"[OLLAMA] JSON decode failed | preview={text[:300]!r}")
                return JSONResponse({"raw": text, "content_type": ctype}, status_code=200)
            return JSONResponse(data)


# -------------------------
# Chat endpoint
# -------------------------
@app.post("/api/chat")
async def chat(request: Request):
    body = await request.json()
    messages = body.get("messages", [])
    stream = body.get("stream", True)  # Default to streaming for OpenWebUI
    model = body.get("model", "mistral:7b")

    if not messages:
        return JSONResponse({"error": "No messages provided"}, status_code=400)

    user_msg = next(
        (m.get("content", "") for m in reversed(messages) if m.get("role") == "user"),
        "",
    )

    context = await get_rag_context(user_msg)

    # ---- Hybrid RAG mode ----
    if context:
        system_msg = {
            "role": "system",
            "content": (
                "You are a helpful and knowledgeable assistant. "
                "Use the following context to answer accurately. "
                "If the context lacks info, you may also use your general knowledge.\n\n"
                f"Context:\n{context}"
            ),
        }
        logger.info(f"[RAG] Injected context into system prompt ({len(context)} chars)")
    else:
        system_msg = {
            "role": "system",
            "content": (
                "You are a helpful and knowledgeable assistant. "
                "Answer the user's question using your general knowledge."
            ),
        }
        logger.warning("[RAG] No context — using general knowledge mode")

    messages.insert(0, system_msg)

    payload = {"model": model, "messages": messages, "stream": stream}
    return await forward_ollama_chat(payload, stream=stream)


# -------------------------
# Other endpoints
# -------------------------
@app.get("/api/tags")
async def tags():
    model = "mistral:7b"
    return {
        "models": [
            {
                "name": model,
                "model": model,
                "modified_at": "2025-01-01T00:00:00Z",
                "details": {
                    "format": "gguf",
                    "family": "llama",
                    "parameter_size": "7B",
                    "quantization_level": "Q4_K_M",
                },
            }
        ]
    }


@app.get("/api/version")
async def version():
    return {
        "version": "rag-proxy-stream-fixed-5.0",
        "ollama_url": OLLAMA_URL,
        "rag_api": RAG_API,
        "debug": DEBUG,
    }


@app.get("/debug/env")
async def debug_env():
    return {"OLLAMA_UPSTREAM": OLLAMA_URL, "RAG_API": RAG_API, "DEBUG": DEBUG}


@app.post("/debug/context")
async def debug_context(request: Request):
    body = await request.json()
    q = body.get("question", "")
    ctx = await get_rag_context(q)
    return {"question": q, "context_length": len(ctx), "context_preview": ctx[:1000]}
