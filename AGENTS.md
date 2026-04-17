# Game-Copilot Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-04-06

## Active Technologies
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.) (001-pixel-pet-companion)
- Local file system (Markdown diary, JSON configs, no database) (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, FAISS/ChromaDB (001-pixel-pet-companion)
- SQLite (structured data + vector index) + Markdown files (human-readable diary archives) (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, FAISS/ChromaDB, Vosk (ASR), PyAudio (001-pixel-pet-companion)
- TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, Vosk (ASR), SQLite, FAISS (001-pixel-pet-companion)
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

## Recent Changes
- 001-search-tools: Added Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2, bilibili_api
- 002-search-tools-mcp: Added Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2
- 001-pixel-pet-companion: Added TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, Vosk (ASR), SQLite, FAISS


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
