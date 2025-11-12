#!/usr/bin/env python3
"""
MCP Server for RAG Stack - OpenShift Integration
Provides Model Context Protocol interface for document retrieval and RAG operations
Designed for deployment on OpenShift with Open WebUI integration
"""

import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional
from pathlib import Path

import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("rag-mcp-openshift")

# Configuration from environment variables (OpenShift compatible)
RAG_API_URL = os.getenv("RAG_API_URL", "http://rag-api:8000")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
DEFAULT_COLLECTION = os.getenv("DEFAULT_COLLECTION", "default")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "mistral:7b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "60"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))


class RAGMCPServer:
    """MCP Server for RAG operations on OpenShift"""

    def __init__(self):
        self.server = Server("rag-mcp-openshift")
        self.http_client: Optional[httpx.AsyncClient] = None

        # Register handlers
        self.server.list_tools()(self.list_tools)
        self.server.call_tool()(self.call_tool)

        logger.info(f"Initializing RAG MCP Server for OpenShift")
        logger.info(f"RAG API URL: {RAG_API_URL}")
        logger.info(f"Ollama URL: {OLLAMA_URL}")

    async def initialize(self):
        """Initialize HTTP client with retry logic"""
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(REQUEST_TIMEOUT),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )

        # Health check
        try:
            response = await self.http_client.get(f"{RAG_API_URL}/health", timeout=5.0)
            if response.status_code == 200:
                logger.info("RAG API is healthy")
            else:
                logger.warning(f"RAG API health check returned status {response.status_code}")
        except Exception as e:
            logger.warning(f"RAG API health check failed: {e}")

        logger.info("RAG MCP Server initialized successfully")

    async def cleanup(self):
        """Cleanup resources"""
        if self.http_client:
            await self.http_client.aclose()
            logger.info("HTTP client closed")

    async def list_tools(self) -> List[Tool]:
        """List available MCP tools for RAG operations"""
        return [
            Tool(
                name="ingest_document",
                description="Ingest a document (CSV, PDF, TXT, DOCX) into the RAG system. The document will be chunked, embedded, and stored in the vector database for semantic search and retrieval.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Absolute path to the file to ingest (supports CSV, PDF, TXT, DOCX)"
                        },
                        "collection": {
                            "type": "string",
                            "description": f"Collection name to organize documents (default: '{DEFAULT_COLLECTION}'). Use different collections to isolate document corpora."
                        },
                        "metadata": {
                            "type": "object",
                            "description": "Optional metadata to attach to the document (e.g., source, author, date)"
                        }
                    },
                    "required": ["file_path"]
                }
            ),
            Tool(
                name="ingest_text",
                description="Ingest raw text directly into the RAG system without a file. Useful for adding content from APIs, web scraping, or generated text.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "The text content to ingest"
                        },
                        "collection": {
                            "type": "string",
                            "description": f"Collection name (default: '{DEFAULT_COLLECTION}')"
                        },
                        "metadata": {
                            "type": "object",
                            "description": "Optional metadata (e.g., title, source, tags)"
                        }
                    },
                    "required": ["text"]
                }
            ),
            Tool(
                name="search_documents",
                description="Perform semantic search across ingested documents using vector similarity. Returns the most relevant document chunks based on the query.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query (can be a question or keywords)"
                        },
                        "collection": {
                            "type": "string",
                            "description": f"Collection to search in (default: '{DEFAULT_COLLECTION}')"
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Number of results to return (default: 5, max: 20)",
                            "minimum": 1,
                            "maximum": 20
                        },
                        "score_threshold": {
                            "type": "number",
                            "description": "Minimum similarity score threshold (0.0-1.0). Only return results above this score.",
                            "minimum": 0.0,
                            "maximum": 1.0
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="rag_query",
                description="Ask a question with full RAG context. Retrieves relevant documents, constructs a context-aware prompt, and generates an answer using the LLM. Best for question-answering over your documents.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The question to ask"
                        },
                        "collection": {
                            "type": "string",
                            "description": f"Collection to search in (default: '{DEFAULT_COLLECTION}')"
                        },
                        "model": {
                            "type": "string",
                            "description": f"LLM model to use for generation (default: '{DEFAULT_MODEL}')"
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Number of context documents to retrieve (default: 5)",
                            "minimum": 1,
                            "maximum": 10
                        },
                        "temperature": {
                            "type": "number",
                            "description": "Sampling temperature for generation (0.0-2.0, default: 0.7)",
                            "minimum": 0.0,
                            "maximum": 2.0
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="list_collections",
                description="List all available document collections in the vector database. Each collection is an isolated corpus of documents.",
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
            Tool(
                name="get_collection_info",
                description="Get detailed information and statistics about a specific collection, including document count, vector dimensions, and metadata.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "collection": {
                            "type": "string",
                            "description": f"Collection name (default: '{DEFAULT_COLLECTION}')"
                        }
                    }
                }
            ),
            Tool(
                name="delete_collection",
                description="Delete an entire collection and all its documents. WARNING: This action is irreversible!",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "collection": {
                            "type": "string",
                            "description": "Collection name to delete"
                        },
                        "confirm": {
                            "type": "boolean",
                            "description": "Must be set to true to confirm deletion"
                        }
                    },
                    "required": ["collection", "confirm"]
                }
            ),
            Tool(
                name="health_check",
                description="Check the health status of all RAG stack components (RAG API, Ollama, Qdrant).",
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            )
        ]

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Execute a tool call with error handling and retries"""
        try:
            logger.info(f"Executing tool: {name} with arguments: {arguments}")

            if name == "ingest_document":
                return await self._ingest_document(arguments)
            elif name == "ingest_text":
                return await self._ingest_text(arguments)
            elif name == "search_documents":
                return await self._search_documents(arguments)
            elif name == "rag_query":
                return await self._rag_query(arguments)
            elif name == "list_collections":
                return await self._list_collections(arguments)
            elif name == "get_collection_info":
                return await self._get_collection_info(arguments)
            elif name == "delete_collection":
                return await self._delete_collection(arguments)
            elif name == "health_check":
                return await self._health_check(arguments)
            else:
                return [TextContent(
                    type="text",
                    text=f"❌ Unknown tool: {name}"
                )]

        except Exception as e:
            logger.error(f"Error executing tool {name}: {e}", exc_info=True)
            return [TextContent(
                type="text",
                text=f"❌ Error executing {name}: {str(e)}"
            )]

    async def _make_request(self, method: str, url: str, **kwargs) -> httpx.Response:
        """Make HTTP request with retry logic"""
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                if method.upper() == "GET":
                    response = await self.http_client.get(url, **kwargs)
                elif method.upper() == "POST":
                    response = await self.http_client.post(url, **kwargs)
                elif method.upper() == "DELETE":
                    response = await self.http_client.delete(url, **kwargs)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                response.raise_for_status()
                return response

            except Exception as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"Request failed (attempt {attempt + 1}/{MAX_RETRIES}), retrying in {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Request failed after {MAX_RETRIES} attempts: {e}")

        raise last_error

    async def _ingest_document(self, args: Dict[str, Any]) -> List[TextContent]:
        """Ingest a document file into the RAG system"""
        file_path = args["file_path"]
        collection = args.get("collection", DEFAULT_COLLECTION)
        metadata = args.get("metadata", {})

        # Validate file exists
        if not Path(file_path).exists():
            return [TextContent(
                type="text",
                text=f"❌ File not found: {file_path}"
            )]

        try:
            # Read file and prepare multipart upload
            with open(file_path, "rb") as f:
                file_name = Path(file_path).name
                files = {"file": (file_name, f, self._get_mime_type(file_name))}
                data = {
                    "collection": collection,
                    "metadata": json.dumps(metadata) if metadata else None
                }

                response = await self._make_request(
                    "POST",
                    f"{RAG_API_URL}/ingest",
                    files=files,
                    data=data
                )
                result = response.json()

                output = f"✅ Successfully ingested document: {file_name}\n\n"
                output += f"📁 Collection: {collection}\n"
                output += f"📄 Chunks created: {result.get('chunks_created', 'N/A')}\n"
                output += f"🔢 Vectors stored: {result.get('vectors_stored', 'N/A')}\n"

                if metadata:
                    output += f"🏷️  Metadata: {json.dumps(metadata, indent=2)}\n"

                return [TextContent(type="text", text=output)]

        except Exception as e:
            logger.error(f"Document ingestion failed: {e}")
            return [TextContent(
                type="text",
                text=f"❌ Failed to ingest document: {str(e)}"
            )]

    async def _ingest_text(self, args: Dict[str, Any]) -> List[TextContent]:
        """Ingest raw text into the RAG system"""
        text = args["text"]
        collection = args.get("collection", DEFAULT_COLLECTION)
        metadata = args.get("metadata", {})

        try:
            response = await self._make_request(
                "POST",
                f"{RAG_API_URL}/ingest/text",
                json={
                    "text": text,
                    "collection": collection,
                    "metadata": metadata
                }
            )
            result = response.json()

            output = f"✅ Successfully ingested text\n\n"
            output += f"📁 Collection: {collection}\n"
            output += f"📄 Chunks created: {result.get('chunks_created', 'N/A')}\n"
            output += f"📝 Text length: {len(text)} characters\n"

            return [TextContent(type="text", text=output)]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Failed to ingest text: {str(e)}"
            )]

    async def _search_documents(self, args: Dict[str, Any]) -> List[TextContent]:
        """Search for relevant documents using semantic similarity"""
        query = args["query"]
        collection = args.get("collection", DEFAULT_COLLECTION)
        top_k = args.get("top_k", 5)
        score_threshold = args.get("score_threshold", 0.0)

        try:
            response = await self._make_request(
                "POST",
                f"{RAG_API_URL}/search",
                json={
                    "query": query,
                    "collection": collection,
                    "top_k": top_k,
                    "score_threshold": score_threshold
                }
            )
            results = response.json()

            output = f"🔍 Search Results for: '{query}'\n"
            output += f"📁 Collection: {collection}\n\n"

            docs = results.get('results', [])
            if not docs:
                output += "❌ No documents found matching your query.\n"
            else:
                output += f"Found {len(docs)} relevant document(s):\n\n"

                for i, doc in enumerate(docs, 1):
                    score = doc.get('score', 0)
                    text = doc.get('text', '')
                    metadata = doc.get('metadata', {})

                    output += f"{'─' * 60}\n"
                    output += f"📄 Result {i} | Similarity: {score:.4f}\n"

                    if metadata:
                        output += f"🏷️  Metadata: {json.dumps(metadata)}\n"

                    # Show preview (first 300 chars)
                    preview = text[:300] + "..." if len(text) > 300 else text
                    output += f"\n{preview}\n\n"

            return [TextContent(type="text", text=output)]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Search failed: {str(e)}"
            )]

    async def _rag_query(self, args: Dict[str, Any]) -> List[TextContent]:
        """Execute a RAG query with LLM generation"""
        query = args["query"]
        collection = args.get("collection", DEFAULT_COLLECTION)
        model = args.get("model", DEFAULT_MODEL)
        top_k = args.get("top_k", 5)
        temperature = args.get("temperature", 0.7)

        try:
            response = await self._make_request(
                "POST",
                f"{RAG_API_URL}/rag",
                json={
                    "prompt": query,
                    "collection": collection,
                    "model": model,
                    "top_k": top_k,
                    "temperature": temperature
                }
            )
            result = response.json()

            output = f"💬 RAG Query Response\n"
            output += f"{'═' * 60}\n\n"

            answer = result.get('answer', 'No answer generated')
            output += f"**Answer:**\n{answer}\n\n"

            output += f"{'─' * 60}\n"
            output += f"📚 Context Sources ({len(result.get('context', []))} documents):\n\n"

            for i, ctx in enumerate(result.get('context', []), 1):
                preview = ctx[:200] + "..." if len(ctx) > 200 else ctx
                output += f"{i}. {preview}\n\n"

            output += f"{'─' * 60}\n"
            output += f"🤖 Model: {model}\n"
            output += f"📁 Collection: {collection}\n"
            output += f"🌡️  Temperature: {temperature}\n"

            return [TextContent(type="text", text=output)]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ RAG query failed: {str(e)}"
            )]

    async def _list_collections(self, args: Dict[str, Any]) -> List[TextContent]:
        """List all collections in the vector database"""
        try:
            response = await self._make_request(
                "GET",
                f"{RAG_API_URL}/collections"
            )
            collections = response.json()

            output = "📚 Available Collections:\n\n"

            coll_list = collections.get('collections', [])
            if not coll_list:
                output += "No collections found.\n"
            else:
                for coll in coll_list:
                    if isinstance(coll, dict):
                        name = coll.get('name', 'unnamed')
                        count = coll.get('vectors_count', 0)
                        output += f"  • {name} ({count} vectors)\n"
                    else:
                        output += f"  • {coll}\n"

            return [TextContent(type="text", text=output)]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Failed to list collections: {str(e)}"
            )]

    async def _get_collection_info(self, args: Dict[str, Any]) -> List[TextContent]:
        """Get detailed information about a collection"""
        collection = args.get("collection", DEFAULT_COLLECTION)

        try:
            response = await self._make_request(
                "GET",
                f"{RAG_API_URL}/collections/{collection}"
            )
            info = response.json()

            output = f"📊 Collection Information: {collection}\n"
            output += f"{'═' * 60}\n\n"
            output += json.dumps(info, indent=2)

            return [TextContent(type="text", text=output)]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Failed to get collection info: {str(e)}"
            )]

    async def _delete_collection(self, args: Dict[str, Any]) -> List[TextContent]:
        """Delete a collection"""
        collection = args["collection"]
        confirm = args.get("confirm", False)

        if not confirm:
            return [TextContent(
                type="text",
                text=f"⚠️  Collection deletion requires confirmation. Set 'confirm' to true to proceed."
            )]

        try:
            response = await self._make_request(
                "DELETE",
                f"{RAG_API_URL}/collections/{collection}"
            )
            result = response.json()

            return [TextContent(
                type="text",
                text=f"✅ Successfully deleted collection: {collection}\n{json.dumps(result, indent=2)}"
            )]

        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Failed to delete collection: {str(e)}"
            )]

    async def _health_check(self, args: Dict[str, Any]) -> List[TextContent]:
        """Check health of all components"""
        output = "🏥 RAG Stack Health Check\n"
        output += f"{'═' * 60}\n\n"

        # Check RAG API
        try:
            response = await self.http_client.get(f"{RAG_API_URL}/health", timeout=5.0)
            if response.status_code == 200:
                output += "✅ RAG API: Healthy\n"
            else:
                output += f"⚠️  RAG API: Status {response.status_code}\n"
        except Exception as e:
            output += f"❌ RAG API: Unreachable ({str(e)})\n"

        # Check Ollama
        try:
            response = await self.http_client.get(f"{OLLAMA_URL}/api/tags", timeout=5.0)
            if response.status_code == 200:
                models = response.json().get('models', [])
                output += f"✅ Ollama: Healthy ({len(models)} models loaded)\n"
            else:
                output += f"⚠️  Ollama: Status {response.status_code}\n"
        except Exception as e:
            output += f"❌ Ollama: Unreachable ({str(e)})\n"

        # Check Qdrant (via RAG API)
        try:
            response = await self.http_client.get(f"{RAG_API_URL}/collections", timeout=5.0)
            if response.status_code == 200:
                collections = response.json().get('collections', [])
                output += f"✅ Qdrant: Healthy ({len(collections)} collections)\n"
            else:
                output += f"⚠️  Qdrant: Status {response.status_code}\n"
        except Exception as e:
            output += f"❌ Qdrant: Unreachable ({str(e)})\n"

        return [TextContent(type="text", text=output)]

    @staticmethod
    def _get_mime_type(filename: str) -> str:
        """Get MIME type from file extension"""
        ext = Path(filename).suffix.lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.csv': 'text/csv',
            '.txt': 'text/plain',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
        }
        return mime_types.get(ext, 'application/octet-stream')


async def main():
    """Main entry point for the MCP server"""
    logger.info("Starting RAG MCP Server for OpenShift...")

    rag_server = RAGMCPServer()
    await rag_server.initialize()

    try:
        async with stdio_server() as (read_stream, write_stream):
            logger.info("MCP Server ready - waiting for stdio connections")
            await rag_server.server.run(
                read_stream,
                write_stream,
                rag_server.server.create_initialization_options()
            )
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
    finally:
        await rag_server.cleanup()
        logger.info("RAG MCP Server shut down")


if __name__ == "__main__":
    asyncio.run(main())
