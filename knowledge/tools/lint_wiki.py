#!/usr/bin/env python3
"""Zero-dependency structural lint for the project knowledge base."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote


WIKI_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_KEYS = {"title", "type", "status", "updated", "tags", "sources"}
ALLOWED_TYPES = {
    "index",
    "concept",
    "literature",
    "evidence",
    "decision",
    "synthesis",
    "question",
    "log",
    "template",
}
ALLOWED_STATUSES = {"current", "provisional", "historical", "superseded"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
KEY_RE = re.compile(r"^([a-z_]+):(?:\s*(.*))?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def compiled_pages() -> list[Path]:
    return sorted(
        path
        for path in WIKI_ROOT.rglob("*.md")
        if "raw" not in path.relative_to(WIKI_ROOT).parts
        and path.name != "AGENTS.md"
    )


def parse_frontmatter(path: Path, text: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if not text.startswith("---\n"):
        return {}, [f"{path}: missing YAML frontmatter"]
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, [f"{path}: unterminated YAML frontmatter"]

    fields: dict[str, str] = {}
    for line in text[4:end].splitlines():
        match = KEY_RE.match(line)
        if match:
            fields[match.group(1)] = (match.group(2) or "").strip()

    missing = REQUIRED_KEYS - fields.keys()
    if missing:
        errors.append(f"{path}: missing frontmatter keys {sorted(missing)}")
    if fields.get("type") not in ALLOWED_TYPES:
        errors.append(f"{path}: invalid type {fields.get('type')!r}")
    if fields.get("status") not in ALLOWED_STATUSES:
        errors.append(f"{path}: invalid status {fields.get('status')!r}")
    if not DATE_RE.match(fields.get("updated", "")):
        errors.append(f"{path}: invalid updated date {fields.get('updated')!r}")
    return fields, errors


def source_entries(text: str) -> list[str]:
    start = re.search(r"(?m)^sources:\s*$", text)
    if not start:
        return []
    entries: list[str] = []
    for line in text[start.end() :].splitlines():
        if line == "---" or re.match(r"^[a-z_]+:", line):
            break
        match = re.match(r"^\s+-\s+(.+?)\s*$", line)
        if match:
            entries.append(match.group(1).strip("'\""))
    return entries


def local_target(path: Path, raw_target: str) -> Path | None:
    target = raw_target.strip().strip("<>")
    if target.startswith(("http://", "https://", "mailto:", "#")):
        return None
    target = unquote(target.split("#", 1)[0])
    if not target:
        return None
    return (path.parent / target).resolve()


def main() -> int:
    errors: list[str] = []
    pages = compiled_pages()
    index_text = (WIKI_ROOT / "index.md").read_text(encoding="utf-8")

    for page in pages:
        text = page.read_text(encoding="utf-8")
        _, frontmatter_errors = parse_frontmatter(page, text)
        errors.extend(frontmatter_errors)

        for target in LINK_RE.findall(text):
            resolved = local_target(page, target)
            if resolved is not None and not resolved.exists():
                errors.append(f"{page}: broken link {target!r}")

        for source in source_entries(text):
            resolved = local_target(page, source)
            if resolved is not None and not resolved.exists():
                errors.append(f"{page}: missing source {source!r}")

        relative = page.relative_to(WIKI_ROOT).as_posix()
        if relative not in {"README.md", "index.md", "log.md"}:
            if relative not in index_text:
                errors.append(f"{page}: page is not linked from index.md")

    if errors:
        print(f"knowledge lint: FAIL ({len(errors)} errors)")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"knowledge lint: PASS ({len(pages)} compiled pages checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
