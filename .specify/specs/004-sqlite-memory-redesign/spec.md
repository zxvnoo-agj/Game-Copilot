# Feature Specification: SQLite-Only Memory System

**Feature Branch**: `004-sqlite-memory-redesign`  
**Created**: 2026-04-17  
**Status**: Draft  
**Input**: User description: "删除Faiss，仅采用SQLite。参考openclaw的记忆管理重新设计智能体的记忆系统。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Continuous Game Companion Memory (Priority: P1)

作为玩家，当我与游戏助手对话时，助手能够记住我之前提到的游戏偏好、进度和困扰，即使对话发生在几天前。

**Why this priority**: 这是记忆系统的核心价值——让助手表现出"记住玩家"的智能，而不是每次对话都像第一次。没有记忆，助手只是状态less的聊天机器人。

**Independent Test**: 可以进行完整测试：玩家在第1天说"我在玩艾尔登法环，卡在恶兆妖鬼"，第2天问"那个boss怎么打"，助手应该能关联到昨天的对话。

**Acceptance Scenarios**:

1. **Given** 玩家昨天说过"我喜欢玩ARPG游戏，特别是魂类游戏", **When** 今天玩家问"有什么新游戏推荐", **Then** 助手应该优先推荐ARPG/魂类游戏
2. **Given** 玩家三天前提及"正在玩《塞尔达传说：王国之泪》", **When** 玩家今天说"那个神庙怎么过", **Then** 助手应该理解"那个"指的是塞尔达中的神庙
3. **Given** 玩家上周表示"讨厌PVP游戏，只喜欢单机", **When** 玩家询问某款游戏时, **Then** 助手应该提醒这款游戏是否包含PVP要素

---

### User Story 2 - Semantic Search Across Conversations (Priority: P2)

作为玩家，当我用不同的措辞描述同一个问题时，助手能够通过语义理解找到相关的历史对话，而不需要我使用完全相同的词汇。

**Why this priority**: 人类不会用完全相同的词汇重复问题。语义搜索让助手理解"老头环"和"艾尔登法环"是同一个东西，"卡关"和"打不过"是同一个意思。

**Independent Test**: 可以进行完整测试：玩家之前说过"老头环的玛莲妮亚好难"，后来问"女武神怎么打"，助手应该关联这两条记录。

**Acceptance Scenarios**:

1. **Given** 历史记录中有"我在玩Elden Ring", **When** 玩家搜索"艾尔登法环攻略", **Then** 系统应该返回那条记录（语义匹配）
2. **Given** 玩家之前说"这个角色build好弱", **When** 玩家问"怎么变强", **Then** 助手应该关联到之前的build讨论
3. **Given** 玩家用"那个游戏"指代之前讨论过的游戏, **When** 进行记忆检索时, **Then** 系统应该通过上下文解析出指代对象

---

### User Story 3 - Memory-Aware Guide Search (Priority: P3)

作为玩家，当我在游戏中遇到困难并请求攻略时，助手应该结合我的游戏历史、当前进度和偏好，提供最相关的搜索结果，而不是通用的搜索。

**Why this priority**: 这提升了搜索质量——知道玩家"是新手"vs"是老玩家"、"玩法爷"vs"玩近战"，搜索结果应该不同。

**Independent Test**: 可以进行完整测试：玩家历史显示"玩法爷build"，当搜索"boss攻略"时，优先返回法师打法视频。

**Acceptance Scenarios**:

1. **Given** 玩家历史记录显示偏好"远程法师玩法", **When** 玩家搜索"恶兆妖鬼攻略", **Then** 搜索结果应该优先展示法师/远程打法
2. **Given** 玩家之前提到过"才打到史东薇尔城", **When** 搜索"后期装备", **Then** 助手应该提示"这是后期内容，当前进度可能过早"
3. **Given** 玩家多次询问某游戏的支线任务, **When** 搜索攻略时, **Then** 优先展示支线相关内容而非主线

---

### Edge Cases

