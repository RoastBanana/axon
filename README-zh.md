# axon

一个将模糊问题转化为结构化分析结果的 AI 研究型 Agent。

`axon` 是一个面向用户的 agent 项目，重点解决 **研究、比较、信息分析与整合** 这类任务。它结合了手写的 agent loop、任务规划、后台执行、联网搜索和本地 RAG，以交付结构化结果，而不是随意的聊天回复。

## 为什么做这个项目

很多 agent demo 最后都停留在：

- 一段 system prompt
- 几个工具
- 一个基础的 tool-calling 循环

`axon` 希望再往前走一步。

它关注的是：什么样的机制，才能让一个 agent 更像**真实可用的产品**。

比如：

- 用任务规划替代一次性回答
- 用持久化任务状态替代只靠上下文记忆
- 用后台任务执行处理长时间操作
- 用结构化输出服务用户，而不只是服务开发者
- 通过联网搜索和本地 RAG 获取外部知识

## axon 能做什么

目前 `axon` 主要面向 **研究型任务**。

例如，用户给出这样的问题：

> 比较一下 LangChain 和 LlamaIndex 在构建知识库型 Agent 时的区别。

axon 可以：

1. 将请求拆解为多个子任务
2. 用持久化任务系统跟踪这些任务
3. 通过联网搜索获取最新信息
4. 通过本地知识库进行 RAG 检索
5. 对慢任务使用后台执行机制
6. 最终输出结构化研究结果，并附上来源

## 核心能力

### 1. 手写 Agent Loop

这个项目的核心 runtime **不是** 建立在高层 `create_agent(...)` 封装上的。

相反，它使用了手写的 loop，显式控制：

- 模型调用
- 工具分发
- 工具结果回灌
- 后台事件触发的 continuation

这让整个 runtime 更透明，也更容易扩展。

### 2. 任务规划与持久化

axon 内置了一个 `TaskManager`，以 JSON 文件形式持久化任务，并支持：

- 创建任务
- 更新任务状态
- 使用 `blockedBy` 表示依赖关系
- 进程重启后仍然保留状态

这意味着 agent 的多步任务不再只依赖对话上下文，而是存在一个外部状态系统中。

### 3. 后台任务执行 + 自动续跑

长时间运行的命令可以被放到后台执行。后台任务完成后，axon 可以通过 continuation runner 自动继续当前 session，而不是等用户再说一句“继续”。

### 4. 联网搜索

axon 集成了 Tavily 作为联网搜索工具，让 agent 能够访问模型训练截止时间之后的新信息。

### 5. 本地 RAG 知识库

axon 使用 Chroma 作为轻量级本地向量库。

当前知识库中包含了 LangChain / LangGraph / LlamaIndex 官方文档的精选摘要。

### 6. Subagent 委托

axon 支持通过 **隔离的 context** 派生出 subagent 来处理聚焦的子任务。这能防止中间探索细节污染主对话，保持主 context 的干净。

- **Context 隔离**：每个 subagent 有独立的 message 列表，不继承父 agent 历史
- **基于类型的工具限制**：不同 agent 类型（explore、code、plan）有不同的工具权限
- **仅返回 summary**：subagent 只返回最终总结，不返回完整执行历史
- **安全边界**：max_turns 限制防止无限循环

这是构建多 agent 编排系统的核心模式。

### 7. 结构化输出

研究型请求会被格式化为稳定的结构，例如：

- Question Understanding
- Key Findings
- Analysis
- Recommendation
- Sources

相比原始聊天输出，这种格式更适合用户阅读，也更像产品结果。

## 当前架构

```text
axon/
├── main.py
├── src/axon/
│   ├── agent/
│   │   ├── loop.py
│   │   ├── planner.py
│   │   ├── background.py
│   │   ├── continuation.py
│   │   └── subagent.py        # 新增：subagent 执行引擎
│   ├── tools/
│   │   ├── file_ops.py
│   │   ├── task_tools.py
│   │   ├── rag_tool.py
│   │   ├── web_search.py
│   │   └── subagent_tools.py # 新增：task 委托工具
│   ├── rag/
│   │   └── store.py
│   ├── prompts/
│   │   └── system.txt
│   ├── utils/
│   │   ├── logger.py
│   │   └── config_loader.py
│   └── config/
│       └── settings.yaml
└── data/knowledge/
    └── frameworks/
```

