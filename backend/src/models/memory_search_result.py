
from pydantic import BaseModel

from models.memory_chunk import MemoryChunk


class MemorySearchResult(BaseModel):
    """Result from a memory search query"""

    chunk: MemoryChunk
    relevance_score: float
    keyword_rank: int | None = None
    vector_distance: float | None = None
    source_context: str = ""

    class Config:
        from_attributes = True
