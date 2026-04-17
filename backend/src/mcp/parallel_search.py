"""MCP parallel search orchestrator.

This module implements the UnifiedSearchTool class for executing searches
across multiple sources (Bilibili, NGA, Bing) concurrently.
"""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from .exceptions import PartialSearchFailure
from .models import (
    SearchResult,
    UnifiedSearchInput,
    UnifiedSearchResponse,
)
from .search_tools import BilibiliSearchTool, BingSearchTool, NGASearchTool


class UnifiedSearchTool(BaseTool):
    """Search tool that queries multiple sources in parallel.

    This tool executes searches across Bilibili, NGA, and Bing simultaneously,
    aggregating results into a unified response. It handles partial failures
    gracefully, returning results from successful sources even if some fail.

    Attributes:
        name: Tool name for LangChain agent
        description: Tool description for LangChain agent
        args_schema: Pydantic model for input validation
    """

    name: str = "unified_search"
    description: str = """Search across Bilibili, NGA, and Bing simultaneously for comprehensive game guides.
    
Use this tool when you want to find comprehensive information about a game from multiple sources.
Input should be a search query string (e.g., "Elden Ring boss guide", "原神攻略").
Returns aggregated results from all sources with execution time and partial failure information."""

    args_schema: Type[BaseModel] = UnifiedSearchInput

    def __init__(self, **kwargs):
        """Initialize unified search tool.

        Creates instances of all single-source search tools.

        Args:
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self._bilibili_tool = BilibiliSearchTool()
        self._nga_tool = NGASearchTool()
        self._bing_tool = BingSearchTool()

    async def _search_with_timeout(
        self,
        tool: BaseTool,
        query: str,
        max_results: int,
        timeout: float = 10.0,
    ) -> tuple[bool, Any]:
        """Execute search with timeout and error handling.

        Args:
            tool: Search tool instance
            query: Search query
            max_results: Maximum results to return
            timeout: Timeout in seconds

        Returns:
            Tuple of (success, result or error)
        """
        try:
            result = await asyncio.wait_for(tool._arun(query, max_results), timeout=timeout)
            return (True, result)
        except asyncio.TimeoutError:
            return (False, "Timeout")
        except Exception as e:
            return (False, str(e))

    async def _arun(
        self,
        query: str,
        max_results: int = 5,
        sources: List[str] = None,
    ) -> str:
        """Execute parallel search across multiple sources.

        Args:
            query: Search query string
            max_results: Maximum results per source (1-20)
            sources: List of sources to search (default: all)

        Returns:
            JSON string containing UnifiedSearchResponse
        """
        # Default to all sources if not specified
        if sources is None:
            sources = ["bilibili", "nga", "bing"]

        # Validate sources
        valid_sources = {"bilibili", "nga", "bing"}
        sources = [s for s in sources if s in valid_sources]

        if not sources:
            return json.dumps(
                {"success": False, "error": "No valid sources specified"}, ensure_ascii=False
            )

        # Map source names to tools
        source_tools = {
            "bilibili": self._bilibili_tool,
            "nga": self._nga_tool,
            "bing": self._bing_tool,
        }

        # Track start time
        start_time = time.time()

        # Create search tasks
        tasks = []
        for source in sources:
            tool = source_tools[source]
            task = self._search_with_timeout(tool, query, max_results, timeout=10.0)
            tasks.append((source, task))

        # Execute all searches concurrently
        results_by_source: Dict[str, List[SearchResult]] = {}
        failed_sources: List[str] = []

        # Use gather with return_exceptions to handle individual failures
        task_results = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)

        # Process results
        for (source, _), task_result in zip(tasks, task_results):
            if isinstance(task_result, Exception):
                failed_sources.append(source)
                continue

            success, result = task_result

            if not success:
                failed_sources.append(source)
                continue

            try:
                # Parse the result
                parsed = json.loads(result)

                if not parsed.get("success", False):
                    failed_sources.append(source)
                    continue

                # Extract results list
                source_results = parsed.get("results", [])
                results_by_source[source] = source_results

            except (json.JSONDecodeError, KeyError) as e:
                failed_sources.append(source)

        # Calculate execution time (ensure at least 0.01 to satisfy validation)
        execution_time = max(time.time() - start_time, 0.01)

        # Calculate total results
        total_results = sum(len(results) for results in results_by_source.values())

        # Build response
        response = UnifiedSearchResponse(
            query=query,
            results_by_source=results_by_source,
            total_results=total_results,
            execution_time=round(execution_time, 2),
            partial_failure=failed_sources if failed_sources else None,
        )

        # Build response dict
        response_dict = {
            "success": True,
            "query": query,
            "results_by_source": results_by_source,
            "total_results": total_results,
            "execution_time": round(execution_time, 2),
            "partial_failure": failed_sources if failed_sources else None,
        }

        return json.dumps(response_dict, ensure_ascii=False, default=str)

    def _run(
        self,
        query: str,
        max_results: int = 5,
        sources: List[str] = None,
    ) -> str:
        """Synchronous wrapper for _arun.

        Args:
            query: Search query string
            max_results: Maximum results per source
            sources: List of sources to search

        Returns:
            JSON string containing UnifiedSearchResponse
        """
        return asyncio.run(self._arun(query, max_results, sources))
