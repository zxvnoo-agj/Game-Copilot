import sqlite3


def create_tables(conn: sqlite3.Connection) -> None:
    """Create all database tables and migrate schema"""

    conn.executescript("""
        -- User Settings
        CREATE TABLE IF NOT EXISTS user_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotkey TEXT NOT NULL DEFAULT 'Ctrl+Shift+K',
            pet_appearance TEXT NOT NULL DEFAULT 'default',
            overlay_position TEXT NOT NULL DEFAULT 'bottom-right',
            overlay_opacity REAL NOT NULL DEFAULT 0.8,
            click_through INTEGER NOT NULL DEFAULT 0,
            audio_input_device TEXT,
            audio_output_device TEXT,
            language TEXT NOT NULL DEFAULT 'zh-CN',
            theme TEXT NOT NULL DEFAULT 'system',
            auto_start INTEGER NOT NULL DEFAULT 0,
            llm_provider TEXT NOT NULL DEFAULT 'openai',
            llm_api_key_encrypted BLOB,
            llm_model TEXT NOT NULL DEFAULT 'gpt-4o',
            vision_enabled INTEGER NOT NULL DEFAULT 0,
            vision_api_key_encrypted BLOB,
            secondary_monitor INTEGER NOT NULL DEFAULT 0,
            asr_model TEXT NOT NULL DEFAULT 'vosk-model-small-cn',
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        
        -- Voice Sessions
        CREATE TABLE IF NOT EXISTS voice_sessions (
            id TEXT PRIMARY KEY,
            started_at INTEGER NOT NULL,
            ended_at INTEGER,
            audio_input_path TEXT,
            transcription TEXT,
            llm_response TEXT,
            tts_audio_path TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            created_at INTEGER NOT NULL
        );
        
        -- Daily Diaries
        CREATE TABLE IF NOT EXISTS daily_diaries (
            id TEXT PRIMARY KEY,
            date TEXT NOT NULL UNIQUE,
            sessions_json TEXT NOT NULL,
            notable_events_json TEXT,
            player_preferences_json TEXT,
            file_path TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        
        -- Guide Searches
        CREATE TABLE IF NOT EXISTS guide_searches (
            id TEXT PRIMARY KEY,
            query TEXT NOT NULL,
            sources_json TEXT NOT NULL,
            results_json TEXT,
            summary TEXT,
            video_url TEXT,
            qr_code_path TEXT,
            created_at INTEGER NOT NULL
        );
        
        -- Launch Chains
        CREATE TABLE IF NOT EXISTS launch_chains (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            game_title TEXT NOT NULL,
            steps_json TEXT NOT NULL,
            voice_trigger TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ready',
            last_executed INTEGER,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        
        -- Conversation Context (short-term cache)
        CREATE TABLE IF NOT EXISTS conversation_contexts (
            session_id TEXT PRIMARY KEY,
            messages_json TEXT NOT NULL,
            active_topics_json TEXT,
            player_preferences_json TEXT,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL
        );
        
        -- Pet State
        CREATE TABLE IF NOT EXISTS pet_states (
            pet_id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            experience INTEGER NOT NULL DEFAULT 0,
            mood TEXT NOT NULL DEFAULT 'neutral',
            skin TEXT NOT NULL DEFAULT 'default',
            unlocked_skins_json TEXT,
            total_interactions INTEGER NOT NULL DEFAULT 0,
            favorite_game TEXT,
            last_active_at INTEGER,
            created_at INTEGER NOT NULL
        );
        
        -- Memory chunks (primary table)
        CREATE TABLE IF NOT EXISTS memory_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_text TEXT NOT NULL,
            source_type TEXT NOT NULL CHECK(source_type IN ('session_raw', 'event_extracted', 'summary')),
            source_id TEXT NOT NULL,
            session_id TEXT,
            created_at INTEGER NOT NULL,
            metadata_json TEXT,
            embedding BLOB  -- 1536 * 4 = 6144 bytes (float32) for text-embedding-v4
        );
        
        -- FTS5 full-text index
        CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
            chunk_text,
            tokenize='trigram',
            content='memory_chunks',
            content_rowid='id'
        );
        
        -- Memory sessions
        CREATE TABLE IF NOT EXISTS memory_sessions (
            session_id TEXT PRIMARY KEY,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            context_json TEXT
        );
        
        -- Extracted events (structured data)
        CREATE TABLE IF NOT EXISTS extracted_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            event_type TEXT NOT NULL CHECK(event_type IN ('game_mentioned', 'preference_stated', 'emotion_expressed', 'action_item', 'key_fact')),
            description TEXT NOT NULL,
            confidence REAL NOT NULL CHECK(confidence BETWEEN 0.0 AND 1.0),
            metadata_json TEXT,
            created_at INTEGER NOT NULL
        );
        
        -- Create indexes for performance
        CREATE INDEX IF NOT EXISTS idx_voice_sessions_created ON voice_sessions(created_at);
        CREATE INDEX IF NOT EXISTS idx_daily_diaries_date ON daily_diaries(date);
        CREATE INDEX IF NOT EXISTS idx_guide_searches_created ON guide_searches(created_at);
        CREATE INDEX IF NOT EXISTS idx_conversation_contexts_expires ON conversation_contexts(expires_at);
        CREATE INDEX IF NOT EXISTS idx_chunks_session ON memory_chunks(session_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_chunks_source ON memory_chunks(source_type, source_id);
        CREATE INDEX IF NOT EXISTS idx_chunks_created ON memory_chunks(created_at);
        CREATE INDEX IF NOT EXISTS idx_sessions_expires ON memory_sessions(expires_at);
        CREATE INDEX IF NOT EXISTS idx_events_session ON extracted_events(session_id);
        CREATE INDEX IF NOT EXISTS idx_events_type ON extracted_events(event_type);
    """)

    # Migration: Add llm_model column if it doesn't exist
    cursor = conn.execute("PRAGMA table_info(user_settings)")
    columns = [row[1] for row in cursor.fetchall()]

    if "llm_model" not in columns:
        conn.execute(
            "ALTER TABLE user_settings ADD COLUMN llm_model TEXT NOT NULL DEFAULT 'gpt-4o'"
        )
        logger.info("Added llm_model column to user_settings table")

    # Migration: Add input_mode column if it doesn't exist
    if "input_mode" not in columns:
        conn.execute(
            "ALTER TABLE user_settings ADD COLUMN input_mode TEXT NOT NULL DEFAULT 'voice'"
        )
        logger.info("Added input_mode column to user_settings table")

    # Create triggers for FTS5 synchronization
    conn.executescript("""
        CREATE TRIGGER IF NOT EXISTS memory_chunks_ai AFTER INSERT ON memory_chunks BEGIN
            INSERT INTO memory_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
        END;

        CREATE TRIGGER IF NOT EXISTS memory_chunks_ad AFTER DELETE ON memory_chunks BEGIN
            INSERT INTO memory_fts(memory_fts, rowid, chunk_text) VALUES ('delete', old.id, old.chunk_text);
        END;

        CREATE TRIGGER IF NOT EXISTS memory_chunks_au AFTER UPDATE ON memory_chunks BEGIN
            INSERT INTO memory_fts(memory_fts, rowid, chunk_text) VALUES ('delete', old.id, old.chunk_text);
            INSERT INTO memory_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
        END;
    """)

    conn.commit()


import logging

logger = logging.getLogger(__name__)
