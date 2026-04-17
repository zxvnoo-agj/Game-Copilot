from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class MemoryChunk(BaseModel):
    """A chunk of memory content stored in SQLite"""

    id: int | None = None
    chunk_text: str
    source_type: str = Field(..., pattern=r"^(session_raw|event_extracted|summary)$")
    source_id: str
    session_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] | None = None
    embedding: bytes | None = None

    class Config:
        from_attributes = True
