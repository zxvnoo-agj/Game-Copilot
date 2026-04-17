# Data Model: Game-Copilot Pixel Pet Companion

**Date**: 2026-04-04  
**Updated**: 2026-04-04 (SQLite + FAISS addition)  
**Source**: Feature requirements from spec.md + research.md decisions

## Storage Architecture

### Hybrid Storage Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                     Game-Copilot Data                        │
├─────────────────────────────────────────────────────────────┤
│  SQLite Database (game_copilot.db)                          │
│  ├── UserSettings (encrypted API keys)                      │
│  ├── LaunchChains (structured configs)                      │
│  ├── PetState (level, mood, skin)                           │
│  ├── DailyDiary (structured summaries)                      │
│  └── ConversationContext (short-term cache)                 │
├─────────────────────────────────────────────────────────────┤
│  FAISS Vector Index (index.faiss)                           │
│  └── Diary embeddings (for semantic RAG search)             │
├─────────────────────────────────────────────────────────────┤
│  Markdown Files (diaries/YYYY-MM-DD.md)                     │
│  └── Human-readable archives (generated from SQLite)        │
└─────────────────────────────────────────────────────────────┘
```

**Rationale**:
- **SQLite**: Fast structured queries, ACID compliance, single-file backup
- **FAISS**: Sub-second semantic search across 1000s of diary entries
- **Markdown**: Human-readable format for user inspection/archival

---

## Core Entities

### 0. DatabaseConfig

Configuration for SQLite + FAISS hybrid storage.

**Fields**:
- `databasePath`: string - Path to SQLite database file (`game_copilot.db`)
- `vectorIndexPath`: string - Path to FAISS index file (`index.faiss`)
- `embeddingsModel`: string - Embedding model name (default: `sentence-transformers/all-MiniLM-L6-v2`)
- `embeddingDimensions`: number - Vector dimensions (default: 768)
- `backupEnabled`: boolean - Auto-backup database on exit (default: true)
- `maxVectorIndexSize`: number - Max vectors before compaction (default: 100000)

**Validation Rules**:
- `databasePath` MUST end with `.db`
- `vectorIndexPath` MUST end with `.faiss`
- `embeddingDimensions` MUST match embeddings model output
- `maxVectorIndexSize` MUST be positive integer

---

### 1. AgentState

Represents the current state of the AI Agent during execution (LangGraph state machine).

**Fields**:
- `id`: string - Unique state identifier
- `status`: "idle" | "listening" | "processing" | "responding" | "error"
- `context`: object - Current conversation/execution context
- `timestamp`: number - Unix timestamp of last state change
- `metadata`: object - Additional state-specific data

**State Transitions**:
```
idle → listening (voice hotkey pressed)
listening → processing (ASR transcription complete)
processing → responding (LLM response generated)
responding → idle (response delivered)
any → error (exception occurred)
```

**Validation Rules**:
- `status` MUST be one of the defined enum values
- `timestamp` MUST be valid Unix timestamp (milliseconds)
- `context` MUST be serializable to JSON

---

### 2. VoiceSession

Represents a single voice interaction instance from activation to response.

**Fields**:
- `id`: string - Unique session identifier (UUID v4)
- `startTime`: number - Session start timestamp
- `endTime`: number | null - Session end timestamp
- `audioInput`: string - Path to recorded audio file (temporary)
- `transcription`: string - ASR output text
- `llmResponse`: string - LLM generated response
- `ttsAudio`: string | null - Path to TTS audio output
- `status`: "active" | "completed" | "failed"

**Validation Rules**:
- `startTime` MUST be valid Unix timestamp
- `transcription` MUST be non-empty if status is "completed"
- `llmResponse` MUST be non-empty if status is "completed"

---

### 3. ConversationContext (Short-Term Memory)

Short-term memory containing current session dialogue history and active topics.

**Fields**:
- `sessionId`: string - Current session identifier
- `messages`: Message[] - Dialogue history (max 50 exchanges)
- `activeTopics`: string[] - Current conversation topics
- `playerPreferences`: object - Extracted preferences from current session
- `createdAt`: number - Context creation timestamp
- `expiresAt`: number - Context expiry timestamp (session end + buffer)

**Message Structure**:
- `role`: "user" | "assistant"
- `content`: string - Message text
- `timestamp`: number - Message timestamp
- `metadata`: object - Additional context (intent, entities, etc.)

**Validation Rules**:
- `messages` array MUST NOT exceed 50 exchanges
- `activeTopics` MUST be non-empty during active conversation
- `expiresAt` MUST be greater than `createdAt`

---

### 4. DailyDiary (Long-Term Memory)

Long-term memory entry with date, conversation summary, notable events, and player preferences. **Stored in SQLite with vector embedding in FAISS.**

**Fields**:
- `id`: string - Unique diary entry identifier (UUID v4)
- `date`: string - Date in YYYY-MM-DD format
- `sessions`: SessionSummary[] - Summary of all sessions on this date
- `notableEvents`: string[] - Significant events extracted from conversations
- `playerPreferences`: object - Accumulated player preferences
- `filePath`: string - Local path to Markdown file (generated from SQLite)
- `embedding`: float[] - Vector embedding for RAG search (768 dimensions)
- `embeddingIndex`: number - Position in FAISS index
- `createdAt`: number - Entry creation timestamp
- `updatedAt`: number - Last update timestamp

**Storage**:
- **SQLite**: All fields except `embedding`
- **FAISS**: `embedding` vector (indexed for similarity search)
- **Markdown**: Human-readable export (generated on-demand or scheduled)

**RAG Query Flow**:
```
User: "我上次打那个 BOSS 用了什么装备？"
  ↓
