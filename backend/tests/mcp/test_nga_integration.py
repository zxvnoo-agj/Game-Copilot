"""Integration tests for NGA search tool.

This module provides manual verification tests for NGA search
using real web scraping (not mocked).

Usage:
    cd backend
    python -m pytest tests/mcp/test_nga_integration.py -v -s
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import NGASearchTool
from mcp.browser_manager import close_browser_manager


async def test_nga_search_real():
    """Test NGA search with real website."""
    print("\n=== NGA Search Integration Test ===\n")

    tool = NGASearchTool()

    test_queries = [
        "魔兽世界",
        "艾尔登法环",
        "原神",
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
                    print(f"     Replies: {item.get('reply_count', 'N/A')}")
            else:
                print(f"Error: {data.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"Exception: {str(e)}")

        await asyncio.sleep(2)  # Rate limiting

    # Cleanup
    await close_browser_manager()

    print("\n=== Test Complete ===")


if __name__ == "__main__":
    asyncio.run(test_nga_search_real())
