"""Integration tests for Bilibili search tool.

This module provides manual verification tests for Bilibili search
using real API calls (not mocked).

Usage:
    cd backend
    python -m pytest tests/mcp/test_bilibili_integration.py -v -s

Note: Requires valid Bilibili credentials.
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.search_tools import BilibiliSearchTool
from mcp.auth.bilibili_auth import BilibiliAuth


async def test_bilibili_search_real():
    """Test Bilibili search with real API."""
    print("\n=== Bilibili Search Integration Test ===\n")

    # Check authentication
    auth = BilibiliAuth()
    credential = auth.load_credential()

    if not credential:
        print("Not authenticated. Starting login flow...")
        login_result = await auth.login_interactive()
        print(f"Status: {login_result['status']}")
        print(f"Message: {login_result['message']}")

        if login_result["status"] == "qrcode_ready":
            print("\n" + login_result["qrcode_terminal"])
            print("\nPlease scan the QR code above with Bilibili App")
            print("Then press Enter to check login status...")
            input()

            # Check login status
            status = await auth.check_login_status()
            while status["status"] in ["scanning", "confirming"]:
                print(f"Status: {status['message']}")
                await asyncio.sleep(3)
                status = await auth.check_login_status()

            print(f"Final status: {status['message']}")

            if status["status"] != "done":
                print("Login failed or cancelled")
                return
    else:
        print("Already authenticated")

    # Test search
    print("\n--- Testing Search ---")
    tool = BilibiliSearchTool()

    test_queries = [
        "原神攻略",
        "Elden Ring guide",
        "艾尔登法环",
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
                    print(f"     Views: {item.get('view_count', 'N/A')}")
            else:
                print(f"Error: {data.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"Exception: {str(e)}")

        await asyncio.sleep(2)  # Rate limiting

    print("\n=== Test Complete ===")


if __name__ == "__main__":
    asyncio.run(test_bilibili_search_real())
