# Implementation Plan: Unified Guide Search System

**Branch**: `003-search-tools` | **Date**: 2026-04-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `.specify/specs/003-search-tools/spec.md`

## Summary

Replace existing MCP tool implementations with a unified search system that supports three data sources (Bilibili, NGA, Bing) using LangChain BaseTool classes. The system enables parallel search execution across all sources with structured results including title, summary, and link.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2, bilibili_api  
**Storage**: N/A (ephemeral search results, no persistence required)  
**Testing**: pytest  
**Target Platform**: Backend service (Linux/Windows/macOS)  
**Project Type**: library  
**Performance Goals**: < 5 seconds for parallel search across all 3 sources  
**Constraints**: No caching (direct API calls), handle rate limits gracefully  
**Scale/Scope**: Single-user desktop application (Game-Copilot)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Gate 1: Technology Stack Compliance ✓ PASS
- **Requirement**: All technologies must be in approved list
- **Check**: Python 3.11+, LangChain 1.0, Playwright, Pydantic v2 are all approved for 003特性
- **Result**: PASS

### Gate 2: BaseTool Implementation Requirement ✓ PASS
- **Requirement**: All search tools must extend LangChain BaseTool
- **Check**: Spec explicitly requires BilibiliSearchTool, NGASearchTool, BingSearchTool as BaseTool subclasses
- **Result**: PASS

### Gate 3: Async Support Requirement ✓ PASS
- **Requirement**: Tools must support async/await pattern
- **Check**: FR-005 mandates async support for all search tools
- **Result**: PASS

### Gate 4: Structured Results Requirement ✓ PASS
- **Requirement**: Results must be Pydantic models
- **Check**: FR-006 and Key Entities specify SearchResult, VideoResult, ForumPostResult, WebPageResult as Pydantic models
- **Result**: PASS

### Gate 5: Spec-First Compliance ✓ PASS
- **Requirement**: Spec exists and is complete
- **Check**: spec.md contains all required sections (User Scenarios, Requirements, Success Criteria)
- **Result**: PASS

### Gate 6: Test-First Readiness ✓ PASS
- **Requirement**: Acceptance scenarios defined
- **Check**: User stories include independent test definitions and acceptance scenarios
- **Result**: PASS

## Project Structure

### Documentation (this feature)

```text
.specify/specs/003-search-tools/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output (to be created later)
```

### Source Code (repository root)

```text
backend/
├── src/
│   └── mcp/
│       ├── __init__.py
│       ├── search_tools.py          # BaseTool implementations (Bilibili, NGA, Bing)
│       ├── models.py                # Pydantic models for search results
│       ├── parallel_search.py       # Parallel execution orchestrator
│       └── auth/
│           └── bilibili_auth.py     # Bilibili credential management
└── tests/
    └── mcp/
        ├── test_bilibili_search.py
        ├── test_nga_search.py
        ├── test_bing_search.py
        └── test_parallel_search.py
```

**Structure Decision**: Single backend library structure with search tools in `backend/src/mcp/` directory. Replaces existing `mcp_toolkit.py` tools as specified in FR-009.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations detected. All requirements align with constitution principles.

## Phase 0: Research Notes

See [research.md](./research.md) for detailed research on:
- bilibili_api library usage patterns
- Playwright web scraping best practices
- LangChain BaseTool implementation patterns
- Rate limiting strategies

## Phase 1: Design Artifacts

See:
- [data-model.md](./data-model.md) - Entity definitions and relationships
- [contracts/](./contracts/) - Interface contracts (if applicable)
- [quickstart.md](./quickstart.md) - Usage examples

## Implementation Notes

### Critical Requirements from Spec:

1. **Bilibili Authentication**: Auto-login flow with QR code for first-time users, credentials saved and reused
2. **Parallel Execution**: Must execute searches concurrently across all 3 sources
3. **Error Handling**: Graceful degradation when sources fail, return partial results
4. **Result Limits**: Configurable max results (default: 5 per source)
5. **Input Sanitization**: Prevent injection attacks in search queries

### Success Criteria Validation:

- SC-001: < 5 second response time for parallel search. Measured as total elapsed time from unified_search invocation to JSON response returned. Includes: network latency, HTML parsing, API calls, result aggregation. Excludes: browser initialization (one-time cost).
- SC-002: 90%+ relevance rate. See Relevance Measurement Protocol below for evaluation methodology.
- SC-003: Partial failure handling
- SC-004: 100% field completeness
- SC-005: LangChain compatibility

### Relevance Measurement Protocol

For SC-002 validation:

1. **Test Dataset**: 50 queries covering:
   - 20 Chinese game queries (原神, 艾尔登法环, etc.)
   - 20 English game queries (Elden Ring, Cyberpunk 2077, etc.)
   - 10 Edge cases (ambiguous terms, short queries, special characters)

2. **Evaluation Criteria** (binary):
   - **Relevant**: Result clearly relates to the game/topic in query
   - **Irrelevant**: Result is off-topic, spam, or unrelated

3. **Scoring**: (Relevant results / Total results) >= 0.90

4. **Algorithm**: TF-IDF vectorization with cosine similarity threshold 0.7

## Next Steps

1. Create research.md with technology research
2. Create data-model.md with entity definitions
3. Create contracts/ directory with interface specs
4. Create quickstart.md with usage examples
5. Run agent context update script
6. Create tasks.md for Phase 2 implementation