1. Generate query embedding (768-dim)
  ↓
2. FAISS similarity search (top-k=5)
  ↓
3. Retrieve diary IDs from SQLite
  ↓
4. Load full diary content
  ↓
5. LLM generates answer with context
```

**SessionSummary Structure**:
- `time`: string - Session time (HH:MM)
- `duration`: number - Session duration in seconds
- `topics`: string[] - Topics discussed
- `highlights`: string[] - Notable quotes or moments

**Markdown Format**:
```markdown
# Daily Diary - 2026-04-04

## Sessions

### Session 1 (10:30, 5 min)
- Topics: Game progress, boss strategy
- Highlights: "Finally defeated Malenia after 20 tries!"

## Notable Events
- Started playing Elden Ring DLC
- Preferred weapon: Moonveil Katana

## Player Preferences
- Favorite genre: Action RPG
- Play style: Aggressive melee
- Preferred language: Chinese
```

**Validation Rules**:
- `date` MUST be in YYYY-MM-DD format
- `filePath` MUST be valid local file path
- `sessions` MUST be non-empty array

---

### 5. GuideSearch

Search query with sources (Bilibili/NGA/Zhihu), results, summary, and associated video URLs.

**Fields**:
- `id`: string - Unique search identifier
- `query`: string - Original search query
- `sources`: string[] - Searched platforms (Bilibili, NGA, Zhihu)
- `results`: SearchResult[] - Search results
- `summary`: string - AI-generated summary of key points
- `videoUrl`: string | null - Primary video URL (for secondary monitor)
- `qrCodePath`: string | null - Generated QR code file path
- `createdAt`: number - Search creation timestamp

**SearchResult Structure**:
- `title`: string - Result title
- `url`: string - Result URL
- `source`: string - Source platform
- `relevanceScore`: number - Relevance score (0.0-1.0)
- `snippet`: string - Result snippet/preview

**Validation Rules**:
- `query` MUST be non-empty
- `sources` MUST contain at least one platform
- `summary` MUST be non-empty
- `relevanceScore` MUST be between 0.0 and 1.0

---

### 6. LaunchChain

Ordered sequence of applications/scripts to execute for game startup with error handling rules.

**Fields**:
- `id`: string - Unique chain identifier
- `name`: string - Human-readable name (e.g., "启动 2077")
- `gameTitle`: string - Target game title
- `steps`: LaunchStep[] - Ordered sequence of launch steps
- `voiceTrigger`: string - Voice command to trigger this chain
- `status`: "ready" | "running" | "completed" | "failed"
- `lastExecuted`: number | null - Last execution timestamp

**LaunchStep Structure**:
- `order`: number - Step order (1-indexed)
- `type`: "app" | "steam" | "epic" | "gog" | "script" | "wait"
- `target`: string - App path, Steam App ID, or script path
- `waitDuration`: number - Seconds to wait after this step (default: 5)
- `onError`: "abort" | "retry" | "continue" - Error handling strategy

**Validation Rules**:
- `name` MUST be non-empty
- `steps` MUST be non-empty array
- `voiceTrigger` MUST be non-empty
- Step `order` MUST be sequential (1, 2, 3...)
- `onError` MUST be one of: "abort", "retry", "continue"

---

### 7. UserSettings

User-configurable application settings.

**Fields**:
- `hotkey`: string - Global shortcut combination for voice activation
- `petAppearance`: string - Pet avatar/skin selection
- `overlayPosition`: "top-left" | "top-right" | "bottom-left" | "bottom-right"
- `overlayOpacity`: number (0.0 - 1.0) - Overlay window transparency
- `clickThrough`: boolean - Allow clicks to pass through overlay
- `audioInputDevice`: string - Audio input device ID
- `audioOutputDevice`: string - Audio output device ID
- `language`: string - Interaction language (e.g., "en", "zh-CN")
- `theme`: "light" | "dark" | "system"
- `autoStart`: boolean - Start app on system boot
- `llmProvider`: "openai" | "anthropic" | "deepseek" | "ollama"
- `llmApiKey`: string | null - User-provided API key (encrypted)
- `visionEnabled`: boolean - Enable multi-modal vision
- `visionApiKey`: string | null - Vision API key (encrypted)
- `secondaryMonitor`: boolean - Force secondary monitor output
- `asrModel`: string - Local ASR model selection

**Validation Rules**:
- `hotkey` MUST follow Tauri global shortcut format
- `overlayOpacity` MUST be between 0.0 and 1.0 inclusive
- `language` MUST be valid BCP 47 locale tag
- `llmApiKey` MUST be encrypted when stored

---

### 8. MCPToolConfig

Configuration for MCP tool integrations.

**Fields**:
- `toolName`: string - MCP tool identifier (e.g., "playwright-mcp")
- `enabled`: boolean - Is this tool enabled
- `endpoint`: string - MCP server endpoint (URL or socket path)
- `timeout`: number - Operation timeout in seconds
- `maxRetries`: number - Maximum retry attempts
- `config`: object - Tool-specific configuration

---

### 9. VectorEmbedding

Vector embedding for semantic search (FAISS index).

**Fields**:
- `id`: string - Unique embedding identifier (UUID v4)
- `entityType`: "DailyDiary" | "ConversationContext" | "GuideSearch"
- `entityId`: string - Reference to source entity ID
- `content`: string - Original text content (for reconstruction)
- `embedding`: float[] - 768-dimensional vector
- `metadata`: object - Additional metadata (date, tags, etc.)
- `createdAt`: number - Embedding creation timestamp

**Storage**: FAISS index file (`index.faiss`)

**Validation Rules**:
- `embedding` MUST be exactly 768 dimensions
- `entityType` MUST be valid entity type
- `entityId` MUST reference existing entity

---

### 10. PetState

Persistent state of the pixel pet companion.

**Fields**:
- `petId`: string - Unique pet identifier
- `ownerId`: string - User identifier (single-user: fixed value)
- `level`: number - Pet experience level (default: 1)
- `experience`: number - Current experience points
- `mood`: "happy" | "neutral" | "tired" | "excited" | "sleepy"
- `skin`: string - Current pet skin/avatar
- `unlockedsSkins`: string[] - Unlocked pet skins
- `totalInteractions`: number - Lifetime interaction count
- `favoriteGame`: string | null - Most-played game
- `lastActiveAt`: number - Last activity timestamp
- `createdAt`: number - Pet creation timestamp

**Validation Rules**:
- `toolName` MUST be non-empty
- `endpoint` MUST be valid URL or socket path
- `timeout` MUST be positive integer
- `maxRetries` MUST be non-negative integer

---

## Entity Relationships

```
UserSettings ─────┬───── MCPToolConfig
                  │
                  ├───── DatabaseConfig ──────┬───── SQLite (structured)
                  │                           │
                  │                           └───── FAISS (vector index)
                  │
                  ├───── AgentState ────── VoiceSession
                  │                           │
                  │                           └───── ConversationContext (cached in SQLite)
                  │
                  ├───── DailyDiary (stored in SQLite + FAISS index)
                  │       │
                  │       └───── Markdown export (human-readable)
                  │
                  ├───── PetState (stored in SQLite)
                  │
                  └───── LaunchChain (stored in SQLite)
                  
