"""Permission pipeline — deny → mode → allow → ask."""

import re
from fnmatch import fnmatch


MODES = ("default", "plan", "auto")
READ_ONLY_TOOLS = {"read_file", "rag_search", "web_search", "load_skill", "todo"}
WRITE_TOOLS = {"write_file", "edit_file", "bash"}

DEFAULT_RULES = [
    {"tool": "bash", "content": "rm -rf /", "behavior": "deny"},
    {"tool": "bash", "content": "sudo *", "behavior": "deny"},
    {"tool": "read_file", "path": "*", "behavior": "allow"},
]


class BashSecurityValidator:
    VALIDATORS = [
        ("sudo",             r"\bsudo\b"),
        ("rm_rf",            r"\brm\s+(-[a-zA-Z]*)?r"),
        ("shell_metachar",   r"[;&|`$]"),
        ("cmd_substitution", r"\$\("),
    ]

    def validate(self, command: str) -> list:
        return [(name, pat) for name, pat in self.VALIDATORS if re.search(pat, command)]

    def describe_failures(self, command: str) -> str:
        failures = self.validate(command)
        if not failures:
            return "No issues"
        return "Security flags: " + ", ".join(f"{n}" for n, _ in failures)


bash_validator = BashSecurityValidator()


class PermissionManager:
    def __init__(self, mode: str = "default", rules: list = None):
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}. Choose from {MODES}")
        self.mode = mode
        self.rules = rules or list(DEFAULT_RULES)
        self.consecutive_denials = 0

    def check(self, tool_name: str, tool_input: dict) -> dict:
        """返回 {"behavior": "allow"|"deny"|"ask", "reason": str}"""

        # Step 0: bash 安全校验
        if tool_name == "bash":
            command = tool_input.get("command", "")
            failures = bash_validator.validate(command)
            if failures:
                severe = {"sudo", "rm_rf"}
                if any(f[0] in severe for f in failures):
                    return {"behavior": "deny",
                            "reason": bash_validator.describe_failures(command)}
                return {"behavior": "ask",
                        "reason": bash_validator.describe_failures(command)}

        # Step 1: deny rules
        for rule in self.rules:
            if rule["behavior"] != "deny":
                continue
            if self._matches(rule, tool_name, tool_input):
                return {"behavior": "deny", "reason": f"Blocked by deny rule: {rule}"}

        # Step 2: mode check
        if self.mode == "plan" and tool_name in WRITE_TOOLS:
            return {"behavior": "deny", "reason": "Plan mode: writes blocked"}
        if self.mode == "auto" and tool_name in READ_ONLY_TOOLS:
            return {"behavior": "allow", "reason": "Auto mode: read-only auto-approved"}

        # Step 3: allow rules
        for rule in self.rules:
            if rule["behavior"] != "allow":
                continue
            if self._matches(rule, tool_name, tool_input):
                self.consecutive_denials = 0
                return {"behavior": "allow", "reason": f"Matched allow rule"}

        # Step 4: ask
        return {"behavior": "ask", "reason": f"No rule matched for {tool_name}"}

    def record_user_decision(self, approved: bool):
        if approved:
            self.consecutive_denials = 0
        else:
            self.consecutive_denials += 1
            if self.consecutive_denials >= 3:
                print(f"  [{self.consecutive_denials} consecutive denials — "
                      "consider switching to plan mode]")

    def _matches(self, rule: dict, tool_name: str, tool_input: dict) -> bool:
        if rule.get("tool") and rule["tool"] != "*" and rule["tool"] != tool_name:
            return False
        if "path" in rule and rule["path"] != "*":
            if not fnmatch(tool_input.get("path", ""), rule["path"]):
                return False
        if "content" in rule:
            if not fnmatch(tool_input.get("command", ""), rule["content"]):
                return False
        return True