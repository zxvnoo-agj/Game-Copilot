<!--
SYNC IMPACT REPORT
==================
Version change: 1.2.0 → 1.3.0 (MINOR - New approved technology 003 added)

Modified Principles:
- **IV. Technology Stack Governance**: Added 003特性相关技术到Approved Technologies

Added Principles:
- None

Added Sections:
- None

Removed Sections:
- None

Templates Status:
- ✅ .specify/templates/plan-template.md - Compatible
- ✅ .specify/templates/spec-template.md - Compatible
- ✅ .specify/templates/tasks-template.md - Compatible

Follow-up TODOs:
- None
-->

# Game-Copilot Constitution

## Core Principles

### I. Spec-First (Single Source of Truth)

All functionality development, modifications, or refactoring MUST begin by updating the requirements specification document (Spec) in `.specify/memory/constitution.md`. AI/developers generate code ONLY after the Spec is updated. Code is the final implementation of the specification; the Spec is the Single Source of Truth.

**Rationale**: Ensures requirements are explicit, reviewable, and traceable before implementation begins.

### II. Test-First (Test-Driven Development)

Tests MUST be written before business logic implementation. AI agents MUST define test boundaries before generating business code. Follow the Red-Green-Refactor cycle: write failing test → implement minimal code to pass → refactor while keeping tests green.

**Rationale**: Ensures code is testable by design and prevents regression.

### III. Simplicity (KISS & YAGNI)

Keep code simple and intuitive. Do not over-engineer. Do not write code for future requirements that are not currently needed. Follow KISS (Keep It Simple, Stupid) and YAGNI (You Aren't Gonna Need It) principles.

**Rationale**: Reduces maintenance burden and technical debt.

### IV. Technology Stack Governance (002, 003)

**UNAUTHORIZED TECHNOLOGIES PROHIBITED**. All technologies, frameworks, libraries, and tools used in the project MUST be explicitly approved and documented. Before introducing any new dependency or technology:

1. **Approval Required**: Obtain explicit approval for new technology introductions
2. **Documentation**: New approved technologies MUST be added to `.specify/memory/constitution.md` under Active Technologies
3. **Justification**: Provide rationale explaining why existing approved technologies cannot satisfy the requirement
4. **Evaluation**: Assess security, maintenance burden, licensing, and team expertise

**Approved Technologies** (as of this amendment):

- **002特性 (Pixel Pet Companion)**: TypeScript 5.x (frontend), Python 3.11+ (backend) + Tauri, React, FastAPI, LangChain 1.0, LangGraph, PyInstaller, MCP tools (playwright-mcp, file-mcp, etc.), SQLite, FAISS/ChromaDB, Vosk (ASR), PyAudio

- **003特性 (Search Tools - 攻略搜索)**: 
  - Python 3.11+ + LangChain 1.0, Playwright (via playwright-mcp or standalone), Pydantic v2
  - **强制要求**: 所有搜索工具必须封装为LangChain的BaseTool类，实现统一的工具接口标准
  - **强制要求**: 搜索工具必须支持异步调用(async/await)模式
  - **强制要求**: 搜索返回结果必须是结构化数据(Pydantic模型)，便于后续处理和展示

**Prohibition**: Using any technology NOT listed in the approved technologies section without prior amendment to this constitution is strictly forbidden.

**Rationale**: Prevents technology sprawl, ensures security compliance, maintains codebase consistency, and reduces onboarding friction. Unvetted technologies introduce unknown risks and maintenance overhead.

## Development Workflow

All feature development MUST follow this sequence:

1. **Spec Update**: Update or create specification in `specs/` directory
2. **Constitution Check**: Verify compliance with all principles before implementation
3. **Test Definition**: Write test cases that define success criteria
4. **Implementation**: Generate code that passes tests and matches spec
5. **Verification**: Run tests and validate against spec

**Rationale**: Enforces Spec-First and Test-First principles in practice.

## Quality Gates

Compliance with this constitution MUST be verified at:

- **Plan Phase**: Constitution Check before Phase 0 research
- **Spec Phase**: User scenarios and acceptance criteria defined
- **Implementation Phase**: Tests written before code, spec referenced during implementation
- **Review Phase**: All PRs MUST verify constitution compliance

Complexity MUST be justified when violating Simplicity principle. Use the Complexity Tracking table in `plan.md` to document violations.

**Rationale**: Ensures principles are enforced throughout development lifecycle.

## Governance

This constitution supersedes all other development practices in this project.

**Amendment Process**:
1. Propose change via PR to `.specify/memory/constitution.md`
2. Document rationale in Sync Impact Report (HTML comment at top)
3. Update version per semantic versioning:
   - MAJOR: Backward-incompatible principle removals or redefinitions
   - MINOR: New principle/section added or materially expanded guidance
   - PATCH: Clarifications, wording, typo fixes
4. Update `LAST_AMENDED_DATE` to current date

**Compliance Review**: All code reviews MUST verify constitution compliance. Complexity violations require explicit justification in `plan.md`. Technology stack violations are treated as critical compliance failures.

**Version**: 1.3.0 | **Ratified**: 2026-04-04 | **Last Amended**: 2026-04-06