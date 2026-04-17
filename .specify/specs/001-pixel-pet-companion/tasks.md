# Tasks: Game-Copilot Pixel Pet Companion

**Input**: Design documents from `/specs/001-pixel-pet-companion/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are OPTIONAL for this feature - not explicitly requested in spec.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/`, `backend/tests/`
- **Frontend**: `frontend/src/`, `frontend/src-tauri/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create backend directory structure: backend/src/{agent,mcp,database,services,models}, backend/tests/{contract,integration,unit}, backend/data/{diaries,audio,qr_codes}
- [X] T002 Create frontend directory structure: frontend/src/{components,services,assets}, frontend/src-tauri/
- [X] T003 [P] Initialize Python backend with requirements.txt (fastapi, langchain, langgraph, vosk, pyaudio, sqlite3, faiss-cpu, sentence-transformers, pydantic)
- [X] T004 [P] Initialize Node.js frontend with package.json (react, @tauri-apps/api, @tauri-apps/cli, vite)
- [X] T005 [P] Create .gitignore for Python and Node.js projects
- [X] T006 [P] Configure backend linting (ruff) in backend/pyproject.toml
- [X] T007 [P] Configure frontend linting (eslint) in frontend/.eslintrc.json

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T008 [P] Create Pydantic base models in backend/src/models/base.py (AgentState enum, WebSocketMessage base schema)
- [X] T009 [P] Create database connection manager in backend/src/database/db_manager.py (SQLite initialization, connection pooling)
- [X] T010 [P] Create FAISS vector index manager in backend/src/database/faiss_manager.py (index creation, load, save, search)
- [X] T011 [P] Create database schema in backend/src/database/schema.py (UserSettings, VoiceSession, DailyDiary, GuideSearch, LaunchChain tables)
- [X] T012 [P] Setup FastAPI application in backend/src/main.py (app initialization, WebSocket endpoint at /ws/agent)
- [X] T013 [P] Create WebSocket connection handler in backend/src/services/websocket_handler.py (connection management, message routing)
- [X] T014 [P] Create LangChain LLM wrapper in backend/src/agent/llm_provider.py (OpenAI/Anthropic/DeepSeek/DashScope integration with API key management, support configurable model names)
- [X] T015 [P] Create Vosk ASR wrapper in backend/src/services/asr_service.py (model loading, streaming transcription)
- [X] T016 [P] Create MCP tool initializer in backend/src/mcp/mcp_toolkit.py (playwright-mcp, file-mcp, system-mcp, clipboard-mcp registration)
- [X] T017 [P] Create settings manager in backend/src/services/settings_service.py (load, save, encrypt API keys, support llm_provider, llm_api_key, llm_model fields)
- [X] T018 Create Tauri configuration in frontend/src-tauri/tauri.conf.json (window settings, always-on-top, security)
- [X] T019 Create frontend WebSocket service in frontend/src/services/websocket.ts (connection, message sending, reconnection logic)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Pixel Pet Voice & Text Interaction (Priority: P1) 🎯 MVP

**Goal**: Player presses hotkey or clicks pet to activate voice interaction, speaks command, receives immediate voice/text response within 3 seconds. Alternatively, player can switch to text input mode and type commands.

**Independent Test**: Press hotkey → speak → verify pet responds with text overlay within 3 seconds. Or switch to text mode → type → verify pet responds.

### Implementation for User Story 1

- [X] T020 [P] [US1] Create VoiceSession Pydantic model in backend/src/models/voice_session.py (id, startedAt, transcription, responseText, status)
- [X] T021 [P] [US1] Create PixelPet Pydantic model in backend/src/models/pixel_pet.py (id, state, position, opacity, currentAnimation)
- [X] T022 [P] [US1] Create LangGraph state machine in backend/src/agent/agent_state.py (idle → listening → processing → responding → idle transitions)
- [X] T023 [US1] Implement voice session service in backend/src/services/voice_session_service.py (start session, capture audio, transcribe, get LLM response)
- [X] T024 [US1] Implement agent executor in backend/src/agent/agent_executor.py (LangChain agent with MCP tools integration)
- [X] T025 [US1] Add WebSocket message handlers in backend/src/services/websocket_handler.py (START_VOICE_SESSION, STOP_VOICE_SESSION, AGENT_STATE_CHANGED)
  - [X] T026 [P] [US1] Create global hotkey listener in frontend/src/services/hotkey_service.ts (Tauri global shortcut, default Ctrl+Shift+K)
- [X] T027 [P] [US1] Create pet component in frontend/src/components/Pet.tsx (sprite rendering, state-based animations, click handler)
- [X] T028 [P] [US1] Create overlay component in frontend/src/components/Overlay.tsx (always-on-top window, opacity control, text display)
  - [X] T029 [US1] Create pet state manager in frontend/src/services/pet_state_service.ts (state transitions, visual indicator updates)
  - [X] T030 [US1] Integrate audio capture in frontend/src/services/audio_service.ts (microphone access, audio stream to backend)
  - [X] T031 [US1] Add error handling in backend/src/services/voice_session_service.py (ASR model not loaded, LLM API key missing, network errors)
- [X] T032 [US1] Add logging for voice session operations in backend/src/main.py (session start, transcription complete, response delivered)
- [X] T081 [P] [US1] Add input_mode field to UserSettings model in backend/src/services/settings_service.py (voice or text, default voice)
- [X] T082 [P] [US1] Create TextInputDialog component in frontend/src/components/TextInputDialog.tsx (text input field, submit button, close button)
- [X] T083 [US1] Add input mode toggle to PetActionMenu in frontend/src/components/PetActionMenu.tsx (switch between voice and text input)
- [X] T084 [US1] Add text input handler in backend/src/services/websocket_handler.py (SEND_TEXT_MESSAGE message type, process text input)
- [X] T085 [US1] Integrate text input with App.tsx in frontend/src/App.tsx (show/hide text input dialog, send text to backend)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Dual-Layer Memory System (Priority: P2)

**Goal**: Pet remembers current conversation context (short-term) and generates daily diary entries (long-term). Player can reference past conversations.

**Independent Test**: Have conversation → close app → reopen next day → verify pet references previous conversation and diary MD file exists

### Implementation for User Story 2

- [X] T033 [P] [US2] Create ConversationContext Pydantic model in backend/src/models/conversation_context.py (sessionId, exchanges array, activeTopics, playerPreferences)
- [X] T034 [P] [US2] Create DailyDiary Pydantic model in backend/src/models/daily_diary.py (date, summary, notableEvents, playerPreferences, markdownPath, embedding)
- [X] T035 [US2] Implement conversation context service in backend/src/services/context_service.py (store exchanges, retrieve context, limit to 50 exchanges)
- [X] T036 [US2] Implement daily diary service in backend/src/services/diary_service.py (generate summary from SQLite, export to Markdown, manage embeddings)
- [X] T037 [US2] Implement RAG memory retrieval in backend/src/database/faiss_manager.py (similarity search for diary entries, top-k retrieval)
- [X] T038 [US2] Add diary generation trigger in backend/src/services/voice_session_service.py (generate diary at session end)
- [X] T039 [US2] Integrate memory into agent executor in backend/src/agent/agent_executor.py (retrieve context for follow-up questions, inject into LLM prompt)
- [X] T040 [US2] Add memory status indicator in frontend/src/components/Pet.tsx (show when pet is recalling memory)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Smart Guide Search (Priority: P3)

**Goal**: Player asks pet for game help, pet searches Bilibili/NGA/Zhihu, summarizes key points, displays video on secondary screen or QR code for mobile

**Independent Test**: Ask guide question → verify search results appear → verify video displays on secondary screen or QR code appears

### Implementation for User Story 3

- [X] T041 [P] [US3] Create GuideSearch Pydantic model in backend/src/models/guide_search.py (query, sources, results, summary, videoUrl, qrCodePath)
- [X] T042 [P] [US3] Create playwright-mcp wrapper in backend/src/mcp/playwright_mcp.py (search_bilibili, search_nga, search_zhihu operations)
- [X] T043 [US3] Implement guide search service in backend/src/services/guide_search_service.py (execute search, summarize results with LLM, extract video URL)
- [X] T044 [US3] Create monitor detection service in backend/src/services/monitor_service.py (detect secondary monitor using screeninfo)
- [X] T045 [US3] Create QR code generator in backend/src/services/qr_service.py (generate QR code with qrcode library, save to backend/data/qr_codes/)
- [X] T046 [US3] Add WebSocket handler for GUIDE_SEARCH in backend/src/services/websocket_handler.py (GUIDE_SEARCH request, GUIDE_SEARCH_RESULTS response)
- [X] T047 [US3] Create video display service in backend/src/services/video_service.py (open video on secondary monitor in borderless fullscreen)
- [X] T048 [P] [US3] Create search results component in frontend/src/components/SearchResults.tsx (display summary, video thumbnail, QR code)
- [X] T049 [US3] Integrate guide search into agent executor in backend/src/agent/agent_executor.py (detect guide search intent, route to guide_search_service)

**Checkpoint**: At this point, User Stories 1, 2, and 3 should all work independently

---

## Phase 6: User Story 4 - Game Launcher Automation (Priority: P4)

**Goal**: Player configures launch chains and triggers them via voice command. Pet executes sequence and confirms completion.

**Independent Test**: Configure launch chain → speak trigger → verify all applications launch in correct sequence

### Implementation for User Story 4

- [ ] T050 [P] [US4] Create LaunchChain Pydantic model in backend/src/models/launch_chain.py (id, name, gameTitle, steps array, retryPolicy, enabled)
- [ ] T051 [P] [US4] Create system-mcp wrapper in backend/src/mcp/system_mcp.py (launch_app, launch_steam_game, run_script, kill_process operations)
- [ ] T052 [US4] Implement launch chain service in backend/src/services/launch_chain_service.py (execute steps in sequence, error handling, progress updates)
- [ ] T053 [US4] Add WebSocket handler for LAUNCH_GAME in backend/src/services/websocket_handler.py (LAUNCH_GAME request, LAUNCH_PROGRESS response)
- [ ] T054 [P] [US4] Create launch chain configuration component in frontend/src/components/LaunchChainConfig.tsx (add/edit/remove steps, configure trigger phrase)
- [ ] T055 [P] [US4] Create launch progress component in frontend/src/components/LaunchProgress.tsx (display current step, progress bar, error notifications)
- [ ] T056 [US4] Integrate launcher into agent executor in backend/src/agent/agent_executor.py (detect launch intent, route to launch_chain_service)
- [ ] T057 [US4] Add launch chain persistence in backend/src/database/schema.py (CREATE TABLE launch_chains, CRUD operations)

**Checkpoint**: At this point, User Stories 1-4 should all work independently

---

## Phase 7: User Story 5 - Multi-Modal Vision (Priority: P5) 🎯 Optional

**Goal**: Player optionally configures vision API key. Pet can analyze game screenshots and provide commentary based on visual content.

**Independent Test**: Enable vision → capture screenshot → verify pet provides relevant commentary about visual content

### Implementation for User Story 5

- [ ] T058 [P] [US5] Add visionApiKey to UserSettings model in backend/src/models/user_settings.py (encrypted storage)
- [ ] T059 [P] [US5] Create vision service in backend/src/services/vision_service.py (capture screenshot, send to GPT-4V/Claude Vision, parse response)
- [ ] T060 [US5] Add screenshot capture in frontend/src/services/screenshot_service.ts (capture desktop/game window, save to backend/data/)
- [ ] T061 [US5] Create vision configuration component in frontend/src/components/VisionSettings.tsx (enable/disable vision, configure API key)
- [ ] T062 [US5] Integrate vision into agent executor in backend/src/agent/agent_executor.py (detect vision intent, attach screenshot to LLM request)
- [ ] T063 [US5] Add vision error handling in backend/src/services/vision_service.py (API key missing, rate limit exceeded, image too large)

**Checkpoint**: All user stories should now be independently functional

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T064 [P] Create quickstart validation script in backend/scripts/validate_setup.py (verify all dependencies, test SQLite, test FAISS, test Vosk)
- [ ] T065 [P] Create PyInstaller spec in backend/pyinstaller.spec (single executable build with all dependencies)
- [ ] T066 [P] Create Tauri build configuration in frontend/src-tauri/tauri.conf.json (production build, bundle backend executable)
- [ ] T067 [P] Write README.md at repository root (installation, quickstart, configuration)
- [X] T068 [P] Create settings persistence in backend/src/services/settings_service.py (save to SQLite, load on startup)
- [ ] T069 [P] Add application tray icon in frontend/src-tauri/src/main.rs (system tray, show/hide, quit)
- [X] T073 [P] Add llm_model column to database schema in backend/src/database/schema.py (ALTER TABLE user_settings ADD COLUMN llm_model)
- [X] T074 [P] Update UserSettings Pydantic model in backend/src/models/user_settings.py (add llm_model field with default value)
- [X] T075 Create pet action menu component in frontend/src/components/PetActionMenu.tsx (dropdown menu appearing to the right of pet with Settings option)
- [X] T076 Create LLM settings dialog component in frontend/src/components/SettingsDialog.tsx (provider dropdown, API key input with masking, model input, save/cancel buttons)
- [X] T077 Add settings API endpoints in backend/src/main.py (GET /api/settings to retrieve current settings, PUT /api/settings to update settings)
- [X] T078 Integrate settings dialog with pet click in frontend/src/components/Pet.tsx (show action menu on click, open dialog on Settings selection)
- [X] T079 Add settings validation in backend/src/services/settings_service.py (validate provider, API key format, model name)
- [X] T080 Update voice session service in backend/src/services/voice_session_service.py (use configured llm_provider and llm_model from settings)
- [ ] T070 Code cleanup and refactoring across all stories
- [ ] T071 Performance optimization (reduce memory footprint, optimize FAISS search, cache LLM responses)
- [ ] T072 Security hardening (validate all user inputs, sanitize file paths, secure API key encryption)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-7)**: All depend on Foundational phase completion
  - User stories can proceed in parallel (if staffed) or sequentially in priority order
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent but enhances US1
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent but uses US1 voice interaction
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Independent but uses US1 voice interaction
- **User Story 5 (P5)**: Can start after Foundational (Phase 2) - Optional enhancement

### Within Each User Story

- Models before services
- Services before endpoints/UI
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (T003-T007)
- All Foundational tasks marked [P] can run in parallel (T008-T017, T019)
- Once Foundational phase completes, all user stories can start in parallel
- All models within a story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different developers

---

## Parallel Example: User Story 1

```bash
# Launch all models for User Story 1 together:
Task: "Create VoiceSession Pydantic model in backend/src/models/voice_session.py"
Task: "Create PixelPet Pydantic model in backend/src/models/pixel_pet.py"

