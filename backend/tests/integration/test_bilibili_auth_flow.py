"""Integration tests for Bilibili authentication flow via WebSocket.

Tests the full authentication flow including:
- AUTH_REQUIRED message generation
- QR code data format
- Status polling
- Auto-retry mechanism
"""

import pytest
import pytest_asyncio
import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from services.auth_state_service import AuthStateService, get_auth_state_service
from services.websocket_handler import WebSocketHandler, ConnectionManager
from mcp.auth.bilibili_auth import BilibiliAuth
from mcp.exceptions import AuthenticationError


@pytest.fixture
def auth_state_service():
    """Create a fresh AuthStateService for each test."""
    return AuthStateService()


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket connection."""
    ws = AsyncMock()
    ws.send_json = AsyncMock()
    return ws


class TestBilibiliAuthFlow:
    """Test Bilibili QR authentication flow."""

    @pytest.mark.asyncio
    async def test_auth_required_message_generation(self, auth_state_service):
        """Test that AUTH_REQUIRED payload contains all required fields."""
        connection_id = "test_conn_1"
        query = "原神攻略"
        
        # Create auth session
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query=query
        )
        
        # Mock the QR code generation
        with patch.object(
            BilibiliAuth, 
            'generate_qrcode_for_websocket', 
            new_callable=AsyncMock
        ) as mock_generate:
            mock_generate.return_value = {
                "provider": "bilibili",
                "qrcode_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
                "qrcode_terminal": "███████...",
                "expires_at": "2026-04-11T10:35:00Z",
                "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)"
            }
            
            result = await auth_state_service.start_auth_flow(connection_id)
        
        # Verify payload schema
        assert result["provider"] == "bilibili"
        assert result["qrcode_data"].startswith("data:image/png;base64,")
        assert result["qrcode_terminal"] == "███████..."
        assert "expires_at" in result
        assert result["message"] == "Please scan the QR code with Bilibili App (valid for 180 seconds)"
    
    @pytest.mark.asyncio
    async def test_qr_code_data_format(self, auth_state_service):
        """Test QR code data format validation."""
        connection_id = "test_conn_2"
        
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test query"
        )
        
        with patch.object(
            BilibiliAuth, 
            'generate_qrcode_for_websocket', 
            new_callable=AsyncMock
        ) as mock_generate:
            mock_generate.return_value = {
                "provider": "bilibili",
                "qrcode_data": "data:image/png;base64,test_data",
                "qrcode_terminal": "terminal_art",
                "expires_at": "2026-04-11T10:35:00Z",
                "message": "Test message"
            }
            
            result = await auth_state_service.start_auth_flow(connection_id)
        
        # Verify it's a valid base64 data URI
        assert result["qrcode_data"].startswith("data:image/png;base64,")
        assert len(result["qrcode_data"]) > len("data:image/png;base64,")
        
        # Verify expires_at is a valid ISO timestamp
        expires = datetime.fromisoformat(result["expires_at"].replace("Z", "+00:00"))
        assert isinstance(expires, datetime)
    
    @pytest.mark.asyncio
    async def test_status_polling_transitions(self, auth_state_service):
        """Test auth status transitions during polling."""
        connection_id = "test_conn_3"
        
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test query"
        )
        
        with patch.object(
            BilibiliAuth, 
            'generate_qrcode_for_websocket', 
            new_callable=AsyncMock
        ) as mock_generate:
            mock_generate.return_value = {
                "provider": "bilibili",
                "qrcode_data": "data:image/png;base64,test",
                "expires_at": "2026-04-11T10:35:00Z",
                "message": "Test"
            }
            
            await auth_state_service.start_auth_flow(connection_id)
        
        # Mock status checks
        status_sequence = [
            {"provider": "bilibili", "status": "pending", "message": "Waiting..."},
            {"provider": "bilibili", "status": "scanning", "message": "Scanned"},
            {"provider": "bilibili", "status": "confirming", "message": "Confirming"},
            {"provider": "bilibili", "status": "done", "message": "Done"},
        ]
        
        with patch.object(
            BilibiliAuth,
            'check_auth_status_for_websocket',
            new_callable=AsyncMock
        ) as mock_check:
            mock_check.side_effect = status_sequence
            
            # Manually call check_auth_status multiple times
            for expected_status in status_sequence:
                result = await auth_state_service.check_auth_status(connection_id)
                assert result["status"] == expected_status["status"]
                assert result["message"] == expected_status["message"]
    
    @pytest.mark.asyncio
    async def test_auto_retry_mechanism(self, auth_state_service):
        """Test that pending query is queued and available for auto-retry."""
        connection_id = "test_conn_4"
        original_query = "艾尔登法环攻略"
        
        session = auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query=original_query
        )
        
        # Verify pending query is stored
        assert auth_state_service.has_pending_query(connection_id) is True
        
        # Simulate auth success and get pending query for retry
        pending = await auth_state_service.retry_search_after_auth(connection_id)
        assert pending == original_query
        
        # Verify it's cleared after retrieval
        assert auth_state_service.get_and_clear_pending_query(connection_id) is None
    
    @pytest.mark.asyncio
    async def test_cancel_auth_session(self, auth_state_service):
        """Test that auth session can be cancelled."""
        connection_id = "test_conn_5"
        
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test"
        )
        
        assert auth_state_service.get_session(connection_id) is not None
        
        auth_state_service.cancel_session(connection_id)
        
        assert auth_state_service.get_session(connection_id) is None
        assert auth_state_service.has_pending_query(connection_id) is False
    
    @pytest.mark.asyncio
    async def test_unsupported_provider(self, auth_state_service):
        """Test error handling for unsupported auth provider."""
        connection_id = "test_conn_6"
        
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="unsupported_provider",
            pending_query="test"
        )
        
        result = await auth_state_service.start_auth_flow(connection_id)
        
        assert "error" in result
        assert result["error"] == "unsupported_provider"
        assert result["retryable"] is False
    
    @pytest.mark.asyncio
    async def test_qr_generation_failure(self, auth_state_service):
        """Test handling of QR code generation failure."""
        connection_id = "test_conn_7"
        
        auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test"
        )
        
        with patch.object(
            BilibiliAuth, 
            'generate_qrcode_for_websocket', 
            new_callable=AsyncMock
        ) as mock_generate:
            mock_generate.side_effect = AuthenticationError("Network error")
            
            result = await auth_state_service.start_auth_flow(connection_id)
        
        assert "error" in result
        assert result["error"] == "generation_failed"
        assert "Network error" in result["message"]
        assert result["retryable"] is True


class TestWebSocketAuthHandlers:
    """Test WebSocket handler auth message routing."""

    @pytest.mark.asyncio
    async def test_websocket_handler_sends_auth_required(self, mock_websocket):
        """Test that WebSocket handler can send AUTH_REQUIRED messages."""
        handler = WebSocketHandler()
        connection_id = handler._get_next_connection_id()
        
        await handler.manager.connect(mock_websocket, connection_id)
        
        with patch.object(
            handler.auth_state_service,
            'create_session',
            return_value=MagicMock()
        ):
            with patch.object(
                handler.auth_state_service,
                'start_auth_flow',
                new_callable=AsyncMock
            ) as mock_start:
                mock_start.return_value = {
                    "provider": "bilibili",
                    "qrcode_data": "data:image/png;base64,test",
                    "expires_at": "2026-04-11T10:35:00Z",
                    "message": "Test"
                }
                
                await handler._send_auth_required(connection_id, "test query")
        
        # Verify message was sent via WebSocket
        assert mock_websocket.send_json.called
        call_args = mock_websocket.send_json.call_args[0][0]
        assert call_args["type"] == "AUTH_REQUIRED"
        assert call_args["payload"]["provider"] == "bilibili"
    
    @pytest.mark.asyncio
    async def test_websocket_handler_auth_status_request(self, mock_websocket):
        """Test AUTH_STATUS message handling."""
        handler = WebSocketHandler()
        connection_id = handler._get_next_connection_id()
        
        await handler.manager.connect(mock_websocket, connection_id)
        
        # Create auth session first
        handler.auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test query"
        )
        
        with patch.object(
            handler.auth_state_service,
            'check_auth_status',
            new_callable=AsyncMock
        ) as mock_check:
            mock_check.return_value = {
                "provider": "bilibili",
                "status": "done",
                "message": "Login successful!"
            }
            
            await handler._handle_auth_status_request(connection_id, {})
        
        # Verify status message was sent
        assert mock_websocket.send_json.called
        call_args = mock_websocket.send_json.call_args[0][0]
        assert call_args["type"] == "AUTH_STATUS"
        assert call_args["payload"]["status"] == "done"
    
    @pytest.mark.asyncio
    async def test_websocket_handler_cancel_auth(self, mock_websocket):
        """Test CANCEL_AUTH message handling."""
        handler = WebSocketHandler()
        connection_id = handler._get_next_connection_id()
        
        await handler.manager.connect(mock_websocket, connection_id)
        
        # Create auth session
        handler.auth_state_service.create_session(
            connection_id=connection_id,
            auth_provider="bilibili",
            pending_query="test query"
        )
        
        await handler._handle_cancel_auth(connection_id, {})
        
        # Verify session is cancelled
        assert handler.auth_state_service.get_session(connection_id) is None
        
        # Verify error message was sent
        assert mock_websocket.send_json.called
        call_args = mock_websocket.send_json.call_args[0][0]
        assert call_args["type"] == "AUTH_ERROR"
        assert call_args["payload"]["error"] == "cancelled"
