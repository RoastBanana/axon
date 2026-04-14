# LangGraph Overview

Official URL: https://docs.langchain.com/oss/python/langgraph/overview

## Key Points
- LangGraph is a low-level orchestration framework and runtime for long-running, stateful agents and workflows.
- It focuses on orchestration rather than prompt abstractions or prebuilt high-level agent behavior.
- It is designed for advanced use cases that need durable execution, state management, and heavy customization.
- LangGraph supports durable execution so workflows can persist through failures and resume from where they stopped.
- It supports human-in-the-loop patterns by letting developers inspect and modify state during execution.
- Memory support covers both short-term working state and longer-term persistence across sessions.
- LangGraph includes streaming support for intermediate progress and outputs.
- LangChain agents are built on top of LangGraph, but LangGraph can also be used independently.
- LangSmith is the recommended companion for tracing, debugging, evaluation, and deployment.
- The programming model is graph-based, using nodes and edges to define workflow execution.

## Best For
LangGraph is best for advanced agent systems and stateful workflows where you need explicit control over execution, state transitions, persistence, and human intervention.
