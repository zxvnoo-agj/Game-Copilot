"""
Integration tests for User Story 1 - Voice Interaction
Tests WebSocket communication and complete voice session flow
"""

import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from services.websocket_handler import ConnectionManager, WebSocketHandler
from models.base import AgentState, MessageType


class TestConnectionManager:
    """Test WebSocket connection management"""

    @pytest.fixture
    def connection_manager(self):
        """Create fresh ConnectionManager"""
        manager = ConnectionManager()
        return manager

    @pytest.mark.asyncio
    async def test_connect(self, connection_manager):
        """Test client connection"""
        mock_websocket = AsyncMock()

        await connection_manager.connect(mock_websocket, "test-conn-1")

        assert "test-conn-1" in connection_manager.active_connections
        assert connection_manager.get_state("test-conn-1") == AgentState.IDLE

    @pytest.mark.asyncio
    async def test_disconnect(self, connection_manager):
        """Test client disconnection"""
        mock_websocket = AsyncMock()

        await connection_manager.connect(mock_websocket, "test-conn-1")
        connection_manager.disconnect("test-conn-1")

        assert "test-conn-1" not in connection_manager.active_connections

    @pytest.mark.asyncio
    async def test_send_personal_message(self, connection_manager):
        """Test sending message to specific client"""
        mock_websocket = AsyncMock()

        await connection_manager.connect(mock_websocket, "test-conn-1")

        message = {"type": "TEST", "payload": {"data": "test"}}
        await connection_manager.send_personal_message(message, "test-conn-1")

        mock_websocket.send_json.assert_called_once()
        sent_message = mock_websocket.send_json.call_args[0][0]
        assert sent_message["type"] == "TEST"

    @pytest.mark.asyncio
    async def test_broadcast_state_change(self, connection_manager):
        """Test broadcasting state change to all clients"""
        mock_websocket1 = AsyncMock()
        mock_websocket2 = AsyncMock()

        await connection_manager.connect(mock_websocket1, "test-conn-1")
        await connection_manager.connect(mock_websocket2, "test-conn-2")

        await connection_manager.broadcast_state_change(AgentState.LISTENING)

        mock_websocket1.send_json.assert_called_once()
        mock_websocket2.send_json.assert_called_once()

    def test_set_and_get_state(self, connection_manager):
        """Test setting and getting connection state"""
        connection_manager.set_state("test-conn-1", AgentState.LISTENING)

        assert connection_manager.get_state("test-conn-1") == AgentState.LISTENING

        connection_manager.set_state("test-conn-1", AgentState.IDLE)
        assert connection_manager.get_state("test-conn-1") == AgentState.IDLE

    def test_get_state_unknown_connection(self, connection_manager):
        """Test getting state for unknown connection returns IDLE"""
        assert connection_manager.get_state("unknown-conn") == AgentState.IDLE


