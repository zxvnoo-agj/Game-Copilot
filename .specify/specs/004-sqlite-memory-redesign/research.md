# Research: SQLite-Only Memory System

**Date**: 2026-04-17
**Feature**: 004-sqlite-memory-redesign

## Decision: Vector Search Implementation

**Decision**: Hybrid approach - sqlite-vec primary, Python cosine similarity fallback

**Rationale**:
- sqlite-vec provides native vector similarity search in SQLite with ~10-100x better performance than Python
- When sqlite-vec unavailable (compilation issues, missing extension), pure Python fallback ensures functionality
- Both use identical BLOB storage format (384-dim float32 vectors) - transparent switching
- Data volume < 10000 chunks, so Python fallback is acceptable for MVP

**Alternatives considered**:
- Pure Python only: Too slow for > 1000 vectors (O(n) scan)
- FAISS (keep): Violates requirement to remove FAISS dependency
- sqlite-vss: Similar to sqlite-vec but less mature, fewer bindings

## Decision: FTS5 Trigram Tokenizer

**Decision**: Use FTS5 with trigram tokenizer for CJK support

**Rationale**:
- SQLite 3.34.0+ includes built-in trigram tokenizer
- Perfect for Chinese/Japanese/Korean text without word boundaries
- No additional dependencies needed (built into SQLite)
- BM25 scoring provides relevance ranking out of the box

**Verification**:
```sql
-- Test trigram availability
SELECT fts5(?1);
-- Or create test table
CREATE VIRTUAL TABLE test USING fts5(content, tokenize='trigram');
```

## Decision: Embedding Model

**Decision**: Keep `paraphrase-multilingual-MiniLM-L6-v2` (384 dims)

**Rationale**:
- Already used in existing codebase
- Supports Chinese and English (project requirement)
- Small enough (~400MB) for desktop deployment
- 384 dimensions balance quality and storage size
- Local cache path configurable to avoid repeated downloads

**Alternative**: `all-MiniLM-L6-v2` (English-only, ~22MB) - rejected due to poor Chinese support

## Decision: Memory Chunking Strategy

**Decision**: 300-400 Chinese characters per chunk, 50-80 char overlap

**Rationale**:
- Chinese text: 1 character ≈ 1 word, so 300 chars ≈ 300 tokens
- Overlap ensures context continuity between chunks
- Keeps chunks semantically coherent (not cutting mid-sentence)
- Aligns with OpenClaw's ~400 token chunking recommendation

**Implementation approach**:
- Split on sentence boundaries (。！？)
- If sentence > 400 chars, split on commas (，)
- Maintain overlap by keeping last 50-80 chars in next chunk

## Decision: RRF (Reciprocal Rank Fusion)

**Decision**: Standard RRF with k=60

**Rationale**:
- k=60 is industry standard (from original RRF paper)
- Formula: score = Σ 1/(k + rank) for each result list
- Simple to implement, no hyperparameter tuning needed
- Combines FTS5 BM25 scores and vector similarity scores effectively

**Example**:
```
Document A: rank 1 in keyword, rank 3 in vector
Score = 1/(60+1) + 1/(60+3) = 0.0164 + 0.0159 = 0.0323

Document B: rank 2 in keyword, rank 1 in vector
Score = 1/(60+2) + 1/(60+1) = 0.0161 + 0.0164 = 0.0325
→ Document B wins (better overall ranking)
```

## Decision: Event Extraction Triggers

**Decision**: Regex-based pre-filtering + LLM extraction

**Rationale**:
- Check for keywords first (游戏, like, 喜欢, 讨厌, boss, 攻略, etc.)
- Only call LLM if keywords detected → reduces API calls by ~60%
- LLM extracts structured data: game mentions, preferences, emotions, actions
- Extraction happens asynchronously after response generation (non-blocking)

**Trigger keywords**:
- Game mentions: 游戏, play, playing, 玩, 打
- Preferences: 喜欢, prefer, want, 想要, 讨厌, hate
- Progress: 卡, stuck, 打不过, boss, 关卡
- Plans: 准备, plan, 想, want to

## Decision: Memory Lifecycle Implementation

**Decision**: Three-tier with automatic transitions

**Tiers**:
1. **Immediate** (0-1h): In-memory ContextService dict, session-scoped
2. **Short-term** (1h-7d): SQLite FTS5 + vector index, full chunk text
3. **Long-term** (>7d): Compressed diary summary + key events only

**Transition rules**:
- Immediate → Short-term: On session end or 1h timeout
- Short-term → Long-term: Daily batch job (00:00), compresses chunks into diary summary
- Long-term cleanup: >90 days, archive to file (optional)

## Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| sqlite-vec compilation fails | Medium | Python fallback ready, no hard dependency |
| sentence-transformers download fails | Medium | Local model cache path, offline mode with FTS5 only |
| FTS5 not available in SQLite build | High | Check at startup, fail gracefully with warning |
| LLM API rate limits | Low | Async extraction, retry with backoff, skip if unavailable |
| Memory growth unbounded | Medium | 7-day auto-archive, 90-day cleanup configurable |

## Dependencies Approval Status

| Dependency | Status | Notes |
|-----------|--------|-------|
| sentence-transformers | ✅ Approved | Already in 002 feature tech stack |
| sqlite-vec | ⚠️ New | Optional, fallback exists, needs constitution amendment |
| SQLite FTS5 | ✅ Approved | Built-in since SQLite 3.34.0 |

## Recommendation

Proceed with implementation using:
1. sqlite-vec as primary vector search (with Python fallback)
2. FTS5 trigram for keyword search
3. RRF (k=60) for result fusion
4. On-demand LLM event extraction with keyword pre-filtering
5. Three-tier memory lifecycle with automatic transitions

No blockers identified.
