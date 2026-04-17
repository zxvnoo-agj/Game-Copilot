# Implementation Tasks: Unified Guide Search System (003)

**Feature**: Unified Guide Search System  
**Branch**: `003-search-tools`  
**Created**: 2026-04-06  
**Status**: Ready for Implementation

---

## Quick Reference

| Item | Details |
|------|---------|
| **Total Tasks** | 48 |
| **Setup Tasks** | 6 |
| **Foundational Tasks** | 6 |
| **US1 Tasks** | 15 |
| **US2 Tasks** | 10 |
| **US3 Tasks** | 6 |
| **Polish Tasks** | 5 |
| **Parallelizable Tasks** | 15 |

---

## Implementation Strategy

### MVP Scope
**User Story 1 (Single Source Search)** provides the fundamental building blocks:
- Bilibili search tool with auth
- NGA search tool  
- Bing search tool
- All with proper error handling and result formatting

This enables basic search functionality and can be delivered independently.

### Incremental Delivery
1. **Phase 1-2**: Setup + Foundation (shared components)
2. **Phase 3 (US1)**: Single source tools (MVP) - Test each independently
3. **Phase 4 (US2)**: Parallel unified search - Builds on US1
4. **Phase 5 (US3)**: Quality enhancements - Relevance ranking
5. **Phase 6**: Polish and integration with existing MCP toolkit

### Parallel Execution Opportunities
- **Within US1**: All three search tools (Bilibili, NGA, Bing) can be developed in parallel once foundation is ready
- **Within US2**: Integration tests can be written while implementing unified search
- **Tool tests**: Each tool's unit tests can run in parallel

---

## Dependency Graph

```
Phase 1: Setup
    │
    ▼
Phase 2: Foundation
    │
    ├──┬──┬──┐
    │  │  │  │
    ▼  ▼  ▼  ▼
   US1: Bilibili  US1: NGA  US1: Bing
    │  │  │
    └──┴──┘
        │
        ▼
   Phase 4: US2 (Unified Search)
        │
        ▼
   Phase 5: US3 (Quality/Ranking)
        │
        ▼
   Phase 6: Polish & Integration
```

**Dependency Rules**:
- US2 depends on all three US1 tools being complete
- US3 can start after US2 foundation is ready
- Integration (Phase 6) must wait for all user stories

---

## Phase 1: Setup

**Goal**: Initialize project structure and dependencies

### Tasks

- [X] T001 Install Python dependencies (bilibili-api-python, playwright, pydantic, langchain) in backend/requirements.txt
- [X] T002 Install Playwright browsers: `playwright install chromium`
- [X] T003 Create directory structure: backend/src/mcp/auth/ for Bilibili authentication
- [X] T004 Create directory structure: backend/tests/mcp/ for test files
- [X] T005 [P] Update backend/src/mcp/__init__.py to export new search tools
- [X] T006 Create .env.example with configuration variables (BILIBILI_CREDENTIAL_PATH, SEARCH_TIMEOUT, RATE_LIMIT_DELAY)

---

## Phase 2: Foundational Components

**Goal**: Build shared infrastructure required by all user stories

**Prerequisites**: Phase 1 complete

### Tasks

- [X] T007 Create Pydantic models in backend/src/mcp/models.py:
  - SearchResult (base class)
  - VideoResult (for Bilibili)
  - ForumPostResult (for NGA)
  - WebPageResult (for Bing)
  - UnifiedSearchResponse
  - SearchInput with validation
- [X] T008 [P] Create custom exceptions in backend/src/mcp/exceptions.py:
  - AuthenticationError
  - RateLimitError
  - SearchTimeoutError
  - BrowserNotAvailableError
  - PlaywrightMCPError
