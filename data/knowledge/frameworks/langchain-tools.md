# LangChain Tools

Official URL: https://docs.langchain.com/oss/python/langchain/tools

## Key Points
- Tools are callable functions with defined schemas that extend what agents can do, such as fetching data, executing code, or taking actions.
- The `@tool` decorator is the simplest way to create tools, and function docstrings become model-facing descriptions.
- Type hints are required because they define the input schema exposed to the model.
- Tool names should use `snake_case` for provider compatibility.
- Tool schemas can be customized with Pydantic models or raw JSON schema for richer inputs.
- Tools can access runtime information through `ToolRuntime`, including state, context, store, streaming, execution info, and server info.
- Tools can read short-term state, use immutable invocation context, and persist long-term data through the store.
- Tools may return plain text, structured objects, or `Command` objects when they need to update graph state.
- `ToolNode` is the LangGraph prebuilt node for executing tools with parallel execution, error handling, and state injection.
- Some model providers also support server-side tools like web search or code interpreters.

## Best For
LangChain tools are best for defining safe, schema-driven actions for agents, especially when tools need access to runtime context, memory, or graph state.
