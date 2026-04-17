# Quickstart: Game-Copilot Pixel Pet Companion Development Setup

**Last Updated**: 2026-04-04  
**Prerequisites**: Node.js 18+, Python 3.11+, Rust (for Tauri)

## System Requirements

### Windows 10/11 (Primary Target)

- **Node.js**: 18.x or higher (LTS recommended)
- **Python**: 3.11 or higher (64-bit)
- **Rust**: Latest stable (via rustup)
- **Visual Studio Build Tools**: 2019 or later (for Tauri compilation)
- **Git**: Latest version

---

## Installation Steps

### 1. Clone Repository

```bash
git clone <repository-url>
cd Game-Copilot
```

### 2. Frontend Setup (Tauri + React)

```bash
cd frontend

# Install dependencies
npm install

# Install Tauri CLI (if not already installed)
npm install -g @tauri-apps/cli

# Verify Tauri installation
tauri --version

# Run development server
npm run tauri dev
```

**Expected Output**: Tauri app window opens with React dev tools available.

### 3. Backend Setup (Python + FastAPI + LangChain + MCP + SQLite + Vosk)

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import fastapi, langchain, langgraph, sqlite3, faiss, vosk; print('OK')"

# Install MCP tools
pip install playwright-mcp file-mcp system-mcp clipboard-mcp

# Install vector search dependencies
pip install faiss-cpu sentence-transformers chromadb

# Install Vosk ASR and audio capture
pip install vosk pyaudio

# Verify database setup
python -c "import sqlite3; conn = sqlite3.connect(':memory:'); print('SQLite OK')"
python -c "import faiss; index = faiss.IndexFlatL2(768); print('FAISS OK')"

# Verify Vosk model (auto-downloads on first run)
python -c "from vosk import Model; model = Model(lang='cn'); print('Vosk OK')"

# Run development server
python src/main.py
```

**Expected Output**: FastAPI server starts on `ws://127.0.0.1:8000` (or random port), SQLite database initialized at `backend/data/game_copilot.db`, Vosk model downloaded to `backend/data/vosk-model/`

### 4. MCP Tools Setup

```bash
# Install Playwright browsers (for playwright-mcp)
playwright install

# Verify MCP tools
python -c "from playwright_mcp import PlaywrightMCP; print('OK')"
python -c "from file_mcp import FileMCP; print('OK')"
python -c "from system_mcp import SystemMCP; print('OK')"
```

### 5. Run Both Services (Development)

**Terminal 1 (Backend)**:
```bash
cd backend
.venv\Scripts\activate  # Windows
# or: source .venv/bin/activate  # macOS/Linux
python src/main.py
```

**Terminal 2 (Frontend)**:
```bash
cd frontend
npm run tauri dev
```

---

## Development Workflow

### Voice Interaction Testing

1. App is running (both frontend + backend)
2. Press configured hotkey (default: `Ctrl+Shift+K` on Windows)
3. Pixel pet enters listening state
4. Speak a command or question
5. Verify pet responds with text overlay within 3 seconds

### Memory System Testing

1. Have a conversation with the pet
2. Close the app
3. Verify SQLite database updated at `backend/data/game_copilot.db`
4. Verify FAISS index at `backend/data/index.faiss`
5. Verify diary MD file created in `backend/data/diaries/`
6. Reopen app next day
7. Ask: "我上次说了什么？"
8. Verify pet retrieves context via RAG (FAISS → SQLite → LLM) within 2 seconds

### Guide Search Testing

1. Ask pet: "如何击败女武神？"
2. Verify search results appear within 10 seconds
3. If dual monitor: verify video opens on secondary screen
4. If single monitor: verify QR code appears next to pet

### Game Launcher Testing

1. Configure launch chain in settings
2. Say: "启动 2077"
3. Verify accelerator → Steam → game launch in sequence
4. Verify progress updates in pet overlay

### Debugging

**Frontend (React)**:
- Open DevTools: `Ctrl+Shift+I` (Windows) or `Cmd+Option+I` (macOS)
- Console logs visible in DevTools
- React DevTools for component inspection

**Backend (Python)**:
- Run with verbose logging:
  ```bash
  python src/main.py --log-level debug
  ```
- Logs written to `backend/logs/app.log`

**MCP Tools**:
- Enable MCP debugging:
  ```bash
  set MCP_DEBUG=1  # Windows
  export MCP_DEBUG=1  # macOS/Linux
  python src/main.py
  ```

---

## Testing

### Frontend Tests

```bash
cd frontend

# Run unit tests
npm test

# Run tests in watch mode
npm run test:watch

# Run E2E tests (requires app running)
npm run test:e2e
```

### Backend Tests

```bash
cd backend
.venv\Scripts\activate  # Windows

# Run unit tests
pytest tests/unit/

# Run integration tests (includes MCP tools)
pytest tests/integration/

# Run contract tests (WebSocket + MCP)
pytest tests/contract/

# Run all tests with coverage
pytest --cov=src tests/
```

### MCP Tool Contract Tests

```bash
cd backend
.venv\Scripts\activate

# Test playwright-mcp integration
pytest tests/contract/test_playwright_mcp.py -v

# Test file-mcp integration
pytest tests/contract/test_file_mcp.py -v

# Test system-mcp integration
pytest tests/contract/test_system_mcp.py -v
```

---

## Building for Production

### Backend (PyInstaller)

```bash
cd backend
.venv\Scripts\activate

# Install PyInstaller
pip install pyinstaller

# Build single-file executable
pyinstaller pyinstaller.spec

# Output: backend/dist/main.exe (Windows)
# Output: backend/dist/main (macOS/Linux)
```

