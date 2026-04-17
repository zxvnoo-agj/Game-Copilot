"""Authentication state manager service for handling Bilibili QR authentication flow.

This service manages authentication sessions, queues search requests during authentication,
and handles auto-retry after successful authentication.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass, field

from mcp.auth.bilibili_auth import BilibiliAuth

logger = logging.getLogger(__name__)


@dataclass
class AuthSession:
    """Represents an active authentication session."""
    
    connection_id: str
    auth_provider: str
    start_time: datetime = field(default_factory=datetime.utcnow)
    pending_query: Optional[str] = None
    status: str = "pending"  # pending, scanning, confirming, done, timeout, error, cancelled
    callback: Optional[Callable[[str, Dict[str, Any]], None]] = None


class AuthStateService:
    """Manages authentication state across WebSocket connections.
    
    This service handles:
    - Tracking active authentication sessions by connection ID
    - Queuing search requests during authentication
    - Auto-retrying searches after successful authentication
    - Coordinating with WebSocket handler for status updates
    """
    
    def __init__(self):
        self._sessions: Dict[str, AuthSession] = {}
        self._bilibili_auth = BilibiliAuth()
        self._status_polling_interval = 2.0  # seconds
        self._polling_tasks: Dict[str, asyncio.Task] = {}
    
    def create_session(
        self, 
        connection_id: str, 
        auth_provider: str = "bilibili",
        pending_query: Optional[str] = None,
        status_callback: Optional[Callable[[str, Dict[str, Any]], None]] = None
    ) -> AuthSession:
        """Create a new authentication session.
        
        Args:
            connection_id: WebSocket connection ID
            auth_provider: Authentication provider (default: bilibili)
            pending_query: Original search query to retry after auth
            status_callback: Callback for status updates (connection_id, status_payload)
        
        Returns:
            AuthSession object
        """
        # Cancel any existing session for this connection
        self.cancel_session(connection_id)
        
        session = AuthSession(
            connection_id=connection_id,
            auth_provider=auth_provider,
            pending_query=pending_query,
            status=auth_provider,
            callback=status_callback
        )
        
        self._sessions[connection_id] = session
        
        # Set up Bilibili auth callback
        if auth_provider == "bilibili":
            self._bilibili_auth.set_pending_query(pending_query) if pending_query else None
            self._bilibili_auth.set_status_callback(
                lambda status, message, next_step: self._on_auth_status_update(
                    connection_id, status, message, next_step
                )
            )
        
        logger.info(f"Created auth session for connection {connection_id}, provider={auth_provider}")
        return session
    
    def get_session(self, connection_id: str) -> Optional[AuthSession]:
        """Get authentication session by connection ID.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            AuthSession if exists, None otherwise
        """
        return self._sessions.get(connection_id)
    
    def cancel_session(self, connection_id: str) -> None:
        """Cancel authentication session.
        
        Args:
            connection_id: WebSocket connection ID
        """
        if connection_id in self._sessions:
            session = self._sessions[connection_id]
            session.status = "cancelled"
            
            # Cancel polling task if exists
            if connection_id in self._polling_tasks:
                self._polling_tasks[connection_id].cancel()
                del self._polling_tasks[connection_id]
            
            # Cancel auth session
            if session.auth_provider == "bilibili":
                self._bilibili_auth.cancel_auth()
            
            del self._sessions[connection_id]
            logger.info(f"Cancelled auth session for connection {connection_id}")
    
    async def start_auth_flow(self, connection_id: str) -> Dict[str, Any]:
        """Start authentication flow for a connection.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            Dictionary with QR code data or error info
        """
        session = self.get_session(connection_id)
        if not session:
            return {
                "provider": "bilibili",
                "error": "no_session",
                "message": "No active authentication session. Please initiate search first.",
                "retryable": True
            }
        
        if session.auth_provider != "bilibili":
            return {
                "provider": session.auth_provider,
                "error": "unsupported_provider",
                "message": f"Provider {session.auth_provider} is not supported.",
                "retryable": False
            }
        
        try:
            # Generate QR code for WebSocket
            qr_data = await self._bilibili_auth.generate_qrcode_for_websocket()
            
            # Start polling for status updates
            self._start_status_polling(connection_id)
            
            return qr_data
            
        except Exception as e:
            logger.error(f"Failed to start auth flow: {e}")
            return {
                "provider": "bilibili",
                "error": "generation_failed",
                "message": f"Failed to generate QR code: {str(e)}",
                "retryable": True
            }
    
    async def check_auth_status(self, connection_id: str) -> Dict[str, Any]:
        """Check current authentication status.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            Dictionary with auth status
        """
        session = self.get_session(connection_id)
        if not session:
            return {
                "provider": "bilibili",
                "status": "error",
                "message": "No active authentication session.",
            }
        
        if session.auth_provider != "bilibili":
            return {
                "provider": session.auth_provider,
                "status": "error",
                "message": f"Provider {session.auth_provider} is not supported.",
            }
        
        return await self._bilibili_auth.check_auth_status_for_websocket()
    
    def _start_status_polling(self, connection_id: str) -> None:
        """Start background task to poll auth status.
        
        Args:
            connection_id: WebSocket connection ID
        """
        if connection_id in self._polling_tasks:
            self._polling_tasks[connection_id].cancel()
        
        task = asyncio.create_task(
            self._poll_auth_status(connection_id),
            name=f"auth_polling_{connection_id}"
        )
        self._polling_tasks[connection_id] = task
    
    async def _poll_auth_status(self, connection_id: str) -> None:
        """Poll authentication status and send updates.
        
        Args:
            connection_id: WebSocket connection ID
        """
        try:
            while True:
                await asyncio.sleep(self._status_polling_interval)
                
                session = self.get_session(connection_id)
                if not session or session.status in ["done", "timeout", "error", "cancelled"]:
                    break
                
                # Check status
                status_data = await self.check_auth_status(connection_id)
                new_status = status_data.get("status", "unknown")
                
                # Update session status
                if new_status != session.status:
                    session.status = new_status
                    
                    # Send status update
                    if session.callback:
                        session.callback(connection_id, {
                            "type": "AUTH_STATUS",
                            "payload": status_data
                        })
                    
                    # If auth is complete, trigger auto-retry
                    if new_status == "done":
                        await self._handle_auth_success(connection_id)
                        break
                    
                    # If timeout or error, stop polling
                    if new_status in ["timeout", "error"]:
                        break
                        
        except asyncio.CancelledError:
            logger.debug(f"Auth polling cancelled for {connection_id}")
        except Exception as e:
            logger.error(f"Error polling auth status: {e}")
    
    async def _handle_auth_success(self, connection_id: str) -> None:
        """Handle successful authentication.
        
        Args:
            connection_id: WebSocket connection ID
        """
        session = self.get_session(connection_id)
        if not session:
            return
        
        # Get pending query
        pending_query = self._bilibili_auth.get_pending_query()
        
        # Send auth success message
        if session.callback:
            session.callback(connection_id, {
                "type": "AUTH_SUCCESS",
                "payload": {
                    "provider": "bilibili",
                    "message": "Login successful! Credentials saved.",
                    "auto_retry": pending_query is not None,
                    "original_query": pending_query
                }
            })
        
        # Clean up session
        if connection_id in self._polling_tasks:
            del self._polling_tasks[connection_id]
        
        if connection_id in self._sessions:
            del self._sessions[connection_id]
        
        logger.info(f"Auth success for {connection_id}, auto_retry={pending_query is not None}")
    
    def _on_auth_status_update(
        self, 
        connection_id: str, 
        status: str, 
        message: str, 
        next_step: Optional[str]
    ) -> None:
        """Handle auth status updates from BilibiliAuth.
        
        Args:
            connection_id: WebSocket connection ID
            status: Auth status
            message: Status message
            next_step: Next step instructions
        """
        session = self.get_session(connection_id)
        if session and session.callback:
            session.callback(connection_id, {
                "type": "AUTH_STATUS",
                "payload": {
                    "provider": "bilibili",
                    "status": status,
                    "message": message,
                    "next_step": next_step
                }
            })
    
    def has_pending_query(self, connection_id: str) -> bool:
        """Check if there's a pending query for auto-retry.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            True if there's a pending query, False otherwise
        """
        session = self.get_session(connection_id)
        return session is not None and session.pending_query is not None
    
    def get_and_clear_pending_query(self, connection_id: str) -> Optional[str]:
        """Get and clear pending query.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            The pending query if exists, None otherwise
        """
        session = self.get_session(connection_id)
        if session:
            query = session.pending_query
            session.pending_query = None
            return query
        return None
    
    async def retry_search_after_auth(self, connection_id: str) -> Optional[str]:
        """Get pending query for auto-retry after auth success.
        
        Args:
            connection_id: WebSocket connection ID
        
        Returns:
            The pending query to retry, or None if no query pending
        """
        return self.get_and_clear_pending_query(connection_id)


# Singleton instance
_auth_state_service: Optional[AuthStateService] = None


def get_auth_state_service() -> AuthStateService:
    """Get or create auth state service singleton."""
    global _auth_state_service
    if _auth_state_service is None:
        _auth_state_service = AuthStateService()
    return _auth_state_service
