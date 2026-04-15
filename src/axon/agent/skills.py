"""Skill registry — discover cheaply, load on demand."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SkillManifest:
    name: str
    description: str
    path: Path


@dataclass
class SkillDocument:
    manifest: SkillManifest
    body: str


class SkillRegistry:
    def __init__(self, skills_dir: Path):
        self.skills_dir = skills_dir
        self.documents: dict[str, SkillDocument] = {}
        self._load_all()

    def _load_all(self):
        if not self.skills_dir.exists():
            return
        for path in sorted(self.skills_dir.rglob("SKILL.md")):
            meta, body = self._parse_frontmatter(path.read_text())
            name = meta.get("name", path.parent.name)
            desc = meta.get("description", "No description")
            manifest = SkillManifest(name=name, description=desc, path=path)
            self.documents[name] = SkillDocument(manifest=manifest, body=body.strip())

    def _parse_frontmatter(self, text: str) -> tuple[dict, str]:
        match = re.match(r"^---\n(.*?)\n---\n(.*)", text, re.DOTALL)
        if not match:
            return {}, text
        meta = {}
        for line in match.group(1).strip().splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
        return meta, match.group(2)

    def describe_available(self) -> str:
        """生成轻量目录，塞进 system prompt。"""
        if not self.documents:
            return "(no skills available)"
        lines = []
        for name in sorted(self.documents):
            m = self.documents[name].manifest
            lines.append(f"- {m.name}: {m.description}")
        return "\n".join(lines)

    def load_full_text(self, name: str) -> str:
        """按需加载完整正文，作为 tool_result 返回。"""
        doc = self.documents.get(name)
        if not doc:
            known = ", ".join(sorted(self.documents)) or "(none)"
            return f"Error: Unknown skill '{name}'. Available: {known}"
        return f'<skill name="{doc.manifest.name}">\n{doc.body}\n</skill>'