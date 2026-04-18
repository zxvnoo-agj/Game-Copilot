# Data Model: SQLite-Only Memory System

**Feature**: 004-sqlite-memory-redesign
**Date**: 2026-04-17

## Entity Relationship Diagram

```
MemorySession (1) ────* MemoryChunk (*)
    │                        │
    │                        ├── source_type: session_raw
    │                        ├── source_type: event_extracted
    │                        └── source_type: summary
    │
    └── session_id, created_at, expires_at

DailyDiary (1) ──────* MemoryChunk (*)
    │                     │
    └── diary_date        └── summary chunks (aggregated daily)
```

## Entities

### MemoryChunk

Primary storage unit for memory content.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PK, AUTOINCREMENT | Unique chunk identifier |
| chunk_text | TEXT | NOT NULL | Text content (300-400 chars) |
| source_type | TEXT | NOT NULL | Enum: `session_raw`, `event_extracted`, `summary` |
| source_id | TEXT | NOT NULL | Original source identifier (session_id or diary_id) |
| session_id | TEXT | FK → MemorySession | Session identifier for grouping |
| created_at | INTEGER | NOT NULL | Unix timestamp |
| metadata_json | TEXT | NULL | Additional metadata (game name, emotion, etc.) |
| embedding | BLOB | NULL | 1536-dim float32 vector (6144 bytes) for text-embedding-v4 |

**Indexes**:
- `idx_chunks_session`: (session_id, created_at) - for session retrieval
- `idx_chunks_source`: (source_type, source_id) - for source lookup
- `idx_chunks_created`: (created_at) - for time-based queries

**FTS5 Virtual Table**: `memory_fts`
- Columns: chunk_text (content=memory_chunks, content_rowid=id)
- Tokenizer: trigram (CJK support)

### MemorySession

Groups related chunks into a conversation session.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| session_id | TEXT | PK | Unique session identifier (UUID) |
| created_at | INTEGER | NOT NULL | Unix timestamp |
| expires_at | INTEGER | NOT NULL | TTL for short-term memory (default: +24h) |
| context_json | TEXT | NULL | Serialized conversation context |

**Indexes**:
- `idx_sessions_expires`: (expires_at) - for cleanup job

### ExtractedEvent

Structured data extracted from conversations by LLM.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PK, AUTOINCREMENT | Unique event identifier |
| session_id | TEXT | FK → MemorySession | Source session |
| event_type | TEXT | NOT NULL | Enum: `game_mentioned`, `preference_stated`, `emotion_expressed`, `action_item`, `key_fact` |
| description | TEXT | NOT NULL | Human-readable description |
| confidence | REAL | NOT NULL | LLM confidence score (0.0-1.0) |
| metadata_json | TEXT | NULL | Additional structured data |
| created_at | INTEGER | NOT NULL | Unix timestamp |

**Storage Note**: ExtractedEvent is also stored as a MemoryChunk (source_type=`event_extracted`) for unified search. This table provides structured query capability.

### DailyDiary

Daily summary of conversations (existing table, updated schema).

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | TEXT | PK | Diary identifier |
| date | TEXT | UNIQUE | ISO date string (YYYY-MM-DD) |
| summary | TEXT | NOT NULL | AI-generated daily summary |
| sessions_count | INTEGER | DEFAULT 0 | Number of sessions today |
| events_json | TEXT | NULL | Key events array |
| preferences_json | TEXT | NULL | Updated preferences |
| created_at | INTEGER | NOT NULL | Unix timestamp |
| updated_at | INTEGER | NOT NULL | Unix timestamp |

## SQLite Schema

