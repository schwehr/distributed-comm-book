# Distributed Communications Protocols

An academic monograph and engineering reference on distributed networking, publish-subscribe systems, asynchronous work queues, field robotics middleware, and distributed sensor networks.

## Repository Contents

- `_quarto.yml` — Quarto book configuration supporting both HTML and LuaLaTeX PDF builds (`output-file: Distributed-Communications-Protocols`, `downloads: [pdf]`).
- `.github/workflows/publish.yml` — GitHub Actions workflow (`build` and `deploy` jobs) that verifies the book, renders HTML and PDF outputs, uploads the PDF artifact, and deploys `_book/` to GitHub Pages.
- `index.qmd` & `references.qmd` — Book preface, pedagogical roadmap, 15-topic scope analysis, and bibliography section.
- `chapters/` — Complete 14-chapter monograph plus Glossary (`appendix-glossary.qmd`) and Methodology (`appendix-ledger-methodology.qmd`) appendices.
- `figures/` & `scripts/generate_figures.py` — Publication-grade 300 DPI matplotlib quantitative plots (latency/throughput map, SEDP discovery scaling, protocol capability heatmap).
- `references.bib` — Verified primary BibTeX citations (`127` entries).
- `preamble.tex` & `styles.css` — LuaLaTeX PDF and HTML styling configurations.
- `LEDGER.md` — Append-only JSONL ledger logging all prompts, architectural decisions, adversarial reviews, revisions, and verifications.
- `AGENTS.md` — Governance rules enforcing `LEDGER.md` usage, citation/URL verification, and multi-model adversarial reviews.
- `scripts/verify_book.py` — Automated validator checking JSONL ledger schema/monotonicity, BibTeX keys, Mermaid quoting/syntax, table formatting, cross-references, per-section unique Wikipedia/YouTube links, evaluation properties (`P01`--`P60`), and the Top-3 archetype matrices.

## Local Build Prerequisites & Commands

Requires **Quarto** (`>= 1.6`), **TeX Live / TinyTeX** with `lualatex` (`koma-script`, `xurl`, `microtype`, `booktabs`, `longtable`, `float`, `amsmath`, `amsfonts`, `adjustbox`, `collectbox`, `needspace`, `selnolig`, `bookmark`, `upquote`, `caption`), **Google Chrome / `chrome-headless-shell`** (for Mermaid-to-PNG PDF rendering), and **Python 3.11+** (`matplotlib`, `numpy` only needed when regenerating `figures/*.png`).

```bash
python3 scripts/verify_book.py
quarto render
```

The rendered website is written to `_book/index.html`, and the compiled monograph PDF is written to `_book/Distributed-Communications-Protocols.pdf`.

## One-Time GitHub Pages Setup

In your GitHub repository settings:

1. Navigate to **Settings** -> **Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Push to `main` (or trigger the workflow manually via **Actions** -> **workflow_dispatch**).
