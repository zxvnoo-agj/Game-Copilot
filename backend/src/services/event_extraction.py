import json
import logging
import re

from models.extracted_event import ExtractedEvent

logger = logging.getLogger(__name__)

# Keywords that trigger event extraction
TRIGGER_KEYWORDS = {
    "game_mentioned": [
        "游戏",
        "game",
        "play",
        "playing",
        "玩",
        "打",
        "通关",
        "副本",
        "关卡",
        "boss",
        "装备",
    ],
    "preference_stated": [
        "喜欢",
        "prefer",
        "want",
        "想要",
        "need",
        "需要",
        "讨厌",
        "hate",
        "不喜欢",
        "最爱",
        "favorite",
    ],
    "emotion_expressed": [
        "开心",
        "难过",
        "兴奋",
        "frustrated",
        "angry",
        "happy",
        "sad",
        "excited",
        "无聊",
        "bored",
    ],
    "action_item": [
        "准备",
        "plan",
        "想",
        "要",
        "打算",
        "准备",
        "下次",
        "以后",
        "明天",
        "待会",
    ],
    "progress": [
        "卡",
        "stuck",
        "打不过",
        "不会",
        "不懂",
        "怎么过",
        "怎么打",
        "攻略",
        "求助",
    ],
}

# Compile regex patterns for efficiency
TRIGGER_PATTERNS = {
    category: re.compile(
        "|".join(re.escape(kw) for kw in keywords), re.IGNORECASE
    )
    for category, keywords in TRIGGER_KEYWORDS.items()
}


class EventExtractionService:
    """Service for extracting structured events from conversations"""

    def __init__(self, llm_provider=None):
        self.llm_provider = llm_provider

    def should_extract(self, text: str) -> bool:
        """Check if text contains triggers for event extraction.

        Args:
            text: Conversation text to check

        Returns:
            True if extraction should be triggered
        """
        for pattern in TRIGGER_PATTERNS.values():
            if pattern.search(text):
                return True
        return False

    async def extract_events(
        self, transcription: str, response: str, session_id: str
    ) -> list[ExtractedEvent]:
        """Extract structured events from conversation.

        Args:
            transcription: User input
            response: Assistant response
            session_id: Session identifier

        Returns:
            List of extracted events (empty if no triggers or extraction fails)
        """
        combined_text = f"{transcription} {response}"

        # Check if extraction should be triggered
        if not self.should_extract(combined_text):
            logger.debug("No extraction triggers found, skipping")
            return []

        # If no LLM provider, return basic keyword-based events
        if not self.llm_provider:
            return self._extract_keywords(combined_text, session_id)

        # Use LLM for structured extraction
        try:
            return await self._extract_with_llm(transcription, response, session_id)
        except Exception as e:
            logger.error(f"LLM extraction failed: {e}")
            return self._extract_keywords(combined_text, session_id)

    def _extract_keywords(self, text: str, session_id: str) -> list[ExtractedEvent]:
        """Extract events based on keyword matching (fallback).

        Args:
            text: Combined conversation text
            session_id: Session identifier

        Returns:
            List of basic extracted events
        """
        events = []

        for category, pattern in TRIGGER_PATTERNS.items():
            matches = pattern.findall(text)
            if matches:
                events.append(
                    ExtractedEvent(
                        session_id=session_id,
                        event_type=category
                        if category != "progress"
                        else "action_item",
                        description=f"Detected {category}: {', '.join(set(matches))}",
                        confidence=0.6,
                        metadata={"matches": list(set(matches))},
                    )
                )

        return events

    async def _extract_with_llm(
        self, transcription: str, response: str, session_id: str
    ) -> list[ExtractedEvent]:
        """Extract events using LLM.

        Args:
            transcription: User input
            response: Assistant response
            session_id: Session identifier

        Returns:
            List of structured events
        """
        prompt = f"""Analyze the following conversation and extract structured events.

User: {transcription}
Assistant: {response}

Extract any of the following event types if present:
- game_mentioned: Games mentioned or discussed
- preference_stated: Player preferences (likes, dislikes, play style)
- emotion_expressed: Emotional states or reactions
- action_item: Plans, goals, or intended actions
- key_fact: Important facts about the player's situation

Return as JSON array:
[{{
    "event_type": "type",
    "description": "human readable description",
    "confidence": 0.0-1.0,
    "metadata": {{}}
}}]

If no relevant events, return empty array []."""

        try:
            result = await self.llm_provider.generate(prompt)
            events_data = json.loads(result)

            events = []
            for event_data in events_data:
                events.append(
                    ExtractedEvent(
                        session_id=session_id,
                        event_type=event_data["event_type"],
                        description=event_data["description"],
                        confidence=event_data.get("confidence", 0.8),
                        metadata=event_data.get("metadata", {}),
                    )
                )

            return events
        except Exception as e:
            logger.error(f"LLM extraction error: {e}")
            return []


# Singleton instance
_event_extraction_service: EventExtractionService | None = None


def get_event_extraction_service(llm_provider=None) -> EventExtractionService:
    """Get or create event extraction service singleton"""
    global _event_extraction_service
    if _event_extraction_service is None:
        _event_extraction_service = EventExtractionService(llm_provider)
    return _event_extraction_service
