# Implementation Plan: SQLite-Only Memory System

**Branch**: `004-sqlite-memory-redesign` | **Date**: 2026-04-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/004-sqlite-memory-redesign/spec.md`

## Summary

Replace FAISS vector database with SQLite-only memory system. Implement hybrid search (FTS5 keywords + vector similarity) with automatic memory chunking, lifecycle management, and on-demand structured event extraction using LLM. Memory retrieval triggers automatically on every user input with configurable relevance threshold.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: FastAPI, SQLite (built-in), sentence-transformers (optional), LangChain 1.0, Pydantic v2  
**Storage**: SQLite (single-file database)  
**Testing**: pytest  
**Target Platform**: Cross-platform desktop (Tauri + Python backend)  
**Project Type**: Desktop application (game companion)  
**Performance Goals**: Query response < 500ms for < 1000 records  
**Constraints**: Offline-capable, single-file database, no external vector DBs  
**Scale/Scope**: Single user, < 10000 memory chunks  

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Spec-First | ✅ PASS | Specification written and clarified |
| II. Test-First | ✅ PASS | Will write tests before implementation |
| III. Simplicity | ⚠️ CHECK | Removing FAISS simplifies stack. Need to justify sqlite-vec if used |
| IV. Technology Governance | ⚠️ CHECK | sqlite-vec and sentence-transformers need approval if not in constitution |

**Constitution Violations to Justify**:
- `sentence-transformers`: Already used in 002 feature (FAISS manager), now required for vector generation
- `sqlite-vec`: New optional dependency for vector search acceleration. Can be replaced with pure Python cosine similarity

## Project Structure

### Documentation (this feature)

```text
specs/004-sqlite-memory-redesign/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── models/
│   │   ├── memory_chunk.py      # MemoryChunk entity
│   │   ├── memory_session.py    # MemorySession entity
│   │   └── extracted_event.py   # ExtractedEvent entity
│   ├── services/
│   │   ├── memory_service.py    # Core memory management
│   │   ├── embedding_service.py # Vector encoding (sentence-transformers)
│   │   └── event_extraction.py  # LLM-based event extraction
│   ├── database/
│   │   ├── schema.py            # Updated schema with FTS5 + vectors
│   │   └── memory_repository.py # SQLite memory operations
│   └── utils/
│       └── chunker.py           # Text chunking utilities
└── tests/
    ├── unit/
    │   ├── test_memory_service.py
    │   ├── test_embedding_service.py
    │   └── test_chunker.py
    ├── integration/
    │   └── test_memory_search.py
    └── contract/
        └── test_memory_api.py
```

**Structure Decision**: Single backend project structure. Memory system integrates with existing ContextService and DiaryService. All new code goes into backend/src/ following existing patterns.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| sqlite-vec (optional) | Vector search acceleration in SQLite | Pure Python cosine similarity is too slow for >1000 vectors. Fallback exists when sqlite-vec unavailable |
| sentence-transformers | Generate text embeddings for semantic search | No simpler alternative for semantic understanding. Essential for the "semantic search" requirement |

