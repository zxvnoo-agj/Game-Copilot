"""MCP toolkit for Game-Copilot.

This module provides various tools for AI agents to interact with external services.
"""

# Export search tools
from .search_tools import (
    BilibiliSearchTool,
    BingSearchTool,
    NGASearchTool,
)

# Export unified search
from .parallel_search import UnifiedSearchTool

# Export models
from .models import (
    SearchResult,
    VideoResult,
    ForumPostResult,
    WebPageResult,
    UnifiedSearchResponse,
    SearchInput,
    BilibiliSearchInput,
    NGASearchInput,
    BingSearchInput,
    UnifiedSearchInput,
)

# Export exceptions
from .exceptions import (
    MCPError,
    AuthenticationError,
    RateLimitError,
    SearchTimeoutError,
    BrowserNotAvailableError,
    PlaywrightMCPError,
    PartialSearchFailure,
    AllSourcesFailedError,
)

# Export utilities
from .utils import (
    sanitize_query,
    sanitize_bilibili_query,
    url_encode_query,
    RateLimiter,
    calculate_relevance_score,
    filter_by_relevance,
    sort_by_relevance,
    limit_results,
    deduplicate_results,
)

# Export browser manager
from .browser_manager import (
    BrowserManager,
    get_browser_manager,
    close_browser_manager,
)

# Export toolkit (new version)
from .mcp_toolkit_v2 import MCPToolkit

__all__ = [
    # Search Tools
    "BilibiliSearchTool",
    "NGASearchTool",
    "BingSearchTool",
    "UnifiedSearchTool",
    # Models
    "SearchResult",
    "VideoResult",
    "ForumPostResult",
    "WebPageResult",
    "UnifiedSearchResponse",
    "SearchInput",
    "BilibiliSearchInput",
    "NGASearchInput",
    "BingSearchInput",
    "UnifiedSearchInput",
    # Exceptions
    "MCPError",
    "AuthenticationError",
    "RateLimitError",
    "SearchTimeoutError",
    "BrowserNotAvailableError",
    "PlaywrightMCPError",
    "PartialSearchFailure",
    "AllSourcesFailedError",
    # Utilities
    "sanitize_query",
    "sanitize_bilibili_query",
    "url_encode_query",
    "RateLimiter",
    "calculate_relevance_score",
    "filter_by_relevance",
    "sort_by_relevance",
    "limit_results",
    "deduplicate_results",
    # Browser Manager
    "BrowserManager",
    "get_browser_manager",
    "close_browser_manager",
    # Toolkit
    "MCPToolkit",
]
