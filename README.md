# axon

An AI research agent that turns vague questions into structured analysis.

`axon` is a user-facing agent project focused on **research, comparison, and information synthesis**. It combines a hand-written agent loop with task planning, background execution, web search, and local RAG to produce structured answers instead of ad-hoc chat responses.

## Why this project exists

Most agent demos stop at:

- a system prompt
- a few tools
- a basic tool-calling loop

`axon` is designed to go one step further.

It explores what makes an agent feel closer to a **real product**:

- task planning instead of one-shot responses
- persistent task state instead of only in-context memory
- background job execution for long-running operations
- structured outputs for users, not just developers
- external knowledge access via web search and local RAG

## What axon does

`axon` is currently optimized for **research-style tasks**.

Given a user request like:

> Compare LangChain and LlamaIndex for building knowledge-base agents.

axon can:

1. break the request into subtasks
2. track those subtasks with a persistent task system
3. search the web for fresh information
4. query a local knowledge base through RAG
5. use background tasks for slow operations
6. return a structured research answer with sources

## Core capabilities

### 1. Hand-written agent loop

This project does **not** rely on a high-level `create_agent(...)` wrapper as its core runtime.

Instead, it uses a hand-written loop that explicitly controls:

- model invocation
- tool dispatch
- tool result injection
- continuation after background events

This keeps the runtime transparent and extensible.

### 2. Task planning and persistence

axon includes a `TaskManager` that stores tasks as JSON files and supports:

- task creation
- task status updates
- dependency tracking with `blockedBy`
- persistence across process restarts

This allows the agent to manage multi-step work as an external state system rather than relying only on the conversation history.

### 3. Background task execution + continuation

Long-running commands can be sent to the background. When a background task finishes, axon can continue the session automatically through a continuation runner instead of waiting for the user to say “continue”.

### 4. Web search

axon integrates Tavily as an online search tool, which gives the agent access to information outside the model’s training cutoff.

### 5. Local RAG knowledge base

axon uses Chroma as a lightweight local vector store.

Current knowledge base content includes curated summaries of official LangChain / LangGraph / LlamaIndex documentation.

### 6. Subagent delegation

axon supports spawning subagents with **isolated context** for focused subtasks. This keeps the main conversation clean by preventing intermediate exploration details from polluting the parent context.

- **Context isolation**: Each subagent has its own message list, not inheriting parent history
- **Type-based tool restriction**: Agent types (explore, code, plan) have different tool permissions
- **Summary-only return**: Subagents only return final summaries, not full execution history
- **Safety bounds**: Max turns limit prevents infinite loops

This is a core pattern for building multi-agent orchestration systems.

### 7. Structured output

Research-style requests are formatted into stable sections such as:

- Question Understanding
- Key Findings
- Analysis
- Recommendation
- Sources

This makes results easier to read and more product-like than raw chat output.

## Current architecture

```text
axon/
├── main.py
├── src/axon/
│   ├── agent/
│   │   ├── loop.py
│   │   ├── planner.py
│   │   ├── background.py
│   │   ├── continuation.py
│   │   └── subagent.py        # NEW: subagent execution engine
│   ├── tools/
│   │   ├── file_ops.py
│   │   ├── task_tools.py
│   │   ├── rag_tool.py
│   │   ├── web_search.py
│   │   └── subagent_tools.py # NEW: task delegation tool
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

## Example demo scenarios

### Demo 1 — Research comparison

```text
Compare LangChain and LlamaIndex for knowledge-base agents.
```

Expected behavior:

- create research subtasks
- use RAG + web search
- synthesize a structured answer
- include sources

### Demo 2 — Background execution

```text
Run `sleep 10 && echo done` in the background, then continue.
```

Expected behavior:

- start a background task immediately
- avoid blocking the main flow
- continue the session automatically when the task finishes

### Demo 3 — Persistent task system

```text
Create 3 tasks: Setup project, Write code, Write tests. Make them depend on each other in order.
```

Expected behavior:

- create tasks with dependencies
- persist them to disk
- allow the agent to retrieve them after restart

### Demo 4 — Subagent delegation

```text
Find all files related to authentication in this project, then summarize what you found.
```

Expected behavior:

- spawn a subagent with isolated context
- explore agent searches files with read-only tools
- subagent returns only a concise summary
- main conversation stays clean without exploration noise

## Tech stack

- Python
- LangChain (tool schemas / model integration)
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

## Notes on RAG

The project uses a small curated local knowledge base rather than blindly ingesting whole websites.

This is intentional:

- less noise
- more reliable retrieval
- easier debugging
- easier explanation during interviews

## Why not build the whole runtime around `create_agent(...)`?

Because the point of this project is to understand and control the runtime itself.

High-level wrappers are useful, but they hide the exact places where advanced features need to be inserted, such as:

- background continuation
- custom task-state persistence
- notification injection
- future context compaction
- future memory and recovery policies

In `axon`, LangChain is used as an **integration layer**, not as a black-box runtime.

## Current limitations

- No UI yet (currently CLI-based)
- No long-term memory system yet
- No context compaction yet
- No explicit error-recovery policy yet
- RAG corpus is still small and curated manually

## Features already implemented

- [x] Hand-written agent loop
- [x] Task planning and persistence
- [x] Background task execution + continuation
- [x] Web search
- [x] Local RAG knowledge base
- [x] Subagent delegation
- [x] Structured output

## Roadmap

- [ ] Add long-term memory
- [ ] Add context compaction
- [ ] Add error recovery policies
- [ ] Add a simple user-facing UI
- [ ] Expand the local knowledge base
- [ ] Add evaluation / quality checks for research outputs

## Project goal

The goal of axon is not to be the biggest agent framework.

The goal is to be a **clear, explainable, product-oriented agent system** that shows:

- runtime understanding
- engineering trade-offs
- tool orchestration
- external knowledge integration
- product-oriented output design

---

If you are evaluating this project for an agent / AI product role, the key point is this:

> `axon` is not just a prompt wrapper. It is a deliberately hand-assembled agent runtime with planning, persistence, background execution, search, and structured user-facing outputs.
