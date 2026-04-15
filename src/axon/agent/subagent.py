"""axon subagent - isolated context execution."""

import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from axon.utils.logger import logger
from axon.tools.file_ops import bash, read_file, write_file, edit_file

# =============================================================================
# AGENT TYPE REGISTRY - 可扩展的agent类型系统
# =============================================================================

AGENT_TYPES = {
    "explore": {
        "description": "Read-only agent for searching and analyzing code",
        "tools": ["bash", "read_file"],  # 只读！
        "system": "You are an exploration agent. Search and analyze, but NEVER modify files. Return a concise summary.",
    },
    "code": {
        "description": "Full agent for implementing features and fixing bugs",
        "tools": "*",  # 全部工具
        "system": "You are a coding agent. Implement requested changes efficiently. Return a summary of what was done.",
    },
    "plan": {
        "description": "Planning agent for design work",
        "tools": ["bash", "read_file"],
        "system": "You are a planning agent. Analyze the codebase and output a numbered implementation plan. Do NOT make any changes.",
    },
}


def create_subagent_llm() -> ChatOpenAI:
    """Create a separate LLM instance for subagent."""
    return ChatOpenAI(
        base_url=os.getenv("OPENAI_BASE_URL"),
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("MODEL_ID", "qwen3.5-plus"),
    )


def run_subagent(
    prompt: str,
    agent_type: str = "explore",
    base_tools: list = None,
    workdir: str = ".",
    max_turns: int = 30,
) -> str:
    """
    在隔离的context中执行subagent任务。
    
    关键设计：
    1. 独立的messages - 不继承父agent历史
    2. 限制的工具集 - 按agent_type过滤
    3. 只返回summary - 不污染父context
    4. max_turns - 防止无限循环
    """
    if base_tools is None:
        raise ValueError("base_tools required")
    
    config = AGENT_TYPES.get(agent_type)
    if not config:
        return f"Error: Unknown agent type '{agent_type}'"
    
    # 根据类型筛选工具
    allowed = config.get("tools", "*")
    if allowed == "*":
        sub_tools = base_tools
    else:
        sub_tools = [t for t in base_tools if t.name in allowed]
    
    # 关键：独立的messages！
    sub_messages = [
        SystemMessage(content=config["system"]),
        HumanMessage(content=prompt)
    ]
    
    # 创建独立的LLM
    sub_llm = create_subagent_llm()
    sub_model = sub_llm.bind_tools(sub_tools)
    tool_map = {t.name: t for t in sub_tools}
    
    logger.info(f"[subagent] Spawning {agent_type}: {prompt[:50]}...")
    
    # 独立循环
    for turn in range(max_turns):
        ai_msg = sub_model.invoke(sub_messages)
        sub_messages.append(ai_msg)
        
        if not ai_msg.tool_calls:
            # 只返回最终结果！
            return ai_msg.content or "(no output)"
        
        # 执行工具
        for tc in ai_msg.tool_calls:
            tool_obj = tool_map.get(tc["name"])
            if tool_obj:
                output = tool_obj.invoke(tc["args"])
            else:
                output = f"Unknown tool: {tc['name']}"
            
            sub_messages.append(ToolMessage(
                content=str(output),
                tool_call_id=tc["id"],
                name=tc["name"]
            ))
    
    return f"Subagent exceeded max turns ({max_turns})"


def get_tools_for_agent(agent_type: str, base_tools: list) -> list:
    """Filter tools based on agent type."""
    allowed = AGENT_TYPES.get(agent_type, {}).get("tools", "*")
    if allowed == "*":
        return base_tools
    return [t for t in base_tools if t.name in allowed]