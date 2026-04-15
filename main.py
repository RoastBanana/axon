import os
from threading import Thread
import time
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_core.tools import tool
from axon.rag.store import VectorStore
from axon.tools.rag_tool import rag_search, init_rag_tool
from axon.utils.config_loader import settings
from langchain_core.messages import HumanMessage
from axon.agent.continuation import ContinuationRunner
from axon.agent.loop import create_llm, agent_loop
from axon.agent.planner import TaskManager
from axon.agent.background import BackgroundManager
from axon.tools.file_ops import bash, read_file, write_file, edit_file
from axon.tools.task_tools import (
    task_create,
    task_get,
    task_list,
    task_update,
    background_run,
    check_background,
    init_task_tools,
    init_bg_tools,
)
from axon.tools.web_search import web_search
from axon.tools.subagent_tools import task, init_subagent_tools
from axon.agent.todo import TodoManager
from axon.tools.todo_tools import todo, init_todo
from axon.agent.skills import SkillRegistry
from axon.tools.skill_tools import load_skill, init_skill_tools
from axon.agent.compact import CompactState
from axon.tools.compact_tools import compact
from axon.agent.permission import PermissionManager
from axon.agent.hooks import HookManager, HookResult
from axon.agent.memory import MemoryManager
from axon.tools.memory_tools import save_memory, init_memory_tools
from axon.agent.prompt_builder import SystemPromptBuilder

load_dotenv()

WORKDIR = Path.cwd()
TASKS_DIR = WORKDIR / ".tasks"
KNOWLEDGE_DIR = WORKDIR / "data" / "knowledge"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")
MEMORY_DIR = WORKDIR / ".memory"
PROMPT_PATH = (
    Path(__file__).resolve().parent / "src" / "axon" / "prompts" / "system.txt"
)


memory_mgr = MemoryManager(MEMORY_DIR)
memory_mgr.load_all()
init_memory_tools(memory_mgr)

tasks_manager = TaskManager(TASKS_DIR)
bg_manager = BackgroundManager(str(WORKDIR))
init_task_tools(tasks_manager)
init_bg_tools(bg_manager)

todo_manager = TodoManager()
init_todo(todo_manager)

SKILLS_DIR = WORKDIR / "skills"
skill_registry = SkillRegistry(SKILLS_DIR)
init_skill_tools(skill_registry)

compact_state = CompactState()
OUTPUT_DIR = WORKDIR / ".task_outputs" / "tool-results"

hook_manager = HookManager()


# 注册示例 hook：会话开始时打印欢迎
def on_session_start(ctx):
    print("[Hook] Session started. Welcome to axon!")
    return HookResult(exit_code=0)


# 注册示例 hook：bash 执行后记录审计日志
def audit_bash(ctx):
    cmd = ctx.get("tool_input", {}).get("command", "")
    print(f"[Audit] bash executed: {cmd[:100]}")
    return HookResult(exit_code=0)


hook_manager.register("SessionStart", on_session_start)
hook_manager.register("PostToolUse", audit_bash, matcher="bash")

embedding_model = DashScopeEmbeddings(model=EMBEDDING_MODEL)
vector_store = VectorStore(
    collection_name=settings.get("rag", {}).get("collection_name", "axon_kb"),
    embedding=embedding_model,
    persist_dir=str(
        WORKDIR / settings.get("rag", {}).get("persist_directory", ".chroma_db")
    ),
    chunk_size=settings.get("rag", {}).get("chunk_size", 1000),
    chunk_overlap=settings.get("rag", {}).get("chunk_overlap", 200),
)

if KNOWLEDGE_DIR.exists():
    vector_store.ingest_directory(KNOWLEDGE_DIR)

retriever = vector_store.get_retriever(k=settings.get("rag", {}).get("k", 4))
init_rag_tool(retriever)


llm = create_llm()

BASE_TOOLS = [bash, read_file, write_file, edit_file]
init_subagent_tools(BASE_TOOLS, bg_manager=bg_manager)

# 完整tool_list
tool_list = [
    *BASE_TOOLS,  # bash, read_file, write_file, edit_file
    todo,
    load_skill,
    save_memory,
    task_create,
    task_get,
    task_list,
    task_update,
    background_run,
    check_background,
    rag_search,
    web_search,
    task,
    compact,
]
tool_map = {t.name: t for t in tool_list}


def main():
    hook_manager.run_hooks("SessionStart", {})
    session = {
        "messages": [],
        "status": "idle",
    }

    mode = input("Permission mode (default/plan/auto): ").strip() or "default"
    permission_mgr = PermissionManager(mode=mode)

    prompt_builder = SystemPromptBuilder(
        workdir=WORKDIR,
        core_prompt_path=PROMPT_PATH,
        tools=tool_list,
        skill_registry=skill_registry,
        memory_mgr=memory_mgr,
        permission_mgr=permission_mgr,
    )

    continuation_runner = ContinuationRunner(
        llm=llm,
        tools=tool_list,
        tool_map=tool_map,
        bg_manager=bg_manager,
        prompt_builder=prompt_builder,
        todo_manager=todo_manager,
        compact_state=compact_state,
        output_dir=OUTPUT_DIR,
        permission_mgr=permission_mgr,
        hook_manager=hook_manager,
    )

    def watcher():
        while True:
            continuation_runner.collect()
            time.sleep(0.5)

    Thread(target=watcher, daemon=True).start()

    while True:
        continuation_runner.inject_and_run(session)

        try:
            query = input("axon >> ")
        except (EOFError, KeyboardInterrupt):
            break
        if query.strip().lower() in ("exit", "quit", ""):
            break

        session["messages"].append(HumanMessage(content=query))
        session["status"] = "running"
        try:
            agent_loop(
                messages=session["messages"],
                llm=llm,
                tools=tool_list,
                tool_map=tool_map,
                prompt_builder=prompt_builder,
                bg_manager=bg_manager,
                todo_manager=todo_manager,
                compact_state=compact_state,
                output_dir=OUTPUT_DIR,
                permission_mgr=permission_mgr,
                hook_manager=hook_manager,
            )
        finally:
            session["status"] = "idle"

        last = session["messages"][-1]
        if hasattr(last, "content") and isinstance(last.content, str):
            print(last.content)
        print()


if __name__ == "__main__":
    main()
