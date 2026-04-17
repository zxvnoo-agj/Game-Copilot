"""Bilibili authentication module for MCP search tools.

This module provides credential management and QR code login flow for Bilibili API.
Based on the reference implementation from 001-pixel-pet-companion/mcp_server.py.
"""

import json
import os
import io
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Callable, Dict, Any

from bilibili_api import Credential
from bilibili_api.login_v2 import QrCodeLogin, QrCodeLoginEvents
from PIL import Image

from ..exceptions import AuthenticationError


# Default credential file path
DEFAULT_CREDENTIAL_PATH = Path(__file__).parent / "bili_credential.json"

# QR code expires in 180 seconds
QR_CODE_TIMEOUT_SECONDS = 180


class BilibiliAuth:
    """Manages Bilibili authentication and credentials.

    This class handles:
    - Loading and saving credentials from/to JSON file
    - QR code login flow for first-time authentication
    - Credential validation
    - WebSocket integration for real-time auth status

    Attributes:
        credential_path: Path to the credential JSON file
        _credential: Cached Credential instance
        _login_session: Active QR code login session
        _status_callback: Optional callback for auth status updates
        _pending_query: Optional pending search query for auto-retry
    """

    def __init__(self, credential_path: Optional[str] = None):
        """Initialize Bilibili authentication manager.

        Args:
            credential_path: Custom path for credential file.
                           Defaults to bili_credential.json in the same directory.
        """
        self.credential_path = Path(credential_path) if credential_path else DEFAULT_CREDENTIAL_PATH
        self._credential: Optional[Credential] = None
        self._login_session: Optional[QrCodeLogin] = None
        self._status_callback: Optional[Callable[[str, str, Optional[str]], None]] = None
        self._pending_query: Optional[str] = None
        self._auth_start_time: Optional[datetime] = None

    def set_status_callback(self, callback: Callable[[str, str, Optional[str]], None]) -> None:
        """Set callback function for auth status updates.

        Args:
            callback: Function to call when auth status changes.
                     Signature: (status: str, message: str, next_step: Optional[str]) -> None
        """
        self._status_callback = callback

    def set_pending_query(self, query: str) -> None:
        """Store pending search query for auto-retry after auth success.

        Args:
            query: The original search query to retry after authentication
        """
        self._pending_query = query

    def get_pending_query(self) -> Optional[str]:
        """Get and clear pending search query.

        Returns:
            The pending query if exists, None otherwise
        """
        query = self._pending_query
        self._pending_query = None
        return query

    def _notify_status(self, status: str, message: str, next_step: Optional[str] = None) -> None:
        """Notify status callback if set.

        Args:
            status: Current auth status
            message: Human-readable status message
            next_step: Optional next step instructions
        """
        if self._status_callback:
            self._status_callback(status, message, next_step)

    def load_credential(self) -> Optional[Credential]:
        """Load credential from file.

        Returns:
            Credential object if file exists and is valid, None otherwise.
        """
        if not self.credential_path.exists():
            return None

        try:
            with open(self.credential_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            credential = Credential(
                sessdata=data.get("sessdata", ""),
                bili_jct=data.get("bili_jct", ""),
                buvid3=data.get("buvid3") or "",
                dedeuserid=data.get("dedeuserid", ""),
            )

            self._credential = credential
            return credential

        except (json.JSONDecodeError, KeyError, IOError) as e:
            # Invalid or corrupted credential file
            return None

    def save_credential(self, credential: Credential) -> None:
        """Save credential to file.

        Args:
            credential: Credential object to save
        """
        data = {
            "sessdata": credential.sessdata,
            "bili_jct": credential.bili_jct,
            "buvid3": credential.buvid3,
            "dedeuserid": credential.dedeuserid,
        }

        # Ensure directory exists
        self.credential_path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.credential_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        self._credential = credential

    def get_credential(self) -> Credential:
        """Get valid credential.

        Returns:
            Credential object

        Raises:
            AuthenticationError: If no valid credential is available
        """
        if self._credential:
            return self._credential

        credential = self.load_credential()
        if credential:
            return credential

        raise AuthenticationError(
            "Bilibili not authenticated. Please call login_interactive() first."
        )

    async def login_interactive(self) -> dict:
        """Start interactive QR code login flow.

        This method generates a QR code for the user to scan with the Bilibili app.

        Returns:
            Dictionary containing QR code information:
            - status: "qrcode_ready"
            - message: Instructions for user
            - qrcode_terminal: ASCII QR code for terminal display
            - next_step: Instructions for next action

        Raises:
            AuthenticationError: If login session cannot be created
        """
        # Check if already logged in
        existing_cred = self.load_credential()
        if existing_cred:
            return {
                "status": "already_logged_in",
                "message": "Already logged in to Bilibili",
            }

        try:
            # Create new login session
            self._login_session = QrCodeLogin()
            await self._login_session.generate_qrcode()
            self._auth_start_time = datetime.utcnow()

            # Get terminal QR code for display
            terminal_qr = self._login_session.get_qrcode_terminal()

            # Notify status
            self._notify_status(
                "pending",
                "Please scan the QR code with Bilibili App",
                "Use your Bilibili mobile app to scan the QR code"
            )

            return {
                "status": "qrcode_ready",
                "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)",
                "qrcode_terminal": terminal_qr,
                "next_step": "After scanning, call check_login_status() to complete login",
            }

        except Exception as e:
            self._notify_status("error", f"Failed to generate QR code: {str(e)}", None)
            raise AuthenticationError(f"Failed to generate QR code: {str(e)}")

    async def generate_qrcode_for_websocket(self) -> Dict[str, Any]:
        """Generate QR code data for WebSocket transmission.

        Returns:
            Dictionary containing:
            - provider: "bilibili"
            - qrcode_data: Base64 encoded PNG image
            - qrcode_terminal: ASCII art representation
            - expires_at: ISO 8601 timestamp when QR code expires
            - message: Human-readable instruction

        Raises:
            AuthenticationError: If QR code generation fails
        """
        # Check if already logged in
        existing_cred = self.load_credential()
        if existing_cred:
            return {
                "provider": "bilibili",
                "status": "already_logged_in",
                "message": "Already logged in to Bilibili",
            }

        try:
            # Create new login session
            self._login_session = QrCodeLogin()
            await self._login_session.generate_qrcode()
            self._auth_start_time = datetime.utcnow()

            # Get QR code image data
            qr_image = self._login_session.get_qrcode_image()
            
            # Convert to base64
            buffered = io.BytesIO()
            qr_image.save(buffered, format="PNG")
            qr_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

            # Get terminal representation
            terminal_qr = self._login_session.get_qrcode_terminal()

            # Calculate expiration time
            expires_at = datetime.utcnow() + timedelta(seconds=QR_CODE_TIMEOUT_SECONDS)

            return {
                "provider": "bilibili",
                "qrcode_data": f"data:image/png;base64,{qr_base64}",
                "qrcode_terminal": terminal_qr,
                "expires_at": expires_at.isoformat() + "Z",
                "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)",
            }

        except Exception as e:
            raise AuthenticationError(f"Failed to generate QR code: {str(e)}")

    def get_qr_code_data(self) -> Optional[bytes]:
        """Get QR code image bytes.

        Returns:
            PNG image bytes if QR code exists, None otherwise
        """
        if not self._login_session:
            return None
        
        try:
            qr_image = self._login_session.get_qrcode_image()
            buffered = io.BytesIO()
            qr_image.save(buffered, format="PNG")
            return buffered.getvalue()
        except Exception:
            return None

    async def check_login_status(self) -> dict:
        """Check QR code login status.

        This method should be called after the user scans the QR code.

        Returns:
            Dictionary containing login status:
            - status: One of "scanning", "confirming", "done", "timeout", "no_session"
            - message: Human-readable status message
            - next_step: Instructions for next action (if applicable)

        Note:
            Call this method repeatedly until status is "done" or "timeout".
            - scanning: User has scanned, waiting for confirmation
            - confirming: User confirmed, processing
            - done: Login successful, credentials saved
            - timeout: QR code expired, need to call login_interactive() again
            - no_session: No active login session
        """
        if not self._login_session:
            # Check if already logged in
            existing_cred = self.load_credential()
            if existing_cred:
                return {
                    "status": "already_logged_in",
                    "message": "Already logged in to Bilibili",
                }

            return {
                "status": "no_session",
                "message": "No active login session. Please call login_interactive() first.",
            }

        try:
            state = await self._login_session.check_state()

            if state == QrCodeLoginEvents.SCAN:
                self._notify_status(
                    "scanning",
                    "QR code scanned, waiting for user confirmation...",
                    "Please confirm login in the Bilibili App"
                )
                return {
                    "status": "scanning",
                    "message": "QR code scanned, waiting for user confirmation...",
                    "next_step": "Please confirm login in the Bilibili App, then call check_login_status() again",
                }

            elif state == QrCodeLoginEvents.CONF:
                self._notify_status(
                    "confirming",
                    "User confirmed, processing...",
                    "Please wait a moment"
                )
                return {
                    "status": "confirming",
                    "message": "User confirmed, processing...",
                    "next_step": "Please wait 2 seconds and call check_login_status() again",
                }

            elif state == QrCodeLoginEvents.TIMEOUT:
                self._login_session = None
                self._auth_start_time = None
                self._notify_status(
                    "timeout",
                    "QR code expired. Please try again.",
                    "Generate a new QR code to continue"
                )
                return {
                    "status": "timeout",
                    "message": "QR code expired. Please call login_interactive() to generate a new one.",
                }

            elif state == QrCodeLoginEvents.DONE:
                # Login successful, save credentials
                credential = self._login_session.get_credential()
                self.save_credential(credential)
                self._login_session = None
                self._auth_start_time = None

                self._notify_status(
                    "done",
                    "Login successful! Credentials saved.",
                    None
                )

                return {
                    "status": "done",
                    "message": "Login successful! Credentials saved.",
                }

            else:
                return {
                    "status": "unknown",
                    "message": f"Unknown login state: {state}",
                }

        except Exception as e:
            self._notify_status("error", f"Failed to check login status: {str(e)}", None)
            raise AuthenticationError(f"Failed to check login status: {str(e)}")

    async def check_auth_status_for_websocket(self) -> Dict[str, Any]:
        """Check authentication status and return WebSocket-compatible format.

        Returns:
            Dictionary containing:
            - provider: "bilibili"
            - status: One of "pending", "scanning", "confirming", "timeout", "done", "error"
            - message: Human-readable status message
            - next_step: Optional instructions for next user action
        """
        if not self._login_session:
            # Check if already logged in
            existing_cred = self.load_credential()
            if existing_cred:
                return {
                    "provider": "bilibili",
                    "status": "done",
                    "message": "Already logged in to Bilibili",
                }

            return {
                "provider": "bilibili",
                "status": "error",
                "message": "No active login session. Please call generate_qrcode_for_websocket() first.",
            }

        try:
            state = await self._login_session.check_state()

            if state == QrCodeLoginEvents.SCAN:
                return {
                    "provider": "bilibili",
                    "status": "scanning",
                    "message": "QR code scanned, waiting for user confirmation...",
                    "next_step": "Please confirm login in the Bilibili App",
                }

            elif state == QrCodeLoginEvents.CONF:
                return {
                    "provider": "bilibili",
                    "status": "confirming",
                    "message": "User confirmed, processing...",
                    "next_step": "Please wait a moment",
                }

            elif state == QrCodeLoginEvents.TIMEOUT:
                self._login_session = None
                self._auth_start_time = None
                return {
                    "provider": "bilibili",
                    "status": "timeout",
                    "message": "QR code expired. Please try again.",
                    "next_step": "Generate a new QR code to continue",
                }

            elif state == QrCodeLoginEvents.DONE:
                # Login successful, save credentials
                credential = self._login_session.get_credential()
                self.save_credential(credential)
                self._login_session = None
                self._auth_start_time = None

                return {
                    "provider": "bilibili",
                    "status": "done",
                    "message": "Login successful! Credentials saved.",
                }

            else:
                return {
                    "provider": "bilibili",
                    "status": "pending",
                    "message": "Waiting for QR code scan...",
                    "next_step": "Please scan the QR code with Bilibili App",
                }

        except Exception as e:
            return {
                "provider": "bilibili",
                "status": "error",
                "message": f"Failed to check login status: {str(e)}",
                "next_step": "Please try again",
            }

    def is_qr_code_expired(self) -> bool:
        """Check if the current QR code has expired.

        Returns:
            True if QR code has expired or no session exists, False otherwise
        """
        if not self._auth_start_time:
            return True
        
        elapsed = (datetime.utcnow() - self._auth_start_time).total_seconds()
        return elapsed > QR_CODE_TIMEOUT_SECONDS

    def get_remaining_time(self) -> int:
        """Get remaining time for QR code in seconds.

        Returns:
            Remaining seconds before QR code expires, 0 if expired or no session
        """
        if not self._auth_start_time:
            return 0
        
        elapsed = (datetime.utcnow() - self._auth_start_time).total_seconds()
        remaining = QR_CODE_TIMEOUT_SECONDS - elapsed
        return max(0, int(remaining))

    async def validate_credential(self) -> bool:
        """Validate if current credential is still valid.

        Returns:
            True if credential is valid, False otherwise
        """
        try:
            credential = self.get_credential()

            # Try to get user info to verify credential
            from bilibili_api import user

            if not credential.dedeuserid:
                return False

            u = user.User(uid=int(credential.dedeuserid), credential=credential)
            await u.get_user_info()

            return True

        except Exception:
            return False

    def logout(self) -> None:
        """Clear credentials and logout.

        Removes the credential file if it exists.
        """
        self._credential = None
        self._login_session = None
        self._auth_start_time = None
        self._pending_query = None

        if self.credential_path.exists():
            self.credential_path.unlink()

    def cancel_auth(self) -> None:
        """Cancel the current authentication session."""
        self._login_session = None
        self._auth_start_time = None
        self._pending_query = None
