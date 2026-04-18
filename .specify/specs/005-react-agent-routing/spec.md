# Feature Specification: ReAct Agent Task Routing

**Feature Branch**: `005-react-agent-routing`  
**Created**: 2026-04-18  
**Status**: Draft  
**Input**: User description: "按照你上面的重构，形成005特性。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agent Autonomously Decides to Search (Priority: P1)

作为玩家，当我用自然语言与助手对话时，助手能够自主判断我的意图，并决定是否需要搜索攻略、如何搜索、以及如何基于搜索结果给出自然回应，而不需要我使用特定的关键词触发搜索。

**Why this priority**: 这是本特性的核心价值——让 Agent 从"被动路由"升级为"主动决策"。当前系统依赖 keyword + regex 强制分流，导致大量边缘意图无法被正确处理（如"我有点卡关了"应该触发搜索，但系统可能误判为闲聊）。

**Independent Test**: 可以进行完整测试：玩家说"刚才那个boss好难打"，Agent 自主识别出需要攻略搜索，搜索后总结并建议玩家查看视频攻略。

**Acceptance Scenarios**:

1. **Given** 玩家说"我想看看怎么打恶兆妖鬼", **When** Agent 处理这条消息, **Then** Agent 自主决定调用攻略搜索工具，并基于搜索结果给出建议
2. **Given** 玩家说"这个游戏的画面真好看", **When** Agent 处理这条消息, **Then** Agent 自主决定不需要搜索，直接进行自然对话回应
3. **Given** 玩家说"我有点卡关了", **When** Agent 处理这条消息, **Then** Agent 能够追问"卡在哪一关"或直接根据上下文（如最近讨论的游戏）进行搜索

---

### User Story 2 - Multi-Step Reasoning with Search Results (Priority: P2)

作为玩家，当 Agent 搜索到攻略结果后，它会分析结果内容，可能进行二次搜索或澄清，最终给我一个经过推理的、自然语言的总结回答，而不是直接罗列链接。

**Why this priority**: 当前系统搜索后直接格式化输出链接列表，缺乏 LLM 的推理和总结能力。多步推理让 Agent 能够"读懂"攻略并转化为对玩家有用的建议。

**Independent Test**: 可以进行完整测试：玩家问"近战怎么打女武神"，Agent 搜索 Bilibili 和 NGA，分析多个结果后总结出"建议带猎犬步法，优先打断水鸟"等要点。

**Acceptance Scenarios**:

1. **Given** Agent 搜索到多个攻略结果, **When** 分析结果后, **Then** Agent 能够提取关键策略点并以自然语言总结，而非直接粘贴链接
2. **Given** 第一次搜索结果不够具体（如搜"艾尔登法环攻略"结果太泛）, **When** Agent 分析后, **Then** Agent 可以自主进行二次搜索（如"艾尔登法环 史东薇尔城 攻略"）
3. **Given** 搜索结果包含与玩家当前进度不符的后期内容, **When** Agent 检测到此情况, **Then** Agent 应该主动提醒玩家"这个攻略涉及后期内容，注意剧透"

---

### User Story 3 - Streaming Experience with Transparent Thinking (Priority: P3)

作为玩家，当 Agent 正在思考或搜索时，我能够在界面上看到实时的状态反馈（如"正在思考...""正在搜索攻略..."），并且最终回复是逐字流式输出的，而不是等待全部生成后才一次性显示。

**Why this priority**: 流式体验减少了用户的等待焦虑，透明的思考状态让用户理解 Agent 正在做什么，提升了产品的智能感知度。

**Independent Test**: 可以进行完整测试：玩家发送消息后，前端依次看到"思考中"→"搜索中"→逐字出现的回复内容。

**Acceptance Scenarios**:

1. **Given** 玩家发送消息, **When** Agent 开始处理, **Then** 前端在 200ms 内显示"正在思考..."状态
2. **Given** Agent 决定调用搜索工具, **When** 工具执行期间, **Then** 前端状态变为"正在搜索攻略..."
3. **Given** Agent 获得最终回复, **When** 开始输出, **Then** 前端逐字/逐句流式显示，而不是等待完整回复

---

### Edge Cases

