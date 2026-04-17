from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, Any
import time


class AgentState(str, Enum):
    """LangGraph agent state machine states"""

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    RESPONDING = "responding"
    ERROR = "error"


class MessageType(str, Enum):
    """WebSocket message types"""

    START_VOICE_SESSION = "START_VOICE_SESSION"
    STOP_VOICE_SESSION = "STOP_VOICE_SESSION"
    SEND_TEXT_MESSAGE = "SEND_TEXT_MESSAGE"
    VOICE_SESSION_STARTED = "VOICE_SESSION_STARTED"
    VOICE_SESSION_STOPPED = "VOICE_SESSION_STOPPED"
    TRANSCRIPTION_UPDATE = "TRANSCRIPTION_UPDATE"
    RESPONSE_READY = "RESPONSE_READY"
    AGENT_STATE_CHANGED = "AGENT_STATE_CHANGED"
    GUIDE_SEARCH = "GUIDE_SEARCH"
    GUIDE_SEARCH_RESULTS = "GUIDE_SEARCH_RESULTS"
    LAUNCH_GAME = "LAUNCH_GAME"
    LAUNCH_PROGRESS = "LAUNCH_PROGRESS"
    ERROR = "ERROR"
    ACK = "ACK"
    # Authentication flow messages
    AUTH_REQUIRED = "AUTH_REQUIRED"
    AUTH_STATUS = "AUTH_STATUS"
    AUTH_SUCCESS = "AUTH_SUCCESS"
    AUTH_ERROR = "AUTH_ERROR"
    CANCEL_AUTH = "CANCEL_AUTH"


class WebSocketMessage(BaseModel):
    """Base schema for WebSocket communication"""

    type: MessageType
    payload: Optional[dict[str, Any]] = None
    timestamp: float = Field(default_factory=time.time)
    correlation_id: Optional[str] = None


class AgentStateMessage(BaseModel):
    """Agent state change notification"""

    state: AgentState
    metadata: Optional[dict[str, Any]] = None
    timestamp: float = Field(default_factory=time.time)


class ErrorResponse(BaseModel):
    """Standard error response"""

    code: str
    message: str
    details: Optional[dict[str, Any]] = None


class SuccessResponse(BaseModel):
    """Standard success response"""

    success: bool = True
    message: Optional[str] = None
    data: Optional[dict[str, Any]] = None
