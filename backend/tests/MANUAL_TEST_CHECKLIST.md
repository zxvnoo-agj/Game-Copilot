# User Story 1 - Manual Testing Checklist

**Purpose**: Verify User Story 1 (Voice Interaction) functionality through manual testing

**Prerequisites**:
- Backend server running on port 8080
- Frontend application running
- ASR model downloaded (Vosk)
- LLM API key configured (or using local Ollama)

---

## Quick Start Test Script

### 1. 环境检查

```bash
# 1.1 检查后端依赖
cd backend
python -c "import vosk; import pyaudio; print('✓ ASR dependencies OK')"
python -c "from src.services.asr_service import get_asr_service; s = get_asr_service(); print(f'✓ ASR Model loaded: {s.is_model_loaded()}')"

# 1.2 检查 LLM 配置
python -c "from src.agent.llm_provider import get_llm_wrapper; w = get_llm_wrapper(); print(f'✓ LLM configured: {w.is_configured()}')"

# 1.3 启动后端
cd backend
python -m src.main

# 1.4 启动前端 (新终端)
cd frontend
npm run tauri dev
```

---

## Test Scenarios

### ✅ T1: Basic Voice Interaction Flow

**Test Steps**:
1. [ ] 打开应用，等待宠物显示
2. [ ] 按下快捷键 `Ctrl+Shift+K`
3. [ ] 观察宠物状态变化：
   - [ ] 状态变为 **listening** (黄色)
   - [ ] 显示 "Listening..." 文字
4. [ ] 说出 "你好"
5. [ ] 观察状态变化：
   - [ ] 状态变为 **processing** (蓝色)
   - [ ] 显示 "Thinking..." 文字
6. [ ] 等待 1-3 秒
7. [ ] 验证响应：
   - [ ] 状态变为 **responding** (紫色)
   - [ ] 显示 LLM 回复文字
8. [ ] 等待响应完成
9. [ ] 验证状态回到 **idle** (绿色)

**Expected Result**: 整个流程在 3 秒内完成

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T2: Hotkey Activation

**Test Steps**:
1. [ ] 应用正常运行
2. [ ] 按下 `Ctrl+Shift+K`
3. [ ] 验证宠物进入 listening 状态
4. [ ] 等待响应完成
5. [ ] 再次按下 `Ctrl+Shift+K`
6. [ ] 验证新一轮对话开始

**Expected Result**: 每次按快捷键都能触发新的语音会话

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T3: Pet Click Activation

**Test Steps**:
1. [ ] 应用正常运行
2. [ ] 点击宠物精灵
3. [ ] 验证进入 listening 状态

**Expected Result**: 点击宠物也能触发语音会话

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T4: Error - ASR Model Not Loaded

**Test Steps**:
1. [ ] 移动或删除 ASR 模型文件
2. [ ] 重启后端服务
3. [ ] 按 `Ctrl+Shift+K`
4. [ ] 验证：
   - [ ] 状态变为 **error** (红色)
   - [ ] 显示错误信息 "ASR model is not loaded"

**Expected Result**: 优雅处理错误，显示用户友好的错误信息

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T5: Error - LLM API Key Missing

**Test Steps**:
1. [ ] 清除 LLM API Key 配置
2. [ ] 重启后端服务
3. [ ] 按 `Ctrl+Shift+K`
4. [ ] 说出 "你好"
5. [ ] 验证：
   - [ ] 状态变为 **error** (红色)
   - [ ] 显示错误信息 "LLM API key is not configured"

**Expected Result**: 优雅处理错误，提示用户配置 API Key

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T6: Error - Network Connection Failed

**Test Steps**:
1. [ ] 断开网络连接
2. [ ] 按 `Ctrl+Shift+K`
3. [ ] 说出 "你好"
4. [ ] 验证：
   - [ ] 状态变为 **error** (红色)
   - [ ] 显示错误信息 "Network connection failed"
   - [ ] 观察到重试 3 次

**Expected Result**: 优雅处理网络错误，显示重试信息

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T7: Error - No Speech Detected

**Test Steps**:
1. [ ] 应用正常运行
2. [ ] 按 `Ctrl+Shift+K`
3. [ ] 不说话，等待 5 秒
4. [ ] 验证：
   - [ ] 状态变为 **error** (红色)
   - [ ] 显示错误信息 "No speech detected"

**Expected Result**: 正确处理静音场景

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T8: UI Overlay Test

**Test Steps**:
1. [ ] 验证宠物始终显示在屏幕顶层
2. [ ] 调整透明度设置
3. [ ] 验证宠物透明度变化
4. [ ] 点击穿透测试：
   - [ ] 尝试点击宠物下方的桌面图标
   - [ ] 验证点击穿透功能

**Expected Result**: 宠物显示正常，可调整透明度，点击穿透有效

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T9: State Indicator Test

**Test Steps**:
1. [ ] 观察 idle 状态颜色 (绿色)
2. [ ] 按快捷键进入 listening (黄色)
3. [ ] 等待进入 processing (蓝色)
4. [ ] 等待进入 responding (紫色)
5. [ ] 故意触发错误进入 error (红色)

**Expected Result**: 每种状态都有对应的颜色指示

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

### ✅ T10: Multiple Sessions Test

**Test Steps**:
1. [ ] 开始第一个语音会话
2. [ ] 在第一个会话进行中，再次按快捷键
3. [ ] 验证：
   - [ ] 第一个会话被正确结束
   - [ ] 第二个会话开始

**Expected Result**: 能正确处理并发会话，自动结束旧会话

**Status**: ⬜ Not Tested / ⬜ Pass / ⬜ Fail

**Notes**: _______________

---

## Test Summary

| Test ID | Description | Status | Notes |
|---------|-------------|--------|-------|
| T1 | Basic Voice Interaction | ⬜ | |
| T2 | Hotkey Activation | ⬜ | |
| T3 | Pet Click Activation | ⬜ | |
| T4 | Error - ASR Model | ⬜ | |
| T5 | Error - LLM API Key | ⬜ | |
| T6 | Error - Network | ⬜ | |
| T7 | Error - No Speech | ⬜ | |
| T8 | UI Overlay | ⬜ | |
| T9 | State Indicator | ⬜ | |
| T10 | Multiple Sessions | ⬜ | |

**Overall Status**: ⬜ Not Complete / ⬜ In Progress / ⬜ Complete

**Blockers**: _______________

**Notes**: _______________

---

## Automated Test Commands

```bash
# Run all unit tests
cd backend
python -m pytest tests/unit/ -v

# Run integration tests
python -m pytest tests/integration/ -v

# Run specific test file
python -m pytest tests/unit/test_voice_session_service.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html
```
