"""MCP models for search tools.

This module defines Pydantic models for search results and inputs.
All models follow the data model specification from data-model.md.
"""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl


class SearchResult(BaseModel):
    """Base search result model.

    Abstract base class for all search results across different sources.
    """

    title: str = Field(..., max_length=200, description="Result title")
    summary: str = Field(..., max_length=500, description="Brief description")
    url: HttpUrl = Field(..., description="Direct link to result")
    source: Literal["bilibili", "nga", "bing"] = Field(..., description="Source identifier")
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Relevance ranking")


class VideoResult(SearchResult):
    """Bilibili video search result.

    Extends SearchResult with video-specific fields for Bilibili content.
    """

    view_count: int = Field(default=0, ge=0, description="Number of views")
    duration: str = Field(default="", description="Video duration (MM:SS or H:MM:SS)")
    author: str = Field(default="", description="Video uploader")
    bvid: str = Field(default="", description="Bilibili video ID")
    danmaku_count: int = Field(default=0, ge=0, description="Number of danmaku")


class ForumPostResult(SearchResult):
    """NGA forum post search result.

    Extends SearchResult with forum-specific fields for NGA content.
    """

    reply_count: int = Field(default=0, ge=0, description="Number of replies")
    author: str = Field(default="", description="Original poster")
    tid: int = Field(default=0, gt=0, description="NGA thread ID")


class WebPageResult(SearchResult):
    """Bing web search result.

    Extends SearchResult with web page-specific fields.
    """

    domain: str = Field(default="", description="Source domain")


class UnifiedSearchResponse(BaseModel):
    """Container for parallel search results.

    Aggregates results from multiple sources into a unified response.
    """

    query: str = Field(..., description="Original search query")
    results_by_source: Dict[str, List[SearchResult]] = Field(
        ..., description="Results grouped by source"
    )
    total_results: int = Field(..., ge=0, description="Total result count")
    execution_time: float = Field(..., gt=0, description="Execution time in seconds")
    partial_failure: Optional[List[str]] = Field(default=None, description="List of failed sources")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class SearchInput(BaseModel):
    """Base input for search tools.

    Defines common input parameters for all search operations.
    """

    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    max_results: int = Field(default=5, ge=1, le=20, description="Maximum results to return")


class BilibiliSearchInput(SearchInput):
    """Input for Bilibili search.

    Extends SearchInput with Bilibili-specific validation.
    """

    pass


class NGASearchInput(SearchInput):
    """Input for NGA search.

    Extends SearchInput with NGA-specific validation.
    """

    pass


class BingSearchInput(SearchInput):
    """Input for Bing search.

    Extends SearchInput with Bing-specific validation.
    """

    pass


class UnifiedSearchInput(SearchInput):
    """Input for unified search across multiple sources.

    Extends SearchInput with source selection capability.
    """

    sources: List[str] = Field(
        default=["bilibili", "nga", "bing"], description="List of sources to search"
    )
