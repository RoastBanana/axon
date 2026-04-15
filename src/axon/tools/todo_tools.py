from langchain_core.tools import tool
from axon.agent.todo import TodoManager

TODO: TodoManager = None

def init_todo(todo_mgr: TodoManager):
    global TODO
    TODO = todo_mgr

@tool(description="""Rewrite the current session plan for multi-step work.
Each item needs: content (string), status (pending|in_progress|completed).
Only ONE item can be in_progress at a time. Max 12 items.""")
def todo(items: list[dict]) -> str:
    return TODO.update(items)