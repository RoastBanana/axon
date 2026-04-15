import os
from threading import Thread
import time
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.embeddings import DashScopeEmbeddings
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
from axon.tools.rag_tool import rag_search
from axon.tools.web_search import web_search
from axon.tools.subagent_tools import task, init_subagent_tools

load_dotenv()

WORKDIR = Path.cwd()
TASKS_DIR = WORKDIR / ".tasks"
KNOWLEDGE_DIR = WORKDIR / "data" / "knowledge"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")

PROMPT_PATH = (Path(__file__).resolve().parent / "src" / "axon" / "prompts" /
               "system.txt")
SYSTEM = PROMPT_PATH.read_text(encoding="utf-8")

tasks_manager = TaskManager(TASKS_DIR)
bg_manager = BackgroundManager(str(WORKDIR))

init_task_tools(tasks_manager)
init_bg_tools(bg_manager)
embedding_model = DashScopeEmbeddings(
    model=EMBEDDING_MODEL
)
vector_store = VectorStore(
    collection_name=settings.get("rag", {}).get("collection_name", "axon_kb"),
    embedding=embedding_model,
    persist_dir=str(WORKDIR / settings.get("rag", {}).get("persist_directory", ".chroma_db")),
    chunk_size=settings.get("rag", {}).get("chunk_size", 1000),
    chunk_overlap=settings.get("rag", {}).get("chunk_overlap", 200),
)

if KNOWLEDGE_DIR.exists():
    vector_store.ingest_directory(KNOWLEDGE_DIR)

retriever = vector_store.get_retriever(
    k=settings.get("rag", {}).get("k", 4)
)
init_rag_tool(retriever)

llm = create_llm()


# 基础tools (不包含task)
BASE_TOOLS = [bash, read_file, write_file, edit_file]
init_subagent_tools(BASE_TOOLS)

# 完整tool_list
tool_list = [
    *BASE_TOOLS,  # bash, read_file, write_file, edit_file
    task_create, task_get, task_list, task_update,
    background_run, check_background,
    rag_search, web_search,
    task, 
]
tool_map = {t.name: t for t in tool_list}


def main():
    session = {
        "messages": [],
        "status": "idle",  # idle | running
    }
    continuation_runner = ContinuationRunner(
        llm=llm,
        tools=tool_list,
        tool_map=tool_map,
        system_prompt=SYSTEM,
        bg_manager=bg_manager,
    )
    def watcher():
        while True:
            continuation_runner.maybe_continue(session)
            time.sleep(0.5)

    Thread(target=watcher, daemon=True).start()
    while True:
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
                system_prompt=SYSTEM,
                bg_manager=None,
            )
        finally:
            session["status"] = "idle"

        last = session["messages"][-1]
        if hasattr(last, "content") and isinstance(last.content, str):
            print(last.content)
        print()


if __name__ == "__main__":
    main()
