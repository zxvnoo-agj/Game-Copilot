"""WebSocket handler for Game-Copilot backend

Manages WebSocket connections and routes messages between frontend and backend services.
"""

import json
import logging
import time
import uuid
from typing import Dict, Optional
from fastapi import WebSocket

from models.base import AgentState, MessageType, WebSocketMessage, ErrorResponse
from models.guide_search import GuideSearch
from services.guide_search_service import get_guide_search_service, GuideSearchError
from services.monitor_service import get_monitor_service
from services.video_service import get_video_service, VideoServiceError
from services.qr_service import get_qr_service, QRServiceError
from services.voice_session_service import get_voice_session_service, VoiceSessionError
from services.auth_state_service import get_auth_state_service, AuthStateService
from mcp.auth.bilibili_auth import BilibiliAuth
from agent.agent_executor import AgentExecutor

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages active WebSocket connections"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.connection_states: Dict[str, AgentState] = {}
        self._connection_counter = 0

    async def connect(self, websocket: WebSocket, connection_id: str) -> None:
        """Register a new WebSocket connection (already accepted by endpoint)"""
        self.active_connections[connection_id] = websocket
        self.connection_states[connection_id] = AgentState.IDLE
        logger.info(f"WebSocket connection established: {connection_id}")

    def disconnect(self, connection_id: str) -> None:
        """Remove a WebSocket connection"""
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
        if connection_id in self.connection_states:
            del self.connection_states[connection_id]
        logger.info(f"WebSocket connection closed: {connection_id}")

    async def send_personal_message(self, message: dict, connection_id: str) -> bool:
        """Send a message to a specific connection"""
        if connection_id not in self.active_connections:
            logger.warning(f"Connection not found: {connection_id}")
            return False

        try:
            websocket = self.active_connections[connection_id]
            await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {connection_id}: {e}")
            return False

    async def broadcast_state_change(self, state: AgentState) -> None:
        """Broadcast agent state change to all connections"""
        message = {
            "type": MessageType.AGENT_STATE_CHANGED.value,
            "payload": {"state": state.value},
            "timestamp": time.time(),
        }

        for connection_id in list(self.active_connections.keys()):
            await self.send_personal_message(message, connection_id)

    def set_state(self, connection_id: str, state: AgentState) -> None:
        """Set the agent state for a connection"""
        self.connection_states[connection_id] = state

    def get_state(self, connection_id: str) -> AgentState:
        """Get the agent state for a connection"""
        return self.connection_states.get(connection_id, AgentState.IDLE)

    def get_connection_count(self) -> int:
        """Get the number of active connections"""
        return len(self.active_connections)


