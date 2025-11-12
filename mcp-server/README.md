# MCP Server for OpenShift RAG Stack

This is a Model Context Protocol (MCP) server designed for RAG (Retrieval-Augmented Generation) operations on OpenShift, integrated with Open WebUI.

## Features

### Available Tools

1. **ingest_document** - Upload and process documents (PDF, CSV, TXT, DOCX)
2. **ingest_text** - Ingest raw text directly
3. **search_documents** - Semantic search across documents
4. **rag_query** - Ask questions with full RAG context
5. **list_collections** - View all document collections
6. **get_collection_info** - Get detailed collection statistics
7. **delete_collection** - Remove a collection (with confirmation)
8. **health_check** - Check status of all RAG components

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `RAG_API_URL` | `http://rag-api:8000` | RAG API backend URL |
| `OLLAMA_URL` | `http://ollama:11434` | Ollama LLM service URL |
| `DEFAULT_COLLECTION` | `default` | Default collection name |
| `DEFAULT_MODEL` | `mistral:7b` | Default LLM model |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model |
| `REQUEST_TIMEOUT` | `60` | HTTP request timeout (seconds) |
| `MAX_RETRIES` | `3` | Maximum retry attempts |

## Running Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables (optional)
export RAG_API_URL=http://localhost:8000
export OLLAMA_URL=http://localhost:11434

# Run the server
python mcp_openshift_server.py
```

## Building Docker Image

```bash
# Build
docker build -t mcp-openshift-server:latest .

# Run
docker run -it \
  -e RAG_API_URL=http://rag-api:8000 \
  -e OLLAMA_URL=http://ollama:11434 \
  mcp-openshift-server:latest
```

## OpenShift Deployment

The server is designed to run as a non-root user (UID 1001) to comply with OpenShift security policies.

```bash
# Build in OpenShift
oc new-build --name mcp-server --binary --strategy docker
oc start-build mcp-server --from-dir=. --follow

# Deploy
oc new-app mcp-server \
  -e RAG_API_URL=http://rag-api:8000 \
  -e OLLAMA_URL=http://ollama:11434

# Expose service (if needed)
oc expose svc/mcp-server
```

## Integration with Open WebUI

The MCP server communicates with Open WebUI via the Model Context Protocol, enabling:
- Document ingestion through the chat interface
- Semantic search capabilities
- RAG-enhanced responses
- Collection management

Configure Open WebUI to use this MCP server by adding it to the MCP configuration:

```json
{
  "mcpServers": {
    "rag-openshift": {
      "command": "python",
      "args": ["/app/mcp_openshift_server.py"],
      "env": {
        "RAG_API_URL": "http://rag-api:8000",
        "OLLAMA_URL": "http://ollama:11434"
      }
    }
  }
}
```

## Example Usage

### Using MCP Tools in Open WebUI

1. **Ingest a document:**
```
Use tool: ingest_document
{
  "file_path": "/data/documents/manual.pdf",
  "collection": "technical-docs",
  "metadata": {"source": "product-manual", "version": "2.0"}
}
```

2. **Search for information:**
```
Use tool: search_documents
{
  "query": "How to configure authentication?",
  "collection": "technical-docs",
  "top_k": 5
}
```

3. **Ask a question with RAG:**
```
Use tool: rag_query
{
  "query": "What are the system requirements?",
  "collection": "technical-docs",
  "model": "mistral:7b"
}
```

## Architecture

```
Open WebUI
    ↓ (MCP Protocol)
MCP Server (this component)
    ↓ (HTTP/REST)
RAG API (FastAPI)
    ↓
Ollama (LLM) + Qdrant (Vector DB)
```

## Error Handling

The server includes:
- Automatic retries with exponential backoff
- Comprehensive error logging
- Health checks for all components
- Graceful degradation

## Security

- Runs as non-root user (UID 1001)
- No sensitive data in logs
- Environment-based configuration
- Input validation on all tools

## License

MIT
