#!/usr/bin/env python3
"""
Merge source.json, overview.json, and section annotation chunks into a verified
reader_data.json with exact character offsets against the verbatim original text.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


VALID_CATEGORIES = {"claim", "target", "concept", "syntax"}


def normalize_char(ch: str) -> str:
    if ch in "“”„‟":
        return '"'
    if ch in "‘’‚‛`":
        return "'"
    if ch in "–—−‐‑":
        return "-"
    if ch.isspace():
        return " "
    return ch


def build_normalized_index(text: str) -> tuple[str, list[int]]:
    """Return normalized string and map from normalized char index -> original char index."""
    norm_chars: list[str] = []
    idx_map: list[int] = []
    prev_space = False
    for i, ch in enumerate(text):
        nch = normalize_char(ch)
        if nch == " ":
            if prev_space:
                continue
            prev_space = True
        else:
            prev_space = False
        norm_chars.append(nch)
        idx_map.append(i)
    return "".join(norm_chars), idx_map


def find_quote_span(text: str, quote: str) -> tuple[int, int] | None:
    quote = quote.strip()
    if not quote:
        return None

    # 1. Exact substring match
    pos = text.find(quote)
    if pos != -1:
        return (pos, pos + len(quote))

    # 2. Typographic & whitespace normalized match (preserving original offsets)
    norm_text, idx_map = build_normalized_index(text)
    norm_quote, _ = build_normalized_index(quote)
    npos = norm_text.find(norm_quote)
    if npos != -1:
        orig_start = idx_map[npos]
        orig_end = idx_map[npos + len(norm_quote) - 1] + 1
        return (orig_start, orig_end)

    # 3. Case-insensitive normalized fallback
    npos_ci = norm_text.lower().find(norm_quote.lower())
    if npos_ci != -1:
        orig_start = idx_map[npos_ci]
        orig_end = idx_map[npos_ci + len(norm_quote) - 1] + 1
        return (orig_start, orig_end)

    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge and verify annotations against verbatim source.json.")
    parser.add_argument("source", type=Path, help="Path to source.json")
    parser.add_argument("--overview", type=Path, required=True, help="Path to overview.json")
    parser.add_argument("--annotations", type=Path, nargs="+", required=True, help="Annotation chunk JSON file(s)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output reader_data.json path")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any quote fails to match")
    args = parser.parse_args()

    source = json.loads(args.source.read_text(encoding="utf-8"))
    overview = json.loads(args.overview.read_text(encoding="utf-8"))

    section_guides: dict[str, str] = {}
    para_annotations: dict[str, dict[str, Any]] = {}

    for ann_path in args.annotations:
        chunk = json.loads(ann_path.read_text(encoding="utf-8"))
        # Support either a single section object or a list of section objects
        chunks = chunk if isinstance(chunk, list) else [chunk]
        for c in chunks:
            if "section_id" in c and "section_guide" in c:
                section_guides[c["section_id"]] = c["section_guide"]
            for p_ann in c.get("paragraphs", []):
                pid = p_ann["paragraph_id"]
                para_annotations[pid] = p_ann

    matched = 0
    unmatched: list[dict[str, str]] = []
    overlaps = 0
    cat_counts: Counter[str] = Counter()
    signposted = 0
    total_paragraphs = 0
    highlight_id_counter = 0

    all_para_ids: set[str] = set()
    for sec in source["sections"]:
        sec["guide"] = section_guides.get(sec["id"], "")
        for para in sec["paragraphs"]:
            total_paragraphs += 1
            pid = para["id"]
            all_para_ids.add(pid)
            p_ann = para_annotations.get(pid, {})
            para["role"] = p_ann.get("role", "")
            para["signpost"] = p_ann.get("signpost", "")
            if para["signpost"]:
                signposted += 1

            resolved: list[dict[str, Any]] = []
            for h in p_ann.get("highlights", []):
                quote = h.get("exact_quote", "").strip()
                cat = h.get("category", "claim").strip().lower()
                if cat not in VALID_CATEGORIES:
                    cat = "claim"
                span = find_quote_span(para["text"], quote)
                if span is None:
                    unmatched.append({"paragraph_id": pid, "exact_quote": quote})
                    continue
                start, end = span
                resolved.append(
                    {
                        "start": start,
                        "end": end,
                        "exact_quote": para["text"][start:end],
                        "category": cat,
                        "label": h.get("label", "").strip(),
                        "plain": h.get("plain", "").strip(),
                        "syntax": h.get("syntax", "").strip(),
                        "context": h.get("context", "").strip(),
                    }
                )

            # Sort by start offset and filter overlapping spans deterministically
            resolved.sort(key=lambda x: (x["start"], -(x["end"] - x["start"])))
            non_overlapping: list[dict[str, Any]] = []
            last_end = -1
            for item in resolved:
                if item["start"] < last_end:
                    overlaps += 1
                    continue
                highlight_id_counter += 1
                item["id"] = f"h{highlight_id_counter:03d}"
                non_overlapping.append(item)
                last_end = item["end"]
                matched += 1
                cat_counts[item["category"]] += 1

            para["highlights"] = non_overlapping

    # Verify argument_map anchors exist
    bad_anchors = []
    for step in overview.get("argument_map", []):
        anchor = step.get("anchor_paragraph_id", "")
        if anchor and anchor not in all_para_ids:
            bad_anchors.append(anchor)

    reader_data = {
        "meta": {
            **source["meta"],
            "subtitle": overview.get("subtitle", ""),
        },
        "reading_brief": overview.get("reading_brief", {}),
        "argument_map": overview.get("argument_map", []),
        "glossary": overview.get("glossary", []),
        "sections": source["sections"],
        "footnotes": source["footnotes"],
        "stats": {
            "total_paragraphs": total_paragraphs,
            "signposted_paragraphs": signposted,
            "total_highlights": matched,
            "by_category": dict(cat_counts),
            "total_footnotes": len(source["footnotes"]),
        },
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reader_data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Verified reader_data.json -> {args.output}")
    print(f"  Paragraphs: {signposted}/{total_paragraphs} signposted")
    print(f"  Highlights: {matched} matched, {len(unmatched)} unmatched, {overlaps} overlaps skipped")
    print(f"  Categories: {dict(cat_counts)}")
    if bad_anchors:
        print(f"  WARNING: bad argument_map anchors: {bad_anchors}", file=sys.stderr)
    if unmatched:
        print("  UNMATCHED QUOTES:", file=sys.stderr)
        for u in unmatched:
            print(f"    [{u['paragraph_id']}] {u['exact_quote'][:100]}", file=sys.stderr)
        if args.strict:
            return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