class WebSocketHandler:
    """Handles WebSocket message routing and processing"""

    def __init__(self):
        self.manager = ConnectionManager()
        self.voice_session_service = get_voice_session_service()
        self.guide_search_service = get_guide_search_service()
        self.monitor_service = get_monitor_service()
        self.video_service = get_video_service()
        self.qr_service = get_qr_service()
        self.auth_state_service = get_auth_state_service()
        self.agent_executor = AgentExecutor()
        self._connection_counter = 0
        self._bilibili_auth = BilibiliAuth()

    def _get_next_connection_id(self) -> str:
        """Generate a unique connection ID"""
        self._connection_counter += 1
        return f"conn_{self._connection_counter}"

    async def handle_connection(self, websocket: WebSocket) -> None:
        """Handle a WebSocket connection lifecycle"""
        connection_id = self._get_next_connection_id()
        await self.manager.connect(websocket, connection_id)

        try:
            while True:
                # Receive message
                message_text = await websocket.receive_text()
                logger.debug(f"Received message from {connection_id}: {message_text[:100]}...")

                # Handle message
                await self._handle_message(connection_id, message_text)

        except Exception as e:
            logger.error(f"WebSocket error for {connection_id}: {e}")
        finally:
            # Clean up auth session on disconnect
            self.auth_state_service.cancel_session(connection_id)
            self.manager.disconnect(connection_id)

    async def _handle_message(self, connection_id: str, message_text: str) -> None:
        """Route and process incoming WebSocket messages"""
        try:
            data = json.loads(message_text)
            msg_type = data.get("type")
            payload = data.get("payload", {})

            if msg_type == MessageType.START_VOICE_SESSION.value:
                await self._handle_start_voice_session(connection_id, payload)
            elif msg_type == MessageType.STOP_VOICE_SESSION.value:
                await self._handle_stop_voice_session(connection_id, payload)
            elif msg_type == MessageType.SEND_TEXT_MESSAGE.value:
                await self._handle_text_message(connection_id, payload)
            elif msg_type == MessageType.GUIDE_SEARCH.value:
                await self._handle_guide_search(connection_id, payload)
            elif msg_type == MessageType.LAUNCH_GAME.value:
                await self._handle_launch_game(connection_id, payload)
            # Authentication flow handlers
            elif msg_type == MessageType.AUTH_STATUS.value:
                await self._handle_auth_status_request(connection_id, payload)
            elif msg_type == MessageType.CANCEL_AUTH.value:
                await self._handle_cancel_auth(connection_id, payload)
            else:
                logger.warning(f"Unknown message type: {msg_type}")
                await self._send_error(connection_id, f"Unknown message type: {msg_type}")

        except json.JSONDecodeError:
            logger.error(f"Invalid JSON received: {message_text[:100]}")
            await self._send_error(connection_id, "Invalid JSON format")
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            await self._send_error(connection_id, str(e))

    async def _handle_start_voice_session(self, connection_id: str, payload: dict) -> None:
        """Handle START_VOICE_SESSION message"""
        logger.info(f"Starting voice session for {connection_id}")

        try:
            # Update agent state
            self.manager.set_state(connection_id, AgentState.LISTENING)
            await self._broadcast_state_change(connection_id, AgentState.LISTENING)

            # Start voice session
            session = await self.voice_session_service.start_session()

            # Send confirmation
            await self.manager.send_personal_message(
                {
                    "type": MessageType.VOICE_SESSION_STARTED.value,
                    "payload": {"session_id": session.id, "status": "active"},
                    "timestamp": time.time(),
                },
                connection_id,
            )

        except VoiceSessionError as e:
            logger.error(f"Voice session error: {e}")
            await self._send_error(connection_id, f"Voice session failed: {e}")
            self.manager.set_state(connection_id, AgentState.ERROR)
            await self._broadcast_state_change(connection_id, AgentState.ERROR)

    async def _handle_stop_voice_session(self, connection_id: str, payload: dict) -> None:
        """Handle STOP_VOICE_SESSION message with audio data"""
        logger.info(f"Stopping voice session for {connection_id}")

        try:
            # Update agent state
            self.manager.set_state(connection_id, AgentState.PROCESSING)
            await self._broadcast_state_change(connection_id, AgentState.PROCESSING)

            # Extract audio data if provided
            audio_data = payload.get("audio_data") if payload else None

            # Complete session with audio data - this will transcribe and get response
            session = await self.voice_session_service.complete_session(audio_data=audio_data)

            # Send transcription update
            if session.transcription:
                await self.manager.send_personal_message(
                    {
                        "type": MessageType.TRANSCRIPTION_UPDATE.value,
                        "payload": {"text": session.transcription, "final": True},
                        "timestamp": time.time(),
                    },
                    connection_id,
                )

            # Send response
            if session.llm_response:
                await self.manager.send_personal_message(
                    {
                        "type": MessageType.RESPONSE_READY.value,
                        "payload": {
                            "text": session.llm_response,
                            "session_id": session.id,
                        },
                        "timestamp": time.time(),
                    },
                    connection_id,
                )

            # Update state to responding then idle
            self.manager.set_state(connection_id, AgentState.RESPONDING)
            await self._broadcast_state_change(connection_id, AgentState.RESPONDING)

            self.manager.set_state(connection_id, AgentState.IDLE)
            await self._broadcast_state_change(connection_id, AgentState.IDLE)

        except VoiceSessionError as e:
            logger.error(f"Voice session completion error: {e}")
            await self._send_error(connection_id, f"Failed to complete session: {e}")
            self.manager.set_state(connection_id, AgentState.ERROR)
            await self._broadcast_state_change(connection_id, AgentState.ERROR)

    async def _handle_guide_search(self, connection_id: str, payload: dict) -> None:
        """Handle GUIDE_SEARCH message - Phase 5 implementation"""
        query = payload.get("query", "")
        sources = payload.get("sources", ["Bilibili", "NGA", "Bing"])
        max_results = payload.get("max_results", 5)

        if not query:
            await self._send_error(connection_id, "Search query cannot be empty")
            return

        logger.info(f"Processing guide search for '{query}' from {connection_id}")

        # Update state to processing
        self.manager.set_state(connection_id, AgentState.PROCESSING)
        await self._broadcast_state_change(connection_id, AgentState.PROCESSING)

        try:
            # Execute search
            search = await self.guide_search_service.search(
                query=query, sources=sources, max_results=max_results
            )

            # Generate QR code if video URL exists
            qr_code_path = None
            if search.video_url:
                try:
                    qr_code_path = self.qr_service.generate_for_video_url(search.video_url)
                    search.set_qr_code_path(qr_code_path)
                    logger.info(f"Generated QR code: {qr_code_path}")
                except QRServiceError as e:
                    logger.warning(f"Failed to generate QR code: {e}")

            # Try to open video on secondary monitor
            video_opened = False
            if search.video_url:
                try:
                    video_opened = self.video_service.open_video_on_secondary(
                        search.video_url, fullscreen=True
                    )
                    if video_opened:
                        logger.info(f"Opened video on secondary monitor: {search.video_url}")
                except VideoServiceError as e:
                    logger.warning(f"Failed to open video: {e}")

            # Prepare response payload
            response_payload = {
                "search_id": search.id,
                "query": search.query,
                "sources": search.sources,
                "results": [r.to_dict() for r in search.results],
                "summary": search.summary,
                "video_url": search.video_url,
                "qr_code_path": search.qr_code_path,
                "video_opened": video_opened,
                "status": search.status,
            }

            # Send results
            await self.manager.send_personal_message(
                {
                    "type": MessageType.GUIDE_SEARCH_RESULTS.value,
                    "payload": response_payload,
                    "timestamp": time.time(),
                },
                connection_id,
            )

            logger.info(f"Guide search completed: {search.id}")

            # Update state back to idle
            self.manager.set_state(connection_id, AgentState.IDLE)
            await self._broadcast_state_change(connection_id, AgentState.IDLE)

        except GuideSearchError as e:
            logger.error(f"Guide search error: {e}")
            await self._send_error(connection_id, f"Search failed: {e}")
            self.manager.set_state(connection_id, AgentState.ERROR)
            await self._broadcast_state_change(connection_id, AgentState.ERROR)

    async def _send_auth_required(self, connection_id: str, query: str) -> None:
        """Send AUTH_REQUIRED message to initiate Bilibili QR authentication.
        
        Args:
            connection_id: WebSocket connection ID
            query: Original search query to retry after auth
        """
        try:
            # Create auth session with pending query
            def status_callback(conn_id: str, payload: dict):
                asyncio.create_task(self.manager.send_personal_message(payload, conn_id))
            
            self.auth_state_service.create_session(
                connection_id=connection_id,
                auth_provider="bilibili",
                pending_query=query,
                status_callback=status_callback
            )
            
            # Start auth flow and get QR code
            qr_data = await self.auth_state_service.start_auth_flow(connection_id)
            
            if "error" in qr_data:
                # Error generating QR code
                await self.manager.send_personal_message(
                    {
                        "type": MessageType.AUTH_ERROR.value,
                        "payload": {
                            "provider": "bilibili",
                            "error": qr_data.get("error", "unknown"),
                            "message": qr_data.get("message", "Failed to generate QR code"),
                            "retryable": qr_data.get("retryable", True)
                        },
                        "timestamp": time.time(),
                    },
                    connection_id,
                )
            else:
                # Send AUTH_REQUIRED with QR code
                await self.manager.send_personal_message(
                    {
                        "type": MessageType.AUTH_REQUIRED.value,
                        "payload": qr_data,
                        "timestamp": time.time(),
                    },
                    connection_id,
                )
                
        except Exception as e:
            logger.error(f"Failed to send AUTH_REQUIRED: {e}")
            await self.manager.send_personal_message(
                {
                    "type": MessageType.AUTH_ERROR.value,
                    "payload": {
                        "provider": "bilibili",
                        "error": "generation_failed",
                        "message": f"Failed to generate QR code: {str(e)}",
                        "retryable": True
                    },
                    "timestamp": time.time(),
                },
                connection_id,
            )

    async def _handle_auth_status_request(self, connection_id: str, payload: dict) -> None:
        """Handle AUTH_STATUS message - poll for authentication status.
        
        Args:
            connection_id: WebSocket connection ID
            payload: Message payload
        """
        try:
            status_data = await self.auth_state_service.check_auth_status(connection_id)
            
            await self.manager.send_personal_message(
                {
                    "type": MessageType.AUTH_STATUS.value,
                    "payload": status_data,
                    "timestamp": time.time(),
                },
                connection_id,
            )
            
            # Check if auth is complete and auto-retry search
            if status_data.get("status") == "done":
                pending_query = await self.auth_state_service.retry_search_after_auth(connection_id)
                if pending_query:
                    logger.info(f"Auth successful, auto-retrying search: {pending_query}")
                    # Auto-retry the original search
                    await self._handle_guide_search(
                        connection_id, 
                        {"query": pending_query, "sources": ["Bilibili", "NGA", "Bing"], "max_results": 5}
                    )
                    
        except Exception as e:
            logger.error(f"Error checking auth status: {e}")
            await self.manager.send_personal_message(
                {
                    "type": MessageType.AUTH_ERROR.value,
                    "payload": {
                        "provider": "bilibili",
                        "error": "status_check_failed",
                        "message": f"Failed to check auth status: {str(e)}",
                        "retryable": True
                    },
                    "timestamp": time.time(),
                },
                connection_id,
            )

    async def _handle_cancel_auth(self, connection_id: str, payload: dict) -> None:
        """Handle CANCEL_AUTH message - cancel authentication flow.
        
        Args:
            connection_id: WebSocket connection ID
            payload: Message payload
        """
        try:
            self.auth_state_service.cancel_session(connection_id)
            
            # Send confirmation
            await self.manager.send_personal_message(
                {
                    "type": MessageType.AUTH_ERROR.value,
                    "payload": {
                        "provider": "bilibili",
                        "error": "cancelled",
                        "message": "Authentication cancelled by user.",
                        "retryable": True
                    },
                    "timestamp": time.time(),
                },
                connection_id,
            )
            
            logger.info(f"Auth cancelled for connection {connection_id}")
            
        except Exception as e:
            logger.error(f"Error cancelling auth: {e}")

    async def _handle_text_message(self, connection_id: str, payload: dict) -> None:
        """Handle SEND_TEXT_MESSAGE from text input mode - uses AgentExecutor for intent detection"""
        text = payload.get("text", "")

        if not text.strip():
            await self._send_error(connection_id, "Message text cannot be empty")
            return

        logger.info("=" * 60)
        logger.info(f"⌨️ 用户文字输入: {text}")
        logger.info("=" * 60)

        # Update state to processing
        self.manager.set_state(connection_id, AgentState.PROCESSING)
        await self._broadcast_state_change(connection_id, AgentState.PROCESSING)

        try:
            # Reset agent executor state for new session
            self.agent_executor.reset()
            session_id = str(uuid.uuid4())

            # Execute agent graph: listening → processing (intent detection) → guide_searching/responding
            result = await self.agent_executor.graph.ainvoke(
                {
                    "session_id": session_id,
                    "transcription": text,
                    "current_state": AgentState.LISTENING,
                },
                config={"recursion_limit": 50}
            )

            # Get the final state from the graph result
            final_state = result

            # Send transcription update
            await self.manager.send_personal_message(
                {
                    "type": MessageType.TRANSCRIPTION_UPDATE.value,
                    "payload": {"text": text, "final": True},
                    "timestamp": time.time(),
                },
                connection_id,
            )

            # Check if guide search was triggered
            is_guide_search = final_state.get("is_guide_search", False)
            guide_search_result = final_state.get("guide_search_result")

            if is_guide_search and guide_search_result:
                # Guide search triggered - get search results
                logger.info("Guide search intent detected, executing search...")
                
                # Generate QR code if video URL exists
                qr_code_path = None
                if guide_search_result.get("video_url"):
                    try:
                        qr_code_path = self.qr_service.generate_for_video_url(
                            guide_search_result["video_url"]
                        )
                        logger.info(f"Generated QR code: {qr_code_path}")
                    except QRServiceError as e:
                        logger.warning(f"Failed to generate QR code: {e}")

                # Try to open video on secondary monitor
                video_opened = False
                if guide_search_result.get("video_url"):
                    try:
                        video_opened = self.video_service.open_video_on_secondary(
                            guide_search_result["video_url"], fullscreen=True
                        )
                        if video_opened:
                            logger.info(f"Opened video on secondary monitor")
                    except VideoServiceError as e:
                        logger.warning(f"Failed to open video: {e}")

                # Send guide search results
                await self.manager.send_personal_message(
                    {
                        "type": MessageType.GUIDE_SEARCH_RESULTS.value,
                        "payload": {
                            "search_id": guide_search_result.get("id", ""),
                            "query": guide_search_result.get("query", ""),
                            "sources": guide_search_result.get("sources", []),
                            "results": guide_search_result.get("results", []),
                            "summary": guide_search_result.get("summary", ""),
                            "video_url": guide_search_result.get("video_url"),
                            "qr_code_path": qr_code_path,
                            "video_opened": video_opened,
                            "status": guide_search_result.get("status", "completed"),
                        },
                        "timestamp": time.time(),
                    },
                    connection_id,
                )

                # Also send text response with summary
                llm_response = final_state.get("llm_response", "")
                if llm_response:
                    await self.manager.send_personal_message(
                        {
                            "type": MessageType.RESPONSE_READY.value,
                            "payload": {
                                "text": llm_response,
                                "session_id": session_id,
                            },
                            "timestamp": time.time(),
                        },
                        connection_id,
                    )
            else:
                # Normal conversation - send LLM response
                llm_response = final_state.get("llm_response", "")
                if llm_response:
                    logger.info(f"💬 AI回复: {llm_response[:100]}...")
                    await self.manager.send_personal_message(
                        {
                            "type": MessageType.RESPONSE_READY.value,
                            "payload": {
                                "text": llm_response,
                                "session_id": session_id,
                            },
                            "timestamp": time.time(),
                        },
                        connection_id,
                    )
                else:
                    # No response - send error
                    error_msg = final_state.get("error", "No response generated")
                    await self._send_error(connection_id, error_msg)

            # Update states
            self.manager.set_state(connection_id, AgentState.RESPONDING)
            await self._broadcast_state_change(connection_id, AgentState.RESPONDING)

            self.manager.set_state(connection_id, AgentState.IDLE)
            await self._broadcast_state_change(connection_id, AgentState.IDLE)

        except Exception as e:
            logger.error(f"Text message handling error: {e}")
            await self._send_error(connection_id, f"Failed to process text: {e}")
            self.manager.set_state(connection_id, AgentState.ERROR)
            await self._broadcast_state_change(connection_id, AgentState.ERROR)

    async def _handle_launch_game(self, connection_id: str, payload: dict) -> None:
        """Handle LAUNCH_GAME message - Phase 6 (placeholder)"""
        logger.info(f"Launch game request received from {connection_id}")
        await self._send_error(connection_id, "Launch game not yet implemented")

    async def _send_error(self, connection_id: str, message: str) -> None:
        """Send error message to client"""
        error_response = ErrorResponse(code="ERROR", message=message)
        await self.manager.send_personal_message(
            {
                "type": MessageType.ERROR.value,
                "payload": error_response.model_dump(),
                "timestamp": time.time(),
            },
            connection_id,
        )

    async def _broadcast_state_change(self, connection_id: str, state: AgentState) -> None:
        """Broadcast state change to all connections"""
        await self.manager.broadcast_state_change(state)

    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return self.manager.get_connection_count()


# Singleton instance
_websocket_handler: Optional[WebSocketHandler] = None


def get_websocket_handler() -> WebSocketHandler:
    """Get or create WebSocket handler singleton"""
    global _websocket_handler
    if _websocket_handler is None:
        _websocket_handler = WebSocketHandler()
    return _websocket_handler
