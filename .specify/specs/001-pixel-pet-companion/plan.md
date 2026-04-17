# Implementation Plan: Game-Copilot Pixel Pet Companion

**Branch**: `001-pixel-pet-companion` | **Date**: 2026-04-04 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-pixel-pet-companion/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

PC desktop AI assistant for gamers featuring a pixel pet companion with voice interaction and text input, dual-layer memory (conversation context + Markdown diary), smart game guide search (Bilibili/NGA/Zhihu), and game launcher automation. Built with Tauri + React frontend, Python + FastAPI backend, local ASR (Vosk), cloud LLM API, and SQLite + FAISS for efficient memory retrieval. Users can switch between voice and text input modes via the pet's context menu.

## Technical Context

**Language/Version**: TypeScript 5.x (frontend), Python 3.11+ (backend)  
**Primary Dependencies**: Tauri, React, FastAPI, LangChain 1.0, LangGraph, Vosk (ASR), SQLite, FAISS  
**Storage**: SQLite (structured data + vector index) + Markdown files (human-readable diary archives)  
**Testing**: pytest (backend), Vitest/Jest (frontend)  
**Target Platform**: Windows 10/11 desktop  
**Project Type**: Desktop application with local backend  
**Performance Goals**: Voice response < 3s, Guide search < 10s, Memory retrieval < 2s, 60fps UI rendering  
**Constraints**: < 500MB memory footprint, Local-only operation, Offline-capable ASR  
**Scale/Scope**: Single-user desktop application, Local file storage, No multi-user concurrency

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Justification |
|-----------|--------|---------------|
| **I. Spec-First** | ✅ Pass | Feature spec complete with 5 user stories, 20 functional requirements, measurable success criteria |
| **II. Test-First** | ✅ Pass | Plan will generate test tasks before implementation tasks; pytest + frontend test framework specified |
| **III. Simplicity** | ⚠️ Conditional | SQLite + FAISS adds complexity but justified for RAG efficiency (50+ conversation exchanges, fast semantic search). Markdown diary keeps long-term storage human-readable. |

**GATE RESULT**: ✅ PASS (Conditional on Complexity Tracking documentation)

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── agent/          # LangChain + LangGraph agent orchestration
│   ├── mcp/            # MCP tool integrations (playwright, file, system, clipboard)
│   ├── database/       # SQLite + FAISS management
│   ├── services/       # Voice session, memory, guide search, launcher
│   ├── models/         # Pydantic data models
│   └── main.py         # FastAPI entry point
├── tests/
│   ├── contract/       # MCP tool contract tests
│   ├── integration/    # Integration tests
│   └── unit/           # Unit tests
├── data/
│   ├── game_copilot.db # SQLite database
│   ├── index.faiss     # FAISS vector index
│   └── diaries/        # Markdown diary exports
├── scripts/            # Utility scripts
├── requirements.txt
└── pyinstaller.spec

frontend/
├── src/
│   ├── components/     # Pet, overlay, settings components
│   ├── services/       # WebSocket, audio, hotkey services
│   └── assets/         # Pet sprites, animations
├── src-tauri/          # Tauri Rust backend
├── package.json
└── vite.config.ts
```

**Structure Decision**: Option 2 (Frontend + Backend separation) selected. Tauri + React frontend for native Windows integration and lightweight UI. Python + FastAPI backend for LangChain ecosystem and MCP tool support.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| SQLite + FAISS database | RAG memory retrieval requires fast semantic search across daily diary entries; pure Markdown file scanning too slow for <2s retrieval goal | Pure Markdown + keyword search rejected: cannot support semantic similarity queries ("that boss we talked about yesterday") efficiently |
| Dual-layer memory architecture | Short-term (conversation context) + Long-term (diary) mirrors human memory; enables both immediate follow-ups and cross-session recall | Single memory store rejected: would require loading entire history for every query, violating <500MB memory constraint |
