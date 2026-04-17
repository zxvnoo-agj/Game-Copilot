"""Guide search service for executing searches and summarizing results

This service integrates with the new MCP search tools (003-search-tools feature)
to provide unified guide search functionality across Bilibili, NGA, and Bing.
"""

import json
import logging
from typing import Optional, List
from pathlib import Path
import asyncio
import traceback

from models.guide_search import GuideSearch, SearchResultItem
from mcp.parallel_search import UnifiedSearchTool
from mcp.browser_manager import get_browser_manager
from agent.llm_provider import get_llm_wrapper, LLMProvider, LLMProviderError
from services.settings_service import get_settings_service

logger = logging.getLogger(__name__)


class GuideSearchError(Exception):
    """Base exception for guide search errors"""

    pass


class SearchExecutionError(GuideSearchError):
    """Raised when search execution fails"""

    pass


class SummarizationError(GuideSearchError):
    """Raised when result summarization fails"""

    pass


class NoResultsError(GuideSearchError):
    """Raised when no search results are found"""

    pass


class GuideSearchService:
    """Service for managing guide searches across multiple platforms"""

    def __init__(self):
        self.llm_wrapper = get_llm_wrapper()
        self.qr_codes_dir = Path("backend/data/qr_codes")
        self.qr_codes_dir.mkdir(parents=True, exist_ok=True)
        self._search_timeout = 30  # seconds
        self._max_results_per_source = 3
        self._unified_search_tool = UnifiedSearchTool()

    def _map_source_to_new_format(self, source: str) -> str:
        """Map old source names to new format
        
        Old format: Bilibili, NGA, Bing
        New format: bilibili, nga, bing
        """
        source_mapping = {
            "Bilibili": "bilibili",
            "NGA": "nga",
            "Zhihu": "bing",  # Keep for backward compatibility
        }
        return source_mapping.get(source, source.lower())

    def _map_source_to_old_format(self, source: str) -> str:
        """Map new source names back to old format for API compatibility
        
        New format: bilibili, nga, bing
        Old format: Bilibili, NGA, Bing
        """
        source_mapping = {
            "bilibili": "Bilibili",
            "nga": "NGA",
            "bing": "Bing",
        }
        return source_mapping.get(source.lower(), source.capitalize())

    async def search(
        self,
        query: str,
        sources: Optional[List[str]] = None,
        max_results: int = 5,
    ) -> GuideSearch:
        """Execute a guide search across multiple platforms

        Args:
            query: Search query string
            sources: List of platforms to search (Bilibili, NGA, Bing)
            max_results: Maximum total results to return

        Returns:
            GuideSearch object with results and summary

        Raises:
            GuideSearchError: If search fails
        """
        if sources is None:
                    sources = ["Bilibili", "NGA", "Bing"]

        logger.info(f"Starting guide search: '{query}' on {sources}")

        # Create search object
        search = GuideSearch(
            query=query,
            sources=sources,
            status="searching",
        )

        try:
            # Map source names to new format
            new_sources = [self._map_source_to_new_format(s) for s in sources]
            
            # Execute unified search
            logger.info(f"Executing unified search with sources: {new_sources}")
            
            result_json = await asyncio.wait_for(
                self._unified_search_tool._arun(
                    query=query,
                    max_results=max_results,
                    sources=new_sources,
                ),
                timeout=self._search_timeout,
            )

            # Parse results
            try:
                result_data = json.loads(result_json)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse search result: {e}")
                search.fail(f"Failed to parse search results: {e}")
                return search

            if not result_data.get("success", False):
                error_msg = result_data.get("error", "Unknown error")
                logger.error(f"Search failed: {error_msg}")
                search.fail(error_msg)
                return search

            # Process results by source
            results_by_source = result_data.get("results_by_source", {})
            all_results = []

            for source_key, source_results in results_by_source.items():
                # Map source name back to old format for compatibility
                old_source_name = self._map_source_to_old_format(source_key)
                
                for result in source_results:
                    search_result_item = SearchResultItem(
                        title=result.get("title", ""),
                        url=str(result.get("url", "")),
                        source=old_source_name,
                        relevance_score=result.get("relevance_score", 0.5),
                        snippet=result.get("summary", ""),
                    )
                    all_results.append(search_result_item)

            # Sort by relevance score
            all_results.sort(key=lambda x: x.relevance_score, reverse=True)

            # Add top results to search object
            for result in all_results[:max_results]:
                search.add_result(result)

            if not search.results:
                logger.warning(f"No results found for query: {query}")
                search.fail("No results found")
                return search

            logger.info(f"Search completed: {len(search.results)} results")

            # Extract video URL if available (from Bilibili results)
            await self._extract_video_url(search)

            search.complete()
            logger.info(f"Guide search completed: {search.id}")

            return search

        except asyncio.TimeoutError:
            logger.error(f"Search timed out after {self._search_timeout}s")
            search.fail(f"Search timed out after {self._search_timeout} seconds")
            return search
        except Exception as e:
            logger.error(f"Guide search failed: {e}")
            logger.debug(f"Search error traceback: {traceback.format_exc()}")
            search.fail(str(e))
            return search

    async def _summarize_results(self, search: GuideSearch) -> None:
        """Summarize search results using LLM

        Args:
            search: GuideSearch object with results
        """
        if not search.results:
            return

        logger.info("Summarizing search results...")
        search.status = "summarizing"

        try:
            # Check LLM configuration
            settings_service = get_settings_service()
            settings = settings_service.get_settings()

            if not settings.llm_provider or not settings.llm_model:
                logger.warning("LLM not configured, using default summary")
                search.set_summary(self._generate_default_summary(search))
                return

            # Configure LLM
            try:
                self.llm_wrapper.configure(
                    LLMProvider(
                        provider=settings.llm_provider,
                        model=settings.llm_model,
                        api_key=settings.llm_api_key,
                        temperature=0.7,
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to configure LLM: {e}")
                search.set_summary(self._generate_default_summary(search))
                return

            # Prepare prompt
            results_text = "\n\n".join(
                f"[{r.source}] {r.title}\n{r.snippet}\nURL: {r.url}" for r in search.results[:5]
            )

            prompt = f"""请根据以下游戏攻略搜索结果，生成一个简洁的总结（不超过200字），提取关键点和实用技巧：

搜索查询: {search.query}

搜索结果:
{results_text}

请用中文总结关键信息："""

            # Generate summary
            summary = await self.llm_wrapper.generate(
                prompt,
                system_prompt="你是一个游戏攻略助手，擅长从搜索结果中提取关键信息并给出简洁实用的建议。",
            )

            if summary:
                search.set_summary(summary.strip())
                logger.info(f"Summary generated: {len(summary)} chars")
            else:
                search.set_summary(self._generate_default_summary(search))

        except LLMProviderError as e:
            logger.error(f"LLM summarization failed: {e}")
            search.set_summary(self._generate_default_summary(search))
        except Exception as e:
            logger.error(f"Failed to summarize results: {e}")
            search.set_summary(self._generate_default_summary(search))

    def _generate_default_summary(self, search: GuideSearch) -> str:
        """Generate a default summary when LLM is not available"""
        if not search.results:
            return "未找到相关攻略。"

        top_result = search.results[0]
        return f"找到 {len(search.results)} 个相关攻略。推荐查看：{top_result.title}（{top_result.source}）"

    async def _extract_video_url(self, search: GuideSearch) -> None:
        """Extract video URL from top Bilibili result

        Args:
            search: GuideSearch object
        """
        # Find first Bilibili result
        bilibili_result = None
        for result in search.results:
            if result.source == "Bilibili":
                bilibili_result = result
                break

        if bilibili_result:
            search.set_video_url(bilibili_result.url)
            logger.info(f"Video URL extracted: {bilibili_result.url}")


# Singleton instance
_guide_search_service: Optional[GuideSearchService] = None


def get_guide_search_service() -> GuideSearchService:
    """Get or create guide search service singleton"""
    global _guide_search_service
    if _guide_search_service is None:
        _guide_search_service = GuideSearchService()
    return _guide_search_service
