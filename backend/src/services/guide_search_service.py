"""Guide search service for executing searches and summarizing results

This service integrates with the new MCP search tools (003-search-tools feature)
to provide unified guide search functionality across Bilibili, NGA, and Bing.
"""

import asyncio
import json
import logging
import traceback
from pathlib import Path

from agent.llm_provider import LLMProvider, LLMProviderError, get_llm_wrapper
from mcp.parallel_search import UnifiedSearchTool
from models.guide_search import GuideSearch, SearchResultItem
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
    """Service for managing guide searches across multiple platforms with memory-aware personalization"""

    def __init__(self):
        self.llm_wrapper = get_llm_wrapper()
        self.qr_codes_dir = Path("backend/data/qr_codes")
        self.qr_codes_dir.mkdir(parents=True, exist_ok=True)
        self._search_timeout = 30  # seconds
        self._max_results_per_source = 3
        self._unified_search_tool = UnifiedSearchTool()

    async def _retrieve_player_context(self) -> dict:
        """Retrieve player preferences and progress from memory system.

        Returns:
            Dictionary with player context (preferences, games, progress)
        """
        try:
            from services.memory_service import get_memory_service

            memory_service = get_memory_service()

            # Search for player preferences
            preference_results = await memory_service.search_memories(
                query="玩家偏好 喜欢 讨厌 游戏类型",
                top_k=3,
            )

            # Search for current games and progress
            progress_results = await memory_service.search_memories(
                query="当前进度 打到 关卡 boss",
                top_k=3,
            )

            # Search for build/playstyle
            build_results = await memory_service.search_memories(
                query="build 玩法 职业 角色",
                top_k=3,
            )

            context = {
                "preferences": [],
                "current_games": [],
                "progress": [],
                "build": [],
            }

            # Extract preferences
            for result in preference_results:
                text = result.chunk.chunk_text
                if any(kw in text for kw in ["喜欢", "prefer", "favorite", "讨厌", "hate"]):
                    context["preferences"].append(text)

            # Extract current games and progress
            for result in progress_results:
                text = result.chunk.chunk_text
                if any(kw in text for kw in ["打到", "通关", "卡", "进度", "关卡", "boss"]):
                    context["progress"].append(text)

            # Extract build info
            for result in build_results:
                text = result.chunk.chunk_text
                if any(kw in text for kw in ["build", "职业", "角色", "法师", "近战"]):
                    context["build"].append(text)

            return context

        except Exception as e:
            logger.debug(f"Failed to retrieve player context: {e}")
            return {}

    def _enhance_query(self, query: str, player_context: dict) -> str:
        """Enhance search query with player context (T044).

        Args:
            query: Original search query
            player_context: Player preferences and progress from memory

        Returns:
            Enhanced query string
        """
        if not player_context:
            return query

        enhancements = []

        # Add build/playstyle context
        if player_context.get("build"):
            build_info = player_context["build"][0][:50]  # Use first build info
            if any(kw in query for kw in ["攻略", "打法", "build", "怎么打"]):
                enhancements.append(f"适合{build_info}的")

        # Add game context if specific game mentioned in query
        if player_context.get("current_games"):
            for game_info in player_context["current_games"]:
                # Only add if query doesn't already specify game
                if not any(g in query for g in ["艾尔登法环", "塞尔达", "黑暗之魂"]):
                    # Extract game name (simplified)
                    if "《" in game_info and "》" in game_info:
                        game_name = game_info.split("《")[1].split("》")[0]
                        enhancements.append(f"《{game_name}》")
                        break

        if enhancements:
            enhanced = " ".join(enhancements) + " " + query
            logger.info(f"Enhanced query: '{query}' -> '{enhanced}'")
            return enhanced

        return query

    def _rank_results_by_memory(
        self, results: list[SearchResultItem], player_context: dict
    ) -> list[SearchResultItem]:
        """Re-rank search results based on player memory context (T045).

        Boosts results that match player's build, playstyle, or preferences.

        Args:
            results: Original search results
            player_context: Player context from memory

        Returns:
            Re-ranked results
        """
        if not player_context:
            return results

        # Build preference keywords
        preference_keywords = []
        for pref in player_context.get("preferences", []):
            # Extract simple keywords (very basic NLP)
            words = pref.replace("喜欢", "").replace("讨厌", "").split()
            preference_keywords.extend([w for w in words if len(w) > 1])

        build_keywords = []
        for build in player_context.get("build", []):
            words = build.split()
            build_keywords.extend([w for w in words if len(w) > 1])

        # Score and re-rank
        scored_results = []
        for result in results:
            score = result.relevance_score
            text = (result.title + " " + result.snippet).lower()

            # Boost for build match
            for kw in build_keywords:
                if kw.lower() in text:
                    score += 0.1
                    logger.debug(f"Boosted result '{result.title[:30]}' for build match: {kw}")

            # Boost for preference match
            for kw in preference_keywords:
                if kw.lower() in text:
                    score += 0.05

            scored_results.append((score, result))

        # Sort by boosted score
        scored_results.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored_results]

    def _check_progress_warning(self, query: str, player_context: dict) -> str | None:
        """Check if search query is beyond player's current progress (T046).

        Args:
            query: Search query
            player_context: Player context from memory

        Returns:
            Warning message if query seems beyond current progress, None otherwise
        """
        if not player_context or not player_context.get("progress"):
            return None

        # Simple heuristic: check for late-game keywords
        late_game_keywords = ["后期", "二周目", "结局", "最终boss", "隐藏", "secret ending"]
        early_game_indicators = ["新手", "入门", "初期", "第一个", "教程"]

        query_lower = query.lower()

        # Check if query asks for late-game content
        is_late_game_query = any(kw in query_lower for kw in late_game_keywords)
        is_early_game_query = any(kw in query_lower for kw in early_game_indicators)

        if not is_late_game_query or is_early_game_query:
            return None

        # Check player's progress from memory
        progress_texts = " ".join(player_context.get("progress", [])).lower()

        # If player is still early in the game
        early_progress_indicators = ["刚开始", "新手", "入门", "早期", "才打到", "卡在第一"]
        is_early_progress = any(kw in progress_texts for kw in early_progress_indicators)

        if is_early_progress:
            return (
                "⚠️ 提示：根据你的游戏记录，你似乎还在游戏早期阶段。"
                "这个攻略可能包含后期内容剧透，建议到达相应进度后再查看。"
            )

        return None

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
        sources: list[str] | None = None,
        max_results: int = 5,
        use_personalization: bool = True,
    ) -> GuideSearch:
        """Execute a guide search across multiple platforms with optional memory-aware personalization.

        Args:
            query: Search query string
            sources: List of platforms to search (Bilibili, NGA, Bing)
            max_results: Maximum total results to return
            use_personalization: Whether to use memory for query enhancement and ranking

        Returns:
            GuideSearch object with results and summary

        Raises:
            GuideSearchError: If search fails
        """
        if sources is None:
            sources = ["Bilibili", "NGA", "Bing"]

        logger.info(f"Starting guide search: '{query}' on {sources}")

        # Retrieve player context from memory (T044)
        player_context = {}
        if use_personalization:
            try:
                player_context = await self._retrieve_player_context()
                logger.debug(f"Retrieved player context: {len(player_context)} categories")
            except Exception as e:
                logger.debug(f"Failed to retrieve player context: {e}")

        # Enhance query with player context (T044)
        enhanced_query = self._enhance_query(query, player_context)

        # Check for progress warnings (T046)
        progress_warning = None
        if use_personalization:
            progress_warning = self._check_progress_warning(query, player_context)
            if progress_warning:
                logger.info(f"Progress warning generated for query: {query}")

        # Create search object
        search = GuideSearch(
            query=query,
            sources=sources,
            status="searching",
        )

        try:
            # Map source names to new format
            new_sources = [self._map_source_to_new_format(s) for s in sources]

            # Execute unified search with enhanced query
            logger.info(f"Executing unified search with sources: {new_sources}")

            result_json = await asyncio.wait_for(
                self._unified_search_tool._arun(
                    query=enhanced_query,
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

            # Re-rank based on player memory context (T045)
            if use_personalization and player_context:
                all_results = self._rank_results_by_memory(all_results, player_context)
                logger.info("Results re-ranked based on player memory context")

            # Add progress warning if applicable (T046)
            if progress_warning:
                search.set_summary(progress_warning)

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

        except TimeoutError:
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
_guide_search_service: GuideSearchService | None = None


def get_guide_search_service() -> GuideSearchService:
    """Get or create guide search service singleton"""
    global _guide_search_service
    if _guide_search_service is None:
        _guide_search_service = GuideSearchService()
    return _guide_search_service
