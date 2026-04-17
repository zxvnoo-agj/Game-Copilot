from datetime import datetime

from pydantic import BaseModel, Field


class MemorySession(BaseModel):
    """A conversation session that groups memory chunks"""

    session_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    expires_at: datetime
    context_json: str | None = None

    class Config:
        from_attributes = True
