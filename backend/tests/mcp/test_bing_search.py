"""Unit tests for Bing search tool.

This module tests the BingSearchTool class using mocks to avoid
making actual web requests during testing.
"""

import json
import pytest
from unittest.mock import AsyncMock, patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import BingSearchTool
from mcp.exceptions import SearchTimeoutError, PlaywrightMCPError


class TestBingSearchTool:
    """Test suite for BingSearchTool."""

    @pytest.fixture
    def tool(self):
        """Provide a BingSearchTool instance."""
        return BingSearchTool()

    @pytest.fixture
    def mock_page(self):
        """Provide a mock Playwright page."""
        page = AsyncMock()

        # Mock JavaScript evaluation result
        page.evaluate.return_value = [
            {
                "title": "Elden Ring Guide - IGN",
                "url": "https://www.ign.com/wikis/elden-ring",
                "description": "Complete guide to Elden Ring including all bosses, weapons, and walkthroughs.",
                "cite": "https://www.ign.com › wikis › elden-ring",
            },
            {
                "title": "Elden Ring Wiki | Fextralife",
                "url": "https://eldenring.wiki.fextralife.com",
                "description": "The #1 community generated wiki resource for Elden Ring.",
                "cite": "https://eldenring.wiki.fextralife.com",
            },
        ]

        return page

    @pytest.mark.asyncio
    async def test_successful_search(self, tool, mock_page):
        """Test successful Bing search."""
        mock_manager = AsyncMock()
        mock_manager.get_page.return_value = mock_page

        with patch(
            "mcp.search_tools.get_browser_manager", new_callable=AsyncMock
        ) as mock_get_manager:
            mock_get_manager.return_value = mock_manager

            result = await tool._arun("Elden Ring guide", max_results=2)

            data = json.loads(result)

            assert data["success"] is True
            assert data["count"] == 2
            assert len(data["results"]) == 2

            # Check first result structure
            first_result = data["results"][0]
            assert "Elden Ring Guide" in first_result["title"]
            assert first_result["source"] == "bing"
            assert "domain" in first_result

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

            result = await tool._arun("Cyberpunk 2077")
            data = json.loads(result)

            assert data["success"] is True

            for item in data["results"]:
                assert "title" in item
                assert "summary" in item
                assert "url" in item
                assert "source" in item
                assert item["source"] == "bing"
                assert "relevance_score" in item
                assert "domain" in item

    @pytest.mark.asyncio
    async def test_domain_extraction(self, tool, mock_page):
        """Test that domain is correctly extracted from URL."""
        mock_manager = AsyncMock()
        mock_manager.get_page.return_value = mock_page

        with patch(
            "mcp.search_tools.get_browser_manager", new_callable=AsyncMock
        ) as mock_get_manager:
            mock_get_manager.return_value = mock_manager

            result = await tool._arun("test query")
            data = json.loads(result)

            assert data["success"] is True

            # Check domain extraction
            domains = [item["domain"] for item in data["results"]]
            assert "ign.com" in domains or "eldenring.wiki.fextralife.com" in domains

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
