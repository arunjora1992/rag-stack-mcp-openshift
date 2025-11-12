import os
from typing import List
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

from .schemas import IngestResponse, QueryRequest, QueryResponse, SourceChunk
from . import vectorstore as vs
from .llm import embed_texts, embedding_dim, generate_answer
from .ingest import chunk_file

UPLOAD_DIR = "/app/uploads"
DEFAULT_COLLECTION = os.getenv("DEFAULT_COLLECTION", "docs")

app = FastAPI(title="RAG API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/ingest", response_model=IngestResponse)
async def ingest(files: List[UploadFile] = File(...), collection: str = Form(DEFAULT_COLLECTION)):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    all_payloads = []
    filenames = []
    for uf in files:
        filename = uf.filename
        path = os.path.join(UPLOAD_DIR, filename)
        with open(path, "wb") as f:
            f.write(await uf.read())
        filenames.append(filename)
        payloads = chunk_file(path, filename)
        all_payloads.extend(payloads)

    dim = await embedding_dim()
    vs.ensure_collection(collection, dim)

    texts = [p["text"] for p in all_payloads]
    embeddings = await embed_texts(texts)

    batch = 128
    total = 0
    for i in range(0, len(all_payloads), batch):
        chunk_emb = embeddings[i:i+batch]
        chunk_payloads = all_payloads[i:i+batch]
        total += vs.upsert_chunks(collection, chunk_emb, chunk_payloads)

    return IngestResponse(collection=collection, files=filenames, chunks_indexed=total, dim=dim)

@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    collection = req.collection or DEFAULT_COLLECTION
    dim = await embedding_dim()
    vs.ensure_collection(collection, dim)

    qvec = (await embed_texts([req.question]))[0]
    hits = vs.search(collection, qvec, top_k=req.top_k)

    context_parts = []
    used = 0
    sources = []
    for h in hits:
        text = h.get("text", "")
        if not text:
            continue
        if used + len(text) > req.max_context_chars:
            break
        used += len(text)
        context_parts.append(f"[source={h.get('source')} page={h.get('page')}]\n{text}")
        sources.append(SourceChunk(
            source=h.get("source"),
            page=h.get("page"),
            score=float(h.get("score", 0.0)),
            text=text[:500]
        ))
    context = "\n\n".join(context_parts) if context_parts else ""
    answer = await generate_answer(req.question, context)
    return QueryResponse(answer=answer, sources=sources)
