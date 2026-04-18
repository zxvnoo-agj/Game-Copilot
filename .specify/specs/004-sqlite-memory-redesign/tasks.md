# Tasks: SQLite-Only Memory System

**Feature**: 004-sqlite-memory-redesign  
**Branch**: `004-sqlite-memory-redesign`  
**Input**: Design documents from `.specify/specs/004-sqlite-memory-redesign/`

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Maps to user story from spec.md (US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, remove FAISS, add new dependencies

- [x] T001 Remove FAISS dependencies from `backend/src/database/faiss_manager.py` and `backend/src/services/voice_session_service.py`
- [x] T002 Add `sentence-transformers` (optional) to `backend/pyproject.toml` dependencies
- [x] T003 [P] Add `sqlite-vec` (optional) to `backend/pyproject.toml` dependencies
- [x] T004 Create `backend/src/models/` directory structure for memory entities
- [x] T005 Create `backend/tests/unit/test_memory_service.py` test file stub
- [x] T006 Create `backend/tests/unit/test_embedding_service.py` test file stub
- [x] T007 Create `backend/tests/unit/test_chunker.py` test file stub

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database Schema

- [x] T008 Update `backend/src/database/schema.py` to add memory_chunks, memory_sessions, extracted_events tables and FTS5 virtual table with trigram tokenizer
- [x] T009 Add FTS5 synchronization triggers (INSERT/UPDATE/DELETE) to `backend/src/database/schema.py`
- [x] T010 Add migration script `backend/src/database/migrations/004_memory_system.py` to migrate existing `daily_diaries` data to new `memory_chunks` table
- [x] T011 Update `backend/src/database/db_manager.py` to support memory database operations

### Text Processing Utilities

- [x] T012 [P] Implement `backend/src/utils/chunker.py` with Chinese text splitting (sentence boundaries, 300-400 chars, 50-80 char overlap)
- [x] T013 [P] Implement `backend/src/utils/sensitive_filter.py` with regex patterns for passwords, phone numbers, IDs

### Models

- [x] T014 [P] Create `backend/src/models/memory_chunk.py` with MemoryChunk Pydantic model
- [x] T015 [P] Create `backend/src/models/memory_session.py` with MemorySession Pydantic model
- [x] T016 [P] Create `backend/src/models/extracted_event.py` with ExtractedEvent Pydantic model
- [x] T017 [P] Create `backend/src/models/memory_search_result.py` with MemorySearchResult Pydantic model

**Checkpoint**: Foundation ready - database schema, models, and utilities are complete. User story implementation can now begin.

---

## Phase 3: User Story 1 - Continuous Game Companion Memory (Priority: P1) 🎯 MVP

**Goal**: Core memory storage and retrieval - assistant remembers player preferences, progress, and troubles across days

**Independent Test**: Player says "I like ARPG games" on day 1. On day 2, asking "recommend games" should prioritize ARPGs.

### Tests for User Story 1

- [x] T018 [P] [US1] Write unit test for MemoryService.store_memory in `backend/tests/unit/test_memory_service.py`
- [x] T019 [P] [US1] Write unit test for MemoryService.search_memories with keyword search in `backend/tests/unit/test_memory_service.py`
- [x] T020 [P] [US1] Write integration test for cross-day memory recall in `backend/tests/integration/test_memory_search.py`

### Implementation

- [x] T021 [US1] Implement `backend/src/services/memory_service.py` - MemoryService with store_memory(), search_memories(), get_session_memories()
- [x] T022 [US1] Implement `backend/src/services/embedding_service.py` - EmbeddingService with encode_text(), is_available(), local model caching
- [x] T023 [US1] Implement `backend/src/database/memory_repository.py` - SQLite operations for CRUD on memory_chunks, memory_sessions
- [x] T024 [US1] Implement `backend/src/services/context_service.py` updates - integrate MemoryService for automatic memory retrieval on every input (threshold 0.6)
- [x] T025 [US1] Update `backend/src/agent/agent_executor.py` - inject retrieved memories into LLM prompt context
- [x] T026 [US1] Update `backend/src/services/voice_session_service.py` - call MemoryService.store_memory() after each conversation ends
- [x] T027 [US1] Add memory lifecycle: immediate → short-term transition in `backend/src/services/memory_service.py` (1h TTL)
- [x] T028 [US1] Add cleanup logic for expired sessions in `backend/src/services/memory_service.py` (24h TTL)

**Checkpoint**: User Story 1 should be fully functional - assistant remembers player preferences and recalls them in new conversations.

---

## Phase 4: User Story 2 - Semantic Search Across Conversations (Priority: P2)

**Goal**: Semantic understanding - assistant finds relevant memories even when player uses different words

**Independent Test**: Player said "Elden Ring" before. Searching "艾尔登法环攻略" should return that memory via semantic matching.

### Tests for User Story 2

- [x] T029 [P] [US2] Write unit test for semantic search (cosine similarity) in `backend/tests/unit/test_memory_service_semantic.py`
- [x] T030 [P] [US2] Write integration test for hybrid search (FTS5 + vector RRF fusion) in `backend/tests/integration/test_memory_search.py`
- [x] T031 [P] [US2] Write test for sqlite-vec fallback to Python cosine similarity in `backend/tests/unit/test_embedding_service.py`

### Implementation

- [x] T032 [US2] Implement vector search with sqlite-vec in `backend/src/database/memory_repository.py` (primary path)
- [x] T033 [US2] Implement Python cosine similarity fallback in `backend/src/database/memory_repository.py` (fallback path)
- [x] T034 [US2] Implement RRF (Reciprocal Rank Fusion, k=60) in `backend/src/services/memory_service.py` - combine BM25 + cosine scores
- [x] T035 [US2] Add vector embedding generation on chunk storage in `backend/src/services/memory_service.py` - encode and store 1536-dim BLOB (text-embedding-v4)
- [x] T036 [US2] Add vector search to `backend/src/services/memory_service.py` search_memories() - semantic similarity retrieval
- [x] T037 [US2] Implement graceful degradation when sentence-transformers unavailable - fallback to FTS5-only search

**Checkpoint**: User Stories 1 AND 2 should both work - keyword search AND semantic search are functional.

---

## Phase 5: User Story 3 - Memory-Aware Guide Search (Priority: P3)

**Goal**: Search personalization - assistant uses player history to rank and filter guide search results

**Independent Test**: Player history shows "mage build". Searching "boss guide" should prioritize mage strategies.

### Tests for User Story 3

- [x] T038 [P] [US3] Write unit test for event extraction trigger detection in `backend/tests/unit/test_event_extraction.py`
- [x] T039 [P] [US3] Write integration test for memory-aware search ranking in `backend/tests/integration/test_memory_search.py`

### Implementation

- [x] T040 [US3] Implement `backend/src/services/event_extraction.py` - EventExtractionService with keyword pre-filtering and LLM extraction
- [x] T041 [US3] Add event extraction triggers in `backend/src/services/event_extraction.py` - detect game mentions, preferences, progress, plans
- [x] T042 [US3] Integrate event extraction into `backend/src/services/voice_session_service.py` - call after conversation if triggers match
- [x] T043 [US3] Store extracted events as memory chunks in `backend/src/services/event_extraction.py` - source_type="event_extracted"
- [x] T044 [US3] Update `backend/src/services/guide_search_service.py` - inject player preferences/progress into search queries
- [x] T045 [US3] Add memory-based ranking to search results - boost results matching player history (game type, build, progress)
- [x] T046 [US3] Add player progress awareness - warn if search query is for content beyond current progress

**Checkpoint**: All user stories should now be independently functional.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

### Long-term Memory & Archival

- [x] T047 [P] Implement daily diary archival in `backend/src/services/memory_service.py` - compress chunks >7 days into DailyDiary summary
- [x] T048 [P] Add long-term memory retrieval in `backend/src/services/memory_service.py` - search compressed summaries for old memories
- [x] T049 Add background cleanup job in `backend/src/services/memory_service.py` - delete chunks >90 days

### Performance & Monitoring

- [x] T050 Add memory search performance logging - track query latency, result counts, search method used
- [x] T051 Add embedding cache in `backend/src/services/embedding_service.py` - cache encoded vectors to avoid re-computation
- [x] T052 [P] Add batch encoding support in `backend/src/services/embedding_service.py` - optimize multiple chunk encoding

### Edge Cases & Robustness

- [x] T053 Handle empty memory库 gracefully in `backend/src/services/memory_service.py` - normal conversation without "amnesia" confusion
- [x] T054 Handle memory conflicts in `backend/src/services/memory_service.py` - prioritize recent memories when contradictions exist
- [x] T055 Handle concurrent sessions in `backend/src/services/context_service.py` - session-scoped short-term memory, shared long-term
- [x] T056 Add event extraction failure handling in `backend/src/services/event_extraction.py` - save raw chunks even if extraction fails

### Documentation & Validation

- [x] T057 Update `AGENTS.md` with new memory system architecture
- [x] T058 Validate `quickstart.md` examples work correctly
- [x] T059 Run full test suite: `cd backend && pytest tests/unit/ tests/integration/ -v`
- [x] T060 Run lint check: `cd backend && ruff check src/services/memory_service.py src/services/embedding_service.py src/services/event_extraction.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies - can start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 - BLOCKS all user stories
- **Phase 3 (US1 - P1)**: Depends on Phase 2 - MVP, highest priority
- **Phase 4 (US2 - P2)**: Depends on Phase 2 + US1 complete - semantic search
- **Phase 5 (US3 - P3)**: Depends on Phase 2 + US1/US2 complete - guide search
- **Phase 6 (Polish)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: Foundational phase → Can start immediately after foundation
- **US2 (P2)**: Foundational + US1 → Semantic search builds on basic memory storage
- **US3 (P3)**: Foundational + US1 + US2 → Event extraction and guide search use both keyword and semantic search

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD)
- Models (Phase 2) before services
- Services before integration
- Core implementation before polish

### Parallel Opportunities

- All Setup tasks (T001-T007) can run in parallel
- All Foundational model tasks (T014-T017) can run in parallel
- Tests for a story can be written in parallel with each other
- Once Phase 2 is complete, all three user stories can proceed in parallel (if team capacity allows)
- Within a story, models and services marked [P] can be developed in parallel
- Polish phase tasks (T047-T060) can mostly run in parallel

---

## Parallel Example: Phase 2 (Foundational)

```bash
# Parallel: Create all models at once
Task T014: "Create backend/src/models/memory_chunk.py"
Task T015: "Create backend/src/models/memory_session.py"
Task T016: "Create backend/src/models/extracted_event.py"
Task T017: "Create backend/src/models/memory_search_result.py"

# Parallel: Create utility modules
Task T012: "Implement backend/src/utils/chunker.py"
Task T013: "Implement backend/src/utils/sensitive_filter.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL)
3. Complete Phase 3: User Story 1 (MVP - basic memory storage and keyword retrieval)
4. **STOP and VALIDATE**: Test cross-day memory recall
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Test keyword search → Deploy/Demo (MVP!)
3. Add US2 → Test semantic search → Deploy/Demo
4. Add US3 → Test guide personalization → Deploy/Demo
5. Polish → Performance optimization, edge cases, cleanup

### Parallel Team Strategy

With multiple developers:

1. Team completes Phase 1 + Phase 2 together
2. Once Foundational is done:
   - Developer A: US1 (core memory)
   - Developer B: US2 (semantic search) - can start after US1 models/services
   - Developer C: US3 (event extraction) - can start after US1 complete
3. Stories complete and integrate independently

---

## Task Count Summary

| Phase | Tasks | Parallel Tasks |
|-------|-------|----------------|
| Phase 1: Setup | 7 | 6 |
| Phase 2: Foundational | 12 | 8 |
| Phase 3: US1 (P1) | 11 | 5 |
| Phase 4: US2 (P2) | 9 | 5 |
| Phase 5: US3 (P3) | 9 | 4 |
| Phase 6: Polish | 14 | 8 |
| **Total** | **62** | **36** |

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing (Red-Green-Refactor)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid vague tasks, same-file conflicts, cross-story dependencies that break independence
