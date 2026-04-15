# axon

An AI research agent that turns vague questions into structured analysis.

`axon` is a user-facing agent project focused on **research, comparison, and information synthesis**. It combines a hand-written agent loop with task planning, background execution, web search, local RAG, and a full set of production-grade mechanisms (permission, hooks, memory, error recovery) to produce structured answers instead of ad-hoc chat responses.

## Why this project exists

Most agent demos stop at:

- a system prompt
- a few tools
- a basic tool-calling loop

`axon` is designed to go further — exploring what makes an agent feel closer to a **real product**:

- session-level planning with focus enforcement
- persistent task state with dependency tracking
- background job execution with automatic continuation
- on-demand skill loading instead of bloated prompts
- three-layer context compaction for long conversations
- permission pipeline for tool execution safety
- hook system for extensibility without touching the loop
- cross-session memory for persistent user preferences
- pipeline-assembled system prompt from independent sources
- error recovery with three distinct paths

## Core capabilities

### 1. Hand-written agent loop

This project does **not** rely on a high-level `create_agent(...)` wrapper as its core runtime.

Instead, it uses a hand-written loop that explicitly controls:

- model invocation
- tool dispatch
- tool result injection
- continuation after background events
- error recovery and retry logic

This keeps the runtime transparent and extensible.

### 2. Session planning (TodoManager)

A lightweight in-session planning system that prevents the model from losing track during multi-step tasks.

- Whole-list rewrite semantics (not patch operations)
- Only one item can be `in_progress` at a time (forced focus)
- Automatic reminder injection when the plan goes stale for N rounds

### 3. Task planning and persistence (TaskManager)

A persistent task graph stored as JSON files, supporting:

- task creation and status updates
- dependency tracking with `blockedBy`
- persistence across process restarts

This separates task state from conversation context, solving the long-conversation state loss problem.

### 4. Background task execution + continuation

Long-running commands and subagent tasks run in background threads. When a background task finishes, the continuation runner collects notifications and injects them into the next loop iteration.

### 5. Subagent delegation

Subagents run in **isolated context** with type-based tool restrictions (explore/code/plan). They execute asynchronously via `BackgroundManager.run_callable()` and return only final summaries to keep the parent context clean.

### 6. On-demand skill loading (SkillRegistry)

Skills are markdown files with frontmatter metadata. The system prompt carries only a lightweight catalog (name + description). The model loads full skill content on demand via `load_skill`, keeping the base prompt small and focused.

### 7. Three-layer context compaction

- Layer 1: Large tool outputs persisted to disk, replaced with preview
- Layer 2: Old `ToolMessage` entries replaced with placeholders (keep recent N)
- Layer 3: Full conversation history summarized by LLM when context exceeds threshold

### 8. Permission system

A four-step pipeline for every tool call: deny → mode → allow → ask.

- Three modes: `default`, `plan` (read-only), `auto` (auto-approve safe ops)
- Bash-specific security validator (sudo, rm -rf, shell metacharacters)
- Consecutive denial tracking with mode-switch suggestion

### 9. Hook system

Extensibility without modifying the loop. Three event points:

- `SessionStart`: welcome messages, config loading
- `PreToolUse`: additional checks, input modification (can block)
- `PostToolUse`: audit logging, output annotation

Unified return protocol: 0 = continue, 1 = block, 2 = inject message.

### 10. Cross-session memory

Persistent memory stored as markdown files in `.memory/`, organized by type:

- `user`: preferences
- `feedback`: corrections
- `project`: non-obvious conventions
- `reference`: external resource pointers

Loaded into system prompt at session start. Strict boundary: only store what can't be re-derived from code.

### 11. Pipeline system prompt assembly

`SystemPromptBuilder` assembles the system prompt from 6 independent sections:

1. Core identity and rules
2. Tool listing
3. Skill catalog
4. Memory content
5. CLAUDE.md instruction chain (user-global → project-root)
6. Dynamic context (date, cwd, platform, permission mode)

Rebuilt every loop iteration so changes (new memory, mode switch) take effect immediately.

### 12. Error recovery

Three recovery paths with independent retry budgets:

- Output truncated (`max_tokens`) → inject continuation prompt, retry
- Prompt too long → compact history, retry
- Network/rate limit → exponential backoff with jitter, retry

All retries exhausted → graceful failure.

### 13. Web search + Local RAG

- Tavily for online search beyond training cutoff
- Chroma-based local vector store with curated knowledge base
- Manifest-based incremental ingestion with deduplication

### 14. Structured output

Research requests are formatted into stable sections: Question Understanding → Key Findings → Analysis → Recommendation → Sources.

## Architecture

```text
axon/
├── main.py
├── src/axon/
│   ├── agent/
│   │   ├── loop.py              # Hand-written agent loop with recovery
│   │   ├── planner.py           # Persistent task graph (TaskManager)
│   │   ├── todo.py              # Session-level planning (TodoManager)
│   │   ├── background.py        # Thread-based background execution
│   │   ├── continuation.py      # Auto-continuation on task completion
│   │   ├── subagent.py          # Isolated-context subagent engine
│   │   ├── skills.py            # On-demand skill registry
│   │   ├── compact.py           # Three-layer context compaction
│   │   ├── permission.py        # Four-step permission pipeline
│   │   ├── hooks.py             # Event-based hook system
│   │   ├── memory.py            # Cross-session memory manager
│   │   ├── prompt_builder.py    # Pipeline system prompt assembly
│   │   └── recovery.py          # Error classification and retry
│   ├── tools/
│   │   ├── file_ops.py          # bash, read_file, write_file, edit_file
│   │   ├── task_tools.py        # Task and background tools
│   │   ├── todo_tools.py        # Session plan tool
│   │   ├── skill_tools.py       # load_skill tool
│   │   ├── memory_tools.py      # save_memory tool
│   │   ├── compact_tools.py     # Manual compact trigger
│   │   ├── rag_tool.py          # RAG search tool
│   │   ├── web_search.py        # Tavily web search
│   │   └── subagent_tools.py    # Async subagent delegation
│   ├── rag/
│   │   └── store.py             # Chroma vector store wrapper
│   ├── prompts/
│   │   └── system.txt           # Core prompt template
│   ├── utils/
│   │   ├── logger.py
│   │   └── config_loader.py
│   └── config/
│       └── settings.yaml
├── skills/                       # Skill markdown files
├── data/knowledge/               # RAG knowledge base
└── .memory/                      # Persistent memory store
```

## Tech stack

- Python
- LangChain (tool schemas / model integration — used as integration layer, not black-box runtime)
- Chroma (local vector store)
- Tavily (web search)
- YAML config
- dotenv

## Setup

### 1. Create environment

```bash
uv sync
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your keys:

```env
OPENAI_BASE_URL=...
OPENAI_API_KEY=...
MODEL_ID=...
TAVILY_API_KEY=...
```

### 3. Run

```bash
python main.py
```

## Project goal

The goal of axon is to be a **clear, explainable, product-oriented agent system** that demonstrates:

- deep understanding of agent runtime internals
- engineering trade-offs at every layer
- production-grade mechanisms (permission, recovery, memory, compaction)
- tool orchestration and multi-agent delegation
- external knowledge integration
- product-oriented output design

---

> `axon` is not a prompt wrapper. It is a deliberately hand-assembled agent runtime with planning, persistence, permission, hooks, memory, error recovery, context compaction, and structured user-facing outputs.