## 示例演示场景

### Demo 1 —— 研究型比较

```text
比较 LangChain 和 LlamaIndex 在知识库型 Agent 场景下的区别。
```

预期行为：

- 创建研究子任务
- 同时使用 RAG 和 web search
- 汇总成结构化结果
- 附带来源

### Demo 2 —— 后台执行

```text
在后台运行 `sleep 10 && echo done`，然后继续。
```

预期行为：

- 立即启动后台任务
- 主流程不被阻塞
- 后台任务完成后自动继续当前 session

### Demo 3 —— 持久化任务系统

```text
Create 3 tasks: Setup project, Write code, Write tests. Make them depend on each other in order.
```

预期行为：

- 创建任务并设置依赖
- 任务落盘保存
- 重启后仍可重新读取

### Demo 4 —— Subagent 委托

```text
查找这个项目中所有与认证相关的文件，然后总结你找到的内容。
```

预期行为：

- 派生出带有隔离 context 的 subagent
- explore agent 使用只读工具搜索文件
- subagent 只返回简洁的总结
- 主对话保持干净，没有探索过程的噪音

## 技术栈

- Python
- LangChain（用于 tool schema 和模型集成）
- Chroma（本地向量库）
- Tavily（联网搜索）
- YAML 配置
- dotenv

## 运行方式

### 1. 创建环境

```bash
uv sync
```

### 2. 配置环境变量

将 `.env.example` 复制为 `.env`，并填写实际密钥：

```env
OPENAI_BASE_URL=...
OPENAI_API_KEY=...
MODEL_ID=...
TAVILY_API_KEY=...
```

### 3. 启动项目

```bash
python main.py
```

## 关于 RAG 的说明

这个项目没有直接把整站网页原样抓进知识库，而是先构建了一个小而精的本地知识库。

这样做是有意的，因为它能带来：

- 更少的噪音
- 更高的检索质量
- 更容易调试
- 更容易在面试中解释数据来源

## 为什么不直接用 `create_agent(...)`

因为这个项目的重点之一，就是理解并掌控 runtime 本身。

高层封装当然有价值，但它也会隐藏很多高级能力真正插入的位置，例如：

- 后台 continuation
- 自定义任务持久化
- 通知注入
- 后续的上下文压缩
- 后续的 memory 和 error recovery 策略

在 `axon` 中，LangChain 被当作 **集成层** 使用，而不是黑盒 runtime。

## 当前限制

- 目前还没有 UI（当前是 CLI）
- 还没有长期 memory system
- 还没有 context compaction
- 还没有显式的 error recovery policy
- RAG 知识库规模还较小，主要由手工精选内容组成

## 已实现功能

- [x] 手写 Agent Loop
- [x] 任务规划与持久化
- [x] 后台任务执行 + 自动续跑
- [x] 联网搜索
- [x] 本地 RAG 知识库
- [x] Subagent 委托
- [x] 结构化输出

## Roadmap

- [ ] 加入长期记忆系统
- [ ] 加入上下文压缩
- [ ] 加入错误恢复策略
- [ ] 增加一个简单的用户界面
- [ ] 扩展本地知识库
- [ ] 增加研究结果质量校验能力

## 项目目标

axon 的目标不是成为最大的 agent 框架。

它的目标是成为一个**结构清楚、可解释、面向产品的 agent 系统**，能够展示：

- runtime 理解
- 工程 trade-off
- 工具编排
- 外部知识接入
- 面向用户的结果设计

---

如果你是在以 agent / AI 产品岗位的视角评估这个项目，那么最关键的一点是：

> `axon` 不只是一个 prompt 包装器，而是一个有意手工组装出来的 agent runtime，具备规划、持久化、后台执行、搜索和面向用户的结构化输出能力。