GuideSearch ────(uses MCP: playwright-mcp)
LaunchChain ────(uses MCP: system-mcp)
DailyDiary  ────(uses MCP: file-mcp for MD export)
```

**Relationships**:
- `UserSettings` contains MCP tool configurations and database paths
- `DatabaseConfig` manages SQLite + FAISS storage backends
- `AgentState` transitions produce `VoiceSession` instances
- `VoiceSession` updates `ConversationContext` (cached in SQLite)
- `DailyDiary` stored in SQLite with FAISS vector index for RAG
- `DailyDiary` exported to Markdown for human readability
- `PetState` and `LaunchChain` stored in SQLite (structured data)
- `GuideSearch` and `LaunchChain` executed via MCP tools

---

## State Machine (LangGraph)

```
┌─────────┐     ┌────────────┐     ┌─────────────┐     ┌──────────────┐
│  Idle   │────▶│ Listening  │────▶│ Processing  │────▶│ Responding   │
└─────────┘     └────────────┘     └─────────────┘     └──────────────┘
     ▲                                                        │
     │                        ┌─────────┐                     │
     └────────────────────────│  Error  │◀────────────────────┘
                              └─────────┘
```

**State Definitions**:
- **Idle**: Agent waiting for user trigger (hotkey or pet click)
- **Listening**: Audio capture active, ASR transcribing user input
- **Processing**: LLM analyzing input, MCP tools executing (search, launch, etc.)
- **Responding**: Delivering response to user (text overlay + TTS audio)
- **Error**: Exception occurred, requires user acknowledgment

**Transition Conditions**:
- `Idle → Listening`: Hotkey pressed or pet clicked
- `Listening → Processing`: ASR transcription complete
- `Processing → Responding`: LLM generated valid response
- `Responding → Idle`: Response delivered successfully
- `Any → Error`: Exception or validation failure

---

## Validation Summary

| Entity | Key Validations |
|--------|-----------------|
| DatabaseConfig | database path `.db`, vector index `.faiss`, embedding dimensions match model |
| AgentState | status enum, timestamp validity, state transitions |
| VoiceSession | timestamps, transcription/response non-empty |
| ConversationContext | max 50 messages, expiry validation |
| DailyDiary | date format, embedding 768-dim, FAISS index sync, Markdown export |
| GuideSearch | query non-empty, sources validation, relevance score range |
| LaunchChain | sequential step order, voice trigger non-empty |
| UserSettings | hotkey format, opacity range, API key encryption |
| MCPToolConfig | endpoint validity, timeout/retry constraints |
| VectorEmbedding | exactly 768 dimensions, valid entity reference |
| PetState | level positive, mood enum, skin validation |
