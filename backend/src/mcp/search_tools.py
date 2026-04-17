"""MCP search tools implementation.

This module implements LangChain BaseTool classes for searching different data sources:
- BilibiliSearchTool: Search Bilibili for video guides
- NGASearchTool: Search NGA forums for game discussions
- BingSearchTool: Search web via Bing

All tools follow the LangChain BaseTool interface and support async execution.
"""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from bilibili_api import search as bilibili_search
from bilibili_api.search import SearchObjectType, OrderVideo

from .auth.bilibili_auth import BilibiliAuth
from .browser_manager import get_browser_manager
from .exceptions import (
    AuthenticationError,
    PlaywrightMCPError,
    RateLimitError,
    SearchTimeoutError,
)
from .models import (
    BilibiliSearchInput,
    BingSearchInput,
    ForumPostResult,
    NGASearchInput,
    VideoResult,
    WebPageResult,
)
from .utils import (
    RateLimiter,
    calculate_relevance_score,
    sanitize_bilibili_query,
    sanitize_query,
    url_encode_query,
)


# Initialize rate limiter with 1 second delay between requests
_rate_limiter = RateLimiter(min_delay=1.0)


class BilibiliSearchTool(BaseTool):
    """Search tool for Bilibili videos.

    This tool searches Bilibili for video guides and tutorials related to games.
    It uses the bilibili_api library for API access and requires authentication.

    Attributes:
        name: Tool name for LangChain agent
        description: Tool description for LangChain agent
        args_schema: Pydantic model for input validation
    """

    name: str = "bilibili_search"
    description: str = """Search Bilibili for video game guides and tutorials.
    
Use this tool when you need to find video content about games from Bilibili.
Input should be a search query string (e.g., "Elden Ring guide", "原神攻略").
Returns video results with title, description, view count, and URL."""

    args_schema: Type[BaseModel] = BilibiliSearchInput

    def __init__(self, **kwargs):
        """Initialize Bilibili search tool.

        Args:
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self._auth = BilibiliAuth()

    async def _arun(
        self,
        query: str,
        max_results: int = 5,
    ) -> str:
        """Execute Bilibili search asynchronously.

        Args:
            query: Search query string
            max_results: Maximum number of results to return (1-20)

        Returns:
            JSON string containing list of VideoResult objects

        Raises:
            AuthenticationError: If not authenticated with Bilibili
            RateLimitError: If rate limit is exceeded
            SearchTimeoutError: If search takes too long
        """
        # Sanitize query
        try:
            sanitized_query = sanitize_bilibili_query(query)
        except ValueError as e:
            return json.dumps(
                {"success": False, "error": f"Invalid query: {str(e)}"}, ensure_ascii=False
            )

        # Rate limiting
        await _rate_limiter.acquire("bilibili")

        # Get credential
        try:
            credential = self._auth.get_credential()
        except AuthenticationError:
            return json.dumps(
                {
                    "success": False,
                    "error": "Not authenticated with Bilibili. Please authenticate first.",
                    "auth_required": True,
                },
                ensure_ascii=False,
            )

        # Execute search with timeout
        try:
            result = await asyncio.wait_for(
                bilibili_search.search_by_type(
                    keyword=sanitized_query,
                    search_type=SearchObjectType.VIDEO,
                    page=1,
                    order_type=OrderVideo.TOTALRANK,
                ),
                timeout=10.0,
            )
        except asyncio.TimeoutError:
            raise SearchTimeoutError("Bilibili search timed out")
        except Exception as e:
            error_msg = str(e).lower()
            if "rate" in error_msg or "limit" in error_msg or "429" in error_msg:
                raise RateLimitError(f"Bilibili rate limit exceeded: {str(e)}")
            raise PlaywrightMCPError(f"Bilibili search failed: {str(e)}")

        # Parse results
        videos = []
        for item in result.get("result", [])[:max_results]:
            # Clean title HTML tags - handle both <em class="keyword"> and <em> formats
            title = item.get("title", "")
            title = title.replace('<em class="keyword">', "").replace('</em>', "")
            title = title.replace('<em>', "").replace('</em>', "")

            # Build video URL
            bvid = item.get("bvid", "")
            video_url = f"https://www.bilibili.com/video/{bvid}" if bvid else ""

            # Calculate relevance score
            description = item.get("description", "")[:200]
            relevance = calculate_relevance_score(sanitized_query, title, description)

            video_result = VideoResult(
                title=title,
                summary=description,
                url=video_url,
                source="bilibili",
                relevance_score=relevance,
                view_count=item.get("play", 0),
                duration=item.get("duration", ""),
                author=item.get("author", ""),
                bvid=bvid,
                danmaku_count=item.get("video_review", 0),
            )
            videos.append(video_result.model_dump())

        return json.dumps(
            {
                "success": True,
                "query": sanitized_query,
                "count": len(videos),
                "results": videos,
            },
            ensure_ascii=False,
            default=str,
        )

    def _run(self, query: str, max_results: int = 5) -> str:
        """Synchronous wrapper for _arun.

        Args:
            query: Search query string
            max_results: Maximum number of results

        Returns:
            JSON string containing search results
        """
        return asyncio.run(self._arun(query, max_results))


class NGASearchTool(BaseTool):
    """Search tool for NGA forums.

    This tool searches NGA forums for game discussions and guides using
    Playwright web scraping.

    Attributes:
        name: Tool name for LangChain agent
        description: Tool description for LangChain agent
        args_schema: Pydantic model for input validation
    """

    name: str = "nga_search"
    description: str = """Search NGA forums for game guides and discussions.
    
