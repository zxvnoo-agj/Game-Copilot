import asyncio
import json
import logging
import threading
from datetime import datetime, timedelta
from typing import Any

from database.db_manager import get_db_manager
from models.conversation_context import ConversationContext, Exchange

logger = logging.getLogger(__name__)


class ContextService:
    """Service for managing short-term conversation context with multi-session support.

    Supports multiple concurrent conversation contexts indexed by session_id.
    Automatically persists exchanges to SQLite on every add.
    Includes background cleanup of expired contexts.
    """

    def __init__(self, memory_service=None):
        self.db_manager = get_db_manager()
        self._contexts: dict[str, ConversationContext] = {}
        self._lock = threading.RLock()
        self._cleanup_interval = 3600  # 1 hour
        self._cleanup_timer: threading.Timer | None = None
        self.memory_service = memory_service
        self._start_cleanup_timer()

    def _start_cleanup_timer(self) -> None:
        """Start background timer for periodic cleanup of expired contexts."""
        def _cleanup():
            try:
                deleted = self.cleanup_expired_contexts()
                if deleted > 0:
                    logger.info(f"Background cleanup removed {deleted} expired contexts")
            except Exception as e:
                logger.error(f"Background cleanup error: {e}")
            finally:
                self._start_cleanup_timer()

        self._cleanup_timer = threading.Timer(self._cleanup_interval, _cleanup)
        self._cleanup_timer.daemon = True
        self._cleanup_timer.start()

    def create_new_context(self, session_id: str | None = None) -> ConversationContext:
        """Create a new conversation context.

        Args:
            session_id: Optional session ID. If not provided, generates a new one.

        Returns:
            New ConversationContext instance
        """
        context = ConversationContext()
        if session_id:
            context.session_id = session_id

        with self._lock:
            self._contexts[context.session_id] = context

        logger.info(f"Created new conversation context: {context.session_id}")
        return context

    def get_context(self, session_id: str) -> ConversationContext | None:
        """Get a conversation context by session ID.

        Args:
            session_id: The session ID to look up

        Returns:
            ConversationContext or None if not found
        """
        with self._lock:
            context = self._contexts.get(session_id)
            if context is None:
                # Try loading from database
                context = self._load_context_from_db(session_id)
                if context:
                    self._contexts[session_id] = context
            return context

    def get_or_create_context(self, session_id: str) -> ConversationContext:
        """Get existing context or create new one for the session.

        Args:
            session_id: The session ID

        Returns:
            Existing or new ConversationContext
        """
        context = self.get_context(session_id)
        if context is None:
            context = self.create_new_context(session_id)
        return context

    def add_exchange(
        self, player_input: str, pet_response: str, session_id: str
    ) -> None:
        """Add an exchange to the specified context and auto-persist.

        Args:
            player_input: Player's input text
            pet_response: Pet's response text
            session_id: Session ID to associate the exchange with
        """
        context = self.get_or_create_context(session_id)
        context.add_exchange(player_input, pet_response, session_id)

        logger.debug(
            f"Added exchange to context {session_id}. "
            f"Total exchanges: {len(context.exchanges)}"
        )

        # Auto-persist to database
        self._save_context_to_db(context)

        # Store to long-term memory system
        if self.memory_service:
            try:
                try:
                    # Already in an async context: schedule as background task
                    loop = asyncio.get_running_loop()
                    asyncio.create_task(
                        self._store_to_memory(player_input, pet_response, session_id)
                    )
                except RuntimeError:
                    # No running loop: create one and run to completion
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(
                        self._store_to_memory(player_input, pet_response, session_id)
                    )
                    loop.close()
            except Exception as e:
                logger.warning(f"Failed to store to memory service: {e}")

    async def add_exchange_async(
        self, player_input: str, pet_response: str, session_id: str
    ) -> None:
        """Async version of add_exchange for use in async contexts.

        Args:
            player_input: Player's input text
            pet_response: Pet's response text
            session_id: Session ID to associate the exchange with
        """
        context = self.get_or_create_context(session_id)
        context.add_exchange(player_input, pet_response, session_id)

        logger.debug(
            f"Added exchange to context {session_id}. "
            f"Total exchanges: {len(context.exchanges)}"
        )

        # Auto-persist to database
        self._save_context_to_db(context)

        # Store to long-term memory system
        if self.memory_service:
            try:
                await self._store_to_memory(player_input, pet_response, session_id)
            except Exception as e:
                logger.warning(f"Failed to store to memory service: {e}")

    async def _store_to_memory(
        self, player_input: str, pet_response: str, session_id: str
    ) -> None:
        """Helper to store exchange to long-term memory."""
        if self.memory_service:
            await self.memory_service.store_memory(
                text=f"Player: {player_input}\nAssistant: {pet_response}",
                session_id=session_id,
                source_type="session_raw",
                metadata={"type": "conversation"},
            )

    def get_recent_context(self, session_id: str, count: int = 5) -> str:
        """Get recent context as formatted text for LLM prompt.

        Args:
            session_id: Session ID to retrieve context for
            count: Number of recent exchanges to include

        Returns:
            Formatted context string or empty string if not found
        """
        context = self.get_context(session_id)
        if not context:
            return ""

        return context.get_context_summary(count)

    def update_active_topics(self, session_id: str, topics: list[str]) -> None:
        """Update active topics in the specified context.

        Args:
            session_id: Session ID
            topics: List of active topics
        """
        context = self.get_or_create_context(session_id)
        context.update_active_topics(topics)
        self._save_context_to_db(context)

    def update_player_preference(
        self, session_id: str, key: str, value: Any
    ) -> None:
        """Store a player preference in the specified context.

        Args:
            session_id: Session ID
            key: Preference key
            value: Preference value
        """
        context = self.get_or_create_context(session_id)
        context.update_player_preference(key, value)
        self._save_context_to_db(context)

    def clear_context(self, session_id: str) -> None:
        """Clear the specified context.

        Args:
            session_id: Session ID to clear
        """
        with self._lock:
            if session_id in self._contexts:
                context = self._contexts[session_id]
                self._save_context_to_db(context)
                context.clear()
                del self._contexts[session_id]
                logger.info(f"Conversation context cleared: {session_id}")

    def _save_context_to_db(self, context: ConversationContext) -> None:
        """Save a context to database.

        Args:
            context: ConversationContext to persist
        """
        if not context:
            return

        try:
            with self.db_manager.get_connection() as conn:
                expires_at = datetime.now() + timedelta(hours=24)

                exchanges_json = json.dumps(
                    [
                        {
                            "timestamp": e.timestamp,
                            "player_input": e.player_input,
                            "pet_response": e.pet_response,
                            "session_id": e.session_id,
                        }
                        for e in context.exchanges
                    ]
                )

                conn.execute(
                    """
                    INSERT OR REPLACE INTO conversation_contexts
                    (session_id, messages_json, active_topics_json, player_preferences_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        context.session_id,
                        exchanges_json,
                        json.dumps(context.active_topics),
                        json.dumps(context.player_preferences),
                        int(context.started_at),
                        int(expires_at.timestamp()),
                    ),
                )
                conn.commit()
                logger.debug(f"Saved context to database: {context.session_id}")
        except Exception as e:
            logger.error(f"Failed to save context to database: {e}")

    def _load_context_from_db(self, session_id: str) -> ConversationContext | None:
        """Load a conversation context from database.

        Args:
            session_id: Session ID to load

        Returns:
            ConversationContext or None if not found/expired
        """
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute(
                    "SELECT * FROM conversation_contexts WHERE session_id = ?",
                    (session_id,),
                )
                row = cursor.fetchone()

                if not row:
                    return None

                # Check if expired
                if datetime.now().timestamp() > row[5]:  # expires_at column
                    conn.execute(
                        "DELETE FROM conversation_contexts WHERE session_id = ?",
                        (session_id,),
                    )
                    conn.commit()
                    logger.info(f"Expired context deleted: {session_id}")
                    return None

                # Reconstruct context
                context = ConversationContext()
                context.session_id = row[0]
                context.started_at = row[4]  # created_at
                context.last_updated = datetime.now().timestamp()

                # Parse exchanges
                exchanges_data = json.loads(row[1])
                for ex_data in exchanges_data:
                    exchange = Exchange(
                        timestamp=ex_data["timestamp"],
                        player_input=ex_data["player_input"],
                        pet_response=ex_data["pet_response"],
                        session_id=ex_data["session_id"],
                    )
                    context.exchanges.append(exchange)

                # Parse topics and preferences
                context.active_topics = json.loads(row[2] or "[]")
                context.player_preferences = json.loads(row[3] or "{}")

                logger.info(f"Loaded context from database: {session_id}")
                return context

        except Exception as e:
            logger.error(f"Failed to load context from database: {e}")
            return None

    def load_context_from_db(self, session_id: str) -> ConversationContext | None:
        """Public method to load context from database into memory.

        Args:
            session_id: Session ID to load

        Returns:
            ConversationContext or None
        """
        context = self._load_context_from_db(session_id)
        if context:
            with self._lock:
                self._contexts[session_id] = context
        return context

    def cleanup_expired_contexts(self) -> int:
        """Remove expired contexts from database and memory.

        Returns:
            Number of contexts deleted
        """
        deleted_count = 0
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute(
                    "DELETE FROM conversation_contexts WHERE expires_at < ?",
                    (int(datetime.now().timestamp()),),
                )
                conn.commit()
                deleted_count = cursor.rowcount

            # Also clean up memory cache
            with self._lock:
                expired_sessions = []
                now = datetime.now().timestamp()
                for session_id, context in self._contexts.items():
                    # Check if context hasn't been updated in 24 hours
                    if now - context.last_updated > 86400:
                        expired_sessions.append(session_id)

                for session_id in expired_sessions:
                    del self._contexts[session_id]

            if deleted_count > 0 or expired_sessions:
                logger.info(
                    f"Cleaned up {deleted_count} expired contexts from DB, "
                    f"{len(expired_sessions)} from memory"
                )

            return deleted_count

        except Exception as e:
            logger.error(f"Failed to cleanup expired contexts: {e}")
            return 0

    def __del__(self):
        """Cleanup background timer on destruction."""
        if self._cleanup_timer:
            self._cleanup_timer.cancel()


# Singleton instance
_context_service: ContextService | None = None


def get_context_service() -> ContextService:
    """Get or create context service singleton"""
    global _context_service
    if _context_service is None:
        from services.memory_service import get_memory_service

        _context_service = ContextService(memory_service=get_memory_service())
    return _context_service
