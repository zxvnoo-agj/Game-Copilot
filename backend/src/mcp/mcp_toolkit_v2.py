"""MCP Toolkit for Game-Copilot.

This module provides a unified toolkit containing all MCP tools including
the new search tools (Bilibili, NGA, Bing) as well as legacy tools.
"""

from typing import List

from langchain_core.tools import BaseTool

from .search_tools import (
    BilibiliSearchTool,
    BingSearchTool,
    NGASearchTool,
)
from .parallel_search import UnifiedSearchTool


class MCPToolkit:
    """MCP toolkit providing all available tools.

    This toolkit includes:
    - Bilibili search tool for video guides
    - NGA search tool for forum discussions
    - Bing search tool for web search
    - Unified search tool for parallel multi-source search

    Usage:
        toolkit = MCPToolkit()
        tools = toolkit.get_tools()

        # Or get specific tool
        bilibili_tool = toolkit.get_tool("bilibili_search")
    """

    def __init__(self):
        """Initialize toolkit with all tools."""
        self._tools: dict[str, BaseTool] = {
            "bilibili_search": BilibiliSearchTool(),
            "nga_search": NGASearchTool(),
            "bing_search": BingSearchTool(),
            "unified_search": UnifiedSearchTool(),
        }

    def get_tools(self) -> List[BaseTool]:
        """Get all available tools.

        Returns:
            List of all tool instances
        """
        return list(self._tools.values())

    def get_tool(self, name: str) -> BaseTool:
        """Get a specific tool by name.

        Args:
            name: Tool name (e.g., "bilibili_search", "unified_search")

        Returns:
            Tool instance

        Raises:
            KeyError: If tool name is not found
        """
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found. Available tools: {list(self._tools.keys())}")
        return self._tools[name]

    def get_tool_names(self) -> List[str]:
        """Get list of available tool names.

        Returns:
            List of tool names
        """
        return list(self._tools.keys())

    @property
    def bilibili_search(self) -> BilibiliSearchTool:
        """Get Bilibili search tool."""
        return self._tools["bilibili_search"]

    @property
    def nga_search(self) -> NGASearchTool:
        """Get NGA search tool."""
        return self._tools["nga_search"]

    @property
    def bing_search(self) -> BingSearchTool:
        """Get Bing search tool."""
        return self._tools["bing_search"]

    @property
    def unified_search(self) -> UnifiedSearchTool:
        """Get unified search tool."""
        return self._tools["unified_search"]