Use this tool when you need to find forum posts and discussions about games from NGA.
Input should be a search query string (e.g., "魔兽世界职业推荐").
Returns forum post results with title, excerpt, reply count, and URL."""

    args_schema: Type[BaseModel] = NGASearchInput

    async def _arun(
        self,
        query: str,
        max_results: int = 5,
    ) -> str:
        """Execute NGA search asynchronously.

        Args:
            query: Search query string
            max_results: Maximum number of results to return (1-20)

        Returns:
            JSON string containing list of ForumPostResult objects

        Raises:
            BrowserNotAvailableError: If browser is not initialized
            SearchTimeoutError: If search takes too long
            PlaywrightMCPError: If web scraping fails
        """
        # Sanitize query
        try:
            sanitized_query = sanitize_query(query)
        except ValueError as e:
            return json.dumps(
                {"success": False, "error": f"Invalid query: {str(e)}"}, ensure_ascii=False
            )

        # Rate limiting
        await _rate_limiter.acquire("nga")

        # Get browser manager
        browser_manager = await get_browser_manager()
        page = None

        try:
            page = await browser_manager.get_page()

            # Build search URL
            encoded_query = url_encode_query(sanitized_query)
            search_url = f"https://nga.178.com/thread.php?key={encoded_query}"

            # Navigate to search page
            await browser_manager.navigate_with_timeout(page, search_url, timeout=10000)

            # Wait for content to load
            await page.wait_for_load_state("networkidle", timeout=5000)

            # Extract forum posts
            posts = await page.evaluate("""() => {
                const results = [];
                const rows = document.querySelectorAll('.topicrow');
                
                rows.forEach(row => {
                    const titleLink = row.querySelector('.topic a');
                    const authorSpan = row.querySelector('.author');
                    const replySpan = row.querySelector('.replies');
                    
                    if (titleLink) {
                        results.push({
                            title: titleLink.textContent?.trim() || '',
                            url: titleLink.href || '',
                            author: authorSpan?.textContent?.trim() || '',
                            reply_count: parseInt(replySpan?.textContent?.trim() || '0'),
                        });
                    }
                });
                
                return results;
            }""")

            # Process and limit results
            forum_posts = []
            for post in posts[:max_results]:
                # Extract thread ID from URL
                tid = 0
                try:
                    import re

                    match = re.search(r"tid=(\d+)", post.get("url", ""))
                    if match:
                        tid = int(match.group(1))
                except:
                    pass

                # Calculate relevance
                relevance = calculate_relevance_score(
                    sanitized_query,
                    post.get("title", ""),
                )

                forum_result = ForumPostResult(
                    title=post.get("title", ""),
                    summary=f"Author: {post.get('author', '')}, Replies: {post.get('reply_count', 0)}",
                    url=post.get("url", ""),
                    source="nga",
                    relevance_score=relevance,
                    reply_count=post.get("reply_count", 0),
                    author=post.get("author", ""),
                    tid=tid,
                )
                forum_posts.append(forum_result.model_dump())

            return json.dumps(
                {
                    "success": True,
                    "query": sanitized_query,
                    "count": len(forum_posts),
                    "results": forum_posts,
                },
                ensure_ascii=False,
                default=str,
            )

        except asyncio.TimeoutError:
            raise SearchTimeoutError("NGA search timed out")
        except Exception as e:
            raise PlaywrightMCPError(f"NGA search failed: {str(e)}")
        finally:
            if page:
                await page.close()

    def _run(self, query: str, max_results: int = 5) -> str:
        """Synchronous wrapper for _arun."""
        return asyncio.run(self._arun(query, max_results))


class BingSearchTool(BaseTool):
    """Search tool for Bing web search.

    This tool performs web searches using Bing via Playwright web scraping.

    Attributes:
        name: Tool name for LangChain agent
        description: Tool description for LangChain agent
        args_schema: Pydantic model for input validation
    """

    name: str = "bing_search"
    description: str = """Search the web for game guides and information via Bing.
    
