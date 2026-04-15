"""Hook system — extend the agent without touching the loop."""

import json
from pathlib import Path
from dataclasses import dataclass, field

HOOK_EVENTS = ("SessionStart", "PreToolUse", "PostToolUse")


@dataclass
class HookResult:
    exit_code: int = 0       # 0=continue, 1=block, 2=inject
    message: str = ""


class HookManager:
    """
    Load and execute hooks from .hooks.json configuration.

    Config format:
    {
      "hooks": {
        "PreToolUse": [
          {"matcher": "bash", "command": "python scripts/lint_check.py"}
        ],
        "PostToolUse": [...],
        "SessionStart": [...]
      }
    }

    先用 Python callable 注册，不走外部进程。
    """

    def __init__(self):
        self.hooks: dict[str, list] = {e: [] for e in HOOK_EVENTS}

    def register(self, event: str, handler, matcher: str = "*"):
        """注册一个 Python callable 作为 hook。"""
        if event not in HOOK_EVENTS:
            raise ValueError(f"Unknown event: {event}. Choose from {HOOK_EVENTS}")
        self.hooks[event].append({"matcher": matcher, "handler": handler})

    def run_hooks(self, event: str, context: dict = None) -> HookResult:
        """
        执行某个事件的所有 hook。

        context 示例:
          PreToolUse:  {"tool_name": "bash", "tool_input": {"command": "ls"}}
          PostToolUse: {"tool_name": "bash", "tool_input": {...}, "tool_output": "..."}
          SessionStart: {}
        """
        context = context or {}
        result = HookResult()

        for hook_def in self.hooks.get(event, []):
            # matcher 过滤：只对匹配的工具名触发
            matcher = hook_def.get("matcher", "*")
            if matcher != "*" and context.get("tool_name") != matcher:
                continue

            handler = hook_def["handler"]
            try:
                hr = handler(context)
                if not isinstance(hr, HookResult):
                    continue

                if hr.exit_code == 1:
                    # 阻止：立即返回
                    return hr

                if hr.exit_code == 2 and hr.message:
                    # 注入：收集消息，继续检查后续 hook
                    result.exit_code = 2
                    result.message += (("\n" if result.message else "") + hr.message)

            except Exception as e:
                print(f"  [hook:{event}] Error: {e}")

        return result