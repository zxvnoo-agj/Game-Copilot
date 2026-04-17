# Feature Specification: Game-Copilot Pixel Pet Companion

**Feature Branch**: `001-pixel-pet-companion`  
**Created**: 2026-04-04  
**Status**: Draft  
**Input**: User description - PC desktop AI assistant for gamers with pixel pet interaction, local ASR, cloud LLM, dual-layer memory, smart guide search, and game launcher automation

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pixel Pet Voice & Text Interaction (Priority: P1) 🎯 MVP

**Description**: Player presses a hotkey or clicks the pixel pet to activate voice interaction, speaks a command or question, and receives an immediate voice/text response from the pet without leaving the game. Alternatively, player can switch to text input mode via the pet's context menu and type commands/questions directly.

**Why this priority**: This is the core value proposition - hands-free AI interaction while gaming, with text input fallback for quiet environments or when voice is inconvenient. It delivers standalone value as an MVP even without other features like game automation or guide search.

**Independent Test**: Can be fully tested by pressing hotkey → speaking → verifying pet responds appropriately with voice/text within 3 seconds. Or by switching to text mode → typing → verifying pet responds appropriately. Delivers immediate companionship value.

**Acceptance Scenarios**:

1. **Given** pet is idle on desktop, **When** player presses voice hotkey, **Then** pet enters listening state with visual indicator
2. **Given** pet is listening, **When** player speaks a command, **Then** pet processes and responds within 3 seconds
3. **Given** pet is responding, **When** response completes, **Then** pet returns to idle state and remains visible
4. **Given** pet is in voice mode, **When** player right-clicks pet and selects "Switch to Text Input", **Then** pet displays a text input field
5. **Given** text input field is visible, **When** player types and presses Enter, **Then** pet processes the text and responds
6. **Given** pet is in text mode, **When** player right-clicks pet and selects "Switch to Voice Input", **Then** text input field closes and voice mode is restored

---

### User Story 2 - Dual-Layer Memory System (Priority: P2)

**Description**: The pet remembers current conversation context (short-term) and automatically generates daily diary entries saved as Markdown files (long-term). Player can reference past conversations and the pet recalls player preferences across sessions.

**Why this priority**: Memory enables personalized companionship and emotional connection. Can be developed after core voice interaction but before advanced features. Works independently as a value-add to Story 1.

**Independent Test**: Can be fully tested by having a conversation → closing app → reopening next day → verifying pet references previous conversation and diary MD file exists.

**Acceptance Scenarios**:

1. **Given** player talks to pet about favorite game, **When** conversation ends, **Then** context is retained for follow-up questions within same session
2. **Given** player closes app at end of day, **When** app generates daily diary, **Then** MD file is saved with date and conversation summary
3. **Given** player opens app next day, **When** player greets pet, **Then** pet references yesterday's activity from diary

---

### User Story 3 - Smart Guide Search (Priority: P3)

**Description**: Player asks pet for game help (e.g., "How do I defeat this boss?"), pet searches Bilibili/NGA/Zhihu for guides, summarizes key points, and displays video on secondary screen or shows QR code for mobile viewing on single-screen setup.

**Why this priority**: Enhances gameplay experience but requires core interaction (Story 1) and memory (Story 2) to be effective. Can be demonstrated independently once Stories 1-2 are complete.

**Independent Test**: Can be fully tested by asking guide question → verifying search results appear → verifying video displays on secondary screen or QR code appears on primary screen.

**Acceptance Scenarios**:

1. **Given** player asks for boss strategy, **When** pet searches guides, **Then** summary appears within 10 seconds with key tactics
2. **Given** player has secondary monitor, **When** pet finds video guide, **Then** video opens fullscreen on secondary monitor
3. **Given** player has single monitor, **When** pet finds video guide, **Then** QR code appears next to pet for mobile scanning

---

### User Story 4 - Game Launcher Automation (Priority: P4)

**Description**: Player configures launch chains (e.g., "accelerator → Steam → Cyberpunk 2077 → performance script") and triggers them via voice command. Pet automatically executes the sequence and confirms completion.

**Why this priority**: Convenience feature that builds on top of voice interaction. Lower priority than core companionship features but provides tangible workflow automation value.

**Independent Test**: Can be fully tested by configuring a launch chain → speaking trigger phrase → verifying all applications launch in correct sequence.

**Acceptance Scenarios**:

1. **Given** launch chain is configured, **When** player says "启动 2077", **Then** accelerator, Steam, and game launch in sequence
2. **Given** game is launching, **When** performance script runs, **Then** script completes before game becomes playable
3. **Given** launch fails at step 2, **When** error occurs, **Then** pet notifies player and offers retry option

---

### User Story 5 - Multi-Modal Vision (Optional) (Priority: P5)

**Description**: Player optionally configures multi-modal API key. When enabled, pet can analyze game screenshots (equipment, environment, error dialogs) and proactively provide commentary or suggestions based on visual content.

**Why this priority**: Advanced feature requiring external API configuration. Lowest priority as it depends on all core features and adds optional complexity. Can be skipped entirely if player prefers not to use cloud vision APIs.

**Independent Test**: Can be fully tested by enabling vision → capturing game screenshot → verifying pet provides relevant commentary about visual content.

**Acceptance Scenarios**:

1. **Given** vision is enabled with API key, **When** player triggers screenshot analysis, **Then** pet describes visible game elements
2. **Given** error dialog appears in game, **When** vision is active, **Then** pet proactively suggests solution based on dialog content
3. **Given** vision is disabled, **When** player takes no action, **Then** no screenshots are captured or sent externally

