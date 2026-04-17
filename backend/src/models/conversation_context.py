from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid


class Exchange(BaseModel):
    """A single exchange between player and pet"""

    timestamp: float = Field(default_factory=lambda: datetime.now().timestamp())
    player_input: str
    pet_response: str
    session_id: str


class ConversationContext(BaseModel):
    """Short-term memory: Current conversation context

    Stores the ongoing conversation exchanges for immediate context
    retrieval during active sessions. Limited to 50 exchanges.
    """

    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    started_at: float = Field(default_factory=lambda: datetime.now().timestamp())
    last_updated: float = Field(default_factory=lambda: datetime.now().timestamp())
    exchanges: List[Exchange] = Field(default_factory=list)
    active_topics: List[str] = Field(default_factory=list)
    player_preferences: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        from_attributes = True

    def add_exchange(self, player_input: str, pet_response: str, session_id: str) -> None:
        """Add a new exchange to the context"""
        exchange = Exchange(
            player_input=player_input, pet_response=pet_response, session_id=session_id
        )
        self.exchanges.append(exchange)
        self.last_updated = datetime.now().timestamp()

        # Keep only last 50 exchanges
        if len(self.exchanges) > 50:
            self.exchanges = self.exchanges[-50:]

    def get_recent_exchanges(self, count: int = 5) -> List[Exchange]:
        """Get the most recent exchanges"""
        return self.exchanges[-count:] if self.exchanges else []

    def get_context_summary(self, max_exchanges: int = 10) -> str:
        """Generate a summary of recent context for LLM prompt"""
        recent = self.get_recent_exchanges(max_exchanges)
        summary_lines = []

        for i, exchange in enumerate(recent, 1):
            summary_lines.append(f"[{i}] Player: {exchange.player_input}")
            summary_lines.append(f"    Pet: {exchange.pet_response}")

        return "\n".join(summary_lines)

    def update_active_topics(self, topics: List[str]) -> None:
        """Update the list of active topics in conversation"""
        self.active_topics = topics
        self.last_updated = datetime.now().timestamp()

    def update_player_preference(self, key: str, value: Any) -> None:
        """Store a player preference"""
        self.player_preferences[key] = value
        self.last_updated = datetime.now().timestamp()

    def clear(self) -> None:
        """Clear all exchanges and context"""
        self.exchanges.clear()
        self.active_topics.clear()
        self.last_updated = datetime.now().timestamp()