class TestWebSocketHandler:
    """Test WebSocketHandler"""

    @pytest.fixture
    def handler(self):
        """Create WebSocketHandler"""
        return WebSocketHandler()

    @pytest.mark.asyncio
    async def test_handle_connection(self, handler):
        """Test handling WebSocket connection"""
        mock_websocket = AsyncMock()
        mock_websocket.receive_text = AsyncMock(
            side_effect=[
                json.dumps({"type": "START_VOICE_SESSION"}),
                Exception("Connection closed"),  # Simulate connection close
            ]
        )

        try:
            await handler.handle_connection(mock_websocket)
        except:
            pass  # Expected due to mock exception

        assert handler._connection_counter == 1
        assert "conn_1" not in handler.manager.active_connections  # Should be cleaned up

    @pytest.mark.asyncio
    async def test_handle_message_start_voice_session(self, handler):
        """Test handling START_VOICE_SESSION message"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        message = json.dumps({"type": MessageType.START_VOICE_SESSION.value})

        # Mock the voice session service to avoid actual service calls
        with patch.object(
            handler.voice_session_service, "start_session", new_callable=AsyncMock
        ) as mock_start:
            mock_session = Mock()
            mock_session.id = "test-session-id"
            mock_start.return_value = mock_session

            await handler._handle_message("test-conn-1", message)

            mock_start.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_message_stop_voice_session(self, handler):
        """Test handling STOP_VOICE_SESSION message"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        message = json.dumps({"type": MessageType.STOP_VOICE_SESSION.value})

        # Mock the services
        with (
            patch.object(handler.voice_session_service, "get_current_session") as mock_get_session,
            patch.object(
                handler.voice_session_service, "get_response", new_callable=AsyncMock
            ) as mock_get_response,
            patch.object(
                handler.voice_session_service, "complete_session", new_callable=AsyncMock
            ) as mock_complete,
        ):
            mock_session = Mock()
            mock_session.transcription = "Hello"
            mock_get_session.return_value = mock_session
            mock_get_response.return_value = "Hi there!"

            await handler._handle_message("test-conn-1", message)

            mock_complete.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_invalid_json(self, handler):
        """Test handling invalid JSON"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        invalid_message = "not valid json"

        await handler._handle_message("test-conn-1", invalid_message)

        # Should send error response
        assert handler.manager.active_connections["test-conn-1"].send_json.called

    @pytest.mark.asyncio
    async def test_handle_unknown_message_type(self, handler):
        """Test handling unknown message type"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        message = json.dumps({"type": "UNKNOWN_TYPE"})

        await handler._handle_message("test-conn-1", message)

        # Should send error response
        calls = handler.manager.active_connections["test-conn-1"].send_json.call_args_list
        assert len(calls) > 0


class TestErrorHandling:
    """Test error handling in WebSocket communication"""

    @pytest.fixture
    def handler(self):
        """Create WebSocketHandler"""
        return WebSocketHandler()

    @pytest.mark.asyncio
    async def test_start_session_error_handling(self, handler):
        """Test error handling when starting voice session fails"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        from services.voice_session_service import ASRModelNotLoadedError

        with patch.object(
            handler.voice_session_service, "start_session", new_callable=AsyncMock
        ) as mock_start:
            mock_start.side_effect = ASRModelNotLoadedError("ASR not loaded")

            message = json.dumps({"type": MessageType.START_VOICE_SESSION.value})
            await handler._handle_message("test-conn-1", message)

            # Should send error response
            calls = handler.manager.active_connections["test-conn-1"].send_json.call_args_list
            error_sent = any("error" in str(call).lower() for call in calls)
            assert error_sent

    @pytest.mark.asyncio
    async def test_llm_api_key_error_handling(self, handler):
        """Test error handling for LLM API key missing"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        from services.voice_session_service import LLMAPIKeyMissingError

        with (
            patch.object(handler.voice_session_service, "get_current_session") as mock_get_session,
            patch.object(
                handler.voice_session_service, "get_response", new_callable=AsyncMock
            ) as mock_get_response,
        ):
            mock_session = Mock()
            mock_session.transcription = "Hello"
            mock_get_session.return_value = mock_session
            mock_get_response.side_effect = LLMAPIKeyMissingError("No API key")

            message = json.dumps({"type": MessageType.STOP_VOICE_SESSION.value})
            await handler._handle_message("test-conn-1", message)

            # Should handle error gracefully
            assert handler.manager.active_connections["test-conn-1"].send_json.called

    @pytest.mark.asyncio
    async def test_network_error_handling(self, handler):
        """Test error handling for network errors"""
        await handler.manager.connect(AsyncMock(), "test-conn-1")

        from services.voice_session_service import NetworkError

        with (
            patch.object(handler.voice_session_service, "get_current_session") as mock_get_session,
            patch.object(
                handler.voice_session_service, "get_response", new_callable=AsyncMock
            ) as mock_get_response,
        ):
            mock_session = Mock()
            mock_session.transcription = "Hello"
            mock_get_session.return_value = mock_session
            mock_get_response.side_effect = NetworkError("Connection failed")

            message = json.dumps({"type": MessageType.STOP_VOICE_SESSION.value})
            await handler._handle_message("test-conn-1", message)

            # Should handle error gracefully
            assert handler.manager.active_connections["test-conn-1"].send_json.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
