# Agent Governance and Ledger Protocol (`AGENTS.md`)

This repository contains the Quarto academic monograph *"Distributed Communications Protocols: Networking, Publish-Subscribe, Work Queues, Field Robotics, and Sensor Networks"*. All human and AI contributors MUST follow the governance rules below.

## 1. Mandatory `LEDGER.md` Usage (Append-Only JSONL)

1. **`LEDGER.md` is strictly JSON Lines (JSONL)**:
   - Every non-empty line MUST be a single, valid JSON object.
   - Do **NOT** place Markdown headings, prose paragraphs, bullet lists, or code fences inside `LEDGER.md`.
   - Never rewrite, truncate, or delete historical entries; always **append** new lines with monotonically increasing IDs (`L0001`, `L0002`, ...).
2. **Required JSON Schema per Line**:
   ```json
   {
     "id": "L0001",
     "timestamp": "YYYY-MM-DDTHH:MM:SSZ",
     "stage": "stage0|stage1|...|stage8|maintenance",
     "type": "prompt|decision|scope_analysis|milestone|adversarial_review|revision|verification",
     "actor": "user|agent|reviewer",
     "model": "model-identifier-or-null",
     "summary": "Concise one-line description",
     "details": "Full prompt text, rationale, findings, or verification results",
     "artifacts": ["relative/path/to/file"],
     "commit": "short-git-sha-or-null"
   }
   ```
3. **When to Append**:
   - Every new user prompt or scope change (`type: "prompt"`).
   - Every architectural, structural, taxonomic, or tooling decision (`type: "decision"` or `"scope_analysis"`).
   - Every adversarial review finding report, explicitly recording the reviewer's actual LLM model (`type: "adversarial_review"`).
   - Every revision batch resolving review findings (`type: "revision"`).
   - Every automated verification and Quarto HTML+PDF build check (`type: "verification"`).
   - Every completed stage milestone (`type: "milestone"`).
4. **Validation Before Commit**:
   Run:
   ```bash
   python3 -c "import json; lines=[json.loads(l) for l in open('LEDGER.md') if l.strip()]; assert lines; print('LEDGER OK:', len(lines))"
   ```

## 2. Academic Precision and Link Verification Policy

1. **Primary References**: Cite primary specifications, peer-reviewed papers, RFCs, and technical reports in `references.bib` using Pandoc citation syntax (`[@citekey]`). Never fabricate DOIs, RFC numbers, technical report numbers, page ranges, or URLs. Verify every entry via web search before adding it.
2. **Per-Section Exploration Links**: Every major numbered section (`##`) in Chapters 1–14 MUST conclude with a `callout-note` block titled `"Further Exploration: Wikipedia & Video Resources"` containing 2–3 verified `en.wikipedia.org/wiki/...` links and 1–2 verified `youtube.com/watch?v=...` links obtained directly from video search results. Never guess YouTube IDs or Wikipedia slugs from memory.

## 3. Formatting & Build Standards (HTML + LuaLaTeX PDF)

1. `_quarto.yml` must support both `html` and `pdf` (`pdf-engine: lualatex`, `documentclass: scrbook`, `mermaid-format: png`, `include-in-header: preamble.tex`).
2. Do **not** use raw Unicode emojis in `.qmd` files; use LaTeX math symbols (`$\checkmark$`, `$\times$`) or plain academic text.
3. Wrap Mermaid node labels containing parentheses, brackets, or colons in double quotes (e.g., `A["CMU IPC (1994)"]`).
4. Keep Markdown tables compact ($\le 7$ columns) and rely on `xurl` in `preamble.tex` so URLs wrap cleanly in PDF output.

## 4. Multi-Model Adversarial Review Gate

1. Every construction stage (Stages 1–7) MUST undergo parallel adversarial review by at least **two** read-only reviewer agents running on **different LLM models** before committing.
2. The final whole-book audit (Stage 8) MUST use **three** distinct LLM models in parallel.
3. All `[CRITICAL]` and `[MAJOR]` defects must be resolved, logged in `LEDGER.md`, and verified with `python3 scripts/verify_book.py` and `quarto render` before each logical git commit.

## 5. Git Commit Hygiene

- Commit after each logical stage with a clear conventional commit message.
- Never commit generated build directories (`_book/`, `.quarto/`) or temporary caches.
