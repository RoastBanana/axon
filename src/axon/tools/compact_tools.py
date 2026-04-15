from langchain_core.tools import tool

@tool(description="Summarize earlier conversation so work can continue in a smaller context.")
def compact(focus: str = "") -> str:
    """手动触发压缩。focus 参数让模型指定要重点保留什么。"""
    return f"Compacting conversation... focus={focus}"