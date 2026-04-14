# LangChain Agents

Official URL: https://docs.langchain.com/oss/python/langchain/agents

## Key Points
- Agents combine a language model with tools so the system can reason, act, observe results, and continue until a stop condition is reached.
- `create_agent` provides a production-ready, graph-based runtime built on LangGraph.
- The core agent loop follows the ReAct pattern, alternating between model reasoning and tool execution.
- Models can be configured statically at creation time or selected dynamically at runtime through middleware.
- Tools can be static or dynamically filtered and registered based on state, permissions, context, or external registries.
- Middleware is a central extension point for prompt shaping, model routing, tool filtering, logging, and guardrails.
- Agents support custom system prompts, including dynamic prompts generated from runtime context.
- Structured output is supported through provider-native strategies or tool-based strategies.
- Agent memory is handled through message state, with optional custom state schemas for extra short-term memory.
- Invocation follows LangGraph state semantics, and agents support both `invoke` and streaming methods.

## Best For
LangChain agents are best for tool-using systems that need a ready-made runtime, middleware hooks, structured output, and gradual customization without dropping immediately to low-level orchestration.
