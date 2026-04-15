"""axon agent loop"""

import time
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from axon.utils.logger import logger
from axon.agent.compact import (
    CompactState,
    micro_compact,
    compact_history,
    persist_large_output,
    estimate_context_size,
    CONTEXT_LIMIT,
)
from axon.agent.recovery import (
    MAX_RECOVERY_ATTEMPTS, CONTINUATION_MESSAGE,
    backoff_delay, classify_error,
)
from axon.agent.compact import compact_history


def create_llm() -> ChatOpenAI:
    return ChatOpenAI(
        base_url=os.getenv("OPENAI_BASE_URL"),
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("MODEL_ID", "qwen3.5-plus"),
    )


def agent_loop(
    messages,
    llm,
    tools,
    tool_map,
    system_prompt=None,  # 保留向后兼容
    prompt_builder=None,
    bg_manager=None,
    todo_manager=None,
    compact_state=None,
    output_dir=None,
    permission_mgr=None,
    hook_manager=None,
):
    max_output_recovery = 0

    """Core agent loop."""
    while True:
        # 每轮重新组装 system prompt
        if prompt_builder:
            current_system = prompt_builder.build()
        else:
            current_system = system_prompt or ""

        # ── 第2层：微压缩旧 tool_result ──
        if compact_state:
            messages[:] = micro_compact(messages)

        # ── 第3层：整体过长时自动压缩 ──
        if compact_state and estimate_context_size(messages) > CONTEXT_LIMIT:
            logger.info("[auto compact]")
            messages[:] = compact_history(messages, compact_state, llm)

        # 1. drain background notifications if available
        if bg_manager:
            notifs = bg_manager.drain_notifications()
            if notifs:
                notif_text = "\n".join(
                    f"[bg:{n['task_id']}] {n['status']}: {n['result']}"
                    for n in notifs)
                messages.append(
                    HumanMessage(
                        content=
                        f"<background-results>\n{notif_text}\n</background-results>"
                    ))

        # 2. call model
        # ── LLM 调用 + 错误恢复 ──
        current_system = prompt_builder.build() if prompt_builder else (system_prompt or "")

        ai_msg = None
        for attempt in range(MAX_RECOVERY_ATTEMPTS + 1):
            try:
                model_with_tools = llm.bind_tools(tools)
                ai_msg = model_with_tools.invoke(
                    [SystemMessage(content=current_system), *messages]
                )
                break  # 成功

            except Exception as e:
                error_kind = classify_error(str(e))

                if error_kind == "compact" and compact_state:
                    logger.info(f"[Recovery] Prompt too long. Compacting... (attempt {attempt + 1})")
                    messages[:] = compact_history(messages, compact_state, llm)
                    continue

                if error_kind == "backoff" and attempt < MAX_RECOVERY_ATTEMPTS:
                    delay = backoff_delay(attempt)
                    logger.info(f"[Recovery] {e}. Retrying in {delay:.1f}s ({attempt + 1}/{MAX_RECOVERY_ATTEMPTS})")
                    time.sleep(delay)
                    continue

                logger.error(f"[Error] Unrecoverable: {e}")
                return

        if ai_msg is None:
            logger.error("[Error] No response after retries.")
            return

        messages.append(ai_msg)

        # ── 路径1：max_tokens 续写 ──
        # LangChain 的 response_metadata 里有 finish_reason
        finish_reason = ai_msg.response_metadata.get("finish_reason", "")
        if finish_reason == "length":  # LangChain 用 "length" 而不是 "max_tokens"
            max_output_recovery += 1
            if max_output_recovery <= MAX_RECOVERY_ATTEMPTS:
                logger.info(f"[Recovery] Output truncated ({max_output_recovery}/{MAX_RECOVERY_ATTEMPTS})")
                messages.append(HumanMessage(content=CONTINUATION_MESSAGE))
                continue
            else:
                logger.error("[Error] Output recovery exhausted.")
                return

        max_output_recovery = 0  # 成功后重置

        # 3. if no tool calls, done
        if not ai_msg.tool_calls:
            return

        # 4. execute each tool call
        for tool_call in ai_msg.tool_calls:
            name = tool_call["name"]
            args = tool_call["args"]

            logger.info(f"[tool] {name}: {args}")

            # ── 权限检查 ──
            if permission_mgr:
                decision = permission_mgr.check(name, args)

                if decision["behavior"] == "deny":
                    output = f"Permission denied: {decision['reason']}"
                    logger.info(f"[DENIED] {name}: {decision['reason']}")
                    messages.append(
                        ToolMessage(content=output,
                                    tool_call_id=tool_call["id"],
                                    name=name))
                    continue

                if decision["behavior"] == "ask":
                    # 非交互模式下可以直接拒绝，或者问用户
                    preview = str(args)[:200]
                    print(f"\n  [Permission] {name}: {preview}")
                    try:
                        answer = input(
                            "  Allow? (y/n/always): ").strip().lower()
                    except (EOFError, KeyboardInterrupt):
                        answer = "n"

                    if answer == "always":
                        permission_mgr.rules.append({
                            "tool": name,
                            "path": "*",
                            "behavior": "allow"
                        })
                        permission_mgr.record_user_decision(True)
                    elif answer in ("y", "yes"):
                        permission_mgr.record_user_decision(True)
                    else:
                        permission_mgr.record_user_decision(False)
                        output = f"Permission denied by user for {name}"
                        messages.append(
                            ToolMessage(content=output,
                                        tool_call_id=tool_call["id"],
                                        name=name))
                        continue

            # ── PreToolUse hook ──
            if hook_manager:
                ctx = {"tool_name": name, "tool_input": args}
                pre = hook_manager.run_hooks("PreToolUse", ctx)

                if pre.exit_code == 1:
                    output = f"Blocked by hook: {pre.message}"
                    messages.append(
                        ToolMessage(content=output,
                                    tool_call_id=tool_call["id"],
                                    name=name))
                    continue

                if pre.exit_code == 2 and pre.message:
                    messages.append(
                        HumanMessage(content=f"[Hook]: {pre.message}"))

            # ── 执行工具 ──
            tool_obj = tool_map.get(name)
            if tool_obj:
                try:
                    output = tool_obj.invoke(args)
                except Exception as e:
                    output = f"Error: {e}"
            else:
                output = f"Unknown tool: {name}"

            logger.info(f"[result] {str(output)[:200]}")
            # ── 第1层：大输出落盘 ──
            if compact_state and output_dir:
                output = persist_large_output(str(output), tool_call["id"],
                                              output_dir)
            messages.append(
                ToolMessage(
                    content=str(output),
                    tool_call_id=tool_call["id"],
                    name=name,
                ))
        # 在执行完所有工具后，检查是否需要提醒更新计划
        if todo_manager:
            used_todo = any(tc["name"] == "todo" for tc in ai_msg.tool_calls)
            if used_todo:
                todo_manager.state.rounds_since_update = 0
            else:
                todo_manager.note_round_without_update()
                reminder = todo_manager.reminder()
                if reminder:
                    # 在 tool_result 消息前插入提醒
                    messages.append(HumanMessage(content=reminder))
