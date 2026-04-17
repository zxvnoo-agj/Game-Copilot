# API Contract: Memory System

**Feature**: 004-sqlite-memory-redesign
**Version**: 1.0.0

## MemoryService

Core service for storing and retrieving memories.

### Store Memory

Store a new memory chunk after conversation.

```python
async def store_memory(
    text: str,
    session_id: str,
    source_type: Literal["session_raw", "event_extracted", "summary"] = "session_raw",
    metadata: Optional[Dict[str, Any]] = None
) -> MemoryChunk:
    """
    Store a memory chunk.
    
    Args:
        text: Text content to store
        session_id: Session identifier for grouping
        source_type: Type of memory content
        metadata: Optional metadata (game name, emotion, etc.)
    
    Returns:
        Stored MemoryChunk with generated ID
    
    Side effects:
        - Splits text into chunks (300-400 chars)
        - Generates embedding if model available
        - Updates FTS5 index
        - Saves to SQLite
    """
```

### Search Memories

Hybrid search combining keyword and semantic search.

```python
async def search_memories(
    query: str,
    top_k: int = 5,
    session_id: Optional[str] = None,
    min_relevance: float = 0.6
) -> List[MemorySearchResult]:
    """
    Search memories using hybrid approach (FTS5 + vector).
    
    Args:
        query: Search query text
        top_k: Number of results to return
        session_id: Optional session filter
        min_relevance: Minimum relevance score (0.0-1.0)
    
    Returns:
        List of search results sorted by fused relevance
    
    Algorithm:
        1. FTS5 keyword search → BM25 scores
        2. Vector similarity search → cosine scores
        3. RRF fusion (k=60) → combined ranking
        4. Filter by min_relevance threshold
    """
```

### Get Session Memories

Retrieve all memories for a specific session.

```python
async def get_session_memories(
    session_id: str,
    include_expired: bool = False
) -> List[MemoryChunk]:
    """
    Get all memory chunks for a session.
    
    Args:
        session_id: Session identifier
        include_expired: Include chunks from expired sessions
    
    Returns:
        List of memory chunks ordered by created_at DESC
    """
```

### Cleanup Expired Memories

Remove expired short-term memories.

```python
async def cleanup_expired_memories(
    max_age_days: int = 7
) -> CleanupResult:
    """
    Archive and remove old memory chunks.
    
    Args:
        max_age_days: Maximum age before archiving
    
    Returns:
        CleanupResult with counts of archived and deleted items
    
    Side effects:
        - Archives chunks > max_age_days to DailyDiary
        - Removes chunks > 90 days
        - Updates FTS5 index
    """
```

## EmbeddingService

Generate vector embeddings for text.

### Encode Text

```python
async def encode_text(
    text: str
) -> Optional[np.ndarray]:
    """
    Generate embedding vector for text.
    
    Args:
        text: Input text (max 512 tokens)
    
    Returns:
        384-dim float32 array or None if model unavailable
    
    Performance:
        - ~50-100ms per text on CPU
        - Cached model instance (lazy loaded)
    """
```

### Batch Encode

```python
async def encode_batch(
    texts: List[str]
) -> List[Optional[np.ndarray]]:
    """
    Batch encode multiple texts.
    
    Args:
        texts: List of input texts
    
    Returns:
        List of embedding arrays (None for failed items)
    
    Performance:
        - ~10-20ms per text in batch (GPU) or ~30-50ms (CPU)
    """
```

### Health Check

```python
def is_available() -> bool:
    """
    Check if embedding model is loaded and ready.
    
    Returns:
        True if model available, False otherwise
    """
```

## EventExtractionService

Extract structured events from conversations.

### Extract Events

```python
async def extract_events(
    transcription: str,
    response: str,
    session_id: str
) -> List[ExtractedEvent]:
    """
    Extract structured events from conversation.
    
    Args:
        transcription: User input text
        response: Assistant response text
        session_id: Session identifier
    
    Returns:
        List of extracted events (empty if no triggers matched)
    
    Trigger conditions:
        - Contains game-related keywords (游戏, play, boss, 攻略)
        - Contains preference keywords (喜欢, prefer, 讨厌, want)
        - Contains progress keywords (卡, stuck, 打不过, 关卡)
        - Contains planning keywords (准备, plan, 想, 要)
    
    Side effects:
        - Calls LLM API (async, non-blocking)
        - Stores extracted events as memory chunks
    """
```

## Data Types

### MemoryChunk

```python
class MemoryChunk(BaseModel):
    id: int
    chunk_text: str
    source_type: Literal["session_raw", "event_extracted", "summary"]
    source_id: str
    session_id: str
    created_at: datetime
    metadata: Optional[Dict[str, Any]]
    embedding: Optional[bytes]  # 1536 bytes (384 float32)
```

### MemorySearchResult

```python
class MemorySearchResult(BaseModel):
    chunk: MemoryChunk
    relevance_score: float  # 0.0-1.0 (RRF fused score)
    keyword_rank: Optional[int]  # FTS5 rank (if available)
    vector_distance: Optional[float]  # Cosine distance (if available)
    source_context: str  # Original conversation context
```

### ExtractedEvent

```python
class ExtractedEvent(BaseModel):
    id: int
    session_id: str
    event_type: Literal[
        "game_mentioned",
        "preference_stated", 
        "emotion_expressed",
        "action_item",
        "key_fact"
    ]
    description: str
    confidence: float  # 0.0-1.0
    metadata: Dict[str, Any]
    created_at: datetime
```

## Error Handling

| Error | Code | Description | Recovery |
|-------|------|-------------|----------|
| ModelUnavailable | 503 | Embedding model not loaded | Fallback to FTS5 only |
| DatabaseError | 500 | SQLite operation failed | Retry with exponential backoff |
| ValidationError | 400 | Invalid input parameters | Return error to caller |
| TimeoutError | 504 | LLM extraction timeout | Skip extraction, log warning |

## Events

### MemoryStored

Emitted when new memory is stored.

```python
class MemoryStoredEvent:
    session_id: str
    chunk_count: int
    has_embedding: bool
    timestamp: datetime
```

### MemorySearched

Emitted when memory search is performed.

```python
class MemorySearchedEvent:
    query: str
    result_count: int
    search_method: Literal["fts5", "vector", "hybrid"]
    duration_ms: int
    timestamp: datetime
```

## Rate Limits

| Operation | Limit | Window |
|-----------|-------|--------|
| store_memory | 100/min | Per session |
| search_memories | 60/min | Global |
| encode_text | 300/min | Global |
| extract_events | 30/min | Per session |
