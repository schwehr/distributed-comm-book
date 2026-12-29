#!/usr/bin/env python3
"""Automated integrity validator for the Distributed Communications Protocols book."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT / "LEDGER.md"
BIB_PATH = ROOT / "references.bib"
QUARTO_YML = ROOT / "_quarto.yml"

REQUIRED_LEDGER_KEYS = {
    "id",
    "timestamp",
    "stage",
    "type",
    "actor",
    "model",
    "summary",
    "details",
    "artifacts",
    "commit",
}

VALID_TYPES = {
    "prompt",
    "decision",
    "scope_analysis",
    "milestone",
    "adversarial_review",
    "revision",
    "verification",
}
VALID_ACTORS = {"user", "agent", "reviewer"}
FORBIDDEN_MODEL_PLACEHOLDERS = {"planning-model", "reviewer-a", "reviewer-b", "tbd", "unknown"}


def strip_code_blocks_and_inline_code(text: str) -> str:
    """Remove fenced code blocks and inline backtick spans before markdown linting."""
    text = re.sub(r"(?ms)^```[^\n]*\n.*?^```\s*$", "", text)
    text = re.sub(r"`[^`\n]+`", "", text)
    return text


def check_ledger(errors: list[str]) -> None:
    if not LEDGER_PATH.exists():
        errors.append("Missing LEDGER.md")
        return
    lines = [
        line.strip()
        for line in LEDGER_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        errors.append("LEDGER.md is empty")
        return

    seen_ids: set[str] = set()
    prev_num = 0
    for idx, line in enumerate(lines, start=1):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"LEDGER.md line {idx} invalid JSON: {exc}")
            continue
        if not isinstance(obj, dict):
            errors.append(f"LEDGER.md line {idx} must be a JSON object")
            continue

        missing = REQUIRED_LEDGER_KEYS - set(obj.keys())
        if missing:
            errors.append(f"LEDGER.md line {idx} missing keys: {sorted(missing)}")

        entry_id = str(obj.get("id", ""))
        m = re.fullmatch(r"L(\d{4,})", entry_id)
        if not m:
            errors.append(f"LEDGER.md line {idx} invalid id '{entry_id}' (expected L0001+)")
        else:
            num = int(m.group(1))
            if num <= prev_num:
                errors.append(
                    f"LEDGER.md line {idx} non-monotonic id '{entry_id}' after L{prev_num:04d}"
                )
            prev_num = num

        if entry_id in seen_ids:
            errors.append(f"LEDGER.md duplicate id: {entry_id}")
        seen_ids.add(entry_id)

        if obj.get("type") not in VALID_TYPES:
            errors.append(f"LEDGER.md {entry_id}: invalid type '{obj.get('type')}'")
        if obj.get("actor") not in VALID_ACTORS:
            errors.append(f"LEDGER.md {entry_id}: invalid actor '{obj.get('actor')}'")

        if not isinstance(obj.get("summary"), str) or not obj["summary"].strip():
            errors.append(f"LEDGER.md {entry_id}: empty summary")
        if not isinstance(obj.get("details"), str) or not obj["details"].strip():
            errors.append(f"LEDGER.md {entry_id}: empty details")
        artifacts = obj.get("artifacts")
        if not isinstance(artifacts, list) or not all(isinstance(a, str) for a in artifacts):
            errors.append(f"LEDGER.md {entry_id}: artifacts must be a list of strings")

        # Enforce non-placeholder model identifiers on all entries after immutable L0002
        model_val = obj.get("model")
        if prev_num >= 3 and isinstance(model_val, str):
            if model_val.strip().lower() in FORBIDDEN_MODEL_PLACEHOLDERS:
                errors.append(
                    f"LEDGER.md {entry_id}: placeholder model '{model_val}' is disallowed"
                )


def extract_bib_keys(errors: list[str]) -> set[str]:
    if not BIB_PATH.exists():
        errors.append("Missing references.bib")
        return set()
    content = BIB_PATH.read_text(encoding="utf-8")
    keys = re.findall(r"@\w+\{([^,\s]+),", content)
    seen: set[str] = set()
    for key in keys:
        if key in seen:
            errors.append(f"references.bib: duplicate BibTeX key '{key}'")
        seen.add(key)
    return seen


def check_quarto_yml(errors: list[str]) -> list[Path]:
    if not QUARTO_YML.exists():
        errors.append("Missing _quarto.yml")
        return []
    yml_text = QUARTO_YML.read_text(encoding="utf-8")
    listed = re.findall(r"^\s*-\s+([A-Za-z0-9_./-]+\.qmd)\s*$", yml_text, flags=re.MULTILINE)
    if not listed:
        errors.append("_quarto.yml: no .qmd chapters listed")
    resolved: list[Path] = []
    for rel in listed:
        p = ROOT / rel
        if not p.exists():
            errors.append(f"_quarto.yml: listed file '{rel}' does not exist")
        else:
            resolved.append(p)
    return resolved


def has_disallowed_symbol(ch: str) -> bool:
    code = ord(ch)
    return (
        code >= 0x1F300
        or (0x2600 <= code <= 0x27BF)
        or (0x2B00 <= code <= 0x2BFF)
        or code == 0xFE0F
    )


def check_mermaid_blocks(rel: str, text: str, errors: list[str]) -> None:
    for block in re.findall(r"(?ms)^```\{?mermaid\}?[^\n]*\n(.*?)^```", text):
        for line in block.splitlines():
            s = line.strip()
            if not s or s.startswith(("%%", "flowchart", "graph", "sequenceDiagram", "participant", "Note", "loop", "alt", "else", "end", "subgraph")):
                continue
            # Check square-bracket node labels containing (, ), or : that are not double-quoted
            for label in re.findall(r"[A-Za-z0-9_-]+\[([^\]\"]+)\]", s):
                if any(c in label for c in ("(", ")", ":")):
                    errors.append(f"{rel}: unquoted Mermaid label '[{label}]' with special chars")


def check_tables(rel: str, text: str, errors: list[str]) -> None:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cols = len([c for c in s.strip("|").split("|")])
            if cols > 7:
                errors.append(f"{rel}: markdown table has {cols} columns (> 7 limit)")
                break


def check_qmd_files(bib_keys: set[str], errors: list[str]) -> None:
    qmd_files = sorted(ROOT.glob("*.qmd")) + sorted((ROOT / "chapters").glob("*.qmd"))
    for qmd in qmd_files:
        raw_text = qmd.read_text(encoding="utf-8")
        rel = qmd.relative_to(ROOT).as_posix()

        for ch in raw_text:
            if has_disallowed_symbol(ch):
                errors.append(f"{rel}: contains disallowed emoji/dingbat U+{ord(ch):04X}")
                break

        check_mermaid_blocks(rel, raw_text, errors)

        prose_text = strip_code_blocks_and_inline_code(raw_text)
        check_tables(rel, prose_text, errors)

        if re.search(r"\b(TODO|TBD|FIXME)\b", prose_text):
            errors.append(f"{rel}: contains TODO/TBD/FIXME placeholder")

        # Validate both bracketed ([@Key]) and narrative (@Key) citations
        for key in re.findall(r"(?<![A-Za-z0-9_.\-/])@([A-Za-z][A-Za-z0-9_:-]*)", prose_text):
            if key.startswith(("fig-", "tbl-", "sec-", "eq-", "lst-")):
                continue
            if key not in bib_keys:
                errors.append(f"{rel}: missing BibTeX key '@{key}' in references.bib")

        is_main_chapter = (
            qmd.parent.name == "chapters" and not qmd.name.startswith("appendix-")
        ) or qmd.name == "index.qmd"
        if is_main_chapter:
            sections = re.split(r"(?m)^##\s+", prose_text)
            for sec in sections[1:]:
                sec_title = sec.splitlines()[0].strip()
                if 'title="Further Exploration: Wikipedia & Video Resources"' not in sec:
                    errors.append(
                        f"{rel} ## {sec_title}: missing 'Further Exploration: Wikipedia & Video Resources' callout"
                    )
                wiki_links = set(re.findall(r"https://en\.wikipedia\.org/wiki/[^\s)\]>]+", sec))
                yt_links = set(
                    re.findall(
                        r"https://(?:www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}|youtu\.be/[A-Za-z0-9_-]{11})",
                        sec,
                    )
                )
                if len(wiki_links) < 2:
                    errors.append(
                        f"{rel} ## {sec_title}: expected >= 2 verified Wikipedia links, found {len(wiki_links)}"
                    )
                if len(yt_links) < 1:
                    errors.append(
                        f"{rel} ## {sec_title}: expected >= 1 verified YouTube watch link, found {len(yt_links)}"
                    )


def check_special_chapters(errors: list[str]) -> None:
    prop_file = ROOT / "chapters" / "12-evaluation-properties.qmd"
    if prop_file.exists():
        text = prop_file.read_text(encoding="utf-8")
        props = set(re.findall(r"\bP(0[1-9]|[1-9][0-9])\b", text))
        if len(props) < 50:
            errors.append(
                f"chapters/12-evaluation-properties.qmd: found {len(props)} properties, expected >= 50"
            )

    sys_file = ROOT / "chapters" / "13-system-types-and-top3.qmd"
    if sys_file.exists():
        text = sys_file.read_text(encoding="utf-8")
        archetypes = re.split(r"(?m)^###\s+Archetype\s+\d+", text)[1:]
        if len(archetypes) < 10:
            errors.append(
                f"chapters/13-system-types-and-top3.qmd: found {len(archetypes)} archetypes, expected >= 10"
            )
        for idx, block in enumerate(archetypes, start=1):
            for rank in ("#1", "#2", "#3"):
                if rank not in block:
                    errors.append(
                        f"chapters/13-system-types-and-top3.qmd: Archetype {idx} missing rank {rank}"
                    )


def main() -> int:
    errors: list[str] = []
    check_ledger(errors)
    bib_keys = extract_bib_keys(errors)
    if not bib_keys:
        errors.append("references.bib missing or empty")
    check_quarto_yml(errors)
    check_qmd_files(bib_keys, errors)
    check_special_chapters(errors)

    if errors:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"VERIFICATION PASSED: {len(bib_keys)} BibTeX entries, LEDGER.md & QMD checks clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
