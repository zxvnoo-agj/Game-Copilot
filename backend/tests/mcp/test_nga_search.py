"""Unit tests for NGA search tool.

This module tests the NGASearchTool class using mocks to avoid
making actual web requests during testing.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import NGASearchTool
from mcp.exceptions import SearchTimeoutError, PlaywrightMCPError


class TestNGASearchTool:
    """Test suite for NGASearchTool."""

    @pytest.fixture
    def tool(self):
        """Provide an NGASearchTool instance."""
        return NGASearchTool()

    @pytest.fixture
    def mock_page(self):
        """Provide a mock Playwright page."""
        page = AsyncMock()

        # Mock JavaScript evaluation result
        page.evaluate.return_value = [
            {
                "title": "[攻略] 艾尔登法环全Boss打法心得",
                "url": "https://nga.178.com/read.php?tid=12345678",
                "author": "褪色者",
                "reply_count": 256,
            },
            {
                "title": "新手求教，老头环开局选什么职业？",
                "url": "https://nga.178.com/read.php?tid=12345679",
                "author": "萌新玩家",
                "reply_count": 128,
            },
        ]

        return page

    @pytest.mark.asyncio
    async def test_successful_search(self, tool, mock_page):
        """Test successful NGA search."""
        mock_manager = AsyncMock()
        mock_manager.get_page.return_value = mock_page

        with patch(
            "mcp.search_tools.get_browser_manager", new_callable=AsyncMock
        ) as mock_get_manager:
            mock_get_manager.return_value = mock_manager

            result = await tool._arun("艾尔登法环攻略", max_results=2)

            data = json.loads(result)

            assert data["success"] is True
            assert data["count"] == 2
            assert len(data["results"]) == 2

            # Check first result structure
            first_result = data["results"][0]
            assert first_result["title"] == "[攻略] 艾尔登法环全Boss打法心得"
            assert first_result["source"] == "nga"
            assert "tid" in first_result

    @pytest.mark.asyncio
    async def test_invalid_query(self, tool):
        """Test handling of invalid query."""
        result = await tool._arun("")  # Empty query

        data = json.loads(result)
        assert data["success"] is False
        assert "Invalid query" in data["error"]

    @pytest.mark.asyncio
    async def test_result_structure(self, tool, mock_page):
        """Test that results have correct structure."""
        mock_manager = AsyncMock()
        mock_manager.get_page.return_value = mock_page

        with patch(
            "mcp.search_tools.get_browser_manager", new_callable=AsyncMock
        ) as mock_get_manager:
            mock_get_manager.return_value = mock_manager

            result = await tool._arun("魔兽世界")
            data = json.loads(result)

            assert data["success"] is True

            for item in data["results"]:
                assert "title" in item
                assert "summary" in item
                assert "url" in item
                assert "source" in item
                assert item["source"] == "nga"
                assert "reply_count" in item
                assert "author" in item
                assert "tid" in item

    @pytest.mark.asyncio
    async def test_page_cleanup(self, tool, mock_page):
        """Test that page is properly closed after search."""
        mock_manager = AsyncMock()
        mock_manager.get_page.return_value = mock_page

        with patch(
            "mcp.search_tools.get_browser_manager", new_callable=AsyncMock
        ) as mock_get_manager:
            mock_get_manager.return_value = mock_manager

            await tool._arun("test query")

            # Verify page.close was called
            mock_page.close.assert_called_once()

    def test_synchronous_wrapper(self, tool):
        """Test the synchronous _run wrapper."""
        with patch.object(tool, "_arun", new_callable=AsyncMock) as mock_arun:
            mock_arun.return_value = '{"success": true}'

            result = tool._run("test query")

            assert result == '{"success": true}'
            mock_arun.assert_called_once_with("test query", 5)