- [X] T009 Create query sanitization utility in backend/src/mcp/utils.py for input validation and injection prevention
- [X] T010 Implement rate limiting utility in backend/src/mcp/utils.py with request throttling (min 1s delay)
- [X] T011 Create Playwright browser manager in backend/src/mcp/browser_manager.py for shared browser instance across NGA/Bing tools
- [X] T011a Create test infrastructure in backend/tests/mcp/conftest.py:
  - Shared pytest fixtures for mocking
  - Common test data for search results
  - Async test helpers

---

## Phase 3: User Story 1 - Single Source Search (P1)

**Goal**: Implement individual search tools for each data source

**User Story**: User asks the AI assistant to find game guides from a specific platform (Bilibili, NGA, or general web search). The assistant uses the appropriate search tool to query that source and returns structured results with title, summary, and link for each result.

**Independent Test Criteria**: Can be fully tested by invoking a single search tool with a query like "Elden Ring beginner guide" and verifying the tool returns structured results containing at least title, summary, and URL fields.

**Acceptance Scenarios**:
1. Bilibili search returns results with title, summary, video URL, and view count
2. NGA search returns results with post title, excerpt/summary, thread URL, and reply count
3. Bing search returns results with page title, description snippet, URL, and source domain

**Prerequisites**: Phase 2 complete

### Tasks

#### Bilibili Search Tool (US1)

- [X] T012 [P] [US1] Create Bilibili authentication module backend/src/mcp/auth/bilibili_auth.py:
  - QR code login flow
  - Credential storage/loading from JSON
  - Credential validation
  - Reference implementation from .specify/specs/001-pixel-pet-companion/mcp_server.py
- [X] T013 [P] [US1] Create unit tests in backend/tests/mcp/test_bilibili_search.py:
  - Test successful search
  - Test authentication error handling
  - Test rate limiting
  - Mock bilibili_api responses
- [X] T014 [P] [US1] Implement BilibiliSearchTool class in backend/src/mcp/search_tools.py:
  - Extend BaseTool
  - Implement _arun method
  - Use bilibili_api library for search
  - Return VideoResult objects
  - Handle authentication errors
- [X] T015 [US1] Create integration test script to manually verify Bilibili search with real API

#### NGA Search Tool (US1)

- [X] T016 [P] [US1] Create unit tests in backend/tests/mcp/test_nga_search.py:
  - Test HTML parsing with mock data
  - Test error handling for network failures
  - Test timeout handling
- [X] T017 [P] [US1] Implement NGA web scraper in backend/src/mcp/search_tools.py:
  - NGASearchTool class extending BaseTool
  - Playwright navigation to nga.178.com
  - Result extraction (title, URL, excerpt, reply count, author)
  - HTML parsing with selectors
- [X] T018 [P] [US1] Implement NGA result parser in backend/src/mcp/search_tools.py:
  - Parse forum thread listings
  - Extract metadata (reply count, author)
  - Handle pagination
  - Return ForumPostResult objects
- [X] T019 [US1] Create integration test script to manually verify NGA search with real website

#### Bing Search Tool (US1)

- [X] T020 [P] [US1] Create unit tests in backend/tests/mcp/test_bing_search.py:
  - Test HTML parsing with mock data
  - Test error handling for network failures
  - Test timeout handling
- [X] T021 [P] [US1] Implement Bing web scraper in backend/src/mcp/search_tools.py:
  - BingSearchTool class extending BaseTool
  - Playwright navigation to bing.com
  - Result extraction (title, URL, description, domain)
  - HTML parsing with selectors
- [X] T022 [P] [US1] Implement Bing result parser in backend/src/mcp/search_tools.py:
  - Parse search result listings
  - Extract domain from URL
  - Handle pagination with `&first={offset}`
  - Return WebPageResult objects
- [X] T023 [US1] Create integration test script to manually verify Bing search with real website

#### US1 Validation

- [X] T024 [US1] Create comprehensive test in backend/tests/mcp/test_single_source_search.py:
  - Test all three tools with sample queries
  - Verify result structure matches data-model.md
  - Verify field completeness (SC-004)

---

