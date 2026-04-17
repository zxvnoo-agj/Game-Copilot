import logging
from typing import Any

logger = logging.getLogger(__name__)


class PersonalizedSearchService:
    """Service for personalizing search results based on player memory"""

    def __init__(self, memory_service=None):
        self.memory_service = memory_service

    async def get_player_context(self, query: str) -> dict[str, Any]:
        """Get player context from memory for search personalization.

        Args:
            query: Current search query

        Returns:
            Dictionary with player preferences, progress, and history
        """
        if not self.memory_service:
            return {}

        context = {
            "preferences": [],
            "games": [],
            "progress": [],
            "builds": [],
        }

        try:
            # Search for relevant player information
            results = await self.memory_service.search_memories(
                query=query,
                top_k=10,
                min_relevance=0.5,
            )

            for result in results:
                chunk = result.chunk
                if not chunk.metadata:
                    continue

                # Extract preferences
                if chunk.metadata.get("type") == "preference":
                    context["preferences"].append(chunk.chunk_text)

                # Extract game mentions
                if chunk.metadata.get("game"):
                    context["games"].append(chunk.metadata["game"])

                # Extract progress info
                if chunk.metadata.get("type") == "progress":
                    context["progress"].append(chunk.chunk_text)

                # Extract build info
                if any(kw in chunk.chunk_text.lower() for kw in ["build", "加点", "属性", "技能"]):
                    context["builds"].append(chunk.chunk_text)

        except Exception as e:
            logger.warning(f"Failed to get player context: {e}")

        return context

    async def personalize_query(
        self, query: str, player_context: dict[str, Any]
    ) -> str:
        """Enhance search query with player context.

        Args:
            query: Original search query
            player_context: Player context from memory

        Returns:
            Enhanced query string
        """
        enhancements = []

        # Add build preference
        if player_context.get("builds"):
            latest_build = player_context["builds"][0]
            if "法师" in latest_build or "mage" in latest_build.lower():
                enhancements.append("法师 build")
            elif "近战" in latest_build or "melee" in latest_build.lower():
                enhancements.append("近战 build")

        # Add game context
        if player_context.get("games"):
            game = player_context["games"][0]
            if game.lower() not in query.lower():
                enhancements.append(game)

        # Add progress context
        if player_context.get("progress"):
            progress = player_context["progress"][0]
            if "新手" in progress or "beginner" in progress.lower():
                enhancements.append("新手攻略")
            elif "后期" in progress or "late game" in progress.lower():
                enhancements.append("后期")

        if enhancements:
            return f"{query} {' '.join(enhancements)}"

        return query

    async def rank_results(
        self,
        results: list[dict],
        player_context: dict[str, Any],
    ) -> list[dict]:
        """Rank search results based on player preferences.

        Args:
            results: Search results from various sources
            player_context: Player context from memory

        Returns:
            Re-ranked results
        """
        if not player_context or not results:
            return results

        # Calculate relevance scores
        scored_results = []
        for result in results:
            score = 0.0
            title = result.get("title", "").lower()
            summary = result.get("summary", "").lower()
            text = f"{title} {summary}"

            # Boost for matching player build
            if player_context.get("builds"):
                build = player_context["builds"][0].lower()
                if any(kw in text for kw in ["法师", "mage", "魔法", "magic"]):
                    if any(kw in build for kw in ["法师", "mage"]):
                        score += 2.0
                elif any(kw in text for kw in ["近战", "melee", "力量", "strength"]):
                    if any(kw in build for kw in ["近战", "melee"]):
                        score += 2.0

            # Boost for matching game
            if player_context.get("games"):
                for game in player_context["games"]:
                    if game.lower() in text:
                        score += 1.5

            # Boost for beginner content if player is new
            if player_context.get("progress"):
                progress = player_context["progress"][0].lower()
                if "新手" in progress or "beginner" in progress:
                    if any(kw in text for kw in ["新手", "入门", "beginner", "guide"]):
                        score += 1.0

            scored_results.append((result, score))

        # Sort by score descending
        scored_results.sort(key=lambda x: x[1], reverse=True)
        return [result for result, _ in scored_results]


# Singleton instance
_personalized_search_service: PersonalizedSearchService | None = None


def get_personalized_search_service(memory_service=None) -> PersonalizedSearchService:
    """Get or create personalized search service singleton"""
    global _personalized_search_service
    if _personalized_search_service is None:
        _personalized_search_service = PersonalizedSearchService(memory_service)
    return _personalized_search_service
