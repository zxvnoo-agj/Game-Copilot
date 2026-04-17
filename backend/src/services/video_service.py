"""Video display service for opening videos on secondary monitors

Handles opening video URLs in browser on secondary monitor in borderless fullscreen.
"""

import logging
import os
import subprocess
import platform
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from services.monitor_service import get_monitor_service, MonitorInfo

logger = logging.getLogger(__name__)


class VideoServiceError(Exception):
    """Base exception for video service errors"""

    pass


class DisplayError(VideoServiceError):
    """Raised when video display fails"""

    pass


class BrowserNotFoundError(VideoServiceError):
    """Raised when no browser is found"""

    pass


class VideoService:
    """Service for displaying videos on secondary monitors"""

    def __init__(self):
        self.monitor_service = get_monitor_service()
        self._browser_paths = self._detect_browsers()

    def _detect_browsers(self) -> dict:
        """Detect available browsers"""
        browsers = {}
        system = platform.system()

        if system == "Windows":
            # Check for common Windows browsers
            program_files = Path(os.environ.get("ProgramFiles", "C:\\Program Files"))
            program_files_x86 = Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"))
            local_appdata = Path(os.environ.get("LOCALAPPDATA", ""))

            # Chrome
            chrome_paths = [
                program_files / "Google\\Chrome\\Application\\chrome.exe",
                program_files_x86 / "Google\\Chrome\\Application\\chrome.exe",
                local_appdata / "Google\\Chrome\\Application\\chrome.exe",
            ]
            for path in chrome_paths:
                if path.exists():
                    browsers["chrome"] = str(path)
                    break

            # Edge
            edge_paths = [
                program_files / "Microsoft\\Edge\\Application\\msedge.exe",
                program_files_x86 / "Microsoft\\Edge\\Application\\msedge.exe",
            ]
            for path in edge_paths:
                if path.exists():
                    browsers["edge"] = str(path)
                    break

            # Firefox
            firefox_paths = [
                program_files / "Mozilla Firefox\\firefox.exe",
                program_files_x86 / "Mozilla Firefox\\firefox.exe",
            ]
            for path in firefox_paths:
                if path.exists():
                    browsers["firefox"] = str(path)
                    break

        elif system == "Darwin":  # macOS
            browsers["chrome"] = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            browsers["edge"] = "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
            browsers["firefox"] = "/Applications/Firefox.app/Contents/MacOS/firefox"
            browsers["safari"] = "/Applications/Safari.app/Contents/MacOS/Safari"

        else:  # Linux
            browsers["chrome"] = "/usr/bin/google-chrome"
            browsers["chromium"] = "/usr/bin/chromium-browser"
            browsers["firefox"] = "/usr/bin/firefox"

        # Filter existing browsers
        available = {k: v for k, v in browsers.items() if Path(v).exists()}
        logger.info(f"Detected browsers: {list(available.keys())}")
        return available

    def get_available_browser(self) -> Optional[str]:
        """Get first available browser path"""
        if self._browser_paths:
            return list(self._browser_paths.values())[0]
        return None

    def open_video(
        self,
        video_url: str,
        monitor: Optional[MonitorInfo] = None,
        fullscreen: bool = True,
        browser: Optional[str] = None,
    ) -> bool:
        """Open video URL on specified monitor

        Args:
            video_url: URL of video to open
            monitor: Target monitor (None for secondary or auto-detect)
            fullscreen: Open in fullscreen mode
            browser: Browser to use (None for auto-detect)

        Returns:
            True if successful

        Raises:
            DisplayError: If display fails
            BrowserNotFoundError: If no browser available
        """
        # Validate URL
        parsed = urlparse(video_url)
        if not parsed.scheme or not parsed.netloc:
            raise DisplayError(f"Invalid URL: {video_url}")

        # Get target monitor
        if monitor is None:
            monitor = self.monitor_service.get_recommended_display_monitor()
            if monitor is None:
                raise DisplayError("No monitor available")

        # Get browser
        if browser is None:
            browser_path = self.get_available_browser()
        else:
            browser_path = self._browser_paths.get(browser)

        if not browser_path:
            raise BrowserNotFoundError("No browser available to open video")

        logger.info(f"Opening video on monitor {monitor.name}: {video_url}")

        try:
            # Build command based on browser and platform
            system = platform.system()

            if system == "Windows":
                cmd = self._build_windows_cmd(browser_path, video_url, monitor, fullscreen)
            elif system == "Darwin":
                cmd = self._build_macos_cmd(browser_path, video_url, monitor, fullscreen)
            else:  # Linux
                cmd = self._build_linux_cmd(browser_path, video_url, monitor, fullscreen)

            # Launch browser
            subprocess.Popen(cmd, shell=False)
            logger.info(f"Video opened successfully on {monitor.name}")
            return True

        except Exception as e:
            logger.error(f"Failed to open video: {e}")
            raise DisplayError(f"Failed to open video: {e}")

    def _build_windows_cmd(
        self, browser_path: str, url: str, monitor: MonitorInfo, fullscreen: bool
    ) -> list:
        """Build Windows command"""
        cmd = [browser_path]

        # Window positioning (Chrome/Edge)
        cmd.extend(
            [
                f"--window-position={monitor.x},{monitor.y}",
                f"--window-size={monitor.width},{monitor.height}",
            ]
        )

        if fullscreen:
            cmd.append("--start-fullscreen")

        # Disable various features for cleaner display
        cmd.extend(
            [
                "--disable-features=Translate",
                "--no-first-run",
                "--no-default-browser-check",
            ]
        )

        cmd.append(url)
        return cmd

    def _build_macos_cmd(
        self, browser_path: str, url: str, monitor: MonitorInfo, fullscreen: bool
    ) -> list:
        """Build macOS command"""
        # macOS doesn't easily support window positioning via CLI
        cmd = [browser_path, url]

        if fullscreen:
            # Fullscreen handling varies by browser on macOS
            pass

        return cmd

    def _build_linux_cmd(
        self, browser_path: str, url: str, monitor: MonitorInfo, fullscreen: bool
    ) -> list:
        """Build Linux command"""
        cmd = [browser_path]

        # Window positioning
        cmd.extend(
            [
                f"--window-position={monitor.x},{monitor.y}",
                f"--window-size={monitor.width},{monitor.height}",
            ]
        )

        if fullscreen:
            cmd.append("--start-fullscreen")

        cmd.append(url)
        return cmd

    def open_video_on_secondary(self, video_url: str, fullscreen: bool = True) -> bool:
        """Open video on secondary monitor if available

        Args:
            video_url: Video URL to open
            fullscreen: Open in fullscreen

        Returns:
            True if successful, False if no secondary monitor
        """
        monitor = self.monitor_service.get_secondary_monitor()

        if monitor is None:
            logger.warning("No secondary monitor available")
            return False

        return self.open_video(video_url, monitor, fullscreen)

    def close_all_video_windows(self) -> bool:
        """Close all video browser windows

        Returns:
            True if successful
        """
        try:
            system = platform.system()

            if system == "Windows":
                # Kill Chrome/Edge processes (careful with this)
                subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"], capture_output=True)
                subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
            elif system == "Darwin":
                subprocess.run(["pkill", "-f", "Google Chrome"], capture_output=True)
            else:
                subprocess.run(["pkill", "-f", "chrome"], capture_output=True)

            logger.info("Closed all video windows")
            return True

        except Exception as e:
            logger.error(f"Failed to close video windows: {e}")
            return False


# Singleton instance
_video_service: Optional[VideoService] = None


def get_video_service() -> VideoService:
    """Get or create video service singleton"""
    global _video_service
    if _video_service is None:
        _video_service = VideoService()
    return _video_service