```sql
-- Memory chunks (primary table)
CREATE TABLE memory_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_text TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK(source_type IN ('session_raw', 'event_extracted', 'summary')),
    source_id TEXT NOT NULL,
    session_id TEXT,
    created_at INTEGER NOT NULL,
    metadata_json TEXT,
    embedding BLOB  -- 384 * 4 = 1536 bytes (float32)
);

-- FTS5 full-text index
CREATE VIRTUAL TABLE memory_fts USING fts5(
    chunk_text,
    tokenize='trigram',
    content='memory_chunks',
    content_rowid='id'
);

-- Memory sessions
CREATE TABLE memory_sessions (
    session_id TEXT PRIMARY KEY,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    context_json TEXT
);

-- Extracted events (structured data)
CREATE TABLE extracted_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK(event_type IN ('game_mentioned', 'preference_stated', 'emotion_expressed', 'action_item', 'key_fact')),
    description TEXT NOT NULL,
    confidence REAL NOT NULL CHECK(confidence BETWEEN 0.0 AND 1.0),
    metadata_json TEXT,
    created_at INTEGER NOT NULL
);

-- Indexes
CREATE INDEX idx_chunks_session ON memory_chunks(session_id, created_at);
CREATE INDEX idx_chunks_source ON memory_chunks(source_type, source_id);
CREATE INDEX idx_chunks_created ON memory_chunks(created_at);
CREATE INDEX idx_sessions_expires ON memory_sessions(expires_at);
CREATE INDEX idx_events_session ON extracted_events(session_id);
CREATE INDEX idx_events_type ON extracted_events(event_type);

-- Triggers for FTS5 synchronization
CREATE TRIGGER memory_chunks_ai AFTER INSERT ON memory_chunks BEGIN
    INSERT INTO memory_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
END;

CREATE TRIGGER memory_chunks_ad AFTER DELETE ON memory_chunks BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, chunk_text) VALUES ('delete', old.id, old.chunk_text);
END;

CREATE TRIGGER memory_chunks_au AFTER UPDATE ON memory_chunks BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, chunk_text) VALUES ('delete', old.id, old.chunk_text);
    INSERT INTO memory_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
END;
```

## State Transitions

### Memory Chunk Lifecycle

```
[Created] → [Active] → [Archived] → [Deleted]
   │           │            │            │
   │           │            │            └── >90 days old
   │           │            └── Daily batch job (>7 days)
   │           └── Searchable via FTS5 + vector
   └── After conversation ends
```

### Session Lifecycle

```
[Active] → [Expiring] → [Archived]
   │            │            │
   │            │            └── Data moved to DailyDiary
   │            └── After 24h TTL
   └── During conversation
```

## Vector Storage Format

**Embedding BLOB layout**:
- 384 dimensions × 4 bytes (float32) = 1536 bytes per vector
- Little-endian byte order
- Null if vector not computed (e.g., model unavailable)

**Example Python encoding**:
```python
import numpy as np
import struct

# Encode: numpy array → BLOB
vector = model.encode(text)  # np.ndarray shape (384,), dtype float32
blob = vector.tobytes()  # 1536 bytes

# Decode: BLOB → numpy array
vector = np.frombuffer(blob, dtype=np.float32)  # shape (384,)
```

## Data Flow

1. **Conversation End** → ContextService saves to immediate memory
2. **Chunking** → Text split into 300-400 char chunks
3. **Embedding** → Each chunk encoded to 384-dim vector (if model available)
4. **Storage** → Chunks inserted into memory_chunks + FTS5 index updated
5. **Event Extraction** → LLM extracts structured events (if triggers match)
6. **Daily Archive** → Old chunks compressed into DailyDiary summary
7. **Cleanup** → Expired sessions and old chunks removed

## Query Patterns

### Hybrid Search (Primary)
```sql
-- Step 1: FTS5 keyword search
SELECT rowid, chunk_text, rank FROM memory_fts 
WHERE chunk_text MATCH ? 
ORDER BY rank 
LIMIT ?;

-- Step 2: Vector similarity search (sqlite-vec)
SELECT id, chunk_text, distance 
FROM memory_chunks 
WHERE embedding MATCH vec_f32(?) 
ORDER BY distance 
LIMIT ?;

-- Step 3: RRF fusion in Python
```

### Session Retrieval
```sql
SELECT * FROM memory_chunks 
WHERE session_id = ? 
ORDER BY created_at DESC;
```

### Time-based Cleanup
```sql
SELECT session_id FROM memory_sessions 
WHERE expires_at < ?;

DELETE FROM memory_chunks 
WHERE created_at < ? AND source_type = 'session_raw';
```

## Migration from Existing Schema

**Source**: `daily_diaries` table (existing)
**Target**: `memory_chunks` table (new)

**Migration steps**:
1. Read existing `daily_diaries.sessions_json`
2. Parse each session's transcription + response
3. Apply chunking (300-400 chars)
4. Generate embeddings (if model available)
5. Insert into `memory_chunks` with source_type='summary'
6. Update `memory_sessions` with source_id mapping

**Rollback**: Keep `daily_diaries` table intact during migration. New writes go to both tables until verification complete.
