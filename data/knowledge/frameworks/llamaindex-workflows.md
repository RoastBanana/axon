# LlamaAgents Workflows Introduction

Official URL: https://developers.llamaindex.ai/python/llamaagents/workflows/

## Key Points
- A workflow is an event-driven, step-based way to control application execution.
- Applications are broken into steps, and steps are triggered by events that can emit new events.
- This model is intended to handle complex AI application logic more naturally than DAG-only approaches.
- The docs highlight better support for loops, branches, and natural Python development patterns.
- Workflows are implemented by subclassing `Workflow` and defining async `@step` methods.
- `StartEvent` and `StopEvent` are special built-in events that mark workflow entry and exit.
- Step input and output types are inferred from annotations, and the framework validates workflow correctness before running.
- Workflows make async execution a first-class concept.
- The docs position workflows as a strong fit for agentic systems, RAG pipelines, tool use, memory, routing, and human-in-the-loop scenarios.
- Example patterns include loops, parallel execution, planning, checkpointing, and corrective RAG.

## Best For
LlamaAgents workflows are best for event-driven agent workflows that need explicit control over branching, looping, async execution, and complex multi-step orchestration.
