"""Manual test script for unified search.

This script provides an interactive way to test the unified search tool.

Usage:
    cd backend
    python tests/manual_test_unified.py
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mcp.parallel_search import UnifiedSearchTool
from mcp.browser_manager import close_browser_manager


async def interactive_test():
    """Run interactive test with user input."""
    print("\n" + "=" * 60)
    print("  Unified Search Tool - Manual Testing")
    print("=" * 60)
    print("\nThis tool searches Bilibili, NGA, and Bing simultaneously.")
    print("Type 'quit' to exit.\n")

    tool = UnifiedSearchTool()

    while True:
        try:
            query = input("Enter search query: ").strip()

            if query.lower() in ["quit", "exit", "q"]:
                print("\nGoodbye!")
                break

            if not query:
                print("Please enter a valid query.\n")
                continue

            print(f"\nSearching for: '{query}'...")
            print("-" * 60)

            result = await tool._arun(query, max_results=3)
            data = json.loads(result)

            if data["success"]:
                print(f"✓ Found {data['total_results']} results in {data['execution_time']:.2f}s")

                if data.get("partial_failure"):
                    print(f"⚠ Note: Some sources failed: {', '.join(data['partial_failure'])}")

                print("\n" + "=" * 60)

                # Display results by source
                for source, results in data["results_by_source"].items():
                    print(f"\n[{source.upper()}] - {len(results)} results")
                    print("-" * 60)

                    for i, item in enumerate(results, 1):
                        print(f"\n{i}. {item['title']}")
                        print(f"   URL: {item['url']}")
                        print(f"   Score: {item.get('relevance_score', 0):.2f}")

                        # Source-specific details
                        if source == "bilibili":
                            print(f"   Views: {item.get('view_count', 'N/A'):,}")
                            print(f"   Author: {item.get('author', 'N/A')}")
                        elif source == "nga":
                            print(f"   Replies: {item.get('reply_count', 'N/A')}")
                            print(f"   Author: {item.get('author', 'N/A')}")
                        elif source == "bing":
                            print(f"   Domain: {item.get('domain', 'N/A')}")

                print("\n" + "=" * 60)
            else:
                print(f"✗ Search failed: {data.get('error', 'Unknown error')}")

            print()  # Empty line for readability

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\n✗ Error: {str(e)}\n")

    # Cleanup
    await close_browser_manager()


if __name__ == "__main__":
    asyncio.run(interactive_test())
