"""axon agent loop"""

import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from axon.utils.logger import logger


def create_llm() -> ChatOpenAI:
    return ChatOpenAI(
        base_url=os.getenv("OPENAI_BASE_URL"),
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("MODEL_ID", "qwen3.5-plus"),
    )


def agent_loop(
    messages: list,
    llm: ChatOpenAI,
    tools: list,
    tool_map: dict,
    system_prompt: str,
    bg_manager=None,
):
    """Core agent loop."""
    while True:
        # 1. drain background notifications if available
        if bg_manager:
            notifs = bg_manager.drain_notifications()
            if notifs:
                notif_text = "\n".join(
                    f"[bg:{n['task_id']}] {n['status']}: {n['result']}" for n in notifs
                )
                messages.append(
                    HumanMessage(
                        content=f"<background-results>\n{notif_text}\n</background-results>"
                    )
                )

        # 2. call model
        model_with_tools = llm.bind_tools(tools)
        ai_msg = model_with_tools.invoke(
            [SystemMessage(content=system_prompt), *messages]
        )
        messages.append(ai_msg)

        # 3. if no tool calls, done
        if not ai_msg.tool_calls:
            return

        # 4. execute each tool call
        for tool_call in ai_msg.tool_calls:
            name = tool_call["name"]
            args = tool_call["args"]

            logger.info(f"[tool] {name}: {args}")

            tool_obj = tool_map.get(name)
            if tool_obj:
                try:
                    output = tool_obj.invoke(args)
                except Exception as e:
                    output = f"Error: {e}"
            else:
                output = f"Unknown tool: {name}"

            logger.info(f"[result] {str(output)[:200]}")

            messages.append(
                ToolMessage(
                    content=str(output),
                    tool_call_id=tool_call["id"],
                    name=name,
                )
            )
