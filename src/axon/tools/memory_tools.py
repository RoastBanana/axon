from langchain_core.tools import tool
from axon.agent.memory import MemoryManager

MEMORY_MGR: MemoryManager = None


def init_memory_tools(memory_mgr: MemoryManager):
    global MEMORY_MGR
    MEMORY_MGR = memory_mgr


@tool(description="""Save a persistent memory that survives across sessions.

Types:
- user: preferences (e.g. "prefers tabs", "likes concise answers")
- feedback: corrections (e.g. "don't use mock-heavy tests")
- project: non-obvious project conventions (e.g. "this dir can't be changed due to compliance")
- reference: external resource pointers (e.g. "issue board at jira.xxx.com")

Do NOT save: file structure, current task state, secrets, anything easily re-read from code.""")
def save_memory(name: str, description: str, type: str, content: str) -> str:
    return MEMORY_MGR.save_memory(name, description, type, content)