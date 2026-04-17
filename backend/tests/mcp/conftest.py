"""Pytest fixtures and test utilities for MCP search tools.

This module provides shared test fixtures, mocks, and helpers for testing
search tools across all data sources (Bilibili, NGA, Bing).
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List

import pytest
import pytest_asyncio

# Import models from the MCP module
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.models import (
    BilibiliSearchInput,
    BingSearchInput,
    ForumPostResult,
    NGASearchInput,
    SearchInput,
    SearchResult,
    UnifiedSearchInput,
    UnifiedSearchResponse,
    VideoResult,
    WebPageResult,
)


@pytest.fixture
def sample_video_result() -> VideoResult:
    """Provide a sample VideoResult for testing."""
    return VideoResult(
        title="原神全角色攻略合集",
        summary="详细介绍每个角色的培养方案",
        url="https://www.bilibili.com/video/BV1xx411c7mD",
        source="bilibili",
        relevance_score=0.95,
        view_count=520000,
        duration="25:30",
        author="攻略君",
        bvid="BV1xx411c7mD",
        danmaku_count=12345,
    )


@pytest.fixture
def sample_forum_post_result() -> ForumPostResult:
    """Provide a sample ForumPostResult for testing."""
    return ForumPostResult(
        title="[攻略] 艾尔登法环全Boss打法心得",
        summary="本帖整理了所有主线Boss和隐藏Boss的打法攻略",
        url="https://nga.178.com/read.php?tid=12345678",
        source="nga",
        relevance_score=0.92,
        reply_count=256,
        author="褪色者",
        tid=12345678,
    )


@pytest.fixture
def sample_web_page_result() -> WebPageResult:
    """Provide a sample WebPageResult for testing."""
    return WebPageResult(
        title="赛博朋克2077全任务攻略 | 游民星空",
        summary="游民星空为您提供赛博朋克2077全主线任务攻略",
        url="https://www.gamersky.com/handbook/202012/1356789.shtml",
        source="bing",
        relevance_score=0.88,
        domain="gamersky.com",
    )


@pytest.fixture
def sample_search_input() -> SearchInput:
    """Provide a sample SearchInput for testing."""
    return SearchInput(query="Elden Ring guide", max_results=5)


@pytest.fixture
def sample_unified_search_response(
    sample_video_result,
    sample_forum_post_result,
    sample_web_page_result,
) -> UnifiedSearchResponse:
    """Provide a sample UnifiedSearchResponse for testing."""
    return UnifiedSearchResponse(
        query="Elden Ring guide",
        results_by_source={
            "bilibili": [sample_video_result],
            "nga": [sample_forum_post_result],
            "bing": [sample_web_page_result],
        },
        total_results=3,
        execution_time=3.24,
        partial_failure=None,
        timestamp=datetime.utcnow(),
    )


@pytest.fixture
def mock_bilibili_search_response() -> Dict[str, Any]:
    """Provide mock Bilibili API response data."""
    return {
        "result": [
            {
                "bvid": "BV1xx411c7mD",
                "title": '<em class="keyword">原神</em>攻略合集',
                "author": "攻略君",
                "play": 520000,
                "review": 1200,
                "video_review": 12345,
                "duration": "25:30",
                "description": "详细介绍每个角色的培养方案",
            },
            {
                "bvid": "BV1yy411c7mE",
                "title": '新手必看！<em class="keyword">原神</em>入门指南',
                "author": "游戏达人",
                "play": 150000,
                "review": 800,
                "video_review": 5678,
                "duration": "15:45",
                "description": "最适合新手的原神入门教程",
            },
        ]
    }


@pytest.fixture
def mock_nga_html_response() -> str:
    """Provide mock NGA HTML response for testing."""
    return """
    <html>
    <body>
        <div class="topicrow">
            <a class="topic">[攻略] 艾尔登法环全Boss打法心得</a>
            <span class="author">褪色者</span>
            <span class="replies">256</span>
        </div>
        <div class="topicrow">
            <a class="topic">新手求教，老头环开局选什么职业？</a>
            <span class="author">萌新玩家</span>
            <span class="replies">128</span>
        </div>
    </body>
    </html>
    """


@pytest.fixture
def mock_bing_html_response() -> str:
    """Provide mock Bing HTML response for testing."""
    return """
    <html>
    <body>
        <div class="b_algo">
            <h2><a href="https://www.gamersky.com/handbook/202012/1356789.shtml">赛博朋克2077全任务攻略</a></h2>
            <p>游民星空为您提供赛博朋克2077全主线任务攻略</p>
        </div>
        <div class="b_algo">
            <h2><a href="https://www.ign.com/wikis/cyberpunk-2077">Cyberpunk 2077 Wiki Guide</a></h2>
            <p>IGN's complete guide to Cyberpunk 2077</p>
        </div>
    </body>
    </html>
    """


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def async_browser_manager():
    """Provide a browser manager for async tests."""
    from mcp.browser_manager import BrowserManager

    manager = BrowserManager()
    await manager.start()
    yield manager
    await manager.stop()


class AsyncMock:
    """Helper class for creating async mocks."""

    def __init__(self, return_value=None, side_effect=None):
        self.return_value = return_value
        self.side_effect = side_effect
        self.call_args = None
        self.call_count = 0

    async def __call__(self, *args, **kwargs):
        self.call_count += 1
        self.call_args = (args, kwargs)

        if self.side_effect:
            if isinstance(self.side_effect, Exception):
                raise self.side_effect
            elif callable(self.side_effect):
                return self.side_effect(*args, **kwargs)
            else:
                # Assume it's an iterable
                try:
                    return next(self.side_effect)
                except StopIteration:
                    raise RuntimeError("AsyncMock side_effect exhausted")

        return self.return_value


def create_mock_video_results(count: int = 3) -> List[VideoResult]:
    """Create a list of mock VideoResult objects for testing.

    Args:
        count: Number of results to create

    Returns:
        List of VideoResult objects
    """
    results = []
    for i in range(count):
        results.append(
            VideoResult(
                title=f"Test Video {i + 1}",
                summary=f"Test summary for video {i + 1}",
                url=f"https://www.bilibili.com/video/BV{i:08d}",
                source="bilibili",
                relevance_score=0.9 - (i * 0.1),
                view_count=100000 - (i * 10000),
                duration=f"{10 + i}:{i * 5:02d}",
                author=f"TestAuthor{i + 1}",
                bvid=f"BV{i:08d}",
                danmaku_count=5000 - (i * 1000),
            )
        )
    return results


def create_mock_forum_results(count: int = 3) -> List[ForumPostResult]:
    """Create a list of mock ForumPostResult objects for testing.

    Args:
        count: Number of results to create

    Returns:
        List of ForumPostResult objects
    """
    results = []
    for i in range(count):
        results.append(
            ForumPostResult(
                title=f"Test Forum Post {i + 1}",
                summary=f"Test summary for forum post {i + 1}",
                url=f"https://nga.178.com/read.php?tid={10000000 + i}",
                source="nga",
                relevance_score=0.85 - (i * 0.1),
                reply_count=200 - (i * 50),
                author=f"ForumUser{i + 1}",
                tid=10000000 + i,
            )
        )
    return results


def create_mock_web_results(count: int = 3) -> List[WebPageResult]:
    """Create a list of mock WebPageResult objects for testing.

    Args:
        count: Number of results to create

    Returns:
        List of WebPageResult objects
    """
    domains = ["gamersky.com", "ign.com", "gamefaqs.com"]
    results = []
    for i in range(count):
        results.append(
            WebPageResult(
                title=f"Test Web Result {i + 1}",
                summary=f"Test summary for web result {i + 1}",
                url=f"https://www.{domains[i]}/guide/{i + 1}",
                source="bing",
                relevance_score=0.8 - (i * 0.1),
                domain=domains[i],
            )
        )
    return results
