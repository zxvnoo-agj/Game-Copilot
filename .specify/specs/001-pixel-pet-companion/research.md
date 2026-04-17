# Phase 0 Research: Game-Copilot Pixel Pet Companion

**Date**: 2026-04-04  
**Input**: Technical Context from plan.md

## Research Tasks

### 0. Local Database Strategy (NEW - User feedback incorporation)

**Decision**: SQLite + FAISS (or ChromaDB) hybrid storage

**Rationale**:
- **SQLite**: Structured data (user settings, launch chains, pet state) with ACID guarantees
- **FAISS/ChromaDB**: Vector index for semantic memory retrieval (RAG)
- **Markdown files**: Human-readable diary archives (generated from SQLite + vector summaries)

**Why MD Files Alone Are Insufficient**:
1. **Retrieval Efficiency**: 100s of MD files require linear scan for semantic search
2. **Structured Config**: Launch chains need ACID-compliant storage (not text parsing)
3. **Vector Index**: Embedding-based search requires dedicated vector store

**Integration Pattern**:
```python
# SQLite for structured data
import sqlite3
conn = sqlite3.connect('game_copilot.db')

# FAISS for vector index
import faiss
index = faiss.IndexFlatL2(768)  # 768-dim embeddings

# LangChain integration
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

# Local embeddings (no API call)
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# Store diary summaries
vectorstore = FAISS.from_texts(diary_summaries, embeddings)
results = vectorstore.similarity_search("上次打 Boss 用了什么装备？")
```

**Alternatives Considered**:
- **Pure MD files**: Rejected (slow semantic search, no structured storage)
- **PostgreSQL**: Rejected (requires server, overkill for single-user)
- **ChromaDB**: Viable alternative to FAISS, slightly more features but heavier
- **SQLite-VSS**: SQLite extension for vectors, less mature than FAISS

**Best Practices**:
- Store embeddings in FAISS index file (`index.faiss`)
- Store metadata in SQLite (diary date, session info, etc.)
- Sync MD file generation with SQLite writes (source of truth = SQLite)
- Use local embeddings model (no cloud API for privacy)

---

### 1. Testing Strategy (NEEDS CLARIFICATION resolved)

**Decision**: 
- **Frontend**: Vitest + React Testing Library
- **Backend**: pytest + pytest-asyncio
- **E2E**: Playwright for Tauri apps
- **MCP Tools**: Contract tests for each MCP integration

**Rationale**:
- Vitest is the standard for Vite-based React apps, fast and type-safe
- pytest is the Python standard, integrates well with FastAPI and LangChain
- Playwright supports Tauri E2E testing via Electron-like automation
- MCP tools require contract testing to verify tool interfaces

**Alternatives Considered**:
- Jest: Slower than Vitest, legacy choice
- unittest: Built-in but verbose, less pytest ergonomics
- Cypress: Limited Tauri support

---

### 2. MCP Tool Integration Strategy

**Decision**: Leverage existing MCP tools instead of building custom solutions

**Key MCP Tools**:
- **playwright-mcp**: Browser automation for guide search (Bilibili/NGA/Zhihu)
- **file-mcp**: File system operations for diary storage and config management
- **system-mcp**: OS-level operations for game launcher automation
- **clipboard-mcp**: Clipboard read/write for QR code sharing

**Rationale**:
- Avoids reinventing well-tested automation tools
- MCP protocol provides standardized interface for tool integration
- LangChain has native MCP tool integration support
- Reduces development time and maintenance burden

**Integration Pattern**:
```python
# LangChain + MCP integration example
from langchain_mcp import MCPToolkit
from playwright_mcp import PlaywrightMCP

# Initialize MCP toolkit
playwright_mcp = PlaywrightMCP()
toolkit = MCPToolkit(tools=[playwright_mcp, file_mcp, system_mcp])

# LangGraph Agent with MCP tools
agent = create_langgraph_agent(
    llm=llm,
    tools=toolkit.tools,
    state_schema=AgentState
)
```

