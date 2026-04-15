from langchain_core.messages import HumanMessage
from axon.agent.loop import agent_loop


class ContinuationRunner:
    def __init__(
        self,
        llm,
        tools,
        tool_map,
        bg_manager,
        prompt_builder=None,
        system_prompt=None,
        todo_manager=None,
        compact_state=None,
        output_dir=None,
        permission_mgr=None,
        hook_manager=None,
    ):
        self.llm = llm
        self.tools = tools
        self.tool_map = tool_map
        self.bg_manager = bg_manager
        self.prompt_builder = prompt_builder
        self.system_prompt = system_prompt
        self.todo_manager = todo_manager
        self.compact_state = compact_state
        self.output_dir = output_dir
        self.permission_mgr = permission_mgr
        self.hook_manager = hook_manager
        self._pending_notifications: list = []

    def _pack_notifications(self, notifs: list) -> str:
        lines = ["<system-reminder>", "[BACKGROUND TASK COMPLETED]"]
        for n in notifs:
            lines.append(
                f"- task_id={n['task_id']} status={n['status']} "
                f"command={n['command']} result={n['result']}"
            )
        lines.append("</system-reminder>")
        return "\n".join(lines)

    def collect(self):
        notifs = self.bg_manager.drain_notifications()
        if notifs:
            self._pending_notifications.extend(notifs)

    def inject_and_run(self, session: dict):
        if not self._pending_notifications:
            return False

        notifs = self._pending_notifications
        self._pending_notifications = []

        reminder = self._pack_notifications(notifs)
        print(f"\n{reminder}")
        session["messages"].append(HumanMessage(content=reminder))

        session["status"] = "running"
        try:
            agent_loop(
                messages=session["messages"],
                llm=self.llm,
                tools=self.tools,
                tool_map=self.tool_map,
                prompt_builder=self.prompt_builder,
                system_prompt=self.system_prompt,
                bg_manager=self.bg_manager,
                todo_manager=self.todo_manager,
                compact_state=self.compact_state,
                output_dir=self.output_dir,
                permission_mgr=self.permission_mgr,
                hook_manager=self.hook_manager,
            )
        finally:
            session["status"] = "idle"

        last = session["messages"][-1]
        if hasattr(last, "content") and isinstance(last.content, str):
            print(last.content)
        return True
