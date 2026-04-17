# WebSocket Contract: Frontend ↔ Backend Communication

**Version**: 1.0.0  
**Date**: 2026-04-04  
**Protocol**: WebSocket (ws://127.0.0.1:{PORT})

## Connection Setup

**Endpoint**: `ws://127.0.0.1:{PORT}/ws/agent`

**Connection Flow**:
1. Backend starts FastAPI server on random available port
2. Backend writes port to shared config file or passes via CLI arg to frontend
3. Frontend connects to `ws://127.0.0.1:{PORT}/ws/agent`
4. Backend sends initial `AGENT_STATE_CHANGED` with status="idle"
5. Connection established, heartbeat begins

**Heartbeat**:
- Frontend sends `PING` every 30 seconds
- Backend responds with `PONG` within 5 seconds
- If no `PONG` received, frontend attempts reconnection

---

## Message Schema (TypeScript)

```typescript
// Base message structure (all messages)
interface WebSocketMessage {
  type: string;
  payload?: any;
  timestamp: number;      // Unix timestamp (ms)
  correlationId?: string; // UUID v4 (optional, for request/response)
}

// ==================== Frontend → Backend ====================

// Start voice interaction (hotkey or pet click)
interface StartVoiceSessionMessage extends WebSocketMessage {
  type: "START_VOICE_SESSION";
  payload?: {
    triggerType: "hotkey" | "pet_click";
    language?: string;    // BCP 47 locale (default: user setting)
  };
}

// Stop voice interaction
interface StopVoiceSessionMessage extends WebSocketMessage {
  type: "STOP_VOICE_SESSION";
  payload?: never;
}

// Open settings window
interface OpenSettingsMessage extends WebSocketMessage {
  type: "OPEN_SETTINGS";
  payload?: never;
}

// Update user settings
interface UpdateSettingsMessage extends WebSocketMessage {
  type: "UPDATE_SETTINGS";
  payload: {
    hotkey?: string;
    petAppearance?: string;
    overlayPosition?: "top-left" | "top-right" | "bottom-left" | "bottom-right";
    overlayOpacity?: number;
    clickThrough?: boolean;
    audioInputDevice?: string;
    audioOutputDevice?: string;
    language?: string;
    theme?: "light" | "dark" | "system";
    autoStart?: boolean;
    llmProvider?: "openai" | "anthropic" | "deepseek" | "ollama";
    llmApiKey?: string;
    visionEnabled?: boolean;
    visionApiKey?: string;
  };
}

// Trigger guide search
interface GuideSearchMessage extends WebSocketMessage {
  type: "GUIDE_SEARCH";
  payload: {
    query: string;        // Search query (e.g., "如何击败女武神")
    game?: string;        // Optional game title for context
    sources?: ("bilibili" | "nga" | "zhihu")[];  // Default: all
  };
}

// Trigger game launch chain
interface LaunchGameMessage extends WebSocketMessage {
  type: "LAUNCH_GAME";
  payload: {
    chainId: string;      // Launch chain identifier
  };
}

// Connection health check
interface PingMessage extends WebSocketMessage {
  type: "PING";
  payload?: never;
}

// ==================== Backend → Frontend ====================

// Agent state transition notification
interface AgentStateChangedMessage extends WebSocketMessage {
  type: "AGENT_STATE_CHANGED";
  payload: {
    state: "idle" | "listening" | "processing" | "responding" | "error";
    context?: {
      sessionId?: string;
      transcription?: string;
      estimatedWait?: number;  // Estimated wait time in ms
    };
    metadata?: {
      error?: string;
      errorCode?: string;
    };
  };
}

// Voice session response
interface VoiceSessionResponseMessage extends WebSocketMessage {
  type: "VOICE_SESSION_RESPONSE";
  payload: {
    sessionId: string;
    transcription: string;
    response: string;
    ttsAudioPath?: string;  // Path to TTS audio file
    duration: number;        // Total session duration in ms
  };
}

// Guide search results
interface GuideSearchResultsMessage extends WebSocketMessage {
  type: "GUIDE_SEARCH_RESULTS";
  payload: {
    searchId: string;
    query: string;
    summary: string;
    videoUrl?: string;      // For secondary monitor
    qrCodePath?: string;    // For single monitor (QR code image path)
    results: Array<{
      title: string;
      url: string;
      source: string;
      snippet: string;
    }>;
  };
}

// Game launch progress
interface LaunchProgressMessage extends WebSocketMessage {
  type: "LAUNCH_PROGRESS";
  payload: {
    chainId: string;
    currentStep: number;
    totalSteps: number;
    stepDescription: string;
    status: "running" | "completed" | "failed";
    error?: string;
  };
}

// Error notification
interface ErrorMessage extends WebSocketMessage {
  type: "ERROR";
  payload: {
    code: string;
    message: string;
    details?: any;
    recoverable: boolean;    // Can user retry?
  };
}

// Connection health check response
interface PongMessage extends WebSocketMessage {
  type: "PONG";
  payload: {
    latency: number;         // Round-trip time in ms
  };
}

// ==================== Type Union ====================

type FrontendMessage = 
  | StartVoiceSessionMessage
  | StopVoiceSessionMessage
  | OpenSettingsMessage
  | UpdateSettingsMessage
  | GuideSearchMessage
  | LaunchGameMessage
  | PingMessage;

type BackendMessage = 
  | AgentStateChangedMessage
  | VoiceSessionResponseMessage
  | GuideSearchResultsMessage
  | LaunchProgressMessage
  | ErrorMessage
  | PongMessage;
```

---

## Message Examples

### Example 1: User Presses Hotkey (Start Voice Session)

**Frontend → Backend**:
```json
{
  "type": "START_VOICE_SESSION",
  "payload": {
    "triggerType": "hotkey",
    "language": "zh-CN"
  },
  "timestamp": 1712236800000,
  "correlationId": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Backend → Frontend** (State Change):
```json
{
  "type": "AGENT_STATE_CHANGED",
  "payload": {
    "state": "listening",
    "context": {
      "sessionId": "session_12345"
    }
  },
  "timestamp": 1712236800050
}
```

---

### Example 2: Agent Responds

**Backend → Frontend** (State Change):
```json
{
  "type": "AGENT_STATE_CHANGED",
  "payload": {
    "state": "responding",
    "context": {
      "sessionId": "session_12345",
      "transcription": "如何击败女武神？"
    }
  },
  "timestamp": 1712236805000
}
```

**Backend → Frontend** (Response):
```json
{
  "type": "VOICE_SESSION_RESPONSE",
  "payload": {
    "sessionId": "session_12345",
    "transcription": "如何击败女武神？",
    "response": "女武神玛莲妮亚的弱点是...建议使用出血流武器...",
    "duration": 2500
  },
  "timestamp": 1712236805100
}
```

---

### Example 3: Guide Search with Video Output

**Frontend → Backend**:
```json
{
  "type": "GUIDE_SEARCH",
  "payload": {
    "query": " Elden Ring  DLC 宝箱位置",
    "game": "Elden Ring"
  },
  "timestamp": 1712236900000
}
```

**Backend → Frontend**:
```json
{
  "type": "GUIDE_SEARCH_RESULTS",
  "payload": {
    "searchId": "search_67890",
    "query": "Elden Ring DLC 宝箱位置",
    "summary": "DLC 区域共有 15 个隐藏宝箱，关键位置包括...",
    "videoUrl": "https://bilibili.com/video/BV123456",
    "results": [
      {
        "title": "Elden Ring DLC 全宝箱位置攻略",
        "url": "https://bilibili.com/video/BV123456",
        "source": "bilibili",
        "snippet": "视频攻略：15 个隐藏宝箱详细位置..."
      }
    ]
  },
  "timestamp": 1712236910000
}
```

---

### Example 4: Error Handling

**Backend → Frontend**:
```json
{
  "type": "ERROR",
  "payload": {
    "code": "ASR_MODEL_NOT_LOADED",
    "message": "本地语音识别模型未加载",
    "details": {
      "model": "faster-whisper-small"
    },
    "recoverable": true
  },
  "timestamp": 1712236802000
}
```

---

## Error Codes

| Code | HTTP Status | Description | Recoverable |
|------|-------------|-------------|-------------|
| `ASR_MODEL_NOT_LOADED` | 503 | Local ASR model not loaded | Yes (reload model) |
| `LLM_API_KEY_MISSING` | 401 | User has not configured LLM API key | Yes (configure in settings) |
| `MCP_TOOL_UNAVAILABLE` | 503 | MCP tool not available | Yes (retry or fallback) |
| `LAUNCH_CHAIN_NOT_FOUND` | 404 | Specified launch chain does not exist | No (reconfigure chain) |
| `WEBSOCKET_CONNECTION_LOST` | 503 | Backend server unreachable | Yes (auto-reconnect) |
| `INVALID_MESSAGE_FORMAT` | 400 | Message schema validation failed | No (bug, requires fix) |
| `INTERNAL_SERVER_ERROR` | 500 | Unexpected backend error | Yes (user can retry) |

---

## Connection Lifecycle

```
┌─────────────┐
│  Disconnected│
└──────┬──────┘
       │ Frontend initiates connection
       ▼
┌─────────────┐
│  Connecting │
└──────┬──────┘
       │ Connection established
       ▼
┌─────────────┐
│  Connected  │◀──────┐
└──────┬──────┘       │
       │              │ Reconnect
       │ Connection   │ (exponential backoff)
       │ lost         │
       ▼              │
┌─────────────┐       │
│  Reconnecting├──────┘
└─────────────┘
```

**Reconnection Strategy**:
- Attempt 1: Immediate
- Attempt 2: 1 second delay
- Attempt 3: 2 seconds delay
- Attempt 4: 4 seconds delay
- Attempt 5+: 8 seconds delay (max)

---

## Security Considerations

1. **Local Binding**: WebSocket server MUST bind to `127.0.0.1` only
2. **No Authentication**: Local-only, no auth required
3. **Port Randomization**: Use dynamic port to avoid conflicts
4. **Message Validation**: All messages MUST validate against schema
5. **API Key Handling**: LLM/Vision API keys MUST be encrypted in settings
6. **Rate Limiting**: Max 100 messages/second per connection

---

## Testing Requirements

### Contract Tests (Mandatory)

1. **Connection Test**: Verify frontend can connect to backend WebSocket
2. **Message Schema Test**: Validate all message types against TypeScript schema
3. **State Transition Test**: Verify Agent state transitions follow state machine
4. **Error Handling Test**: Verify all error codes handled gracefully
5. **Reconnection Test**: Verify reconnection logic with simulated disconnections

### Integration Tests (Recommended)

1. **End-to-End Flow**: Hotkey → Listening → Processing → Response → Idle
2. **Settings Persistence**: Update settings → Restart app → Verify settings retained
3. **Guide Search Flow**: Search request → MCP tool execution → Results → Video/QR output
4. **Launch Chain Flow**: Launch trigger → Step execution → Progress updates → Completion

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-04-04 | Initial contract definition |
