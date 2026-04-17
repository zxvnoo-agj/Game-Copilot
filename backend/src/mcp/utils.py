"""MCP utilities for search tools.

This module provides utility functions for query sanitization, rate limiting,
relevance scoring, and other shared functionality across search tools.
"""

import asyncio
import re
import time
from typing import Dict, List, Optional
from urllib.parse import quote

from .exceptions import RateLimitError


def sanitize_query(query: str, max_length: int = 500) -> str:
    """Sanitize search query to prevent injection attacks.

    Args:
        query: Raw search query string
        max_length: Maximum allowed query length

    Returns:
        Sanitized query string

    Raises:
        ValueError: If query is empty or too long
    """
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    query = query.strip()

    if len(query) > max_length:
        raise ValueError(f"Search query too long (max {max_length} characters)")

    # Remove potentially dangerous characters while preserving Chinese/Unicode
    # Keep: alphanumeric, spaces, common punctuation, Chinese characters
    sanitized = re.sub(r'[<>&"\x00-\x08\x0b\x0c\x0e-\x1f]', "", query)

    return sanitized


def sanitize_bilibili_query(query: str) -> str:
    """Sanitize query specifically for Bilibili search.

    Bilibili has stricter requirements (max 100 chars).

    Args:
        query: Raw search query string

    Returns:
        Sanitized Bilibili query string
    """
    sanitized = sanitize_query(query, max_length=100)

    # Bilibili-specific: remove special characters that might break search
    # Keep only essential characters for game titles and search terms
    sanitized = re.sub(r"[^\w\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef-]", "", sanitized)

    return sanitized.strip()


def url_encode_query(query: str) -> str:
    """URL encode query for use in URLs.

    Args:
        query: Search query string

    Returns:
        URL-encoded query string
    """
    return quote(query, safe="")


class RateLimiter:
    """Rate limiter for controlling request frequency.

    Implements a simple token bucket-like algorithm to ensure
    minimum delays between requests to the same source.

    Attributes:
        min_delay: Minimum delay in seconds between requests
        last_request_time: Dictionary tracking last request time per source
    """

    def __init__(self, min_delay: float = 1.0):
        """Initialize rate limiter.

        Args:
            min_delay: Minimum delay in seconds between requests (default: 1.0)
        """
        self.min_delay = min_delay
        self.last_request_time: Dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def acquire(self, source: str) -> None:
        """Acquire permission to make a request to the specified source.

        This method will delay if the minimum time between requests
        has not elapsed since the last request to this source.

        Args:
            source: Source identifier (e.g., 'bilibili', 'nga', 'bing')

        Raises:
            RateLimitError: If rate limit is exceeded and cannot be satisfied
        """
        async with self._lock:
            now = time.time()
            last_time = self.last_request_time.get(source, 0)
            elapsed = now - last_time

            if elapsed < self.min_delay:
                delay = self.min_delay - elapsed
                await asyncio.sleep(delay)

            self.last_request_time[source] = time.time()

    async def check_rate_limit(self, source: str) -> bool:
        """Check if rate limit would be exceeded without waiting.

        Args:
            source: Source identifier

        Returns:
            True if request is allowed, False if rate limited
        """
        async with self._lock:
            now = time.time()
            last_time = self.last_request_time.get(source, 0)
            elapsed = now - last_time
            return elapsed >= self.min_delay


def calculate_relevance_score(query: str, title: str, summary: str = "") -> float:
    """Calculate relevance score for a search result.

    Uses simple keyword matching to compute relevance score.
    This is a basic implementation that can be enhanced with TF-IDF or
    other more sophisticated algorithms.

    Args:
        query: Original search query
        title: Result title
        summary: Result summary/description

    Returns:
        Relevance score between 0.0 and 1.0
    """
    if not query or not title:
        return 0.0

    query_lower = query.lower()
    title_lower = title.lower()
    summary_lower = summary.lower() if summary else ""

    # Extract keywords from query (simple tokenization)
    keywords = set(re.findall(r"\b\w+\b", query_lower))

    if not keywords:
        return 0.0

    # Count keyword matches in title and summary
    title_matches = sum(1 for kw in keywords if kw in title_lower)
    summary_matches = sum(1 for kw in keywords if kw in summary_lower)

    # Weight title matches more heavily than summary matches
    title_weight = 0.7
    summary_weight = 0.3

    # Calculate scores
    title_score = title_matches / len(keywords) * title_weight
    summary_score = summary_matches / len(keywords) * summary_weight

    # Combine scores and normalize to 0.0-1.0
    total_score = min(title_score + summary_score, 1.0)

    # Boost exact match in title
    if query_lower in title_lower:
        total_score = min(total_score + 0.2, 1.0)

    return round(total_score, 2)


def filter_by_relevance(results: List[dict], query: str, min_threshold: float = 0.3) -> List[dict]:
    """Filter results by minimum relevance threshold.

    Args:
        results: List of result dictionaries
        query: Search query for relevance calculation
        min_threshold: Minimum relevance score (0.0-1.0)

    Returns:
        Filtered list of results meeting threshold
    """
    filtered = []
    for result in results:
        title = result.get("title", "")
        summary = result.get("summary", "")

        score = calculate_relevance_score(query, title, summary)
        result["relevance_score"] = score

        if score >= min_threshold:
            filtered.append(result)

    return filtered


def sort_by_relevance(results: List[dict]) -> List[dict]:
    """Sort results by relevance score in descending order.

    Args:
        results: List of result dictionaries with relevance_score

    Returns:
        Sorted list with highest relevance first
    """
    return sorted(results, key=lambda x: x.get("relevance_score", 0.0), reverse=True)


def limit_results(results: List[dict], max_results: int = 5) -> List[dict]:
    """Limit number of results to prevent information overload.

    Args:
        results: List of result dictionaries
        max_results: Maximum number of results to return

    Returns:
        Truncated list of results
    """
    return results[:max_results]


def deduplicate_results(results: List[dict]) -> List[dict]:
    """Remove duplicate results based on URL.

    When duplicates are found, keeps the one with better metadata
    (higher relevance score or more complete fields).

    Args:
        results: List of result dictionaries

    Returns:
        Deduplicated list of results
    """
    seen_urls: Dict[str, dict] = {}

    for result in results:
        url = result.get("url", "")
        if not url:
            continue

        if url in seen_urls:
            # Compare and keep the better one
            existing = seen_urls[url]
            existing_score = existing.get("relevance_score", 0.0)
            new_score = result.get("relevance_score", 0.0)

            # Keep result with higher relevance score
            if new_score > existing_score:
                seen_urls[url] = result
        else:
            seen_urls[url] = result

    return list(seen_urls.values())