**Best Practices**:
- Wrap MCP tools with error handling and retry logic
- Implement timeout limits for MCP operations (prevent hangs)
- Log all MCP tool invocations for debugging
- Provide fallback mechanisms when MCP tools unavailable

**Alternatives Considered**:
- Custom Playwright wrapper: Reinventing existing solution
- Direct subprocess calls: Less standardized, harder to test
- LangChain built-in tools: Limited compared to MCP ecosystem

---

### 3. LangChain 1.0 + LangGraph Architecture

**Decision**: 
- LangChain 1.0 for Agent chains and tool integration
- LangGraph for stateful Agent workflows (multi-turn conversations)
- MCP tools integrated via LangChain MCP toolkit

**Rationale**:
- LangChain 1.0 provides standardized Agent interface with MCP support
- LangGraph enables complex Agent state machines (idle → listening → processing → responding)
- Native integration with MCP protocol reduces custom code

**Agent State Machine (LangGraph)**:
```
┌─────────┐     ┌────────────┐     ┌─────────────┐     ┌──────────────┐
│  Idle   │────▶│ Listening  │────▶│ Processing  │────▶│ Responding   │
└─────────┘     └────────────┘     └─────────────┘     └──────────────┘
     ▲                                                        │
     │                        ┌─────────┐                     │
     └────────────────────────│  Error  │◀────────────────────┘
                              └─────────┘
```

**Key Components**:
- **Agent Executor**: LangChain Agent with MCP tools
- **State Manager**: LangGraph state machine for conversation flow
- **Memory Layer**: Short-term (conversation context) + Long-term (MD diary retrieval)
- **Tool Router**: Routes intents to appropriate MCP tools

**Best Practices**:
- Separate Agent logic from WebSocket transport layer
- Use Pydantic models for all state schemas
- Implement conversation context window management
- Cache frequently accessed long-term memory entries

**Alternatives Considered**:
- Pure LangChain without LangGraph: Insufficient for stateful workflows
- Custom state machine: Reinventing LangGraph capabilities
- AutoGen: Less mature, LangChain has better MCP ecosystem

---

### 4. Local ASR Integration (Vosk)

**Decision**: Vosk for lightweight offline speech-to-text (no cloud dependency, minimal setup)

**Rationale**:
- **Lightweight**: Small model sizes (50MB-800MB), low CPU/memory usage during gaming
- **Offline**: No cloud API required, works without internet
- **Multi-language**: Supports Chinese, English, and 15+ other languages
- **Streaming**: Real-time transcription with low latency (<200ms)
- **User Preference**: Aligns with user request for minimal configuration (only LLM API key needed)

**Vosk Models**:
- **vosk-model-small-cn**: ~50MB, good for commands, fast
- **vosk-model-cn**: ~800MB, higher accuracy for conversations
- **Recommended**: Start with `vosk-model-small-cn` for gaming context

**Integration Pattern**:
```python
from vosk import Model, KaldiRecognizer
import pyaudio

# Load model (download once, cache locally)
model = Model(lang="cn")  # or Model("path/to/vosk-model-small-cn")

# Audio capture setup
audio = pyaudio.PyAudio()
stream = audio.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True)

# Real-time recognition
rec = KaldiRecognizer(model, 16000)
while True:
    data = stream.read(4000)
    if rec.AcceptWaveform(data):
        result = rec.Result()  # JSON with transcription
        print(result)
```

**Best Practices**:
- Download model on first app launch (auto-download from Vosk repo)
- Cache model in `backend/data/vosk-model/` directory
- Use streaming recognition for real-time feedback
- Run ASR in separate thread to avoid blocking UI
- Implement VAD (Voice Activity Detection) to trigger transcription

**Alternatives Considered**:
- **Faster Whisper**: More accurate but heavier (~2GB model), slower inference
- **VibeVoice**: Gaming-optimized but less mature, unclear maintenance
- **Whisper.cpp**: Good but requires C++ integration complexity

**Why Vosk Wins**: Lightest weight, simplest setup (user only configures LLM API key), proven stability, active maintenance.

---

