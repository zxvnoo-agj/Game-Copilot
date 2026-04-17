# User Story 1 测试文档

本文档描述了如何测试 Pixel Pet Companion 的用户故事 1（语音交互功能）。

## 测试概览

User Story 1 的测试分为三个层次：

1. **单元测试** - 测试各个服务组件
2. **集成测试** - 测试 WebSocket 通信和完整流程
3. **手动测试** - 端到端的功能验证

## 快速开始

### Windows

```bash
cd scripts
run_tests.bat
```

### macOS/Linux

```bash
cd scripts
chmod +x run_tests.sh
./run_tests.sh
```

### Python 脚本（跨平台）

```bash
python scripts/validate_us1.py
```

## 测试文件说明

### 1. 单元测试

**位置**: `backend/tests/unit/`

- `test_voice_session_service.py` - 测试语音会话服务
  - 会话启动/停止
  - 音频捕获
  - LLM 响应生成
  - 错误处理（ASR 未加载、API Key 缺失、网络错误）

- `test_asr_service.py` - 测试 ASR 服务
  - 模型加载检查
  - 音频流管理
  - 转录功能

- `test_llm_provider.py` - 测试 LLM Provider
  - 多提供商配置（OpenAI、Anthropic、DeepSeek、Ollama）
  - API Key 验证
  - 响应生成

**运行单元测试**:
```bash
cd backend
python -m pytest tests/unit/ -v
```

### 2. 集成测试

**位置**: `backend/tests/integration/`

- `test_websocket_integration.py` - 测试 WebSocket 通信
  - 连接管理
  - 消息处理
  - 错误场景

**运行集成测试**:
```bash
cd backend
python -m pytest tests/integration/ -v
```

### 3. 手动测试

**位置**: `backend/tests/MANUAL_TEST_CHECKLIST.md`

包含 10 个手动测试场景：

| 测试 | 描述 |
|------|------|
| T1 | 基础语音交互流程 |
| T2 | 快捷键激活 |
| T3 | 宠物点击激活 |
| T4 | 错误 - ASR 模型未加载 |
| T5 | 错误 - LLM API Key 缺失 |
| T6 | 错误 - 网络连接失败 |
| T7 | 错误 - 未检测到语音 |
| T8 | UI 覆盖层测试 |
| T9 | 状态指示器测试 |
| T10 | 多会话测试 |

**打开检查清单**:
```bash
# Windows
notepad backend/tests/MANUAL_TEST_CHECKLIST.md

# macOS/Linux
code backend/tests/MANUAL_TEST_CHECKLIST.md
```

## 测试场景详解

### ✅ 场景 1: 正常语音交互

```
1. 按 Ctrl+Shift+K
2. 说"你好"
3. 等待 1-3 秒
4. 验证显示 LLM 回复
5. 状态回到 idle
```

**期望**: 整个流程在 3 秒内完成

### ✅ 场景 2: ASR 模型未加载

**准备**: 移动或删除 ASR 模型文件

```
1. 重启后端
2. 按 Ctrl+Shift+K
3. 验证显示错误信息
```

**期望**: 优雅处理错误，显示"ASR model is not loaded"

### ✅ 场景 3: API Key 缺失

**准备**: 清除 LLM API Key

```
1. 重启后端
2. 按 Ctrl+Shift+K
3. 说"你好"
4. 验证显示错误信息
```

**期望**: 显示"LLM API key is not configured"

### ✅ 场景 4: 网络错误

**准备**: 断开网络连接

```
1. 按 Ctrl+Shift+K
2. 说"你好"
3. 观察重试 3 次
4. 验证显示网络错误
```

**期望**: 重试 3 次后显示"Network connection failed"

## 自动化测试脚本

### validate_us1.py

综合性验证脚本，执行以下检查：

1. ✅ 依赖检查（Vosk、PyAudio、LangChain、FastAPI）
2. ✅ 服务初始化检查（ASR、LLM）
3. ✅ 单元测试运行
4. ✅ 集成测试运行
5. ✅ 文件结构验证

**使用方法**:
```bash
python scripts/validate_us1.py
```

### run_tests.bat / run_tests.sh

交互式测试运行器，提供菜单选项：

1. 快速验证（全部检查）
2. 仅单元测试
3. 仅集成测试
4. 手动测试清单
5. 启动服务器并测试

**使用方法**:

Windows:
```bash
scripts\run_tests.bat
```

macOS/Linux:
```bash
scripts/run_tests.sh
```

## 覆盖率报告

生成测试覆盖率报告：

```bash
cd backend
python -m pytest tests/ --cov=src --cov-report=html --cov-report=term
```

报告将生成在 `backend/htmlcov/index.html`

## 调试技巧

### 1. 查看详细日志

```bash
cd backend
python -m src.main --log-level=debug
```

### 2. 测试单个文件

```bash
cd backend
python -m pytest tests/unit/test_voice_session_service.py -v -s
```

### 3. 测试特定函数

```bash
cd backend
python -m pytest tests/unit/test_voice_session_service.py::TestVoiceSessionService::test_start_session_success -v
```

### 4. 使用 pdb 调试

```bash
cd backend
python -m pytest tests/unit/test_voice_session_service.py -v --pdb
```

## 常见问题

### Q: 测试失败提示缺少依赖？

```bash
cd backend
pip install -r requirements.txt
pip install pytest pytest-asyncio pytest-cov
```

### Q: ASR 模型未加载？

下载 Vosk 模型：
```bash
cd backend/data
# 下载中文模型
wget https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip
unzip vosk-model-small-cn-0.22.zip
mv vosk-model-small-cn-0.22 vosk-model-small-cn
```

### Q: LLM 测试失败？

配置 API Key：
```bash
# 创建 .env 文件
echo "OPENAI_API_KEY=your-key-here" > backend/.env
```

或使用本地 Ollama（无需 API Key）：
```python
# 在设置中选择 Ollama 提供商
```

## 测试结果记录

测试完成后，请更新以下文件：

1. `backend/tests/MANUAL_TEST_CHECKLIST.md` - 标记完成的测试
2. 如有 bug，创建 issue 并关联到 User Story 1

## 联系

如有测试问题，请参考：
- 技术文档: `specs/001-pixel-pet-companion/`
- 代码实现: `backend/src/` 和 `frontend/src/`
- 任务列表: `specs/001-pixel-pet-companion/tasks.md`
