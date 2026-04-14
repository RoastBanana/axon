from langchain_core.messages import HumanMessage
from axon.agent.loop import agent_loop


class ContinuationRunner:
    def __init__(self, llm, tools, tool_map, system_prompt, bg_manager):
        self.llm = llm
        self.tools = tools
        self.tool_map = tool_map
        self.system_prompt = system_prompt
        self.bg_manager = bg_manager

    def _pack_notifications(self, notifs: list) -> str:
        lines = ["<system-reminder>"]
        lines.append("[BACKGROUND TASK COMPLETED]")
        for n in notifs:
            lines.append(
                f"- task_id={n['task_id']} status={n['status']} command={n['command']} result={n['result']}"
            )
        lines.append("</system-reminder>")
        return "\n".join(lines)

    def maybe_continue(self, session: dict):
        if session["status"] != "idle":
            return

        notifs = self.bg_manager.drain_notifications()
        if not notifs:
            return

        reminder = self._pack_notifications(notifs)
        session["messages"].append(HumanMessage(content=reminder))

        session["status"] = "running"
        try:
            agent_loop(
                messages=session["messages"],
                llm=self.llm,
                tools=self.tools,
                tool_map=self.tool_map,
                system_prompt=self.system_prompt,
                bg_manager=None,
            )
        finally:
            session["status"] = "idle"
