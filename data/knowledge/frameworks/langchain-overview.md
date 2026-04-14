# LangChain Overview

Official URL: https://docs.langchain.com/oss/python/langchain/overview

## Key Points
- LangChain is an open source framework for building LLM-powered agents and applications.
- It provides a prebuilt agent architecture plus integrations across model and tool providers.
- LangChain standardizes model interfaces, making provider swapping easier and reducing lock-in.
- It is positioned as a fast starting point for custom agents and autonomous applications.
- LangChain agents are built on top of LangGraph, inheriting durable execution, streaming, persistence, and human-in-the-loop support.
- You do not need to know LangGraph to use basic LangChain agents.
- `create_agent` is the main high-level entry point for creating a production-ready agent quickly.
- LangSmith is the recommended observability layer for tracing, debugging, and evaluation.
- LangChain sits between higher-level batteries-included agent products and lower-level orchestration with LangGraph.

## Best For
LangChain is best for quickly building custom agents or LLM applications when you want a high-level framework with flexible model and tool integrations.
