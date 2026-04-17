# Game-Copilot Pixel Pet Companion

AI-powered desktop gaming companion featuring a pixel pet with voice interaction, memory system, and game guide search.

## Features

- 🎤 **Voice Interaction**: Press hotkey or click pet to activate voice commands
- 🧠 **Dual-Layer Memory**: Short-term conversation context + long-term Markdown diary
- 🔍 **Smart Guide Search**: Search Bilibili/NGA/Zhihu for game guides
- 🚀 **Game Launcher**: Automated game launch chains via voice commands
- 👁️ **Multi-Modal Vision**: Optional screenshot analysis (GPT-4V/Claude Vision)

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Windows 10/11

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd Game-Copilot
```

2. **Install backend dependencies**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. **Install frontend dependencies**
```bash
cd ../frontend
npm install
```

4. **Run the application**

Terminal 1 (Backend):
```bash
cd backend
.venv\Scripts\activate
uvicorn src.main:app --reload --port 8080
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run tauri dev
```

## Configuration

1. **LLM API Key**: Open settings and enter your OpenAI/Anthropic/DeepSeek API key
2. **Hotkey**: Default is `Ctrl+Shift+K` (configurable in settings)
3. **Pet Appearance**: Choose from available pet skins

## Project Structure

```
Game-Copilot/
├── backend/
│   ├── src/
│   │   ├── agent/          # LangChain + LangGraph agent
│   │   ├── mcp/            # MCP tool integrations
│   │   ├── database/       # SQLite + FAISS storage
│   │   ├── services/       # Business logic services
│   │   ├── models/         # Pydantic data models
│   │   └── main.py         # FastAPI entry point
│   ├── tests/
│   ├── data/               # Database, audio, diaries
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── services/       # WebSocket, audio, hotkey
│   │   └── assets/         # Pet sprites
│   ├── src-tauri/          # Tauri Rust backend
│   └── package.json
└── specs/                  # Feature specifications
```

## Development

### Backend

```bash
cd backend
.venv\Scripts\activate
pytest              # Run tests
ruff check .        # Lint
```

### Frontend

```bash
cd frontend
npm run lint        # Lint
npm run test        # Test
```

## User Stories

### MVP (User Story 1) - Voice Interaction ✅
- [x] Press hotkey → speak → pet responds within 3 seconds
- [x] Text overlay with transcription and response
- [x] Pet state animations (idle, listening, processing, responding)

### User Story 2 - Memory System
- [ ] Conversation context (short-term)
- [ ] Daily Markdown diary (long-term)
- [ ] RAG-based semantic search

### User Story 3 - Guide Search
- [ ] Search Bilibili/NGA/Zhihu
- [ ] AI summary of results
- [ ] Video on secondary monitor or QR code

### User Story 4 - Game Launcher
- [ ] Configure launch chains
- [ ] Voice-triggered execution
- [ ] Progress feedback

### User Story 5 - Vision (Optional)
- [ ] Screenshot capture
- [ ] Vision API analysis
- [ ] Visual commentary

## Technology Stack

- **Frontend**: TypeScript 5.x, React, Tauri
- **Backend**: Python 3.11+, FastAPI, LangChain 1.0, LangGraph
- **Storage**: SQLite (structured), FAISS (vector), Markdown (diaries)
- **ASR**: Vosk (offline speech-to-text)
- **LLM**: OpenAI/Anthropic/DeepSeek (user-provided API key)

## License

MIT
