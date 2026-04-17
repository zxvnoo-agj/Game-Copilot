"""Integration tests for unified search.

This module provides manual verification tests for the unified search
tool using real API calls (not mocked).

Usage:
    cd backend
    python -m pytest tests/mcp/test_unified_integration.py -v -s

Note: Requires valid credentials for Bilibili.
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.parallel_search import UnifiedSearchTool
from mcp.browser_manager import close_browser_manager


async def test_unified_search_real():
    """Test unified search with real sources."""
    print("\n=== Unified Search Integration Test ===\n")

    tool = UnifiedSearchTool()

    test_queries = [
        "Elden Ring guide",
        "原神攻略",
        "艾尔登法环",
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        print("-" * 50)

        try:
            result = await tool._arun(query, max_results=2)
            data = json.loads(result)

            if data["success"]:
                print(f"✓ Total results: {data['total_results']}")
                print(f"✓ Execution time: {data['execution_time']:.2f}s")

                if data.get("partial_failure"):
                    print(f"⚠ Partial failure: {data['partial_failure']}")

                # Show results by source
                for source, results in data["results_by_source"].items():
                    print(f"\n  [{source.upper()}] {len(results)} results")
                    for i, item in enumerate(results[:1], 1):
                        print(f"    {i}. {item['title'][:60]}...")
                        print(f"       URL: {item['url'][:50]}...")
            else:
                print(f"✗ Error: {data.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"✗ Exception: {str(e)}")

        await asyncio.sleep(2)  # Rate limiting

    # Cleanup
    await close_browser_manager()

    print("\n" + "=" * 50)
    print("=== Test Complete ===")


if __name__ == "__main__":
    asyncio.run(test_unified_search_real())
