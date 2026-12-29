#!/usr/bin/env python3
"""Automated integrity validator for the Distributed Communications Protocols book."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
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

VALID_STAGES = {f"stage{i}" for i in range(9)} | {"maintenance"}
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
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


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
        num = 0
        if not m:
            errors.append(f"LEDGER.md line {idx} invalid id '{entry_id}' (expected L0001+)")
        else:
            num = int(m.group(1))
            if num != prev_num + 1:
                errors.append(
                    f"LEDGER.md line {idx} expected L{prev_num + 1:04d}, found '{entry_id}'"
                )
            prev_num = num

        if entry_id in seen_ids:
            errors.append(f"LEDGER.md duplicate id: {entry_id}")
        seen_ids.add(entry_id)

        ts = obj.get("timestamp")
        if not isinstance(ts, str) or not ISO_UTC_RE.fullmatch(ts):
            errors.append(f"LEDGER.md {entry_id}: invalid UTC timestamp '{ts}'")
        if obj.get("stage") not in VALID_STAGES:
            errors.append(f"LEDGER.md {entry_id}: invalid stage '{obj.get('stage')}'")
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

        # Enforce non-null, canonical model identifiers (preserving documented L0002-L0038 append-only history)
        model_val = obj.get("model")
        if obj.get("actor") != "user" and num >= 3:
            if not isinstance(model_val, str) or not model_val.strip():
                errors.append(f"LEDGER.md {entry_id}: non-user entry requires non-empty model")
            else:
                low = model_val.strip().lower()
                if low in FORBIDDEN_MODEL_PLACEHOLDERS:
                    errors.append(
                        f"LEDGER.md {entry_id}: placeholder model '{model_val}' is disallowed"
                    )
                if num >= 39 and (low == "gemini-execution-agent" or " & " in low):
                    errors.append(
                        f"LEDGER.md {entry_id}: Stage 8+ model '{model_val}' must be a single canonical identifier"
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
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        is_seq = any(ln.startswith("sequenceDiagram") for ln in lines)
        for s in lines:
            if s.startswith(("%%", "flowchart", "graph", "sequenceDiagram", "direction", "loop", "alt", "else", "end")):
                continue
            if is_seq:
                if s.startswith("participant "):
                    if any(ch in s for ch in ("(", ")", ";", "<", ">")):
                        errors.append(f"{rel}: risky chars in sequenceDiagram participant '{s}'")
                elif s.startswith("Note "):
                    if ";" in s:
                        errors.append(f"{rel}: semicolon in sequenceDiagram Note '{s}'")
                elif ":" in s:
                    if any(ch in s.split(":", 1)[1] for ch in ("<", "[", "]", ";")):
                        errors.append(f"{rel}: risky syntax in sequenceDiagram message '{s}'")
                continue

            if s.startswith(("subgraph",)):
                continue
            # Check unquoted node labels containing (, ), or :
            for opener, closer, pat in (
                ("[", "]", r"[A-Za-z0-9_-]+\[([^\]\"]+)\]"),
                ("(", ")", r"[A-Za-z0-9_-]+\(([^)\"]+)\)(?!\))"),
                ("{", "}", r"[A-Za-z0-9_-]+\{([^}\"]+)\}"),
            ):
                for label in re.findall(pat, s):
                    if any(c in label for c in ("(", ")", ":", "[", "]")):
                        errors.append(
                            f"{rel}: unquoted Mermaid label '{opener}{label}{closer}' with special chars"
                        )


def check_tables(rel: str, text: str, errors: list[str]) -> None:
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = re.split(r"(?<!\\)\|", s.strip("|"))
        if len(cells) > 7:
            errors.append(f"{rel}:{idx + 1}: markdown table has {len(cells)} columns (> 7 limit)")


def collect_anchors(qmd_files: list[Path]) -> set[str]:
    anchors: set[str] = set()
    for qmd in qmd_files:
        raw = qmd.read_text(encoding="utf-8")
        for m in re.finditer(r"\{#((?:fig|tbl|sec|eq|lst)-[A-Za-z0-9_-]+)\}", raw):
            anchors.add(m.group(1))
        for m in re.finditer(r"^%%\|\s*label:\s*((?:fig|tbl|sec|eq|lst)-[A-Za-z0-9_-]+)", raw, re.M):
            anchors.add(m.group(1))
    return anchors


def check_qmd_files(bib_keys: set[str], errors: list[str]) -> None:
    qmd_files = sorted(ROOT.glob("*.qmd")) + sorted((ROOT / "chapters").glob("*.qmd"))
    anchors = collect_anchors(qmd_files)
    yt_global: dict[str, list[str]] = defaultdict(list)

    for qmd in qmd_files:
        raw_text = qmd.read_text(encoding="utf-8")
        rel = qmd.relative_to(ROOT).as_posix()

        for ch in raw_text:
            if has_disallowed_symbol(ch):
                errors.append(f"{rel}: contains disallowed emoji/dingbat U+{ord(ch):04X}")
                break

        fence_count = sum(1 for ln in raw_text.splitlines() if ln.strip().startswith("```"))
        if fence_count % 2 != 0:
            errors.append(f"{rel}: odd number of triple-backtick code fences ({fence_count}); check for unclosed block")

        check_mermaid_blocks(rel, raw_text, errors)

        # Flag literal double-hyphens in numeric ranges inside inline backticks (e.g. `1--10 kHz`)
        text_no_fences = re.sub(r"(?ms)^```[^\n]*\n.*?^```\s*$", "", raw_text)
        for line in text_no_fences.splitlines():
            for span in re.findall(r"`([^`\n]+)`", line):
                if re.search(r"\d--\d", span):
                    errors.append(f"{rel}: double-hyphen inside backticks renders literally: `{span}`")

        prose_text = strip_code_blocks_and_inline_code(raw_text)
        check_tables(rel, prose_text, errors)

        if re.search(r"\b(TODO|TBD|FIXME)\b", prose_text):
            errors.append(f"{rel}: contains TODO/TBD/FIXME placeholder")

        # Validate both BibTeX citations and internal Quarto cross-references
        for raw_key in re.findall(r"(?<![A-Za-z0-9_.\-/])@([A-Za-z][A-Za-z0-9_:-]*)", prose_text):
            key = raw_key.rstrip(":")
            if key.startswith(("fig-", "tbl-", "sec-", "eq-", "lst-")):
                if key not in anchors:
                    errors.append(f"{rel}: unresolved cross-reference '@{key}'")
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
                yt_ids = re.findall(
                    r"https://(?:www\.youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})",
                    sec,
                )
                for vid in yt_ids:
                    yt_global[vid].append(f"{rel} ## {sec_title}")

                if not (2 <= len(wiki_links) <= 3):
                    errors.append(
                        f"{rel} ## {sec_title}: expected 2-3 Wikipedia links, found {len(wiki_links)}"
                    )
                if not (1 <= len(set(yt_ids)) <= 2):
                    errors.append(
                        f"{rel} ## {sec_title}: expected 1-2 YouTube watch links, found {len(set(yt_ids))}"
                    )

    for vid, locs in sorted(yt_global.items()):
        if len(locs) > 1:
            errors.append(f"Duplicate YouTube video '{vid}' across sections: {locs}")


def check_special_chapters(errors: list[str]) -> None:
    prop_file = ROOT / "chapters" / "12-evaluation-properties.qmd"
    if prop_file.exists():
        text = prop_file.read_text(encoding="utf-8")
        defined_props = sorted(set(re.findall(r"(?m)^\|\s*`(P\d{2})`\s*\|", text)))
        expected = [f"P{i:02d}" for i in range(1, 61)]
        if defined_props != expected:
            missing = sorted(set(expected) - set(defined_props))
            errors.append(
                f"chapters/12-evaluation-properties.qmd: expected table rows P01..P60, missing={missing}, count={len(defined_props)}"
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
