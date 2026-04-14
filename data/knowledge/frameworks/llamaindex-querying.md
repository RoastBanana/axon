# LlamaIndex Querying

Official URL: https://developers.llamaindex.ai/python/framework/understanding/rag/querying/

## Key Points
- Querying is the stage of a RAG pipeline that turns indexed data into an answerable response path.
- In LlamaIndex, querying is supported by modular abstractions such as query engines, retrievers, node postprocessors, routers, and response synthesizers.
- Retrievers are responsible for selecting relevant nodes or documents for a query.
- Response synthesizers turn retrieved context into final answers.
- Node postprocessors allow refinement of retrieved results before synthesis.
- Routers support dispatching a query to different tools, engines, or retrieval strategies.
- Structured output options exist for cases where responses must fit a schema or typed format.
- Querying is treated as configurable and composable, not a single fixed retrieval pipeline.
- The docs separate conceptual querying guidance from deployable query engine modules and response modes.

## Best For
LlamaIndex querying is best for RAG systems where you need to tune retrieval, reranking, routing, and answer synthesis instead of relying on a one-size-fits-all query flow.