### Frontend (Tauri)

```bash
cd frontend

# Build production app
npm run tauri build

# Output: frontend/src-tauri/target/release/Game-Copilot.exe (Windows)
# Output: frontend/src-tauri/target/release/Game-Copilot.app (macOS)
```

### Full Distribution

1. Build backend executable
2. Copy backend executable to frontend resources
3. Build Tauri app (bundles backend)
4. Distribute single installer

---

## Troubleshooting

### Issue: Tauri app fails to start

**Solution**:
```bash
# Verify Rust installation
rustc --version

# Reinstall Tauri CLI
npm uninstall -g @tauri-apps/cli
npm install -g @tauri-apps/cli

# Clean and rebuild
cd frontend/src-tauri
cargo clean
cd ..
npm install
```

### Issue: Backend WebSocket connection refused

**Solution**:
```bash
# Check if port is in use
# Windows:
netstat -ano | findstr :8000
# macOS/Linux:
lsof -i :8000

# Use different port
python src/main.py --port 8001

# Verify firewall not blocking localhost
```

### Issue: MCP tools not available

**Solution**:
```bash
# Verify MCP tool installation
pip list | findstr mcp  # Windows
pip list | grep mcp  # macOS/Linux

# Reinstall MCP tools
pip install --force-reinstall playwright-mcp file-mcp system-mcp clipboard-mcp

# Verify Playwright browsers installed
playwright install
```

### Issue: ASR model not loading

**Solution**:
```bash
# Verify faster-whisper installation
pip show faster-whisper

# Download model manually
python -c "from faster_whisper import WhisperModel; model = WhisperModel('small')"

# Check disk space (models require ~500MB)
```

### Issue: SQLite database corrupted

**Solution**:
```bash
# Backup current database
cp backend/data/game_copilot.db backend/data/game_copilot.db.bak

# Verify database integrity
python -c "import sqlite3; conn = sqlite3.connect('game_copilot.db'); conn.execute('PRAGMA integrity_check'); print('OK')"

# Restore from backup if corrupted
cp backend/data/game_copilot.db.bak backend/data/game_copilot.db
```

### Issue: FAISS index not found

**Solution**:
```bash
# Verify FAISS index exists
ls backend/data/index.faiss

# Rebuild index from SQLite (if missing)
python scripts/rebuild_vector_index.py

# Verify embeddings model
python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('all-MiniLM-L6-v2'); print('OK')"
```

### Issue: Vosk model not found or ASR failing

**Solution**:
```bash
# Verify Vosk installation
pip show vosk

# Check if model directory exists
ls backend/data/vosk-model/

# Re-download Vosk model manually
python -c "from vosk import Model; Model(lang='cn')"

# Verify PyAudio installation
# Windows: pip install pipwin && pipwin install pyaudio
# macOS: brew install portaudio && pip install pyaudio
# Linux: sudo apt-get install python3-pyaudio

# Test Vosk recognition
python scripts/test_vosk_asr.py
```

### Issue: PyAudio installation fails

**Solution**:
- **Windows**: Install pre-built wheel from https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
  ```bash
  pip install path\to\PyAudio‑0.2.14‑cp311‑cp311‑win_amd64.whl
  ```
- **macOS**: Install portaudio via Homebrew first
  ```bash
  brew install portaudio
  pip install pyaudio
  ```
- **Linux**: Install system package
  ```bash
  sudo apt-get install python3-pyaudio
  ```

### Issue: Pet rendering laggy during gaming

**Solution**:
- Reduce overlay opacity in settings
- Lower pet animation frame rate
- Verify hardware acceleration enabled in Tauri config
- Check GPU usage in Task Manager

---

## Project Structure Reference

```
Game-Copilot/
├── frontend/              # Tauri + React application
│   ├── src/              # React source code
│   │   ├── components/   # Pet, overlay, settings
│   │   ├── services/     # WebSocket, audio, hotkey
│   │   └── assets/       # Pet sprites, animations
│   ├── src-tauri/        # Tauri Rust backend
│   ├── package.json
│   └── vite.config.ts
├── backend/              # Python + FastAPI backend
│   ├── src/              # Python source code
│   │   ├── agent/        # LangChain + LangGraph
│   │   ├── mcp/          # MCP tool integrations
│   │   ├── database/     # SQLite + FAISS management
│   │   └── services/     # Voice, memory, guide search
│   ├── tests/            # Test suites
│   ├── data/             # Runtime data
│   │   ├── game_copilot.db    # SQLite database
│   │   ├── index.faiss        # FAISS vector index
│   │   └── diaries/           # Markdown diary exports
│   ├── scripts/          # Utility scripts (rebuild index, etc.)
│   ├── requirements.txt
│   └── pyinstaller.spec
├── mcp-servers/          # MCP tool configurations
│   └── ...
├── specs/                # Feature specifications
│   └── 001-pixel-pet-companion/
│       ├── spec.md
│       ├── plan.md
│       ├── research.md
│       ├── data-model.md
│       └── contracts/
└── .specify/             # Development workflow configuration
```

---

## Next Steps

After setup:
1. Read `specs/001-pixel-pet-companion/spec.md` for feature requirements
2. Read `specs/001-pixel-pet-companion/plan.md` for implementation plan
3. Read `specs/001-pixel-pet-companion/data-model.md` for entity definitions
4. Read `specs/001-pixel-pet-companion/contracts/` for API contracts
5. Run `/speckit.tasks` command to generate task list

---

## Support

For issues:
- Check existing GitHub issues
- Create new issue with:
  - OS version
  - Node.js version
  - Python version
  - Error logs from frontend/backend
  - MCP tool versions
