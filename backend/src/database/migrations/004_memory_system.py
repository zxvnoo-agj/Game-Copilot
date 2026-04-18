"""Migration: 004 - SQLite Memory System

Migrates existing daily_diaries data to new memory_chunks table.
This is a one-time migration that preserves historical conversation data.

Migration steps:
1. Read existing daily_diaries records
2. Convert diary summaries and events into memory chunks
3. Create memory_sessions for each diary date
4. Insert chunks into memory_chunks with source_type='summary'
5. FTS5 index is automatically updated via triggers

Rollback: Keep daily_diaries table intact. New writes go to both tables
until verification is complete.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Any

from database.db_manager import get_db_manager
from utils.chunker import chunk_text

logger = logging.getLogger(__name__)


def run_migration() -> dict[str, Any]:
    """Run the 004 memory system migration.

    Returns:
        Migration statistics
    """
    db_manager = get_db_manager()
    stats = {
        "diaries_processed": 0,
        "chunks_created": 0,
        "sessions_created": 0,
        "errors": 0,
    }

    try:
        with db_manager.get_connection() as conn:
            # Check if migration already ran
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='migration_log'"
            )
            if not cursor.fetchone():
                conn.execute("""
                    CREATE TABLE migration_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        migration_name TEXT NOT NULL,
                        applied_at INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        details TEXT
                    )
                """)
                conn.commit()

            # Check if already migrated
            cursor = conn.execute(
                "SELECT 1 FROM migration_log WHERE migration_name = '004_memory_system' AND status = 'success'"
            )
            if cursor.fetchone():
                logger.info("Migration 004 already applied, skipping")
                return stats

            # Get all existing daily_diaries
            cursor = conn.execute("SELECT * FROM daily_diaries ORDER BY date")
            diaries = cursor.fetchall()

            if not diaries:
                logger.info("No daily_diaries found, nothing to migrate")
                _log_migration(conn, "success", "No data to migrate")
                return stats

            logger.info(f"Found {len(diaries)} daily_diaries to migrate")

            for diary_row in diaries:
                try:
                    diary_id = diary_row[0]
                    diary_date = diary_row[1]
                    sessions_json = diary_row[2]
                    events_json = diary_row[3]
                    preferences_json = diary_row[4]
                    created_at = diary_row[6]

                    # Create memory session for this diary
                    session_id = f"diary_{diary_date}"
                    expires_at = int((datetime.now() + timedelta(days=7)).timestamp())

                    conn.execute(
                        """
                        INSERT OR REPLACE INTO memory_sessions (session_id, created_at, expires_at, context_json)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            session_id,
                            created_at,
                            expires_at,
                            json.dumps({"diary_id": diary_id, "date": diary_date}),
                        ),
                    )
                    stats["sessions_created"] += 1

                    # Build text content from diary data
                    text_parts = []

                    # Add diary summary if available
                    # Note: The summary field might not exist in old schema, so we build from events
                    events = json.loads(events_json or "[]")
                    if events:
                        text_parts.append(f"日记 {diary_date} 记录:")
                        for event in events:
                            text_parts.append(f"- {event.get('description', '')}")

                    # Add preferences
                    preferences = json.loads(preferences_json or "{}")
                    if preferences:
                        text_parts.append("玩家偏好:")
                        for key, value in preferences.items():
                            text_parts.append(f"- {key}: {value}")

                    # Add session info
                    sessions_data = json.loads(sessions_json or "{}")
                    if sessions_data.get("total_sessions"):
                        text_parts.append(
                            f"今天进行了 {sessions_data['total_sessions']} 次对话"
                        )

                    full_text = "\n".join(text_parts)

                    if full_text.strip():
                        # Chunk the text
                        chunks = chunk_text(full_text, chunk_size=350, overlap=60)

                        for chunk_text_content in chunks:
                            conn.execute(
                                """
                                INSERT INTO memory_chunks
                                (chunk_text, source_type, source_id, session_id, created_at, metadata_json, embedding)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    chunk_text_content,
                                    "summary",
                                    diary_id,
                                    session_id,
                                    created_at,
                                    json.dumps(
                                        {
                                            "migrated_from": "daily_diaries",
                                            "diary_date": diary_date,
                                            "chunk_count": len(chunks),
                                        }
                                    ),
                                    None,  # No embedding for migrated data
                                ),
                            )
                            stats["chunks_created"] += 1

                    stats["diaries_processed"] += 1
                    logger.debug(f"Migrated diary {diary_id} with {len(chunks) if full_text.strip() else 0} chunks")

                except Exception as e:
                    logger.error(f"Failed to migrate diary {diary_row[0]}: {e}")
                    stats["errors"] += 1

            # Log migration completion
            _log_migration(
                conn,
                "success",
                json.dumps(stats),
            )
            conn.commit()

            logger.info(
                f"Migration 004 complete: {stats['diaries_processed']} diaries, "
                f"{stats['chunks_created']} chunks, {stats['sessions_created']} sessions, "
                f"{stats['errors']} errors"
            )

            return stats

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise


def _log_migration(conn, status: str, details: str) -> None:
    """Log migration status."""
    conn.execute(
        """
        INSERT INTO migration_log (migration_name, applied_at, status, details)
        VALUES (?, ?, ?, ?)
        """,
        ("004_memory_system", int(datetime.now().timestamp()), status, details),
    )


def rollback_migration() -> None:
    """Rollback migration by removing migrated chunks.

    Note: This only removes chunks with source_type='summary' that were
    created by this migration. Original daily_diaries table is untouched.
    """
    db_manager = get_db_manager()

    try:
        with db_manager.get_connection() as conn:
            # Delete migrated chunks
            cursor = conn.execute(
                """
                DELETE FROM memory_chunks
                WHERE source_type = 'summary'
                AND metadata_json LIKE '%"migrated_from": "daily_diaries"%'
                """
            )
            deleted_chunks = cursor.rowcount

            # Delete associated sessions
            cursor = conn.execute(
                """
                DELETE FROM memory_sessions
                WHERE session_id LIKE 'diary_%'
                """
            )
            deleted_sessions = cursor.rowcount

            # Update migration log
            conn.execute(
                """
                UPDATE migration_log
                SET status = 'rolled_back',
                    details = ?
                WHERE migration_name = '004_memory_system'
                """,
                (json.dumps({"deleted_chunks": deleted_chunks, "deleted_sessions": deleted_sessions}),),
            )

            conn.commit()

            logger.info(
                f"Migration 004 rolled back: {deleted_chunks} chunks, {deleted_sessions} sessions removed"
            )

    except Exception as e:
        logger.error(f"Rollback failed: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = run_migration()
    print(f"Migration result: {result}")
