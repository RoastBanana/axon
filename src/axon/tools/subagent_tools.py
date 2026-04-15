from langchain_core.tools import tool
from axon.agent.subagent import run_subagent, AGENT_TYPES

BASE_TOOLS = None
BG_MANAGER = None


def init_subagent_tools(base_tools, bg_manager=None):
    global BASE_TOOLS, BG_MANAGER
    BASE_TOOLS = base_tools
    BG_MANAGER = bg_manager


@tool(
    description="""Spawn a subagent for a focused subtask.

Subagents run in ISOLATED context - they don't see parent's history.
Runs in background — results arrive via background notifications.

Agent types:
- explore: Read-only, for searching and analyzing
- code: Full implementation capabilities
- plan: Planning and design (read-only)

Example:
- task(prompt="Find all auth-related files", agent_type="explore")
- task(prompt="Add logging to user.py", agent_type="code")
"""
)
def task(prompt: str, agent_type: str = "explore", description: str = None) -> str:
    if BASE_TOOLS is None:
        return "Error: Subagent not initialized."

    if agent_type not in AGENT_TYPES:
        return f"Error: Unknown agent type. Available: {list(AGENT_TYPES.keys())}"

    if BG_MANAGER is None:
        return run_subagent(prompt=prompt, agent_type=agent_type, base_tools=BASE_TOOLS)

    label = description or f"subagent:{agent_type} - {prompt[:60]}"
    return BG_MANAGER.run_callable(
        run_subagent,
        kwargs={"prompt": prompt, "agent_type": agent_type, "base_tools": BASE_TOOLS},
        description=label,
    )
