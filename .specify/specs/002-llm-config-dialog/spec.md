# Feature Specification: LLM Config Dialog

**Feature Branch**: `002-llm-config-dialog`  
**Created**: 2026-04-05  
**Status**: Draft  
**Input**: User description: "settings_service.py中的用户设置表中我没有看到大模型名称的参数，只有提供商和api key，没有模型名称，需要修改。用户点击宠物时，出现选择栏，宠物右侧出现，包括修改配置选项，点击出现弹窗，引导用户填写提供商以及api-key和模型选择，选择保存即可将配置保存进数据库，下次启动直接加载该配置。如果已有配置，用户打开了配置弹窗，弹窗中应当加载已有的配置。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure LLM Provider (Priority: P1)

User clicks on the pet companion and opens a configuration panel to set up their LLM provider, API key, and model selection. The system saves these settings to the database and loads them automatically on subsequent launches.

**Why this priority**: Without LLM configuration, the voice session and AI features cannot function. This is the foundational setup step.

**Independent Test**: Can be fully tested by opening the config dialog, entering provider details, saving, restarting the app, and verifying settings persist.

**Acceptance Scenarios**:

1. **Given** no LLM configuration exists, **When** user clicks the pet and opens config, **Then** an empty form with provider, API key, and model fields is displayed
2. **Given** user fills in provider, API key, and model, **When** user clicks Save, **Then** settings are persisted to database and a success confirmation is shown
3. **Given** LLM configuration already exists, **When** user opens the config dialog, **Then** existing provider, API key (masked), and model values are pre-populated in the form

---

### User Story 2 - Quick Access Config Panel (Priority: P2)

User can access the configuration panel directly from the pet UI without navigating through menus. The panel appears as a dropdown or popup next to the pet.

**Why this priority**: Provides convenient access to settings without disrupting the user's workflow.

**Independent Test**: Can be fully tested by clicking the pet and verifying the config panel appears in the correct position.

**Acceptance Scenarios**:

1. **Given** pet is visible on screen, **When** user clicks the pet, **Then** a small action menu appears to the right of the pet with a "Settings" option
2. **Given** action menu is visible, **When** user clicks "Settings", **Then** the configuration dialog opens

---

### User Story 3 - Validate and Handle Config Errors (Priority: P3)

System validates user input before saving and provides clear error messages for invalid configurations.

**Why this priority**: Prevents broken configurations that would cause runtime failures.

**Independent Test**: Can be tested by entering invalid data and verifying error messages appear.

**Acceptance Scenarios**:

1. **Given** user leaves API key field empty, **When** user clicks Save, **Then** an error message indicates the API key is required
2. **Given** user selects a provider but no model, **When** user clicks Save, **Then** an error message indicates a model must be selected
3. **Given** user enters an invalid API key format, **When** user clicks Save, **Then** an error message indicates the format is invalid

---

### Edge Cases

- What happens when the database is unavailable during save? System shows an error and retains unsaved data in the form.
- How does the system handle API key changes mid-session? New API key takes effect on next voice session; current session continues with old config.
- What if the user closes the dialog without saving? All unsaved changes are discarded; previous settings remain active.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST store LLM model name in the user settings database table alongside provider and API key
- **FR-002**: System MUST display a configuration dialog with fields for LLM provider selection, API key input, and model name input
- **FR-003**: Users MUST be able to open the configuration dialog by clicking the pet companion
- **FR-004**: System MUST pre-populate the configuration dialog with existing settings when they are available
- **FR-005**: System MUST mask the API key field in the dialog for security (showing only last 4 characters)
- **FR-006**: System MUST validate that API key and model fields are not empty before saving
- **FR-007**: System MUST persist settings to the SQLite database on save
- **FR-008**: System MUST load saved LLM settings on application startup
- **FR-009**: System MUST support at least the following LLM providers: OpenAI, DashScope (Alibaba), DeepSeek, Anthropic, Ollama
- **FR-010**: System MUST display a confirmation message upon successful save

### Key Entities

- **UserSettings**: User configuration record containing LLM provider type, API key (encrypted), model name, and other application preferences
- **LLMProvider**: Enum or selection of supported LLM service providers (OpenAI, DashScope, DeepSeek, Anthropic, Ollama)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can configure LLM provider, API key, and model in under 30 seconds
- **SC-002**: 100% of saved configurations persist across application restarts
- **SC-003**: Users can successfully open and view existing configuration in under 2 seconds
- **SC-004**: Invalid input is caught and displayed to users before any database write occurs

## Assumptions

- Users have a valid API key from their chosen LLM provider before configuring
- The pet UI already exists and is clickable; we are adding a config action to it
- SQLite database schema can be modified to add a new column for model name
- The backend voice session service will use the configured LLM provider and model for generating responses
- API keys are stored in plaintext in the database for MVP (encryption can be added later)
