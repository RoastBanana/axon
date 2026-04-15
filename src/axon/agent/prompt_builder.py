"""System prompt pipeline — assemble from independent sections."""

import datetime
import os
from pathlib import Path

DYNAMIC_BOUNDARY = "=== DYNAMIC_BOUNDARY ==="


class SystemPromptBuilder:
    def __init__(
        self,
        workdir: Path,
        core_prompt_path: Path,
        tools: list = None,
        skill_registry=None,
        memory_mgr=None,
        permission_mgr=None,
    ):
        self.workdir = workdir
        self.core_prompt_path = core_prompt_path
        self.tools = tools or []
        self.skill_registry = skill_registry
        self.memory_mgr = memory_mgr
        self.permission_mgr = permission_mgr

    def build(self) -> str:
        sections = []

        core = self._build_core()
        if core:
            sections.append(core)

        tools = self._build_tool_listing()
        if tools:
            sections.append(tools)

        skills = self._build_skills()
        if skills:
            sections.append(skills)

        memory = self._build_memory()
        if memory:
            sections.append(memory)

        claude_md = self._build_claude_md()
        if claude_md:
            sections.append(claude_md)

        sections.append(DYNAMIC_BOUNDARY)

        dynamic = self._build_dynamic()
        if dynamic:
            sections.append(dynamic)

        return "\n\n".join(sections)

    # -- Section 1: Core --
    def _build_core(self) -> str:
        if self.core_prompt_path.exists():
            return self.core_prompt_path.read_text().strip()
        return f"You are a coding agent at {self.workdir}."

    # -- Section 2: Tools --
    def _build_tool_listing(self) -> str:
        if not self.tools:
            return ""
        lines = ["# Available tools"]
        for t in self.tools:
            props = t.args_schema.schema().get("properties", {}) if hasattr(t, "args_schema") else {}
            params = ", ".join(props.keys())
            lines.append(f"- {t.name}({params}): {t.description[:80]}")
        return "\n".join(lines)

    # -- Section 3: Skills --
    def _build_skills(self) -> str:
        if not self.skill_registry:
            return ""
        desc = self.skill_registry.describe_available()
        if not desc or desc == "(no skills available)":
            return ""
        return "# Available skills (use load_skill to load full instructions)\n" + desc

    # -- Section 4: Memory --
    def _build_memory(self) -> str:
        if not self.memory_mgr:
            return ""
        return self.memory_mgr.build_prompt_section()

    # -- Section 5: CLAUDE.md chain --
    def _build_claude_md(self) -> str:
        sources = []

        user_claude = Path.home() / ".claude" / "CLAUDE.md"
        if user_claude.exists():
            sources.append(("user global", user_claude.read_text()))

        project_claude = self.workdir / "CLAUDE.md"
        if project_claude.exists():
            sources.append(("project root", project_claude.read_text()))

        if not sources:
            return ""
        parts = ["# CLAUDE.md instructions"]
        for label, content in sources:
            parts.append(f"## From {label}")
            parts.append(content.strip())
        return "\n\n".join(parts)

    # -- Section 6: Dynamic --
    def _build_dynamic(self) -> str:
        lines = [
            "# Dynamic context",
            f"Current date: {datetime.date.today().isoformat()}",
            f"Working directory: {self.workdir}",
            f"Platform: {os.uname().sysname}",
        ]
        if self.permission_mgr:
            lines.append(f"Permission mode: {self.permission_mgr.mode}")
        return "\n".join(lines)