"""Subagent tool definitions."""

from langchain_core.tools import tool
from axon.agent.subagent import run_subagent, AGENT_TYPES, get_tools_for_agent

BASE_TOOLS = None


def init_subagent_tools(base_tools):
    """Initialize with base tools (excludes task tool itself!)."""
    global BASE_TOOLS
    # 不包含task工具，防止无限递归
    BASE_TOOLS = base_tools


@tool(description="""Spawn a subagent for a focused subtask.

Subagents run in ISOLATED context - they don't see parent's history.
Use this to keep the main conversation clean.

Agent types:
- explore: Read-only, for searching and analyzing
- code: Full implementation capabilities  
- plan: Planning and design (read-only)

Example:
- task(prompt="Find all auth-related files", agent_type="explore")
- task(prompt="Add logging to user.py", agent_type="code")
""")
def task(prompt: str, agent_type: str = "explore", description: str = None) -> str:
    """Run a subtask in a clean subagent context."""
    if BASE_TOOLS is None:
        return "Error: Subagent not initialized. Call init_subagent_tools() first."
    
    if agent_type not in AGENT_TYPES:
        return f"Error: Unknown agent type. Available: {list(AGENT_TYPES.keys())}"
    
    return run_subagent(
        prompt=prompt,
        agent_type=agent_type,
        base_tools=BASE_TOOLS,
    )