- **搜索超时**：当搜索工具超过 30 秒未返回时，Agent 应该放弃搜索并礼貌地告知用户"搜索暂时不可用，我根据已有知识回答"
- **搜索结果为空**：当所有搜索源都未返回结果时，Agent 不应崩溃，而应告知用户"未找到相关攻略，建议换个关键词试试"
- **循环调用防护**：Agent 可能陷入"搜索→不满意→再搜索"的循环，系统必须限制单轮对话中最多 3 次工具调用
- **LLM 拒绝调用工具**：某些 LLM 可能不遵循指令调用工具，系统需要有 fallback 逻辑（如直接进行通用对话）
- **并发请求**：同一连接在 Agent 处理过程中收到新消息时，应该排队或取消当前处理，避免状态混乱
- **流式中断**：用户在中途关闭连接或发送新消息时，流式输出应该优雅终止

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Agent 必须基于 ReAct（Reasoning + Acting）模式运行，由 LLM 自主决定是否需要调用外部工具（如攻略搜索），而非通过硬编码 keyword 或 regex 进行意图路由
- **FR-002**: 系统必须将攻略搜索能力封装为 Agent 可调用的工具（Tool），工具描述必须清晰说明使用场景，引导 LLM 在适当的对话上下文中自主调用
- **FR-003**: 系统必须在每次 LLM 调用前自动注入玩家的记忆上下文（长期记忆 + 短期对话历史），无需 Agent 显式调用记忆检索工具。注入的记忆上下文必须有 token 上限控制（默认 2000 字符），超出时自动截断
- **FR-004**: Agent 必须支持多步推理循环：LLM 可以多次调用工具（单次对话最多 3 次），每次收到工具结果后重新推理，直到得出最终回复或达到循环上限
- **FR-005**: Agent 必须支持流式执行，能够实时输出中间状态（思考中、搜索中）和最终回复的 token 流，前端可以在 200ms 内感知到状态变化
- **FR-006**: 当 Agent 调用攻略搜索工具时，系统必须自动复用现有的个性化逻辑：包括 query enhancement（基于玩家 build/偏好增强搜索词）、搜索结果 re-ranking（基于玩家记忆排序）、progress warning（检测搜索内容是否超出当前进度）
- **FR-007**: 系统必须实现渐进式迁移策略：新 ReAct Agent 与旧手动路由系统通过 feature flag 共存，默认优先使用新系统，但可以通过配置回退到旧系统
- **FR-008**: 新 Agent 架构必须保持与现有记忆系统（MemoryService、ContextService、EventExtractionService）的兼容性，对话结束后自动存储交换内容到记忆库
- **FR-009**: Agent 的工具调用循环必须设置递归上限（默认 10 次，单次对话工具调用不超过 3 次），防止无限循环或资源耗尽
- **FR-010**: 当 LLM 无法或拒绝调用工具时，系统必须 graceful degradation 为纯对话模式，直接基于已有上下文（含注入的记忆）回复用户

### Key Entities

- **AgentMessage**: Agent 对话消息，包含角色（user/assistant/tool）、内容、时间戳、工具调用信息（如适用）
- **AgentTool**: Agent 可调用的工具，包含名称、描述、参数模式、执行函数。当前至少包含攻略搜索工具
- **AgentSession**: Agent 会话状态，包含消息历史、会话 ID、当前流式状态、工具调用计数
- **AgentStateEvent**: Agent 状态变更事件，用于向前端广播当前状态（思考中/搜索中/回复中/空闲）

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Agent 在 100 组测试对话中，对需要攻略搜索的意图识别准确率达到 90% 以上（人工评估标准：玩家明显在求助，Agent 是否调用了搜索工具）
- **SC-002**: Agent 对闲聊类输入的误判率（不需要搜索但调用了搜索）低于 10%
- **SC-003**: 从用户发送消息到前端收到第一个状态反馈（"思考中"）的延迟不超过 200 毫秒
- **SC-004**: 从用户发送消息到收到第一个回复 token 的平均延迟不超过 3 秒（含可能的搜索耗时）
- **SC-005**: Agent 的回复自然度评分（通过人工评估 50 组对话，对比旧系统的直接链接列表 vs 新系统的总结回答）提升 40% 以上
- **SC-006**: 系统能够无中断支持新旧 Agent 的切换（feature flag 切换后，同一连接的新消息使用新 Agent，旧消息不影响）
- **SC-007**: 新增一个 Agent 工具（如未来添加的 Wiki 查询）时，不需要修改 Agent 核心路由逻辑，仅通过注册新工具即可生效

## Assumptions

- 目标 LLM 支持 tool calling 能力（如 OpenAI、Claude、DeepSeek、DashScope 等主流模型）。对于不支持 tool calling 的模型，系统回退到纯对话模式
- 攻略搜索的底层服务（GuideSearchService、UnifiedSearchTool、各平台 SearchTool）在重构期间保持不变，仅被封装为 Agent Tool 的调用接口
- 流式输出通过 WebSocket 实现，前端已具备逐字渲染能力
- 单轮对话中 Agent 调用工具的次数限制为 3 次，这个阈值是合理的默认值，能够覆盖绝大多数场景（搜索→分析→二次搜索）
- 自动注入的记忆上下文不需要 Agent 显式请求，因为每个用户查询都应该基于完整上下文进行理解
- 新旧系统共存期间，会话记忆（ContextService）共享同一份数据，确保切换 Agent 后历史对话不丢失

## Technical Constraints

- **向后兼容**：重构期间不能破坏现有的语音会话路径（VoiceSessionService）和直接攻略搜索接口（WebSocketHandler._handle_guide_search）
- **状态图简化**：新的 LangGraph 状态图必须显著简化当前 6 节点手动状态机，核心循环为 agent → tools → agent → END
- **工具描述优化**：工具 description 是影响 LLM 决策质量的关键，必须使用中文和英文双语描述以兼容不同 LLM 的理解能力
- **Memory 注入透明性**：记忆上下文的注入对 LLM 透明（通过 System Prompt），Agent 不需要知道 memory retrieval 的实现细节

## Dependencies

- 依赖现有的 GuideSearchService 及底层搜索工具链（BilibiliSearchTool、NGASearchTool、BingSearchTool）
- 依赖现有的 MemoryService（SQLite + FTS5 + vector）和 ContextService（短期记忆）
- 依赖现有的 LLMWrapper（多 provider 支持）
- 依赖 LangGraph 1.0 的 `ToolNode`、`tools_condition` 和 `bind_tools` 能力
- 依赖现有的 WebSocket 基础设施（WebSocketHandler、ConnectionManager）
