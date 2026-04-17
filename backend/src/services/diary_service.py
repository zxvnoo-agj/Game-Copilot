import logging
from typing import Optional, List
from datetime import datetime, date, timedelta
from pathlib import Path
import json

from models.daily_diary import DailyDiary, NotableEvent
from database.db_manager import get_db_manager

logger = logging.getLogger(__name__)


class DiaryService:
    """Service for managing daily diary entries"""

    def __init__(self):
        self.db_manager = get_db_manager()
        self.diaries_dir = Path("backend/data/diaries")
        self.diaries_dir.mkdir(parents=True, exist_ok=True)
        self._current_diary: Optional[DailyDiary] = None

    def get_or_create_diary(self, diary_date: date = None) -> DailyDiary:
        """Get existing diary for date or create new one"""
        diary_date = diary_date or date.today()

        # Try to load existing
        if self._current_diary and self._current_diary.date == diary_date:
            return self._current_diary

        loaded = self._load_diary_from_db(diary_date)
        if loaded:
            self._current_diary = loaded
            return loaded

        # Create new
        diary = DailyDiary(date=diary_date)
        self._current_diary = diary
        logger.info(f"Created new diary for {diary_date}")
        return diary

    def add_session_to_diary(
        self, transcription: str, response: str, session_id: str, diary_date: date = None
    ) -> None:
        """Add a voice session to the current diary"""
        diary = self.get_or_create_diary(diary_date)
        diary.total_sessions += 1

        # Extract notable information (simple heuristic)
        self._extract_notable_events(diary, transcription, response)

        logger.debug(f"Added session to diary. Total sessions: {diary.total_sessions}")

    def _extract_notable_events(self, diary: DailyDiary, transcription: str, response: str) -> None:
        """Extract notable events from conversation"""
        # Simple heuristics for notable events
        text_lower = (transcription + " " + response).lower()

        # Check for game mentions
        game_keywords = ["游戏", "game", "play", "playing", "打", "玩"]
        for keyword in game_keywords:
            if keyword in text_lower:
                diary.add_notable_event(
                    description=f"Discussed gaming topic: {transcription[:50]}...",
                    category="game_mentioned",
                    importance=3,
                )
                break

        # Check for preferences
        preference_keywords = ["喜欢", "prefer", "want", "想要", "need", "需要"]
        for keyword in preference_keywords:
            if keyword in text_lower:
                diary.add_notable_event(
                    description=f"Player preference mentioned: {transcription[:50]}...",
                    category="preference_stated",
                    importance=4,
                )
                break

    def generate_diary_summary(self, diary: DailyDiary) -> str:
        """Generate AI summary of the diary (placeholder - will use LLM)"""
        lines = [f"今天你和宠物助手进行了 {diary.total_sessions} 次对话。"]

        if diary.notable_events:
            lines.append("值得注意的事件：")
            for event in diary.notable_events[:3]:
                lines.append(f"- {event.description}")

        if diary.games_discussed:
            lines.append(f"讨论的游戏：{', '.join(diary.games_discussed)}")

        return " ".join(lines)

    def save_diary(self, diary: DailyDiary = None, generate_markdown: bool = True) -> None:
        """Save diary to database and optionally export to Markdown"""
        diary = diary or self._current_diary
        if not diary:
            logger.warning("No diary to save")
            return

        # Generate summary if empty
        if not diary.summary:
            diary.summary = self.generate_diary_summary(diary)

        # Save to database
        self._save_diary_to_db(diary)

        # Export to Markdown
        if generate_markdown:
            self._export_to_markdown(diary)

        logger.info(f"Saved diary for {diary.date}")

    def _save_diary_to_db(self, diary: DailyDiary) -> None:
        """Save diary to SQLite database"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO daily_diaries 
                    (id, date, sessions_json, notable_events_json, player_preferences_json, file_path, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        diary.id,
                        diary.date.isoformat(),
                        json.dumps({"total_sessions": diary.total_sessions}),
                        json.dumps(
                            [
                                {
                                    "timestamp": e.timestamp,
                                    "description": e.description,
                                    "category": e.category,
                                    "importance": e.importance,
                                }
                                for e in diary.notable_events
                            ]
                        ),
                        json.dumps(diary.player_preferences),
                        str(self._get_markdown_path(diary.date)),
                        int(diary.created_at),
                        int(datetime.now().timestamp()),
                    ),
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to save diary to database: {e}")

    def _load_diary_from_db(self, diary_date: date) -> Optional[DailyDiary]:
        """Load diary from database"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute(
                    "SELECT * FROM daily_diaries WHERE date = ?", (diary_date.isoformat(),)
                )
                row = cursor.fetchone()

                if not row:
                    return None

                diary = DailyDiary(id=row[0], date=date.fromisoformat(row[1]), created_at=row[6])

                # Parse sessions
                sessions_data = json.loads(row[2])
                diary.total_sessions = sessions_data.get("total_sessions", 0)

                # Parse events
                events_data = json.loads(row[3] or "[]")
                for event_data in events_data:
                    event = NotableEvent(
                        timestamp=event_data["timestamp"],
                        description=event_data["description"],
                        category=event_data["category"],
                        importance=event_data["importance"],
                    )
                    diary.notable_events.append(event)

                # Parse preferences
                diary.player_preferences = json.loads(row[4] or "{}")
                diary.markdown_path = row[5]

                return diary

        except Exception as e:
            logger.error(f"Failed to load diary from database: {e}")
            return None

    def _get_markdown_path(self, diary_date: date) -> Path:
        """Get path for Markdown export"""
        return self.diaries_dir / f"diary_{diary_date.isoformat()}.md"

    def _export_to_markdown(self, diary: DailyDiary) -> None:
        """Export diary to Markdown file"""
        try:
            md_path = self._get_markdown_path(diary.date)
            md_content = diary.to_markdown()

            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            diary.markdown_path = str(md_path)
            logger.debug(f"Exported diary to Markdown: {md_path}")
        except Exception as e:
            logger.error(f"Failed to export diary to Markdown: {e}")

    def get_recent_diaries(self, days: int = 7) -> List[DailyDiary]:
        """Get recent diaries for the past N days"""
        diaries = []
        today = date.today()

        for i in range(days):
            diary_date = today - timedelta(days=i)
            diary = self._load_diary_from_db(diary_date)
            if diary:
                diaries.append(diary)

        return diaries

    def search_diaries(self, query: str, days: int = 30) -> List[DailyDiary]:
        """Search diaries for relevant entries (simple text search)"""
        diaries = self.get_recent_diaries(days)
        results = []

        query_lower = query.lower()
        for diary in diaries:
            # Simple text matching
            if query_lower in diary.summary.lower():
                results.append(diary)
                continue

            for event in diary.notable_events:
                if query_lower in event.description.lower():
                    results.append(diary)
                    break

        return results


# Singleton instance
_diary_service: Optional[DiaryService] = None


def get_diary_service() -> DiaryService:
    """Get or create diary service singleton"""
    global _diary_service
    if _diary_service is None:
        _diary_service = DiaryService()
    return _diary_service
