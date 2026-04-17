"""Unit tests for parallel search orchestrator.

This module tests the UnifiedSearchTool class with mocked single-source
tools to verify parallel execution and partial failure handling.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.parallel_search import UnifiedSearchTool


class TestUnifiedSearchTool:
    """Test suite for UnifiedSearchTool."""

    @pytest.fixture
    def tool(self):
        """Provide a UnifiedSearchTool instance."""
        return UnifiedSearchTool()

    @pytest.fixture
    def mock_bilibili_result(self):
        """Provide mock Bilibili search result."""
        return json.dumps(
            {
                "success": True,
                "results": [
                    {
                        "title": "Bilibili Video 1",
                        "summary": "Test video",
                        "url": "https://bilibili.com/video/BV1",
                        "source": "bilibili",
                        "view_count": 1000,
                    }
                ],
            }
        )

    @pytest.fixture
    def mock_nga_result(self):
        """Provide mock NGA search result."""
        return json.dumps(
            {
                "success": True,
                "results": [
                    {
                        "title": "NGA Post 1",
                        "summary": "Test post",
                        "url": "https://nga.178.com/read.php?tid=1",
                        "source": "nga",
                        "reply_count": 50,
                    }
                ],
            }
        )

    @pytest.fixture
    def mock_bing_result(self):
        """Provide mock Bing search result."""
        return json.dumps(
            {
                "success": True,
                "results": [
                    {
                        "title": "Bing Result 1",
                        "summary": "Test web page",
                        "url": "https://example.com/page1",
                        "source": "bing",
                        "domain": "example.com",
                    }
                ],
            }
        )

    @pytest.mark.asyncio
    async def test_parallel_search_all_sources(
        self,
        tool,
        mock_bilibili_result,
        mock_nga_result,
        mock_bing_result,
    ):
        """Test parallel search with all sources."""
        # Mock all three tools
        tool._bilibili_tool._arun = AsyncMock(return_value=mock_bilibili_result)
        tool._nga_tool._arun = AsyncMock(return_value=mock_nga_result)
        tool._bing_tool._arun = AsyncMock(return_value=mock_bing_result)

        result = await tool._arun("test query", max_results=1)

        data = json.loads(result)

        assert data["success"] is True
        assert data["query"] == "test query"
        assert data["total_results"] == 3
        assert "bilibili" in data["results_by_source"]
        assert "nga" in data["results_by_source"]
        assert "bing" in data["results_by_source"]
        assert data["partial_failure"] is None
        assert "execution_time" in data

    @pytest.mark.asyncio
    async def test_partial_failure(self, tool, mock_bilibili_result, mock_nga_result):
        """Test handling of partial failure (one source fails)."""
        # Mock: Bilibili succeeds, NGA succeeds, Bing fails
        tool._bilibili_tool._arun = AsyncMock(return_value=mock_bilibili_result)
        tool._nga_tool._arun = AsyncMock(return_value=mock_nga_result)
        tool._bing_tool._arun = AsyncMock(
            return_value=json.dumps({"success": False, "error": "Network error"})
        )

        result = await tool._arun("test query", max_results=1)

        data = json.loads(result)

        assert data["success"] is True
        assert data["total_results"] == 2
        assert "bilibili" in data["results_by_source"]
        assert "nga" in data["results_by_source"]
        assert "bing" not in data["results_by_source"]
        assert data["partial_failure"] == ["bing"]

    @pytest.mark.asyncio
    async def test_total_failure(self, tool):
        """Test handling of total failure (all sources fail)."""
        # Mock all tools to fail
        tool._bilibili_tool._arun = AsyncMock(
            return_value=json.dumps({"success": False, "error": "Auth error"})
        )
        tool._nga_tool._arun = AsyncMock(
            return_value=json.dumps({"success": False, "error": "Timeout"})
        )
        tool._bing_tool._arun = AsyncMock(
            return_value=json.dumps({"success": False, "error": "Network error"})
        )

        result = await tool._arun("test query", max_results=1)

        data = json.loads(result)

        assert data["success"] is True  # Still returns successfully
        assert data["total_results"] == 0
        assert data["partial_failure"] == ["bilibili", "nga", "bing"]

    @pytest.mark.asyncio
    async def test_specific_sources(self, tool, mock_bilibili_result):
        """Test searching specific sources only."""
        tool._bilibili_tool._arun = AsyncMock(return_value=mock_bilibili_result)

        result = await tool._arun("test query", max_results=1, sources=["bilibili"])

        data = json.loads(result)

        assert data["success"] is True
        assert data["total_results"] == 1
        assert "bilibili" in data["results_by_source"]
        assert "nga" not in data["results_by_source"]
        assert "bing" not in data["results_by_source"]

        # Verify only bilibili tool was called
        tool._bilibili_tool._arun.assert_called_once()
        tool._nga_tool._arun.assert_not_called()
        tool._bing_tool._arun.assert_not_called()

    @pytest.mark.asyncio
    async def test_timeout_handling(self, tool):
        """Test timeout handling during search."""

        # Mock one tool to timeout
        async def slow_search(*args, **kwargs):
            await asyncio.sleep(15)  # Exceeds timeout
            return json.dumps({"success": True, "results": []})

        tool._bilibili_tool._arun = AsyncMock(side_effect=slow_search)
        tool._nga_tool._arun = AsyncMock(
            return_value=json.dumps({"success": True, "results": [{"title": "NGA Post"}]})
        )
        tool._bing_tool._arun = AsyncMock(
            return_value=json.dumps({"success": True, "results": [{"title": "Bing Result"}]})
        )

        result = await tool._arun("test query", max_results=1)

        data = json.loads(result)

        assert data["success"] is True
        assert data["total_results"] == 2
        assert "bilibili" in data["partial_failure"]
        assert "nga" not in data["partial_failure"]
        assert "bing" not in data["partial_failure"]

    @pytest.mark.asyncio
    async def test_execution_time_tracking(self, tool, mock_bilibili_result):
        """Test that execution time is properly tracked."""
        tool._bilibili_tool._arun = AsyncMock(return_value=mock_bilibili_result)
        tool._nga_tool._arun = AsyncMock(return_value=mock_bilibili_result)
        tool._bing_tool._arun = AsyncMock(return_value=mock_bilibili_result)

        result = await tool._arun("test query", max_results=1)

        data = json.loads(result)

        assert "execution_time" in data
        assert data["execution_time"] >= 0
        assert data["execution_time"] < 30  # Should be much less than 30s

    def test_synchronous_wrapper(self, tool):
        """Test the synchronous _run wrapper."""
        with patch.object(tool, "_arun", new_callable=AsyncMock) as mock_arun:
            mock_arun.return_value = '{"success": true}'

            result = tool._run("test query")

            assert result == '{"success": true}'
            mock_arun.assert_called_once_with("test query", 5, None)
