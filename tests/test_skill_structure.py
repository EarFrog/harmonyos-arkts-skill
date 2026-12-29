from __future__ import annotations

import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


SKILL_ROOT = Path(__file__).resolve().parents[1]
LOCAL_LINK_PATTERN = re.compile(r"\]\(([^)\n]+)\)")
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)\s*$", re.MULTILINE)


def prose(path: Path) -> str:
    """Skip fenced examples, which may contain URLs, shell comments and mock links."""
    lines = []
    fence = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if fence is not None:
            if fence.fullmatch(line):
                fence = None
            continue
        opening = re.match(r"^ {0,3}(```+|~{3,})", line)
        if opening:
            marker = opening[1]
            fence = re.compile(r" {0,3}" + marker[0] + r"{%d,}\s*" % len(marker))
        else:
            lines.append(line)
    if fence is not None:
        raise AssertionError(f"{path}: unclosed code fence")
    return "\n".join(lines)


def anchors(body: str) -> set[str]:
    """Preserve Unicode words and repeated spaces, including GitHub duplicate suffixes."""
    result = set()
    for title in HEADING.findall(body):
        title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        candidate = slug
        i = 0
        while candidate in result:
            i += 1
            candidate = f"{slug}-{i}"
        result.add(candidate)
    return result


def local_target(document: Path, link: str) -> tuple[Path, str]:
    parts = urlsplit(link.strip().strip("<>"))
    name = unquote(parts.path)
    if parts.scheme or parts.netloc or Path(name).is_absolute():
        raise AssertionError(f"expected a local, relative link: {link}")
    path = (document.parent / name if name else document).resolve()
    if not path.is_relative_to(SKILL_ROOT) or not path.is_file():
        raise AssertionError(f"missing or outside skill: {document.name} -> {link}")
    return path, unquote(parts.fragment)


class SkillStructureTest(unittest.TestCase):
    def test_skill_entrypoint_stays_concise(self) -> None:
        lines = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()

        self.assertLess(len(lines), 500)
        self.assertIn("name: harmonyos-arkts", lines)
        self.assertTrue(any("Native/NDK" in line for line in lines))
        self.assertTrue(any("Android 转鸿蒙" in line for line in lines))
        self.assertTrue(any("纯血鸿蒙" in line for line in lines))

    def test_required_native_resources_exist(self) -> None:
        required_paths = {
            "references/native-arkts-interop.md",
            "references/native-canvas-performance.md",
            "references/native-cmake-build.md",
            "references/native-engineering-lessons.md",
            "references/native-napi-process.md",
            "references/native-architecture-patterns.md",
            "references/native-debugging.md",
            "references/native-safety.md",
            "references/native-official-node-api-guide.md",
            "references/native-persistence-export-scheduling.md",
            "references/native-rendering-architecture.md",
            "scripts/audit_harmony_native.py",
        }

        missing = [
            relative_path
            for relative_path in sorted(required_paths)
            if not (SKILL_ROOT / relative_path).is_file()
        ]
        self.assertEqual([], missing)

    def test_references_are_one_level_deep(self) -> None:
        references_root = SKILL_ROOT / "references"
        nested_references = [
            str(path.relative_to(SKILL_ROOT))
            for path in references_root.rglob("*.md")
            if path.parent != references_root
        ]

        self.assertEqual([], nested_references)

    def test_skill_has_one_entrypoint(self) -> None:
        self.assertEqual([SKILL_ROOT / "SKILL.md"], list(SKILL_ROOT.rglob("SKILL.md")))
        self.assertFalse((SKILL_ROOT / "skills").exists(), "remove legacy skills/")

    def entrypoint_targets(self) -> set[Path]:
        entry = SKILL_ROOT / "SKILL.md"
        return {local_target(entry, link)[0] for link in LOCAL_LINK_PATTERN.findall(prose(entry))}

    def test_every_reference_is_linked_directly_from_skill(self) -> None:
        references = set((SKILL_ROOT / "references").glob("*.md"))
        self.assertTrue(references)
        self.assertEqual(set(), references - self.entrypoint_targets())

    def test_scripts_are_discoverable(self) -> None:
        scripts = set((SKILL_ROOT / "scripts").glob("*.py"))
        self.assertTrue(scripts)
        self.assertEqual(set(), scripts - self.entrypoint_targets())

    def test_bundled_script_uses_skill_root(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn(
            'python3 "$SKILL_ROOT/scripts/audit_harmony_native.py"',
            skill_text,
        )

    def test_declares_official_developer_knowledge_mcp(self) -> None:
        metadata = (SKILL_ROOT / "agents" / "openai.yaml").read_text(
            encoding="utf-8"
        )

        expected_fields = {
            'type: "mcp"',
            'value: "harmonyos_developer_knowledge"',
            'transport: "streamable_http"',
            'url: "https://connect-api.cloud.huawei.com/api/developerknowledge/mcp"',
        }
        missing_fields = [
            field for field in sorted(expected_fields) if field not in metadata
        ]

        self.assertIn("dependencies:\n  tools:", metadata)
        self.assertEqual([], missing_fields)

    def test_skill_explains_mcp_decline_fallback(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("## 官方开发者知识 MCP", skill_text)
        self.assertIn("不要在普通开发任务中重复询问", skill_text)
        self.assertIn("继续使用目标仓库", skill_text)

    def test_acceptance_cases_target_real_references(self) -> None:
        cases = SKILL_ROOT / "tests" / "scenarios.md"
        # Read the table body only, not links in the introductory instructions.
        rows = []
        in_body = False
        for line in prose(cases).splitlines():
            if not line.strip().startswith("|"):
                in_body = False
            elif re.fullmatch(r"[\s|:-]+", line):
                in_body = True
            elif in_body:
                rows.append(line)
        self.assertTrue(rows, "missing acceptance case table")
        for row in rows:
            with self.subTest(case=row):
                links = LOCAL_LINK_PATTERN.findall(row)
                self.assertTrue(links, "missing reference")
                for link in links:
                    target, _ = local_target(cases, link)
                    self.assertEqual(SKILL_ROOT / "references", target.parent)
                    self.assertEqual(".md", target.suffix)

    def test_local_markdown_links_resolve(self) -> None:
        pages = {doc: prose(doc) for doc in SKILL_ROOT.rglob("*.md")}
        sections = {doc: anchors(body) for doc, body in pages.items()}
        for doc, body in pages.items():
            readme = doc == SKILL_ROOT / "README.md"
            with self.subTest(document=doc.relative_to(SKILL_ROOT)):
                # Installation and maintainer links in the README are not runtime inputs.
                if not readme:
                    self.assertNotRegex(body, r"(?i)https?://[\w.-]+")
                for link in LOCAL_LINK_PATTERN.findall(body):
                    if readme and urlsplit(link.strip("<>")).scheme in {"http", "https"}:
                        continue
                    target, fragment = local_target(doc, link)
                    if fragment and target.suffix == ".md":
                        self.assertIn(fragment, sections[target], f"{doc.name} -> {link}")


if __name__ == "__main__":
    unittest.main()
