"""Integration tests for Bing search tool.

This module provides manual verification tests for Bing search
using real web scraping (not mocked).

Usage:
    cd backend
    python -m pytest tests/mcp/test_bing_integration.py -v -s
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import BingSearchTool
from mcp.browser_manager import close_browser_manager


async def test_bing_search_real():
    """Test Bing search with real website."""
    print("\n=== Bing Search Integration Test ===\n")

    tool = BingSearchTool()

    test_queries = [
        "Elden Ring walkthrough",
        "Cyberpunk 2077 guide",
        "原神攻略",
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        try:
            result = await tool._arun(query, max_results=3)
            data = json.loads(result)

            if data["success"]:
                print(f"Found {data['count']} results")
                for i, item in enumerate(data["results"][:2], 1):
                    print(f"  {i}. {item['title']}")
                    print(f"     URL: {item['url']}")
                    print(f"     Domain: {item.get('domain', 'N/A')}")
            else:
                print(f"Error: {data.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"Exception: {str(e)}")

        await asyncio.sleep(2)  # Rate limiting

    # Cleanup
    await close_browser_manager()

    print("\n=== Test Complete ===")


if __name__ == "__main__":
    asyncio.run(test_bing_search_real())
