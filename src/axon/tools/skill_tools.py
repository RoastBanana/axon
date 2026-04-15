from langchain_core.tools import tool
from axon.agent.skills import SkillRegistry

REGISTRY: SkillRegistry = None


def init_skill_tools(registry: SkillRegistry):
    global REGISTRY
    REGISTRY = registry


@tool(description="Load the full body of a named skill into the current context. "
      "Use this when a task needs specialized instructions before you act.")
def load_skill(name: str) -> str:
    return REGISTRY.load_full_text(name)