## Phase 4: User Story 2 - Parallel Multi-Source Search (P1)

**Goal**: Implement unified search that executes across all sources concurrently

**User Story**: User asks the AI assistant for comprehensive game guide information without specifying a source. The assistant automatically searches all three data sources (Bilibili, NGA, Bing) in parallel, aggregates the results, and presents a unified response organized by source type with the most relevant results from each.

**Independent Test Criteria**: Can be fully tested by requesting a search without specifying the source (e.g., "Find guides for Black Myth Wukong boss fights") and verifying that results from all three sources are returned within 5 seconds.

**Acceptance Scenarios**:
1. Parallel execution of Bilibili, NGA, and Bing searches concurrently
2. Results aggregated and grouped by source
3. Partial failure handling - if 1 of 3 sources fails, remaining 2 still return results

**Prerequisites**: US1 complete (all three single-source tools working)

### Tasks

- [X] T025 [US2] Implement parallel search orchestrator in backend/src/mcp/parallel_search.py:
  - UnifiedSearchTool class extending BaseTool
  - Use asyncio.gather() for concurrent execution
  - Individual timeout handling per source (10s)
  - Aggregate results into UnifiedSearchResponse
- [X] T026 [US2] Implement partial failure handling in backend/src/mcp/parallel_search.py:
  - Capture exceptions from individual searches
  - Return results from successful sources
  - Track failed sources in partial_failure field
  - Log errors appropriately
- [X] T027 [US2] Implement total execution time tracking in backend/src/mcp/parallel_search.py:
  - Measure time from start to completion
  - Include in UnifiedSearchResponse
  - Ensure < 5 second target (SC-001)
- [X] T028 [P] [US2] Create unit tests in backend/tests/mcp/test_parallel_search.py:
  - Test successful parallel search
  - Test partial failure (1 source fails)
  - Test total failure (all sources fail)
  - Test timeout handling
  - Mock all three search tools
- [X] T029 [US2] Create integration test in backend/tests/mcp/test_unified_integration.py:
  - Test with real APIs/websites
  - Verify execution time < 5 seconds (SC-001)
  - Verify partial failure handling (SC-003)
- [X] T030 [P] [US2] Create manual verification script tests/manual_test_unified.py:
  - Interactive test with user input
  - Display results from all sources
  - Show timing information
- [X] T031 [US2] Update backend/src/mcp/search_tools.py to export UnifiedSearchTool
- [X] T032 [US2] Add unified_search to MCPToolkit in backend/src/mcp/mcp_toolkit.py (new toolkit)

---

## Phase 5: User Story 3 - Search Result Quality and Ranking (P2)

**Goal**: Implement relevance scoring, filtering, and result quality improvements

**User Story**: User receives search results that are ranked by relevance to their query. The assistant filters out low-quality or irrelevant results and presents the top N most relevant entries from each source.

**Independent Test Criteria**: Can be tested by searching for a specific game title and verifying that all returned results are actually related to that game (not false positives) and that the most relevant results appear first.

**Acceptance Scenarios**:
1. All results relate to the query (no unrelated games)
2. Results ordered by relevance score (most relevant first)
3. Top 5 results shown when more available (prevent information overload)

**Prerequisites**: US2 complete

### Tasks

- [X] T032a Create relevance test dataset in backend/tests/data/relevance_test_queries.json:
  - 50 test queries with expected relevance labels
  - Ground truth annotations for validation
  - Test coverage for Chinese and English games
- [X] T033 [US3] Implement relevance scoring algorithm in backend/src/mcp/utils.py:
  - TF-IDF or simple keyword matching
  - Score calculation based on title/summary similarity
  - Normalize scores to 0.0-1.0 range
- [X] T034 [US3] Implement result filtering in backend/src/mcp/search_tools.py:
  - Filter by minimum relevance threshold (e.g., 0.3)
  - Filter out empty/invalid results
  - Apply to all three search tools
