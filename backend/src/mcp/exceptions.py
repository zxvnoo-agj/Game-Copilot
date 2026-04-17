"""MCP exceptions for search tools.

This module defines custom exceptions for error handling across all search tools.
"""


class MCPError(Exception):
    """Base exception for all MCP-related errors."""

    pass


class AuthenticationError(MCPError):
    """Raised when authentication fails or credentials are invalid.

    This can occur when:
    - Bilibili credentials are expired or invalid
    - Required authentication is missing
    - Token refresh fails
    """

    pass


class RateLimitError(MCPError):
    """Raised when rate limit is exceeded.

    This can occur when:
    - Too many requests are made in a short time
    - API quota is exceeded
    - Service temporarily blocks requests
    """

    pass


class SearchTimeoutError(MCPError):
    """Raised when a search operation times out.

    This can occur when:
    - Network request takes too long
    - Service is unresponsive
    - Operation exceeds configured timeout
    """

    pass


class BrowserNotAvailableError(MCPError):
    """Raised when Playwright browser is not initialized.

    This can occur when:
    - Browser manager is not started
    - Browser process crashed
    - Browser resources are unavailable
    """

    pass


class PlaywrightMCPError(MCPError):
    """Raised when Playwright web scraping fails.

    This can occur when:
    - Page navigation fails
    - Element selectors don't match
    - Network errors during scraping
    - JavaScript execution errors
    """

    pass


class PartialSearchFailure(MCPError):
    """Raised when some but not all search sources fail.

    This is a non-fatal error that indicates partial results are available.
    """

    def __init__(self, message: str, failed_sources: list):
        super().__init__(message)
        self.failed_sources = failed_sources


class AllSourcesFailedError(MCPError):
    """Raised when all search sources fail.

    This is a fatal error indicating no results could be retrieved.
    """

    pass
