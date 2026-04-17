"""Unit tests for Bilibili search tool.

This module tests the BilibiliSearchTool class using mocks to avoid
making actual API calls during testing.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import BilibiliSearchTool
from mcp.exceptions import AuthenticationError


class TestBilibiliSearchTool:
    """Test suite for BilibiliSearchTool."""

    @pytest.fixture
    def tool(self):
        """Provide a BilibiliSearchTool instance."""
        return BilibiliSearchTool()

    @pytest.mark.asyncio
    async def test_successful_search(self, tool, mock_bilibili_search_response):
        """Test successful Bilibili search."""
        # Mock the auth to return a credential
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        # Mock the bilibili search API
        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_bilibili_search_response

            result = await tool._arun("原神攻略", max_results=2)

            # Parse result
            data = json.loads(result)

            assert data["success"] is True
            assert data["count"] == 2
            assert len(data["results"]) == 2

            # Check first result structure
            first_result = data["results"][0]
            assert "title" in first_result
            assert "url" in first_result
            assert "source" in first_result
            assert first_result["source"] == "bilibili"

    @pytest.mark.asyncio
    async def test_authentication_required(self, tool):
        """Test that authentication error is returned when not authenticated."""
        # Mock auth to raise AuthenticationError
        tool._auth.get_credential = MagicMock(side_effect=AuthenticationError("Not authenticated"))

        result = await tool._arun("原神攻略")

        data = json.loads(result)
        assert data["success"] is False
        assert "auth_required" in data
        assert data["auth_required"] is True

    @pytest.mark.asyncio
    async def test_invalid_query(self, tool):
        """Test handling of invalid query."""
        result = await tool._arun("")  # Empty query

        data = json.loads(result)
        assert data["success"] is False
        assert "Invalid query" in data["error"]

    @pytest.mark.asyncio
    async def test_result_formatting(self, tool, mock_bilibili_search_response):
        """Test that results are properly formatted."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_bilibili_search_response

            result = await tool._arun("Elden Ring", max_results=1)
            data = json.loads(result)

            assert data["success"] is True
            assert data["count"] == 1

            first_result = data["results"][0]

            # Check all required fields are present
            assert "title" in first_result
            assert "summary" in first_result
            assert "url" in first_result
            assert "source" in first_result
            assert "relevance_score" in first_result
            assert "view_count" in first_result
            assert "duration" in first_result
            assert "author" in first_result
            assert "bvid" in first_result
            assert "danmaku_count" in first_result

    def test_synchronous_wrapper(self, tool):
        """Test the synchronous _run wrapper."""
        with patch.object(tool, "_arun", new_callable=AsyncMock) as mock_arun:
            mock_arun.return_value = '{"success": true}'

            result = tool._run("test query")

            assert result == '{"success": true}'
            mock_arun.assert_called_once_with("test query", 5)

    @pytest.mark.asyncio
    async def test_rate_limit_error(self, tool):
        """Test handling of rate limit error."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            from mcp.exceptions import RateLimitError
            mock_search.side_effect = RateLimitError("Rate limit exceeded")

            with pytest.raises(RateLimitError) as exc_info:
                await tool._arun("原神攻略")

            assert "Rate limit" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_search_timeout(self, tool):
        """Test handling of search timeout."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            import asyncio
            mock_search.side_effect = asyncio.TimeoutError()

            from mcp.exceptions import SearchTimeoutError
            with pytest.raises(SearchTimeoutError) as exc_info:
                await tool._arun("原神攻略")

            assert "timed out" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_empty_search_results(self, tool):
        """Test handling of empty search results."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = {"result": []}

            result = await tool._arun("不存在的游戏xyz123")

            data = json.loads(result)
            assert data["success"] is True
            assert data["count"] == 0
            assert data["results"] == []

    @pytest.mark.asyncio
    async def test_relevance_score_calculation(self, tool, mock_bilibili_search_response):
        """Test that relevance scores are calculated correctly."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_bilibili_search_response

            result = await tool._arun("原神攻略")

            data = json.loads(result)
            assert data["success"] is True

            for result_item in data["results"]:
                assert "relevance_score" in result_item
                assert 0.0 <= result_item["relevance_score"] <= 1.0

    @pytest.mark.asyncio
    async def test_html_tag_removal_in_title(self, tool):
        """Test that HTML tags are removed from titles."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        mock_response = {
            "result": [
                {
                    "bvid": "BV1xx411c7mD",
                    "title": '<em class="keyword">原神</em>全攻略<em>指南</em>',
                    "author": "攻略君",
                    "play": 100000,
                    "review": 500,
                    "video_review": 1000,
                    "duration": "20:00",
                    "description": "攻略介绍",
                }
            ]
        }

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_response

            result = await tool._arun("原神")

            data = json.loads(result)
            first_result = data["results"][0]
            assert "<em" not in first_result["title"]
            assert "</em>" not in first_result["title"]
            assert "原神全攻略指南" == first_result["title"]

    @pytest.mark.asyncio
    async def test_max_results_parameter(self, tool, mock_bilibili_search_response):
        """Test that max_results parameter is respected."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        # Create response with 10 results
        mock_response = {
            "result": [
                {
                    "bvid": f"BV{i:08d}",
                    "title": f"视频{i}",
                    "author": f"作者{i}",
                    "play": 1000 * i,
                    "review": 100,
                    "video_review": 50,
                    "duration": "10:00",
                    "description": f"描述{i}",
                }
                for i in range(1, 11)
            ]
        }

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_response

            result = await tool._arun("原神攻略", max_results=3)

            data = json.loads(result)
            assert data["count"] == 3
            assert len(data["results"]) == 3

    @pytest.mark.asyncio
    async def test_url_construction(self, tool, mock_bilibili_search_response):
        """Test that Bilibili video URLs are correctly constructed."""
        mock_credential = MagicMock()
        tool._auth.get_credential = MagicMock(return_value=mock_credential)

        with patch(
            "mcp.search_tools.bilibili_search.search_by_type", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = mock_bilibili_search_response

            result = await tool._arun("原神攻略")

            data = json.loads(result)
            first_result = data["results"][0]

            assert first_result["url"] == "https://www.bilibili.com/video/BV1xx411c7mD"
            assert first_result["bvid"] == "BV1xx411c7mD"
