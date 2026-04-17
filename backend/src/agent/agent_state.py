from typing import TypedDict, Optional, Any, List
from models.base import AgentState


class Message(TypedDict):
    """A single message in conversation"""

    role: str
    content: str
    timestamp: float
    metadata: Optional[dict[str, Any]]


class AgentGraphState(TypedDict):
    """LangGraph state schema for the agent"""

    current_state: AgentState
    messages: List[Message]
    transcription: Optional[str]
    llm_response: Optional[str]
    session_id: Optional[str]
    error: Optional[str]
    metadata: dict[str, Any]
    is_guide_search: bool
    search_query: str
    guide_search_result: Optional[dict[str, Any]]


def create_initial_state() -> AgentGraphState:
    """Create initial agent state"""
    return {
        "current_state": AgentState.IDLE,
        "messages": [],
        "transcription": None,
        "llm_response": None,
        "session_id": None,
        "error": None,
        "metadata": {},
        "is_guide_search": False,
        "search_query": "",
        "guide_search_result": None,
    }
