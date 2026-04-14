from langchain_core.tools import tool
from axon.agent.planner import TaskManager
from axon.agent.background import BackgroundManager

TASKS: TaskManager = None
BG: BackgroundManager = None


def init_task_tools(tasks: TaskManager):
    global TASKS
    TASKS = tasks


def init_bg_tools(bg: BackgroundManager):
    global BG
    BG = bg


@tool(description="Create a new task. 'subject' is a short title.")
def task_create(subject: str, description: str = "") -> str:
    return TASKS.create(subject, description)


@tool(description="Get full details of a task by ID.")
def task_get(task_id: int) -> str:
    return TASKS.get(task_id)


@tool(description="List all tasks with status summary.")
def task_list() -> str:
    return TASKS.list_all()


@tool(description="Update a task. Use addBlockedBy/removeBlockedBy for dependencies.")
def task_update(
    task_id: int,
    status: str = None,
    addBlockedBy: list[int] = None,
    removeBlockedBy: list[int] = None,
) -> str:
    return TASKS.update(task_id, status, addBlockedBy, removeBlockedBy)


@tool(description="Run a command in the background. Returns task_id immediately.")
def background_run(command: str) -> str:
    return BG.run(command)


@tool(description="Check background task status. Omit task_id to list all.")
def check_background(task_id: str = None) -> str:
    return BG.check(task_id)