Use this tool when you need to find general web content about games.
Input should be a search query string (e.g., "Cyberpunk 2077 walkthrough").
Returns web page results with title, description, URL, and domain."""

    args_schema: Type[BaseModel] = BingSearchInput

    async def _arun(
        self,
        query: str,
        max_results: int = 5,
    ) -> str:
        """Execute Bing search asynchronously.

        Args:
            query: Search query string
            max_results: Maximum number of results to return (1-20)

        Returns:
            JSON string containing list of WebPageResult objects

        Raises:
            BrowserNotAvailableError: If browser is not initialized
            SearchTimeoutError: If search takes too long
            PlaywrightMCPError: If web scraping fails
        """
        # Sanitize query
        try:
            sanitized_query = sanitize_query(query)
        except ValueError as e:
            return json.dumps(
                {"success": False, "error": f"Invalid query: {str(e)}"}, ensure_ascii=False
            )

        # Rate limiting
        await _rate_limiter.acquire("bing")

        # Get browser manager
        browser_manager = await get_browser_manager()
        page = None

        try:
            page = await browser_manager.get_page()

            # Build search URL
            encoded_query = url_encode_query(sanitized_query)
            search_url = f"https://www.bing.com/search?q={encoded_query}"

            # Navigate to search page
            await browser_manager.navigate_with_timeout(page, search_url, timeout=10000)

            # Wait for content to load
            await page.wait_for_load_state("networkidle", timeout=5000)

            # Extract search results
            results = await page.evaluate("""() => {
                const data = [];
                const items = document.querySelectorAll('.b_algo');
                
                items.forEach(item => {
                    const titleLink = item.querySelector('h2 a');
                    const descElem = item.querySelector('p');
                    const citeElem = item.querySelector('cite');
                    
                    if (titleLink) {
                        data.push({
                            title: titleLink.textContent?.trim() || '',
                            url: titleLink.href || '',
                            description: descElem?.textContent?.trim() || '',
                            cite: citeElem?.textContent?.trim() || '',
                        });
                    }
                });
                
                return data;
            }""")

            # Process and limit results
            web_results = []
            for result in results[:max_results]:
                # Extract domain from URL
                domain = ""
                try:
                    from urllib.parse import urlparse

                    parsed = urlparse(result.get("url", ""))
                    domain = parsed.netloc.replace("www.", "")
                except:
                    pass

                # Calculate relevance
                relevance = calculate_relevance_score(
                    sanitized_query,
                    result.get("title", ""),
                    result.get("description", ""),
                )

                web_result = WebPageResult(
                    title=result.get("title", ""),
                    summary=result.get("description", "")[:200],
                    url=result.get("url", ""),
                    source="bing",
                    relevance_score=relevance,
                    domain=domain,
                )
                web_results.append(web_result.model_dump())

            return json.dumps(
                {
                    "success": True,
                    "query": sanitized_query,
                    "count": len(web_results),
                    "results": web_results,
                },
                ensure_ascii=False,
                default=str,
            )

        except asyncio.TimeoutError:
            raise SearchTimeoutError("Bing search timed out")
        except Exception as e:
            raise PlaywrightMCPError(f"Bing search failed: {str(e)}")
        finally:
            if page:
                await page.close()

    def _run(self, query: str, max_results: int = 5) -> str:
        """Synchronous wrapper for _arun."""
        return asyncio.run(self._arun(query, max_results))