- [X] T035 [US3] Implement result deduplication in backend/src/mcp/parallel_search.py:
  - Detect duplicate URLs across sources
  - Prefer source with better metadata
  - Handle near-duplicate titles
- [X] T036 [US3] Implement result ranking and limiting in backend/src/mcp/utils.py:
  - Sort by relevance_score descending
  - Limit to max_results (default 5)
  - Apply consistently across all tools
- [X] T037 [US3] Create quality validation tests in backend/tests/mcp/test_quality.py:
  - Test relevance scoring accuracy
  - Test deduplication logic
  - Test result limiting
  - Verify 90%+ relevance rate (SC-002)

---

## Phase 5.5: User Story 4 - Bilibili QR Code Authentication (P1)

**Goal**: Implement Bilibili authentication flow with QR code display when credentials are missing

**User Story**: When the assistant needs to search Bilibili but the user hasn't authenticated, the system initiates a QR code authentication flow. The frontend displays a QR code for the user to scan with the Bilibili App, and upon successful authentication, the search automatically continues.

**Independent Test Criteria**: Test by searching on Bilibili without prior authentication, verify QR code displays correctly, scan with Bilibili App, and confirm search completes automatically without manual intervention.

**Acceptance Scenarios**:
1. Search requiring Bilibili triggers AUTH_REQUIRED message when no valid credentials
2. Frontend displays QR code modal with countdown timer and clear instructions
3. AUTH_STATUS updates are sent as user progresses through scanning (pending → scanning → confirming → done)
4. After successful auth, system automatically retries the original search and displays results
5. QR code timeout triggers retry option with ability to generate new QR code
6. User can cancel/skip authentication and fallback to NGA/Bing results only

**Prerequisites**: US1 (Bilibili search) complete

### Tasks

#### Backend Authentication Messages

- [X] T043 [US4] Add WebSocket message handlers for authentication flow in backend/src/services/websocket_handler.py:
  - AUTH_REQUIRED message when BilibiliSearchTool returns auth_required=true
  - AUTH_STATUS for polling and status updates
  - AUTH_SUCCESS when login completes
  - AUTH_ERROR for timeout/cancellation handling
  - Queue and auto-retry original search after successful auth

- [X] T044 [P] [US4] Implement BilibiliAuth integration with WebSocket in backend/src/mcp/auth/bilibili_auth.py:
  - generate_qrcode_for_websocket() method returning base64 image
  - get_qr_code_data() returning image bytes
  - Store pending search queries for auto-retry after auth

- [X] T045 [P] [US4] Create authentication state manager in backend/src/services/auth_state_service.py:
  - Track pending authentication sessions
  - Map connection_id to auth state
  - Queue search requests during authentication
  - Auto-retry queued searches after auth success

#### Frontend Authentication UI

- [X] T046 [P] [US4] Create AuthModal component in frontend/src/components/AuthModal.tsx:
  - Display QR code image (base64 data)
  - Show countdown timer (180 seconds)
  - Status indicator (pending/scanning/confirming/done/error)
  - Cancel/Skip button
  - Retry button for timeout

- [X] T047 [P] [US4] Update SearchResults component in frontend/src/components/SearchResults.tsx:
  - Listen for AUTH_REQUIRED WebSocket messages
  - Open AuthModal when auth required
  - Close modal and show loading when AUTH_SUCCESS received
  - Handle AUTH_ERROR with retry option
  - Option to skip Bilibili and search only NGA/Bing

- [X] T048 [US4] Update WebSocket service in frontend/src/services/websocket.ts:
  - Add AUTH_REQUIRED, AUTH_STATUS, AUTH_SUCCESS, AUTH_ERROR message types
  - Implement authentication state polling
  - Handle auto-retry after successful auth

#### Integration & Tests

- [X] T049 [US4] Create integration test for full auth flow in backend/tests/integration/test_bilibili_auth_flow.py:
  - Test auth_required message generation
  - Test QR code data format
  - Test status polling
  - Test auto-retry mechanism

