"""MCP browser manager for web scraping.

This module provides a shared Playwright browser manager for NGA and Bing search tools.
The browser manager maintains a single browser instance to be reused across searches.
"""

import asyncio
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from .exceptions import BrowserNotAvailableError, PlaywrightMCPError


class BrowserManager:
    """Manager for Playwright browser instances.

    This class manages the lifecycle of a Playwright browser,
    providing shared browser and context instances for web scraping.

    Attributes:
        browser: Playwright Browser instance
        context: BrowserContext instance with shared settings
        _playwright: Playwright instance
        _lock: Async lock for thread-safe operations
    """

    def __init__(self):
        """Initialize browser manager."""
        self._playwright: Optional[async_playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        """Start the browser manager and initialize browser.

        This method should be called before using the browser for scraping.
        It initializes Playwright and launches a headless browser instance.

        Raises:
            PlaywrightMCPError: If browser fails to start
        """
        async with self._lock:
            if self.browser is not None:
                return

            try:
                self._playwright = await async_playwright().start()

                # Launch browser with reasonable defaults
                self.browser = await self._playwright.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-gpu",
                    ],
                )

                # Create context with common settings
                self.context = await self.browser.new_context(
                    viewport={"width": 1280, "height": 800},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    accept_downloads=False,
                )

            except Exception as e:
                raise PlaywrightMCPError(f"Failed to start browser: {str(e)}")

    async def stop(self) -> None:
        """Stop the browser manager and cleanup resources.

        This method should be called when the browser is no longer needed
        to properly release resources.
        """
        async with self._lock:
            if self.context:
                await self.context.close()
                self.context = None

            if self.browser:
                await self.browser.close()
                self.browser = None

            if self._playwright:
                await self._playwright.stop()
                self._playwright = None

    async def get_page(self) -> Page:
        """Get a new page from the browser context.

        Returns:
            Playwright Page instance

        Raises:
            BrowserNotAvailableError: If browser is not initialized
        """
        async with self._lock:
            if self.context is None:
                raise BrowserNotAvailableError("Browser not initialized. Call start() first.")

            return await self.context.new_page()

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.stop()

    async def navigate_with_timeout(
        self,
        page: Page,
        url: str,
        timeout: int = 10000,
    ) -> None:
        """Navigate to URL with timeout handling.

        Args:
            page: Playwright page instance
            url: URL to navigate to
            timeout: Timeout in milliseconds (default: 10000)

        Raises:
            PlaywrightMCPError: If navigation fails or times out
        """
        try:
            await page.goto(url, timeout=timeout, wait_until="networkidle")
        except Exception as e:
            raise PlaywrightMCPError(f"Navigation failed: {str(e)}")


# Global browser manager instance
_browser_manager: Optional[BrowserManager] = None


async def get_browser_manager() -> BrowserManager:
    """Get or create the global browser manager instance.

    Returns:
        BrowserManager instance (creates new one if needed)
    """
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager()
        await _browser_manager.start()
    return _browser_manager


async def close_browser_manager() -> None:
    """Close the global browser manager instance."""
    global _browser_manager
    if _browser_manager is not None:
        await _browser_manager.stop()
        _browser_manager = None
