# axon

一个将模糊问题转化为结构化分析结果的 AI 研究型 Agent。

`axon` 是一个面向用户的 agent 项目，重点解决 **研究、比较、信息分析与整合** 这类任务。它结合了手写的 agent loop、任务规划、后台执行、联网搜索、本地 RAG，以及一整套产品级机制（权限、钩子、记忆、错误恢复），以交付结构化结果，而不是随意的聊天回复。

## 为什么做这个项目

很多 agent demo 最后都停留在：

- 一段 system prompt
- 几个工具
- 一个基础的 tool-calling 循环

`axon` 希望再往前走一步，探索什么样的机制才能让一个 agent 更像**真实可用的产品**：

- 会话级规划 + 聚焦约束
- 持久化任务状态 + 依赖追踪
- 后台执行 + 自动续跑
- 按需加载 skill，而不是把所有知识塞进 prompt
- 三层上下文压缩，支撑长对话
- 权限管道，保障工具执行安全
- Hook 系统，不改主循环也能扩展
- 跨会话记忆，持久化用户偏好
- 管道式 system prompt 组装
- 三条错误恢复路径

## 核心能力

### 1. 手写 Agent Loop

核心 runtime **不是** 建立在高层 `create_agent(...)` 封装上的，而是手写的 loop，显式控制模型调用、工具分发、结果回灌、后台续跑和错误恢复。

### 2. 会话内规划 (TodoManager)

轻量的会话级计划系统，防止模型在多步任务中走一步忘一步。

- 整份重写语义（不是 patch 操作）
- 同一时间只能有一个 `in_progress`（强制聚焦）
- 连续 N 轮没更新计划时自动注入提醒

### 3. 持久化任务系统 (TaskManager)

基于 JSON 文件的持久任务图，支持创建、状态更新、`blockedBy` 依赖追踪，进程重启后仍然保留。将任务状态从对话上下文剥离，解决长对话状态丢失问题。

### 4. 后台执行 + 自动续跑

长耗时命令和 subagent 任务在后台线程中执行。任务完成后，ContinuationRunner 收集通知并在下一轮循环中注入。

### 5. Subagent 委托

Subagent 在**隔离的 context** 中运行，按类型限制工具（explore/code/plan）。通过 `BackgroundManager.run_callable()` 异步执行，只返回最终总结，保持父 context 干净。

### 6. 按需 Skill 加载 (SkillRegistry)

Skill 是带 frontmatter 元信息的 markdown 文件。System prompt 中只放轻量目录（名字 + 描述），模型需要时通过 `load_skill` 按需加载完整内容，保持基础 prompt 精简。

### 7. 三层上下文压缩

- 第 1 层：大工具输出写磁盘，只留预览
- 第 2 层：旧 ToolMessage 替换为占位符（保留最近 N 个）
- 第 3 层：整体历史超过阈值时，用 LLM 生成摘要替换

### 8. 权限系统

每个工具调用都经过四步管道：deny → mode → allow → ask。

- 三种模式：`default`、`plan`（只读）、`auto`（安全操作自动放行）
- Bash 专用安全校验器（sudo、rm -rf、shell 元字符）
- 连续拒绝计数 + 模式切换建议

### 9. Hook 系统

不改主循环也能扩展。三个事件点：

- `SessionStart`：欢迎信息、配置加载
- `PreToolUse`：额外检查、输入修改（可阻止执行）
- `PostToolUse`：审计日志、输出补充

统一返回协议：0 = 继续，1 = 阻止，2 = 注入消息。

### 10. 跨会话记忆

持久化记忆存储在 `.memory/` 目录，按类型组织：

- `user`：用户偏好
- `feedback`：用户纠正
- `project`：项目隐性约定
- `reference`：外部资源指针

会话开始时加载到 system prompt。严格边界：只存不能从代码重新推导的信息。

### 11. 管道式 System Prompt 组装

`SystemPromptBuilder` 从 6 个独立段落组装 system prompt：

1. 核心身份与规则
2. 工具列表
3. Skill 目录
4. Memory 内容
5. CLAUDE.md 指令链（用户级 → 项目级）
6. 动态上下文（日期、目录、平台、权限模式）

每轮循环重新构建，新保存的 memory、切换的模式立即生效。

### 12. 错误恢复

三条恢复路径，各自独立的重试预算：

- 输出截断（max_tokens）→ 注入续写提示，重试
- Prompt 过长 → 压缩历史，重试
- 网络/限流 → 指数退避 + 随机抖动，重试

所有重试耗尽 → 优雅失败。

### 13. 联网搜索 + 本地 RAG

- Tavily 联网搜索，获取训练截止后的新信息
- 基于 Chroma 的本地向量库 + 精选知识库
- Manifest 增量更新机制，自动去重

### 14. 结构化输出

研究型请求格式化为稳定结构：问题理解 → 关键发现 → 分析结论 → 推荐建议 → 来源引用。

## 当前架构

```text
axon/
├── main.py
├── src/axon/
│   ├── agent/
│   │   ├── loop.py              # 手写 agent loop + 错误恢复
│   │   ├── planner.py           # 持久化任务图 (TaskManager)
│   │   ├── todo.py              # 会话级规划 (TodoManager)
│   │   ├── background.py        # 线程后台执行
│   │   ├── continuation.py      # 任务完成后自动续跑
│   │   ├── subagent.py          # 隔离 context 的 subagent 引擎
│   │   ├── skills.py            # 按需 skill 注册表
│   │   ├── compact.py           # 三层上下文压缩
│   │   ├── permission.py        # 四步权限管道
│   │   ├── hooks.py             # 事件驱动 hook 系统
│   │   ├── memory.py            # 跨会话记忆管理
│   │   ├── prompt_builder.py    # 管道式 system prompt 组装
│   │   └── recovery.py          # 错误分类与重试
│   ├── tools/
│   │   ├── file_ops.py          # bash, read_file, write_file, edit_file
│   │   ├── task_tools.py        # 任务与后台工具
│   │   ├── todo_tools.py        # 会话计划工具
│   │   ├── skill_tools.py       # load_skill 工具
│   │   ├── memory_tools.py      # save_memory 工具
│   │   ├── compact_tools.py     # 手动压缩触发
│   │   ├── rag_tool.py          # RAG 检索工具
│   │   ├── web_search.py        # Tavily 联网搜索
│   │   └── subagent_tools.py    # 异步 subagent 委托
│   ├── rag/
│   │   └── store.py             # Chroma 向量库封装
│   ├── prompts/
│   │   └── system.txt           # 核心 prompt 模板
│   ├── utils/
│   │   ├── logger.py
│   │   └── config_loader.py
│   └── config/
│       └── settings.yaml
├── skills/                       # Skill markdown 文件
├── data/knowledge/               # RAG 知识库
└── .memory/                      # 持久化记忆存储
```

## 技术栈

- Python
- LangChain（tool schema 和模型集成 — 作为集成层使用，不是黑盒 runtime）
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

## 项目目标

axon 的目标是成为一个**结构清楚、可解释、面向产品的 agent 系统**，能够展示：

- 对 agent runtime 内部机制的深入理解
- 每一层的工程 trade-off
- 产品级机制（权限、恢复、记忆、压缩）
- 工具编排与多 agent 委托
- 外部知识接入
- 面向用户的结果设计

---

> `axon` 不只是一个 prompt 包装器，而是一个有意手工组装出来的 agent runtime，具备规划、持久化、权限、钩子、记忆、错误恢复、上下文压缩和面向用户的结构化输出能力。
