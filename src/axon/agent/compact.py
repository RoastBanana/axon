"""Context compact — keep the active context small enough to keep working."""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

PERSIST_THRESHOLD = 30000
PREVIEW_CHARS = 2000
KEEP_RECENT_RESULTS = 3
CONTEXT_LIMIT = 50000


@dataclass
class CompactState:
    has_compacted: bool = False
    last_summary: str = ""
    recent_files: list[str] = field(default_factory=list)


def track_recent_file(state: CompactState, path: str):
    """记录最近碰过的文件，压缩后用于提示模型。"""
    if path in state.recent_files:
        state.recent_files.remove(path)
    state.recent_files.append(path)
    if len(state.recent_files) > 5:
        state.recent_files[:] = state.recent_files[-5:]


def estimate_context_size(messages: list) -> int:
    """粗略估算上下文大小。"""
    return len(str(messages))


# ── 第1层：大输出落盘 ──

def persist_large_output(output: str, tool_use_id: str, output_dir: Path) -> str:
    """超过阈值的输出写磁盘，只留预览。"""
    if len(output) <= PERSIST_THRESHOLD:
        return output

    output_dir.mkdir(parents=True, exist_ok=True)
    stored_path = output_dir / f"{tool_use_id}.txt"
    if not stored_path.exists():
        stored_path.write_text(output)

    preview = output[:PREVIEW_CHARS]
    return (
        "<persisted-output>\n"
        f"Full output saved to: {stored_path}\n"
        f"Preview:\n{preview}\n"
        "</persisted-output>"
    )


# ── 第2层：旧 tool_result 微压缩 ──

def micro_compact(messages: list) -> list:
    """只保留最近 N 个 ToolMessage 的完整内容，更旧的替换成占位符。"""
    from langchain_core.messages import ToolMessage

    # 收集所有 ToolMessage 的索引
    tool_indices = [i for i, m in enumerate(messages) if isinstance(m, ToolMessage)]

    if len(tool_indices) <= KEEP_RECENT_RESULTS:
        return messages

    # 旧的替换成占位
    old_indices = tool_indices[:-KEEP_RECENT_RESULTS]
    for idx in old_indices:
        msg = messages[idx]
        if len(msg.content) > 120:
            messages[idx] = ToolMessage(
                content="[Earlier tool result compacted. Re-run the tool if needed.]",
                tool_call_id=msg.tool_call_id,
                name=msg.name,
            )
    return messages


# ── 第3层：整体历史摘要 ──

def summarize_history(messages: list, llm: ChatOpenAI) -> str:
    """用 LLM 把整段对话压缩成一份可续写的摘要。"""
    conversation = str(messages)[:80000]
    prompt = (
        "Summarize this coding-agent conversation so work can continue.\n"
        "Preserve:\n"
        "1. The current goal and success criteria\n"
        "2. Completed work and key decisions\n"
        "3. Files read or changed\n"
        "4. Remaining next steps\n"
        "5. User constraints and preferences\n"
        "Be compact but concrete.\n\n"
        f"{conversation}"
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content.strip()


def compact_history(messages: list, state: CompactState, llm: ChatOpenAI) -> list:
    """替换整个历史为一条摘要消息。"""
    summary = summarize_history(messages, llm)

    if state.recent_files:
        recent = "\n".join(f"- {p}" for p in state.recent_files)
        summary += f"\n\nRecent files to reopen if needed:\n{recent}"

    state.has_compacted = True
    state.last_summary = summary

    return [
        HumanMessage(content=(
            "This conversation was compacted so the agent can continue working.\n\n"
            f"{summary}"
        ))
    ]