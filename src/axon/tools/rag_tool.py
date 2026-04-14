from langchain_core.tools import tool

_retriever = None


def init_rag_tool(retriever):
    global _retriever
    _retriever = retriever


@tool(description="Search the local knowledge base for relevant information.")
def rag_search(query: str) -> str:
    if not _retriever:
        return "Error: RAG not initialized. Ingest documents first."
    docs = _retriever.invoke(query)
    if not docs:
        return "No relevant documents found."
    results = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "unknown")
        results.append(f"[{i}] (source: {source})\n{doc.page_content[:500]}")
    return "\n\n".join(results)
