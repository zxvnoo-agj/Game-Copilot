from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
import uuid


class SearchResultItem(BaseModel):
    """Individual search result from a platform"""

    title: str = Field(..., description="Result title")
    url: str = Field(..., description="Result URL")
    source: str = Field(..., description="Source platform (Bilibili, NGA, Bing)")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance score (0.0-1.0)")
    snippet: str = Field(..., description="Result snippet/preview")

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        allowed = ["Bilibili", "NGA", "Bing"]
        if v not in allowed:
            raise ValueError(f"Source must be one of {allowed}")
        return v


class GuideSearch(BaseModel):
    """Search query with sources, results, summary, and associated video URLs"""

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Unique search identifier"
    )
    query: str = Field(..., min_length=1, description="Original search query")
    sources: List[str] = Field(
        ..., min_length=1, description="Searched platforms (Bilibili, NGA, Bing)"
    )
    results: List[SearchResultItem] = Field(default_factory=list, description="Search results")
    summary: str = Field(default="", description="AI-generated summary of key points")
    video_url: Optional[str] = Field(
        default=None, description="Primary video URL for secondary monitor"
    )
    qr_code_path: Optional[str] = Field(default=None, description="Generated QR code file path")
    created_at: float = Field(
        default_factory=lambda: datetime.now().timestamp(), description="Search creation timestamp"
    )
    status: str = Field(
        default="pending",
        description="Search status: pending, searching, summarizing, completed, failed",
    )

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, v: List[str]) -> List[str]:
        allowed = ["Bilibili", "NGA", "Bing"]
        for source in v:
            if source not in allowed:
                raise ValueError(f"Source must be one of {allowed}, got: {source}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = ["pending", "searching", "summarizing", "completed", "failed"]
        if v not in allowed:
            raise ValueError(f"Status must be one of {allowed}")
        return v

    class Config:
        from_attributes = True

    def add_result(self, result: SearchResultItem) -> None:
        """Add a search result"""
        self.results.append(result)

    def set_summary(self, summary: str) -> None:
        """Set the AI-generated summary"""
        self.summary = summary
        self.status = "summarizing"

    def set_video_url(self, url: str) -> None:
        """Set the primary video URL"""
        self.video_url = url

    def set_qr_code_path(self, path: str) -> None:
        """Set the QR code file path"""
        self.qr_code_path = path

    def complete(self) -> None:
        """Mark search as completed"""
        self.status = "completed"

    def fail(self, error: str) -> None:
        """Mark search as failed"""
        self.status = "failed"
        self.summary = f"Error: {error}"

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "id": self.id,
            "query": self.query,
            "sources": self.sources,
            "results": [r.model_dump() for r in self.results],
            "summary": self.summary,
            "video_url": self.video_url,
            "qr_code_path": self.qr_code_path,
            "created_at": self.created_at,
            "status": self.status,
        }
