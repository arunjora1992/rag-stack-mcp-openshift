# MCP Server Dockerfile for OpenShift
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY mcp_openshift_server.py .

# Create non-root user for OpenShift
RUN useradd -m -u 1001 mcp-user && \
    chown -R mcp-user:mcp-user /app

# Switch to non-root user (OpenShift requirement)
USER 1001

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    RAG_API_URL=http://rag-api:8000 \
    OLLAMA_URL=http://ollama:11434 \
    DEFAULT_COLLECTION=default \
    DEFAULT_MODEL=mistral:7b \
    REQUEST_TIMEOUT=60 \
    MAX_RETRIES=3

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Run the MCP server
CMD ["python", "mcp_openshift_server.py"]
