from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


class VoiceSession(BaseModel):
    """Represents a single voice interaction instance"""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    started_at: float = Field(default_factory=lambda: datetime.now().timestamp())
    ended_at: Optional[float] = None
    audio_input: Optional[str] = None
    transcription: Optional[str] = None
    llm_response: Optional[str] = None
    tts_audio: Optional[str] = None
    status: str = "active"

    class Config:
        from_attributes = True

    def complete(self, transcription: str, llm_response: str) -> None:
        """Mark session as completed"""
        self.ended_at = datetime.now().timestamp()
        self.transcription = transcription
        self.llm_response = llm_response
        self.status = "completed"

    def fail(self, error: Optional[str] = None) -> None:
        """Mark session as failed"""
        self.ended_at = datetime.now().timestamp()
        self.status = "failed"
        if error:
            self.llm_response = f"Error: {error}"
