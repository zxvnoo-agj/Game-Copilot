from datetime import datetime

from pydantic import BaseModel, Field


class ExtractedEvent(BaseModel):
    """A structured event extracted from conversation by LLM"""

    id: int | None = None
    session_id: str
    event_type: str = Field(
        ..., pattern=r"^(game_mentioned|preference_stated|emotion_expressed|action_item|key_fact)$"
    )
    description: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: dict | None = None
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True
