---
name: html-guided-reader
description: Create a standalone interactive HTML guided reader for dense texts (especially academic PDFs and English papers). Preserves 100% of the original text verbatim and overlays AI-indexed highlights, directional paragraph signposts, a clickable argument map, and anchored margin/inline explanations. Use whenever the user asks for an annotated reader, guided reading guide, or AI-indexed reading HTML of a PDF or document.
---

# HTML Guided Reader

Turn a dense document (PDF, Markdown, or plain text) into a **standalone, offline-capable HTML guided reader** where the original text remains the protagonist and AI serves strictly as an index and margin tutor.

Deliver the HTML as a standalone file, not embedded in the conversation.

## Core Principles

1. **Original-First, Never a Replacement**
   - Preserve 100% of the original body text verbatim. Never rewrite, abridge, or replace paragraphs with prose summaries.
   - Do **not** generate a long narrative summary that tempts the reader to skip the text. The top/sidebar overview is a compact **Argument Map** whose steps link directly into the original paragraphs.

2. **Index-over-Raw-Text (Deterministic Assembly)**
   - Never ask an LLM to reprint the full source text with `<mark>` tags (long texts get truncated or subtly altered).
   - Extract and segment the verbatim source deterministically with `scripts/extract_source.py` -> `source.json`.
   - Generate only structured JSON annotations anchored by `paragraph_id` and `exact_quote`.
   - Merge, align character offsets, and verify 100% quote fidelity with `scripts/merge_and_verify.py` -> `reader_data.json`.

3. **Functional, High-Signal Highlighting**
   - Use four functional categories rather than generic "important" highlights:
     - `claim` — Core thesis, conclusion, or main analytical claim
     - `target` — Rival view, target of critique, contrast, or tension the author pushes against
     - `concept` — Theoretical term, non-literal everyday word, or key analytical concept
     - `syntax` — Grammatically dense or heavily nominalized sentence that benefits from structural unpacking
   - Be selective: target **1–3 highlights per dense paragraph** and **0 on simple transitional paragraphs**. Never flood the page.

4. **Layered, Anchored Explanations**
   - Write annotations in the user's preferred language (e.g., Traditional Chinese for Traditional Chinese requests) while keeping the source text in its original language.
   - Each paragraph gets a short directional **signpost** (10–25 Chinese chars or 8–15 English words) tagged with its rhetorical role (e.g., `[設靶]`, `[主張]`, `[界定]`, `[例證]`, `[轉折]`, `[推論]`).
   - Each highlight explanation stays anchored to that exact span and provides:
     - `plain`: Direct plain-language meaning of this exact quote in context
     - `syntax` (optional, required for `syntax` highlights): Grammatical skeleton (`主詞 → 動作 → 對象/對比`) unpacking dense clauses
     - `context` (optional): Theoretical, historical, or disciplinary background when needed

## Workflow

1. **Extract verbatim source**
   ```sh
   python3 scripts/extract_source.py <input-file> -o work/source.json
   ```
   Inspect `work/source.json` briefly to confirm section splits, paragraph continuity across page breaks, tables, and footnotes look clean. Fix any extraction anomalies before annotating.

2. **Generate overview & section annotations**
   - Read `references/schema.md` for the exact JSON shapes.
   - For multi-section texts, split `source.json` by section and annotate chunks in parallel into `work/annotations_s01.json`, `work/annotations_s02.json`, etc., plus `work/overview.json` (compact reading orientation, clickable `argument_map`, and key `glossary` terms).
   - Every `exact_quote` must be copied verbatim from the corresponding paragraph in `source.json`.

3. **Merge & verify exact alignment**
   ```sh
   python3 scripts/merge_and_verify.py work/source.json \
     --overview work/overview.json \
     --annotations work/annotations_*.json \
     -o work/reader_data.json \
     --strict
   ```
   If any `exact_quote` fails to match, fix those quotes and re-run until unmatched count is `0`.

4. **Design & build standalone HTML**
   - Build a single self-contained HTML file that embeds `work/reader_data.json` inline (works directly via `file://` with no server or external build step).
   - Required reader capabilities:
     - **Light mode default** with a clean theme switcher (light / sepia or dark).
     - **3 Reading Modes**: `純原文` (Original only, hides signposts & highlights), `僅劃線` (Highlights & signposts visible, notes collapsed until clicked), `劃線＋旁註` (Full guided mode with margin notes on wide screens / inline cards on narrower screens).
     - **Category Filters**: Toggle visibility of `claim`, `target`, `concept`, `syntax` highlights.
     - **Clickable Argument Map**: Collapsible sidebar or drawer listing the paper's logical steps; clicking any step smoothly scrolls to and briefly pulses the anchored paragraph.
     - **Anchored Margin / Inline Notes**: Clicking any highlighted span activates/focuses its layered explanation (`plain`, `syntax`, `context`) without losing scroll position in the original text.
     - **Footnotes & Page Numbers**: Subtle margin page markers (e.g., `p. 65`) and clickable inline footnote references that reveal the footnote cleanly without breaking paragraph flow.
     - **Reading Progress**: Subtle section tracker and scroll progress indicator.

## Delegation (T3 Code only)

- Annotation & indexing JSON: GPT models (or current model), in parallel by section when useful.
- UI design and standalone HTML implementation: **Claude models**.
- Use the newest available model in each family.
- GPT models make no visual design decisions. If Claude is unavailable and the user hasn't supplied a design or approved reference, ask for one.

## Design

Use the `frontend-design` skill when available. Prioritize editorial reading comfort (generous measure, clear serif/sans hierarchy, muted highlight tints that never hurt sustained reading, Tufte-style margin notes on desktop with graceful inline fallback on narrow viewports). Default to light mode; add a theme switcher if feasible.