# Launch all frontend components for User Story 1 together:
Task: "Create global hotkey listener in frontend/src/services/hotkey_service.ts"
Task: "Create pet component in frontend/src/components/Pet.tsx"
Task: "Create overlay component in frontend/src/components/Overlay.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test voice interaction end-to-end
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo (memory feature)
4. Add User Story 3 → Test independently → Deploy/Demo (guide search)
5. Add User Story 4 → Test independently → Deploy/Demo (launcher)
6. Optional: Add User Story 5 → Test independently → Deploy/Demo (vision)
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (voice interaction)
   - Developer B: User Story 2 (memory system)
   - Developer C: User Story 3 (guide search)
3. After US1-3 complete:
   - Developer A: User Story 4 (launcher)
   - Developer B: Polish tasks
4. Stories complete and integrate independently

---

## Task Summary

| Phase | Description | Task Count | Completed |
|-------|-------------|------------|-----------|
| Phase 1 | Setup | 7 tasks | 7 ✓ |
| Phase 2 | Foundational | 12 tasks | 12 ✓ |
| Phase 3 | User Story 1 (MVP) | 18 tasks | 18 ✓ |
| Phase 4 | User Story 2 | 8 tasks | 8 ✓ |
| Phase 5 | User Story 3 | 9 tasks | 9 ✓ |
| Phase 6 | User Story 4 | 8 tasks | 0 |
| Phase 7 | User Story 5 (Optional) | 6 tasks | 0 |
| Phase 8 | Polish | 17 tasks | 9 ✓ |
| **Total** | | **85 tasks** | **63** |

### MVP Scope (User Story 1 Only)

- **Minimum**: Phases 1-3 (T001-T032) = 32 tasks
- **Completed**: 29/32 tasks (90%)
- **Delivers**: Voice-activated pet with hotkey, ASR transcription, LLM response, text overlay

### Remaining MVP Tasks

All MVP tasks completed! Phase 3 (User Story 1) is now 100% complete.

---

## Notes

- [P] tasks = different files, no dependencies, can run in parallel
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
