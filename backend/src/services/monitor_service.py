"""Monitor detection service for detecting secondary monitors

Uses screeninfo to detect multiple monitors and provide information
about available displays.
"""

import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

try:
    from screeninfo import get_monitors

    SCREENINFO_AVAILABLE = True
except ImportError:
    SCREENINFO_AVAILABLE = False
    logging.warning("screeninfo not available, monitor detection disabled")

logger = logging.getLogger(__name__)


@dataclass
class MonitorInfo:
    """Monitor information"""

    index: int
    name: str
    width: int
    height: int
    x: int
    y: int
    is_primary: bool
    width_mm: Optional[int] = None
    height_mm: Optional[int] = None

    @property
    def resolution(self) -> str:
        """Get resolution as string"""
        return f"{self.width}x{self.height}"

    @property
    def position(self) -> str:
        """Get position as string"""
        return f"({self.x}, {self.y})"


class MonitorServiceError(Exception):
    """Base exception for monitor service errors"""

    pass


class NoSecondaryMonitorError(MonitorServiceError):
    """Raised when no secondary monitor is detected"""

    pass


class MonitorService:
    """Service for detecting and managing monitors"""

    def __init__(self):
        self._monitors: List[MonitorInfo] = []
        self._last_refresh: float = 0

    def _refresh_monitors(self) -> None:
        """Refresh the list of connected monitors"""
        if not SCREENINFO_AVAILABLE:
            logger.warning("screeninfo not available")
            return

        try:
            monitors = get_monitors()
            self._monitors = []

            for i, monitor in enumerate(monitors):
                info = MonitorInfo(
                    index=i,
                    name=getattr(monitor, "name", f"Monitor {i}"),
                    width=monitor.width,
                    height=monitor.height,
                    x=monitor.x,
                    y=monitor.y,
                    is_primary=getattr(monitor, "is_primary", i == 0),
                    width_mm=getattr(monitor, "width_mm", None),
                    height_mm=getattr(monitor, "height_mm", None),
                )
                self._monitors.append(info)

            logger.debug(f"Detected {len(self._monitors)} monitors")

        except Exception as e:
            logger.error(f"Failed to detect monitors: {e}")
            self._monitors = []

    def get_all_monitors(self) -> List[MonitorInfo]:
        """Get all connected monitors

        Returns:
            List of MonitorInfo objects
        """
        self._refresh_monitors()
        return self._monitors.copy()

    def get_primary_monitor(self) -> Optional[MonitorInfo]:
        """Get the primary monitor

        Returns:
            Primary monitor info or None if not detected
        """
        self._refresh_monitors()

        for monitor in self._monitors:
            if monitor.is_primary:
                return monitor

        # Return first monitor if no primary found
        if self._monitors:
            return self._monitors[0]

        return None

    def get_secondary_monitor(self) -> Optional[MonitorInfo]:
        """Get the secondary monitor (non-primary)

        Returns:
            Secondary monitor info or None if not available
        """
        self._refresh_monitors()

        # Find first non-primary monitor
        for monitor in self._monitors:
            if not monitor.is_primary:
                return monitor

        # If only one monitor, return None
        return None

    def has_secondary_monitor(self) -> bool:
        """Check if a secondary monitor is available

        Returns:
            True if secondary monitor detected
        """
        return self.get_secondary_monitor() is not None

    def get_monitor_count(self) -> int:
        """Get total number of monitors

        Returns:
            Number of connected monitors
        """
        self._refresh_monitors()
        return len(self._monitors)

    def get_monitor_by_index(self, index: int) -> Optional[MonitorInfo]:
        """Get monitor by index

        Args:
            index: Monitor index

        Returns:
            Monitor info or None if not found
        """
        self._refresh_monitors()

        if 0 <= index < len(self._monitors):
            return self._monitors[index]

        return None

    def get_recommended_display_monitor(self) -> Optional[MonitorInfo]:
        """Get the recommended monitor for displaying video

        Returns:
            Secondary monitor if available, otherwise primary
        """
        secondary = self.get_secondary_monitor()
        if secondary:
            logger.info(f"Using secondary monitor: {secondary.name} at {secondary.position}")
            return secondary

        primary = self.get_primary_monitor()
        if primary:
            logger.info(f"No secondary monitor, using primary: {primary.name}")
            return primary

        logger.warning("No monitors detected")
        return None

    def get_display_bounds(self, monitor: MonitorInfo) -> Dict[str, int]:
        """Get display bounds for a monitor

        Args:
            monitor: Monitor info

        Returns:
            Dict with x, y, width, height
        """
        return {
            "x": monitor.x,
            "y": monitor.y,
            "width": monitor.width,
            "height": monitor.height,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert monitor information to dictionary"""
        monitors = self.get_all_monitors()
        return {
            "count": len(monitors),
            "has_secondary": self.has_secondary_monitor(),
            "monitors": [
                {
                    "index": m.index,
                    "name": m.name,
                    "resolution": m.resolution,
                    "position": m.position,
                    "is_primary": m.is_primary,
                }
                for m in monitors
            ],
        }


# Singleton instance
_monitor_service: Optional[MonitorService] = None


def get_monitor_service() -> MonitorService:
    """Get or create monitor service singleton"""
    global _monitor_service
    if _monitor_service is None:
        _monitor_service = MonitorService()
    return _monitor_service