- [X] T050 [US4] Create frontend component tests in frontend/src/components/__tests__/AuthModal.test.tsx:
  - Test QR code display
  - Test timer countdown
  - Test status transitions
  - Test cancel/retry actions

- [X] T051 [US4] Create WebSocket auth contract tests in tests/contract/test_websocket_auth.py:
  - Verify AUTH_REQUIRED payload schema
  - Verify AUTH_STATUS state transitions
  - Verify error handling

---

## Phase 6: Polish & Integration

**Goal**: Final integration, cleanup, and replacement of old toolkit

**Prerequisites**: All user stories complete

### Tasks

- [X] T038 Create new MCPToolkit class in backend/src/mcp/mcp_toolkit_v2.py:
  - Replace old tool implementations
  - Include all new search tools
  - Maintain backward compatibility
  - Update tool registry
- [X] T039 [P] Update backend/src/mcp/__init__.py to export new toolkit and deprecate old
- [X] T040 [P] Update backend/src/mcp/playwright_mcp.py to use new search tools (if still needed)
- [X] T041 Create migration guide docs/MIGRATION.md:
  - Document API changes
  - Provide code examples
  - List deprecated features
- [X] T042 Run full test suite: `cd backend && pytest tests/mcp/ -v`

---

## Summary

### Task Count by Phase

| Phase | Tasks | Parallelizable | Description |
|-------|-------|----------------|-------------|
| Phase 1: Setup | 6 | 1 | Project initialization |
| Phase 2: Foundation | 6 | 2 | Shared infrastructure + test fixtures |
| Phase 3: US1 | 15 | 8 | Single source search tools (test-first) |
| Phase 4: US2 | 10 | 2 | Parallel unified search |
| Phase 5: US3 | 6 | 0 | Quality & ranking + test dataset |
| Phase 5.5: US4 | 9 | 5 | Bilibili QR authentication flow |
| Phase 6: Polish | 5 | 2 | Integration & cleanup |
| **Total** | **57** | **20** | |

### Parallel Execution Examples

**Within US1 (can run simultaneously)**:
```bash
# Terminal 1 - Bilibili
cd backend && python -m pytest tests/mcp/test_bilibili_search.py -v

# Terminal 2 - NGA
cd backend && python -m pytest tests/mcp/test_nga_search.py -v

# Terminal 3 - Bing
cd backend && python -m pytest tests/mcp/test_bing_search.py -v
```

**Within Phase 5.5 (US4)**:
```bash
# Terminal 1 - Backend auth messages
cd backend && python -m pytest tests/integration/test_bilibili_auth_flow.py -v

# Terminal 2 - Frontend component
cd frontend && npm test -- AuthModal.test.tsx

# Terminal 3 - WebSocket contract
cd backend && python -m pytest tests/contract/test_websocket_auth.py -v
```

### Independent Test Criteria Summary

| User Story | Test Criteria |
|------------|---------------|
| US1 | Invoke single search tool, verify results contain title, summary, URL |
| US2 | Request search without source, verify results from all 3 sources within 5s |
| US3 | Search specific game, verify results are relevant (90%+) and ordered by relevance |
| US4 | Search Bilibili without auth, verify QR code displays and auto-retry works |

### Suggested MVP

**Scope**: Complete Phase 1 + Phase 2 + US1 (Bilibili only)

**Rationale**:
- Bilibili is the primary video guide source for Chinese games
- Authentication is the most complex part (solved in Bilibili implementation)
- Once Bilibili works, NGA/Bing follow same pattern
- Demonstrates end-to-end functionality

**Deliverables**:
- Working Bilibili search tool
- Authentication flow
- Result formatting
- Basic error handling

---

**Generated**: 2026-04-06  
**Updated**: 2026-04-11 (Added US4 - Bilibili Authentication Flow)  
**Next Step**: Begin Phase 5.5 - Implement authentication flow