### 5. Cloud LLM Provider Strategy

**Decision**: User-provided API key for cloud LLM (flexible provider choice)

**Supported Providers**:
- **OpenAI (GPT-4o)**: Best overall, expensive
- **Anthropic (Claude 3.5)**: Excellent reasoning, good for companionship
- **DeepSeek**: Cost-effective Chinese LLM, good for game guides
- **Local LLM (Optional)**: Ollama for privacy-focused users

**Integration Pattern** (LangChain):
```python
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

# User selects provider in settings
if provider == "openai":
    llm = ChatOpenAI(api_key=user_api_key, model="gpt-4o")
elif provider == "anthropic":
    llm = ChatAnthropic(api_key=user_api_key, model="claude-3-5-sonnet")
```

**Best Practices**:
- Never hardcode API keys (user provides via settings)
- Implement rate limiting and cost tracking
- Cache common responses to reduce API calls
- Provide fallback to cheaper model if primary unavailable

---

### 6. Multi-Monitor Detection & Video Output

**Decision**: Use Windows display APIs for monitor detection

**Implementation Approach**:
- **Python**: `screeninfo` or `win32api` for monitor detection
- **Video Output**: 
  - Secondary monitor: Open borderless fullscreen window on target display
  - Single monitor: Generate QR code with video URL

**Integration Pattern**:
```python
import screeninfo

def get_monitors():
    monitors = screeninfo.get_monitors()
    return monitors  # List of monitor objects with x, y, width, height

def is_dual_monitor():
    return len(get_monitors()) > 1
```

**QR Code Generation**:
```python
import qrcode

def generate_qr(url):
    qr = qrcode.make(url)
    qr.save("temp_qr.png")
    # Display in pet overlay
```

**Best Practices**:
- Cache monitor configuration (don't detect on every request)
- Allow user to select target monitor in settings
- Handle monitor disconnect/reconnect gracefully
- QR code should include expiry time for security

---

### 7. Game Launcher Automation

**Decision**: Use system-mcp for process management and app launching

**Implementation Pattern**:
```python
# Launch chain configuration
launch_chain = {
    "name": "Cyberpunk 2077",
    "steps": [
        {"type": "app", "path": "accelerator.exe", "wait": 5},
        {"type": "app", "path": "Steam.exe", "wait": 10},
        {"type": "steam", "app_id": "1091500"},  # Cyberpunk 2077
        {"type": "script", "path": "performance_optimize.ps1"}
    ]
}

# Execute via system-mcp
from system_mcp import launch_app, run_script

for step in launch_chain["steps"]:
    if step["type"] == "app":
        launch_app(step["path"])
        time.sleep(step["wait"])
    elif step["type"] == "script":
        run_script(step["path"])
```

**Best Practices**:
- Validate all paths before execution
- Implement rollback on failure (close already-opened apps)
- Provide progress feedback to pet overlay
- Support Steam, Epic, GOG platforms out of box

---

## Summary of Resolved Clarifications

| Item | Decision |
|------|----------|
| **Database** | **SQLite (structured) + FAISS (vector index)** - see Complexity Tracking |
| **Local ASR** | **Vosk** (lightweight, offline, Chinese/English, streaming) |
| Testing Framework | Vitest (frontend), pytest (backend), Playwright (E2E) |
| MCP Tools | playwright-mcp, file-mcp, system-mcp, clipboard-mcp |
| Agent Framework | LangChain 1.0 + LangGraph for stateful workflows |
| Cloud LLM | User-provided API key (OpenAI/Anthropic/DeepSeek) |
| Multi-Monitor | screeninfo library + QR code fallback |
| Game Launcher | system-mcp with platform support (Steam/Epic/GOG) |

## Next Steps (Phase 1)

1. Define data models: AgentState, VoiceSession, ConversationContext, DailyDiary, GuideSearch, LaunchChain
2. Define WebSocket contract schemas (frontend ↔ backend)
3. Define MCP tool contracts (Agent ↔ MCP tools)
4. Create quickstart.md for development setup
5. Update agent context with technology stack