- **空记忆库**：当系统没有任何历史记录时，助手应该正常对话而不崩溃，且不表现出"失忆"的困惑
- **敏感信息过滤**：如果玩家意外透露了密码、地址等敏感信息，系统不应该将其存入长期记忆
- **记忆冲突**：当玩家说"我现在喜欢RPG"但之前说"我讨厌RPG"时，系统应该优先使用最近的记忆
- **长时间离线**：玩家一个月没有使用后，系统应该保留关键偏好（如喜欢的游戏类型），但可以遗忘具体关卡细节
- **并发会话**：如果玩家同时打开多个对话窗口，每个会话应该有独立的短期记忆，但共享长期记忆

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统必须删除所有 FAISS 依赖，改为仅使用 SQLite 作为记忆存储后端
- **FR-002**: 系统必须使用 SQLite FTS5 全文索引支持关键词搜索，并配置 trigram 分词器以支持中文（CJK）内容
- **FR-003**: 系统必须支持将对话内容分块存储（每块约300-400字符，重叠50-80字符），每个分块包含来源类型（session_raw/event_extracted/summary）、来源ID、会话ID和时间戳
- **FR-004**: 系统必须实现混合搜索（Hybrid Search），结合 FTS5 关键词搜索（BM25评分）和向量相似度搜索，使用 RRF（Reciprocal Rank Fusion）算法融合两种搜索结果
- **FR-005**: 系统必须支持向量的存储和检索：将文本通过 sentence-transformers 编码为384维向量，以BLOB形式存储在SQLite中，搜索时在Python层计算余弦相似度（作为 sqlite-vec 不可用的降级方案）
- **FR-006**: 系统必须实现对话内容的自动分块和索引：每次对话结束后，将 transcription 和 response 分块存入 SQLite，同时更新FTS5索引和向量索引
- **FR-007**: 系统必须使用LLM从对话中提取结构化事件（游戏提及、玩家偏好、情绪状态、行动项、关键事实），并将提取结果作为独立分块存入记忆库
- **FR-008**: 系统必须支持记忆的生命周期管理：即时记忆（0-1小时，内存缓存）、短期记忆（1-24小时，SQLite FTS5+向量）、长期记忆（>24小时，压缩摘要+重要事件）
- **FR-009**: 系统必须实现记忆的自动清理：过期上下文（24小时TTL）自动删除，短期记忆超过7天自动归档为长期摘要
- **FR-010**: 当 sentence-transformers 模型不可用时，系统必须降级为仅使用FTS5关键词搜索，保证核心功能可用
- **FR-011**: 记忆检索结果必须支持相关性评分和来源追溯，显示匹配内容的原始对话上下文

### Key Entities

- **MemoryChunk**: 记忆分块，包含文本内容、来源类型、来源ID、会话ID、创建时间、向量嵌入（BLOB）、元数据JSON
- **MemorySession**: 记忆会话，关联多个MemoryChunk，包含会话ID、创建时间、过期时间
- **ExtractedEvent**: 结构化事件，从对话中提取的游戏提及、偏好、情绪、行动项等，作为MemoryChunk存储
- **DiarySummary**: 日记摘要，每日对话的压缩总结，用于长期记忆检索
- **MemorySearchResult**: 搜索结果，包含分块文本、相关性评分、来源信息、距离/BM25分数

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 玩家在进行跨天对话时，助手能够正确关联历史内容的概率达到85%以上（通过人工评估100组对话测试）
- **SC-002**: 关键词搜索的召回率（Recall）达到90%以上，即玩家搜索"艾尔登法环"时，至少90%包含该游戏的记录被返回
- **SC-003**: 语义搜索的Top-5准确率达到80%以上，即玩家用不同措辞表达时，前5个结果中包含相关内容的概率
- **SC-004**: 混合搜索的NDCG@5（归一化折损累计增益）比单一关键词搜索提升20%以上
- **SC-005**: 记忆系统的响应时间（从查询到返回结果）在1000条记录以内时不超过500毫秒
- **SC-006**: 当外部向量模型不可用时，系统仍能通过FTS5提供可用的关键词搜索，核心对话功能不中断
- **SC-007**: 系统启动时无需下载任何外部模型文件即可运行基础功能（关键词搜索），向量功能在模型可用时自动增强

## Assumptions

- 系统仍然使用 sentence-transformers 生成文本嵌入，但模型文件支持本地缓存路径配置，避免每次都从Hugging Face下载
- SQLite FTS5 的 trigram 分词器在目标平台的 SQLite 版本中是可用的（SQLite 3.34.0+）
- 混合搜索中的向量相似度计算在Python层进行，适用于数据量<10000条的场景；超过此规模建议后续迁移到sqlite-vec
- 记忆分块大小以中文字符计算，因为主要用户群体使用中文
- 短期记忆的24小时TTL和长期记忆的7天归档策略是合理的默认值，用户无法自定义（如需自定义可在后续版本中增加）
- 敏感信息过滤通过简单的正则表达式实现（如匹配密码模式、手机号、身份证号），不依赖LLM判断
- 每个会话的上下文隔离通过session_id实现，同一session_id下的对话共享短期记忆

## Technical Constraints

- **无外部向量数据库**：禁止使用FAISS、Milvus、Chroma等外部向量库，所有数据必须存储在SQLite中
- **离线可用**：系统必须在无网络环境下正常工作（关键词搜索必须完全离线，向量搜索依赖本地模型）
- **单文件数据库**：所有记忆数据存储在单个SQLite文件中，便于备份和迁移
- **向后兼容**：迁移过程中不应丢失已有的对话历史数据（需要将现有daily_diaries表数据迁移到新的memory_chunks表）

## Dependencies

- 依赖现有的 SQLite 数据库基础设施（db_manager.py, schema.py）
- 依赖现有的对话上下文服务（ContextService）用于短期记忆管理
- 依赖 sentence-transformers 库（可选，用于生成嵌入向量）
- 依赖现有的LLM Provider用于结构化事件提取
