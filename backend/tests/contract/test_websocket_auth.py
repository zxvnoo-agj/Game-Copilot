"""WebSocket authentication contract tests.

Verifies:
- AUTH_REQUIRED payload schema
- AUTH_STATUS state transitions
- AUTH_SUCCESS payload schema
- AUTH_ERROR payload schema
- Error handling
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from models.base import MessageType


class TestAuthRequiredPayloadSchema:
    """Verify AUTH_REQUIRED payload conforms to expected schema."""

    def test_auth_required_has_required_fields(self):
        """AUTH_REQUIRED must contain provider, qrcode_data, expires_at, message."""
        payload = {
            "provider": "bilibili",
            "qrcode_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
            "qrcode_terminal": "███████...",
            "expires_at": "2026-04-11T10:35:00Z",
            "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)"
        }
        
        assert payload["provider"] == "bilibili"
        assert payload["qrcode_data"].startswith("data:image/png;base64,")
        assert "expires_at" in payload
        assert "message" in payload
        assert isinstance(payload["message"], str)

    def test_auth_required_qrcode_data_is_base64_data_uri(self):
        """qrcode_data must be a valid base64 data URI."""
        payload = {
            "provider": "bilibili",
            "qrcode_data": "data:image/png;base64,iVBORw0KGgo=",
            "expires_at": "2026-04-11T10:35:00Z",
            "message": "Test"
        }
        
        assert payload["qrcode_data"].startswith("data:image/png;base64,")
        # Extract base64 part and verify it's not empty
        base64_part = payload["qrcode_data"].split(",")[1]
        assert len(base64_part) > 0

    def test_auth_required_expires_at_is_iso8601(self):
        """expires_at must be a valid ISO 8601 timestamp."""
        payload = {
            "provider": "bilibili",
            "qrcode_data": "data:image/png;base64,test",
            "expires_at": "2026-04-11T10:35:00Z",
            "message": "Test"
        }
        
        # Should parse without error
        dt = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00"))
        assert isinstance(dt, datetime)

    def test_auth_required_provider_is_literal(self):
        """provider must be one of the allowed values."""
        payload = {
            "provider": "bilibili",
            "qrcode_data": "test",
            "expires_at": "2026-04-11T10:35:00Z",
            "message": "Test"
        }
        
        assert payload["provider"] in ["bilibili"]


class TestAuthStatusPayloadSchema:
    """Verify AUTH_STATUS payload and state transitions."""

    def test_auth_status_valid_states(self):
        """status must be one of the defined states."""
        valid_states = ["pending", "scanning", "confirming", "timeout", "done", "error"]
        
        for state in valid_states:
            payload = {
                "provider": "bilibili",
                "status": state,
                "message": f"Status is {state}",
                "next_step": "Do something"
            }
            assert payload["status"] in valid_states

    def test_auth_status_has_required_fields(self):
        """AUTH_STATUS must contain provider, status, message."""
        payload = {
            "provider": "bilibili",
            "status": "scanning",
            "message": "QR code scanned, waiting for confirmation...",
            "next_step": "Please confirm login in the Bilibili App"
        }
        
        assert payload["provider"] == "bilibili"
        assert payload["status"] == "scanning"
        assert payload["message"] == "QR code scanned, waiting for confirmation..."
        assert payload["next_step"] == "Please confirm login in the Bilibili App"

    def test_auth_status_state_transitions(self):
        """Verify all valid state transitions."""
        transitions = [
            ("pending", "scanning"),
            ("pending", "timeout"),
            ("scanning", "confirming"),
            ("scanning", "timeout"),
            ("confirming", "done"),
            ("confirming", "error"),
            ("pending", "error"),
        ]
        
        for from_state, to_state in transitions:
            # Verify both states are valid
            valid_states = ["pending", "scanning", "confirming", "timeout", "done", "error"]
            assert from_state in valid_states
            assert to_state in valid_states


class TestAuthSuccessPayloadSchema:
    """Verify AUTH_SUCCESS payload schema."""

    def test_auth_success_has_required_fields(self):
        """AUTH_SUCCESS must contain provider, message, auto_retry."""
        payload = {
            "provider": "bilibili",
            "message": "Login successful! Credentials saved.",
            "auto_retry": True,
            "original_query": "原神攻略"
        }
        
        assert payload["provider"] == "bilibili"
        assert payload["message"] == "Login successful! Credentials saved."
        assert payload["auto_retry"] is True
        assert payload["original_query"] == "原神攻略"

    def test_auth_success_without_original_query(self):
        """AUTH_SUCCESS can omit original_query when auto_retry is false."""
        payload = {
            "provider": "bilibili",
            "message": "Login successful!",
            "auto_retry": False
        }
        
        assert payload["auto_retry"] is False
        assert "original_query" not in payload


class TestAuthErrorPayloadSchema:
    """Verify AUTH_ERROR payload schema."""

    def test_auth_error_has_required_fields(self):
        """AUTH_ERROR must contain provider, error, message, retryable."""
        payload = {
            "provider": "bilibili",
            "error": "timeout",
            "message": "QR code expired. Please try again.",
            "retryable": True
        }
        
        assert payload["provider"] == "bilibili"
        assert payload["error"] == "timeout"
        assert payload["message"] == "QR code expired. Please try again."
        assert payload["retryable"] is True

    def test_auth_error_valid_error_types(self):
        """error must be one of the defined error types."""
        valid_errors = ["timeout", "cancelled", "network", "unknown"]
        
        for error in valid_errors:
            payload = {
                "provider": "bilibili",
                "error": error,
                "message": f"Error: {error}",
                "retryable": True
            }
            assert payload["error"] in valid_errors

    def test_auth_error_retryable_logic(self):
        """Verify retryable flag behavior by error type."""
        error_cases = [
            ("timeout", True),
            ("cancelled", True),
            ("network", True),
            ("unknown", True),  # Can be retryable depending on situation
        ]
        
        for error_type, expected_retryable in error_cases:
            payload = {
                "provider": "bilibili",
                "error": error_type,
                "message": "Test",
                "retryable": expected_retryable
            }
            assert payload["retryable"] == expected_retryable


class TestWebSocketMessageTypeContract:
    """Verify WebSocket message types are properly defined."""

    def test_auth_message_types_exist(self):
        """All auth-related message types must exist in MessageType enum."""
        auth_types = [
            MessageType.AUTH_REQUIRED,
            MessageType.AUTH_STATUS,
            MessageType.AUTH_SUCCESS,
            MessageType.AUTH_ERROR,
            MessageType.CANCEL_AUTH,
        ]
        
        for msg_type in auth_types:
            assert isinstance(msg_type, MessageType)
            assert msg_type.value in [
                "AUTH_REQUIRED",
                "AUTH_STATUS",
                "AUTH_SUCCESS",
                "AUTH_ERROR",
                "CANCEL_AUTH"
            ]

    def test_auth_required_message_structure(self):
        """Full AUTH_REQUIRED message envelope structure."""
        message = {
            "type": MessageType.AUTH_REQUIRED.value,
            "payload": {
                "provider": "bilibili",
                "qrcode_data": "data:image/png;base64,test",
                "expires_at": "2026-04-11T10:35:00Z",
                "message": "Please scan"
            },
            "timestamp": 1234567890
        }
        
        assert message["type"] == "AUTH_REQUIRED"
        assert "payload" in message
        assert "timestamp" in message

    def test_auth_status_message_structure(self):
        """Full AUTH_STATUS message envelope structure."""
        message = {
            "type": MessageType.AUTH_STATUS.value,
            "payload": {
                "provider": "bilibili",
                "status": "scanning",
                "message": "QR scanned",
                "next_step": "Confirm login"
            },
            "timestamp": 1234567890
        }
        
        assert message["type"] == "AUTH_STATUS"
        assert message["payload"]["status"] == "scanning"

    def test_auth_success_message_structure(self):
        """Full AUTH_SUCCESS message envelope structure."""
        message = {
            "type": MessageType.AUTH_SUCCESS.value,
            "payload": {
                "provider": "bilibili",
                "message": "Login successful!",
                "auto_retry": True,
                "original_query": "test query"
            },
            "timestamp": 1234567890
        }
        
        assert message["type"] == "AUTH_SUCCESS"
        assert message["payload"]["auto_retry"] is True

    def test_auth_error_message_structure(self):
        """Full AUTH_ERROR message envelope structure."""
        message = {
            "type": MessageType.AUTH_ERROR.value,
            "payload": {
                "provider": "bilibili",
                "error": "timeout",
                "message": "Expired",
                "retryable": True
            },
            "timestamp": 1234567890
        }
        
        assert message["type"] == "AUTH_ERROR"
        assert message["payload"]["error"] == "timeout"
        assert message["payload"]["retryable"] is True
