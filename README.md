# Dockerized RAG (Always-RAG via Open WebUI) — Ollama + Qdrant + FastAPI

## What this is
A complete Retrieval-Augmented Generation stack:
- **Open WebUI** (frontend) → points to **rag-proxy**
- **rag-proxy** → mimics Ollama API and ALWAYS injects RAG context
- **rag-api** (FastAPI) → CSV/PDF ingest + Qdrant search + generation via Ollama
- **Ollama** → LLM + embeddings
- **Qdrant** → Vector DB

## Quickstart
```bash
docker compose up -d --build

# Pull models into Ollama (one-time)
docker exec -it ollama ollama pull mistral:7b
docker exec -it ollama ollama pull nomic-embed-text
```

Open:
- WebUI: http://localhost:3000
- RAG API docs: http://localhost:8000/docs
- Qdrant dashboard: http://localhost:6333/dashboard
- Proxy (Ollama-like): http://localhost:11435/api/tags

## Using it
1. Go to **RAG API docs** → `POST /ingest` → upload CSV/PDF (optional `collection`).
2. Use Open WebUI as normal. Every prompt is routed through RAG automatically.

## Switch between ALWAYS-RAG and normal Ollama
- ALWAYS-RAG (default): `open-webui` env `OLLAMA_BASE_URL=http://rag-proxy:11434`
- Normal Ollama: change to `http://ollama:11434` and `docker compose up -d`

## Notes
- Upload dir is `rag-api/app/uploads` (mounted).
- Tune chunking with `MAX_CHARS` and `OVERLAP` envs.
- Create isolated corpora using the `collection` field.

## Security
- Protect WebUI and rag-api behind a reverse proxy with auth (Keycloak OIDC).
- Restrict CORS and upload sizes; consider ClamAV.

## for docker gpu integration
- dnf config-manager --add-repo https://developer.download.nvidia.com/compute/cuda/repos/rhel9/x86_64/cuda-rhel9.repo
- yum install -y nvidia-container-toolkit
- sudo nvidia-ctk runtime configure --runtime=docker
- sudo systemctl restart docker
- docker ps
- docker compose up -d --build
- docker exec -it rag-stack-ollama-1 nvidia-smi

# rag-stack-mcp-openshift
# rag-stack-mcp-openshift
