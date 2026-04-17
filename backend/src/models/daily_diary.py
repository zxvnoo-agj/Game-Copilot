from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
import uuid
import numpy as np


class NotableEvent(BaseModel):
    """A notable event from a conversation session"""

    timestamp: float
    description: str
    category: str  # e.g., "game_mentioned", "preference_stated", "achievement"
    importance: int = Field(ge=1, le=5, default=3)  # 1-5 scale


class DailyDiary(BaseModel):
    """Long-term memory: Daily diary entry

    Represents a summary of a day's conversations, stored both in SQLite
    and exported to Markdown for human readability.
    """

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    diary_date: date = Field(default_factory=date.today, alias="date")
    created_at: float = Field(default_factory=lambda: datetime.now().timestamp())

    # Content
    summary: str = Field(default="", description="AI-generated summary of the day's conversations")
    notable_events: List[NotableEvent] = Field(default_factory=list)
    player_preferences: Dict[str, Any] = Field(default_factory=dict)
    games_discussed: List[str] = Field(default_factory=list)
    total_sessions: int = 0

    # Storage
    markdown_path: Optional[str] = None

    # Vector embedding for semantic search (not stored in Pydantic, handled separately)
    embedding: Optional[List[float]] = None

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True

    def add_notable_event(self, description: str, category: str, importance: int = 3) -> None:
        """Add a notable event to the diary"""
        event = NotableEvent(
            timestamp=datetime.now().timestamp(),
            description=description,
            category=category,
            importance=importance,
        )
        self.notable_events.append(event)
        # Sort by importance (descending) and timestamp
        self.notable_events.sort(key=lambda e: (-e.importance, e.timestamp))

    def add_game_discussed(self, game_title: str) -> None:
        """Add a game that was discussed"""
        if game_title not in self.games_discussed:
            self.games_discussed.append(game_title)

    def update_player_preference(self, key: str, value: Any) -> None:
        """Update a player preference discovered during the day"""
        self.player_preferences[key] = value

    def to_markdown(self) -> str:
        """Generate Markdown representation of the diary entry"""
        lines = [
            f"# Daily Diary - {self.diary_date.isoformat()}",
            "",
            f"**Created:** {datetime.fromtimestamp(self.created_at).strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Total Sessions:** {self.total_sessions}",
            "",
            "## Summary",
            "",
            self.summary,
            "",
        ]

        if self.games_discussed:
            lines.extend(
                [
                    "## Games Discussed",
                    "",
                ]
            )
            for game in self.games_discussed:
                lines.append(f"- {game}")
            lines.append("")

        if self.notable_events:
            lines.extend(
                [
                    "## Notable Events",
                    "",
                ]
            )
            for event in self.notable_events[:10]:  # Top 10 events
                timestamp = datetime.fromtimestamp(event.timestamp).strftime("%H:%M:%S")
                lines.append(f"- [{timestamp}] ({event.category}) {'★' * event.importance}")
                lines.append(f"  {event.description}")
            lines.append("")

        if self.player_preferences:
            lines.extend(
                [
                    "## Player Preferences",
                    "",
                ]
            )
            for key, value in self.player_preferences.items():
                lines.append(f"- **{key}:** {value}")
            lines.append("")

        return "\n".join(lines)

    def set_embedding(self, embedding_vector: np.ndarray) -> None:
        """Set the FAISS embedding vector"""
        self.embedding = embedding_vector.tolist()

    def get_embedding_array(self) -> Optional[np.ndarray]:
        """Get embedding as numpy array for FAISS"""
        if self.embedding:
            return np.array(self.embedding, dtype=np.float32)
        return None

    def get_text_for_embedding(self) -> str:
        """Generate text representation for embedding"""
        parts = [
            self.summary,
            " ".join(self.games_discussed),
        ]

        # Add notable events
        for event in self.notable_events[:5]:  # Top 5 events
            parts.append(event.description)

        # Add preferences
        for key, value in self.player_preferences.items():
            parts.append(f"{key}: {value}")

        return " ".join(parts)

    @property
    def date(self) -> date:
        """Alias for diary_date to maintain backward compatibility"""
        return self.diary_date
