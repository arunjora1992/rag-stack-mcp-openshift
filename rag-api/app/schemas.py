from pydantic import BaseModel, Field
from typing import List, Optional

class IngestResponse(BaseModel):
    collection: str
    files: List[str]
    chunks_indexed: int
    dim: int

class QueryRequest(BaseModel):
    question: str = Field(..., description="User question")
    collection: Optional[str] = Field(default=None, description="Qdrant collection (default from env)")
    top_k: int = Field(default=5, ge=1, le=20)
    max_context_chars: int = Field(default=6000)

class SourceChunk(BaseModel):
    source: str
    page: Optional[int] = None
    score: float
    text: str

class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]
