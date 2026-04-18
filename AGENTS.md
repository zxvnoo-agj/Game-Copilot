# Game-Copilot Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-04-06

## Active Technologies
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.) (001-pixel-pet-companion)
- Local file system (Markdown diary, JSON configs, no database) (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, FAISS/ChromaDB (001-pixel-pet-companion)
- SQLite (structured data + vector index) + Markdown files (human-readable diary archives) (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, FAISS/ChromaDB, Vosk (ASR), PyAudio (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, Vosk (ASR), SQLite, FAISS (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, Vosk (ASR) (001-pixel-pet-companion)
- SQLite + FTS5 (full-text) + vector embeddings (1536-dim via DashScope text-embedding-v4) + hybrid search (RRF fusion) (004-sqlite-memory-redesign)
- Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2 (002-search-tools-mcp)
- N/A (ephemeral search results, no persistence required) (002-search-tools-mcp)
- Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2, bilibili_api (001-search-tools)

- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller (main)

## Project Structure

```text
src/
tests/
```

## Commands

cd src; pytest; ruff check .

## Code Style

TypeScript 5.x (frontend), Python 3.11+ (backend): Follow standard conventions

## Memory System Architecture (004-sqlite-memory-redesign)

### Overview
SQLite-only memory system with hybrid search (FTS5 keywords + vector similarity).
Replaces FAISS vector database.

### Components

**Storage Layer:**
- `memory_chunks` - Primary storage with text, source_type, embedding BLOB
- `memory_fts` - FTS5 virtual table with trigram tokenizer (CJK support)
- `memory_sessions` - Session grouping with TTL
- `extracted_events` - Structured events from LLM extraction

**Services:**
- `MemoryService` - Core CRUD + hybrid search (BM25 + vector RRF fusion)
- `EmbeddingService` - HTTP API to DashScope text-embedding-v4 (1536-dim)
- `EventExtractionService` - Keyword triggers + LLM-based event extraction
- `ContextService` - Short-term session memory, auto-persists to SQLite

**Integration:**
- AgentExecutor (LangGraph) - Retrieves memories in processing_node, stores in responding_node
- VoiceSessionService - Stores conversations + extracts events after each session
- GuideSearchService - Memory-aware query enhancement and result ranking

### Key Features
- **Hybrid Search**: FTS5 keywords + vector similarity with RRF (Reciprocal Rank Fusion)
- **Graceful Degradation**: Works without sentence-transformers (FTS5-only fallback)
- **Lifecycle**: Immediate (1h) → Short-term (24h) → Long-term (archive)
- **Personalization**: Player preferences/progress injected into search queries
- **Progress Awareness**: Warns if searching content beyond current game progress

## Recent Changes
- 001-search-tools: Added Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2, bilibili_api
- 002-search-tools-mcp: Added Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2
- 001-pixel-pet-companion: Added TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, Vosk (ASR), SQLite, FAISS
- 004-sqlite-memory-redesign: Replaced FAISS with SQLite-only memory system using FTS5 + vector search (text-embedding-v4 via DashScope API)


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