---

### Edge Cases

- What happens when microphone is not available or permissions denied? → Pet displays error and offers text input alternative
- How does system handle network disconnection during LLM call? → Pet notifies player, retries with exponential backoff, offers to queue request
- What happens when secondary screen is disconnected after video was sent? → Video redirects to primary screen with QR code fallback
- How does pet handle conflicting voice commands? → Pet requests clarification ("Did you mean A or B?")
- What happens when game launcher path is invalid? → Pet notifies player and offers to reconfigure launch chain
- How does system handle very long conversations? → Short-term memory limited to last 50 exchanges; older context moved to long-term diary
- What happens when text input is empty and player presses Enter? → Pet ignores input, keeps text field open
- How does player switch between voice and text input modes? → Right-click pet to open context menu, select input mode toggle

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST display pixel pet as floating window on desktop (always-on-top, click-through optional)
- **FR-002**: System MUST support voice activation via configurable hotkey (global, works when app not focused)
- **FR-003**: System MUST support pet click interaction to activate voice input
- **FR-004**: System MUST convert speech to text using local ASR model (no cloud dependency for voice recognition)
- **FR-005**: System MUST send transcribed text to cloud LLM for intent understanding and response generation
- **FR-006**: System MUST display pet responses as text overlay and optional text-to-speech audio
- **FR-007**: System MUST retain current conversation context for follow-up questions (short-term memory)
- **FR-008**: System MUST automatically generate daily diary summary in Markdown format at end of session
- **FR-009**: System MUST save all diary entries to local folder with date-based filenames
- **FR-010**: System MUST retrieve historical diary entries when player references past events (long-term memory)
- **FR-011**: System MUST search Bilibili, NGA, and Zhihu for game guides when player asks for help
- **FR-012**: System MUST summarize guide search results into concise key points
- **FR-013**: System MUST detect secondary monitor presence automatically
- **FR-014**: System MUST display video guides on secondary monitor when available
- **FR-015**: System MUST generate QR code for mobile viewing when single monitor detected
- **FR-016**: System MUST allow players to configure custom game launch chains
- **FR-017**: System MUST execute launch chains in correct sequence via voice trigger
- **FR-018**: System MUST support optional multi-modal vision with user-provided API key
- **FR-019**: System MUST capture game screenshots for vision analysis only when explicitly enabled
- **FR-020**: System MUST store all configuration files and memory data locally (no central server)
- **FR-021**: System MUST allow players to configure LLM provider, API key, and model name via settings dialog accessible from pet click menu
- **FR-022**: System MUST persist LLM configuration (provider, API key, model) to local database
- **FR-023**: System MUST load saved LLM configuration on application startup
- **FR-024**: System MUST mask API key display in settings dialog (show only last 4 characters)
- **FR-025**: System MUST validate LLM configuration before saving (non-empty API key and model)
- **FR-026**: System MUST support text input mode as alternative to voice input, switchable via pet context menu
- **FR-027**: System MUST display text input field when text mode is active, positioned near the pet
- **FR-028**: System MUST send typed text to LLM for processing and display response as text overlay
- **FR-029**: System MUST remember last used input mode (voice or text) across sessions

---

### Key Entities

- **PixelPet**: Virtual companion avatar with visual states (idle, listening, speaking, thinking) and interaction methods (click, voice, text input)
- **VoiceSession**: Single voice interaction instance with audio input, transcription, LLM response, and output
- **ConversationContext**: Short-term memory containing current session dialogue history and active topics
- **DailyDiary**: Long-term memory entry with date, conversation summary, notable events, and player preferences extracted
- **GuideSearch**: Search query with sources (Bilibili/NGA/Zhihu), results, summary, and associated video URLs
- **LaunchChain**: Ordered sequence of applications/scripts to execute for game startup with error handling rules
- **UserSettings**: User configuration including LLM provider, API key, model name, hotkeys, and display preferences

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Voice activation to pet response completes within 3 seconds (end-to-end latency)
- **SC-002**: Speech-to-text accuracy achieves 95%+ for clear speech in quiet environment
- **SC-003**: Daily diary generation completes within 30 seconds of session end
- **SC-004**: Guide search returns relevant results within 10 seconds for common game queries
- **SC-005**: Game launch chain executes all steps successfully in 95% of attempts
- **SC-006**: Pet visual state updates within 100ms of state change (idle → listening → speaking)
- **SC-007**: Memory retrieval returns relevant historical context within 2 seconds
- **SC-008**: QR code generation and display completes within 1 second of video detection on single-screen setup
- **SC-009**: System operates with less than 500MB memory footprint during normal operation
- **SC-010**: 90% of users successfully complete voice interaction on first attempt without retry

---

## Assumptions

- Player has microphone available (built-in or external) for voice input
- Player has stable internet connectivity for cloud LLM and guide search functionality
- Windows 10/11 is the primary target platform (PC desktop application)
- Player grants necessary permissions (microphone, file system, application launch)
- Local ASR model is lightweight enough to run without significant performance impact on gaming
- Cloud LLM API costs are acceptable for expected usage patterns (player may need to provide own API key)
- Secondary monitor detection uses standard Windows display APIs
- Game launch chains assume games are installed at known paths or accessible via platforms (Steam, Epic, etc.)
- Vision feature requires player to provide their own multi-modal API key (e.g., GPT-4V, Claude Vision)
- All data stored locally in player-accessible folder structure (no hidden or system directories)
- Pet rendering uses lightweight graphics (pixel art sprites) to minimize CPU/GPU usage during gaming
- Text-to-speech is optional and can use system default voice or cloud TTS service
