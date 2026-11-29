#!/usr/bin/env python3
"""
Extract verbatim text from a PDF, Markdown, or plain-text file into structured
source.json with stable paragraph IDs, section grouping, page numbers, and
footnotes cleanly separated from body text.

Zero external Python dependencies; uses `pdftotext` (poppler-utils) for PDFs.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


COMPOUND_PREFIXES = {
    "agro", "all", "anti", "broad", "capital", "caste", "center", "centre",
    "civil", "class", "cross", "deep", "double", "eighty", "ever", "export",
    "far", "fast", "fifty", "first", "forty", "free", "full", "half", "hard",
    "high", "import", "labor", "labour", "land", "large", "left", "local",
    "long", "low", "lower", "macro", "market", "micro", "mid", "middle",
    "multi", "nation", "neo", "new", "ninety", "non", "old", "one", "open",
    "part", "party", "peak", "post", "pre", "private", "pro", "public",
    "quasi", "rational", "rent", "right", "rural", "second", "self", "semi",
    "seventy", "short", "single", "sixty", "slow", "small", "social", "soft",
    "state", "sub", "third", "thirty", "three", "time", "top", "triple",
    "twenty", "two", "union", "upper", "urban", "vote", "well", "wide",
    "worker", "world",
}


@dataclass
class PdfWord:
    xmin: float
    ymin: float
    xmax: float
    ymax: float
    text: str

    @property
    def height(self) -> float:
        return self.ymax - self.ymin


@dataclass
class PdfLine:
    page_idx: int
    xmin: float
    ymin: float
    xmax: float
    ymax: float
    text: str
    words: list[PdfWord] = field(default_factory=list)
    word_height: float = 0.0
    baseline_ymax: float = 0.0

    @property
    def height(self) -> float:
        return self.word_height if self.word_height > 0 else (self.ymax - self.ymin)


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(cmd)}): {proc.stderr.strip()}")
    return proc.stdout


def get_pdf_metadata(pdf_path: Path) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "title": pdf_path.stem,
        "author": "",
        "source_file": pdf_path.name,
        "page_count": 0,
    }
    try:
        out = run_cmd(["pdfinfo", str(pdf_path)])
    except Exception:
        return meta
    for line in out.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "title" and v:
            meta["title"] = v
        elif k == "author" and v:
            meta["author"] = v
        elif k == "pages" and v.isdigit():
            meta["page_count"] = int(v)
    return meta


def parse_bbox_xml(pdf_path: Path) -> tuple[list[tuple[float, float, list[PdfLine]]], set[str], set[str]]:
    xml_str = run_cmd(["pdftotext", "-bbox-layout", str(pdf_path), "-"])
    root = ET.fromstring(xml_str)
    ns = {"x": "http://www.w3.org/1999/xhtml"}

    pages: list[tuple[float, float, list[PdfLine]]] = []
    plain_vocab: set[str] = set()
    hyphen_vocab: set[str] = set()

    for page_idx, page_el in enumerate(root.findall(".//x:page", ns)):
        pw = float(page_el.attrib.get("width", "0"))
        ph = float(page_el.attrib.get("height", "0"))
        lines: list[PdfLine] = []
        for line_el in page_el.findall(".//x:line", ns):
            words: list[PdfWord] = []
            for w_el in line_el.findall("x:word", ns):
                wtxt = (w_el.text or "").strip()
                if not wtxt:
                    continue
                words.append(
                    PdfWord(
                        xmin=float(w_el.attrib["xMin"]),
                        ymin=float(w_el.attrib["yMin"]),
                        xmax=float(w_el.attrib["xMax"]),
                        ymax=float(w_el.attrib["yMax"]),
                        text=wtxt,
                    )
                )
            if not words:
                continue
            non_sup_heights = [
                w.height for i, w in enumerate(words)
                if not (i > 0 and re.fullmatch(r"\d{1,2}", w.text))
            ]
            word_h = statistics.median(non_sup_heights or [w.height for w in words])
            baseline_ymax = statistics.median(
                [w.ymax for i, w in enumerate(words) if not (i > 0 and re.fullmatch(r"\d{1,2}", w.text))]
                or [w.ymax for w in words]
            )
            text = " ".join(w.text for w in words)
            lines.append(
                PdfLine(
                    page_idx=page_idx,
                    xmin=float(line_el.attrib["xMin"]),
                    ymin=float(line_el.attrib["yMin"]),
                    xmax=float(line_el.attrib["xMax"]),
                    ymax=float(line_el.attrib["yMax"]),
                    text=text,
                    words=words,
                    word_height=word_h,
                    baseline_ymax=baseline_ymax,
                )
            )
            # Collect vocabulary from non-line-final tokens for smart dehyphenation
            for w in words[:-1]:
                clean = re.sub(r"^[^A-Za-z]+|[^A-Za-z-]+$", "", w.text).lower()
                if "-" in clean:
                    hyphen_vocab.add(clean)
                elif clean.isalpha() and len(clean) >= 4:
                    plain_vocab.add(clean)
        lines.sort(key=lambda l: (round(l.ymin, 1), round(l.xmin, 1)))
        pages.append((pw, ph, lines))

    return pages, plain_vocab, hyphen_vocab


def format_body_line_with_superscripts(line: PdfLine, body_h: float) -> str:
    """Reconstruct line text, converting geometric superscript digits into [^N] markers."""
    parts: list[str] = []
    for i, w in enumerate(line.words):
        is_sup_digit = (
            i > 0
            and re.fullmatch(r"\d{1,2}", w.text) is not None
            and w.height <= body_h * 0.85
            and w.ymax < line.baseline_ymax - 1.2
        )
        if is_sup_digit and parts:
            parts[-1] = f"{parts[-1]}[^{w.text}]"
        else:
            parts.append(w.text)
    return " ".join(parts)


def join_lines(lines_text: list[str], plain_vocab: set[str], hyphen_vocab: set[str]) -> str:
    if not lines_text:
        return ""
    out = lines_text[0].strip()
    for nxt in lines_text[1:]:
        nxt = nxt.strip()
        if not nxt:
            continue
        if out.endswith("-") and not out.endswith(" -") and not out.endswith("--") and nxt and nxt[0].islower():
            m_left = re.search(r"([A-Za-z]+)-$", out)
            m_right = re.match(r"^([A-Za-z]+)", nxt)
            if m_left and m_right:
                left_tok = m_left.group(1).lower()
                right_tok = m_right.group(1).lower()
                joined = left_tok + right_tok
                hyphenated = f"{left_tok}-{right_tok}"
                if hyphenated in hyphen_vocab:
                    out = out + nxt
                elif joined in plain_vocab:
                    out = out[:-1] + nxt
                elif left_tok in COMPOUND_PREFIXES:
                    out = out + nxt
                else:
                    out = out[:-1] + nxt
            else:
                out = out[:-1] + nxt
        else:
            out = out + " " + nxt
    # Normalize unicode combining diaeresis/accent artifacts if any, keep clean spaces
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def normalize_for_header_check(text: str) -> str:
    return re.sub(r"\d+", "", text).strip().lower()


def extract_pdf(pdf_path: Path) -> dict[str, Any]:
    meta = get_pdf_metadata(pdf_path)
    pages, plain_vocab, hyphen_vocab = parse_bbox_xml(pdf_path)
    meta["page_count"] = len(pages)

    # 1. Estimate global body font height and line spacing
    all_heights = [round(l.height, 1) for _, _, ls in pages for l in ls if len(l.text) > 35]
    if not all_heights:
        all_heights = [round(l.height, 1) for _, _, ls in pages for l in ls]
    body_h = Counter(all_heights).most_common(1)[0][0] if all_heights else 9.0

    # Detect repeated top/bottom running headers
    top_counts: Counter[str] = Counter()
    bottom_counts: Counter[str] = Counter()
    for _, ph, ls in pages:
        for l in ls:
            norm = normalize_for_header_check(l.text)
            if not norm:
                continue
            if l.ymin < ph * 0.085:
                top_counts[norm] += 1
            elif l.ymax > ph * 0.87:
                bottom_counts[norm] += 1

    repeated_headers = {k for k, c in top_counts.items() if c >= 2}
    repeated_footers = {k for k, c in bottom_counts.items() if c >= 2}

    # Global line step estimate
    dy_samples: list[float] = []
    for _, _, ls in pages:
        for a, b in zip(ls, ls[1:]):
            if abs(a.height - body_h) <= 0.6 and abs(b.height - body_h) <= 0.6:
                dy = b.ymin - a.ymin
                if 0.8 * body_h < dy < 2.2 * body_h:
                    dy_samples.append(dy)
    line_step = statistics.median(dy_samples) if dy_samples else body_h * 1.35

    # Track printed page numbers, footnotes, and body blocks
    footnotes: list[dict[str, Any]] = []
    fn_by_num: dict[str, dict[str, Any]] = {}
    current_fn: dict[str, Any] | None = None

    # Raw linear stream of typed elements: ("heading"|"chapter_title"|"paragraph"|"blockquote"|"table", page_num, text, continued)
    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {
        "id": "s01",
        "title": "Introduction",
        "page_start": None,
        "paragraphs": [],
    }
    sections.append(current_section)

    chapter_title_parts: list[str] = []
    active_para: dict[str, Any] | None = None  # {"kind", "page_start", "page_end", "lines"}
    pending_tables: list[dict[str, Any]] = []
    para_counter = 0

    def emit_block(block: dict[str, Any]) -> None:
        nonlocal para_counter
        if block["kind"] == "table":
            text = "\n".join(block["lines"]).strip()
        else:
            text = join_lines(block["lines"], plain_vocab, hyphen_vocab)
        if text:
            para_counter += 1
            if current_section["page_start"] is None:
                current_section["page_start"] = block["page_start"]
            fn_refs: list[str] = []
            for m in re.finditer(r"\[\^(\d{1,2})\]", text):
                num = m.group(1)
                if num not in fn_refs:
                    fn_refs.append(num)
            current_section["paragraphs"].append(
                {
                    "id": f"p{para_counter:03d}",
                    "kind": block["kind"],
                    "page_start": block["page_start"],
                    "page_end": block["page_end"],
                    "text": text,
                    "footnote_refs": fn_refs,
                }
            )

    def flush_para() -> None:
        nonlocal active_para, pending_tables
        if active_para:
            emit_block(active_para)
            active_para = None
        if pending_tables:
            for tb in pending_tables:
                emit_block(tb)
            pending_tables = []

    inferred_page_offset: int | None = None

    for page_idx, (pw, ph, ls) in enumerate(pages):
        # Compute page body margins
        body_like = [l for l in ls if abs(l.height - body_h) <= 0.6 and len(l.text) > 35 and l.ymin > ph * 0.08]
        if body_like:
            left_margin = Counter(round(l.xmin, 0) for l in body_like).most_common(1)[0][0]
            right_margin = max(l.xmax for l in body_like)
        else:
            left_margin = min((l.xmin for l in ls), default=50.0)
            right_margin = max((l.xmax for l in ls), default=pw - 50.0)

        # Strip running headers/footers and capture printed page number
        printed_page: int | None = None
        content_lines: list[PdfLine] = []
        for l in ls:
            txt = l.text.strip()
            norm = normalize_for_header_check(txt)
            is_top_band = l.ymin < ph * 0.085
            is_bottom_band = l.ymax > ph * 0.87

            if (is_top_band or is_bottom_band) and re.fullmatch(r"\d{1,4}", txt):
                printed_page = int(txt)
                if inferred_page_offset is None:
                    inferred_page_offset = printed_page - page_idx
                continue
            if is_top_band and (norm in repeated_headers or re.fullmatch(r"\d+\s+.+", txt) and norm in repeated_headers):
                m_num = re.match(r"^(\d{1,4})\b|\b(\d{1,4})$", txt)
                if m_num and printed_page is None:
                    printed_page = int(m_num.group(1) or m_num.group(2))
                continue
            if is_bottom_band and norm in repeated_footers:
                continue
            content_lines.append(l)

        if printed_page is None:
            printed_page = (inferred_page_offset + page_idx) if inferred_page_offset is not None else (page_idx + 1)

        # Separate footnote region at bottom of page
        # Footnote lines have height <= body_h * 0.85, OR are the first line of a footnote
        # starting with a footnote number (`^(\d{1,2})\s+\S`) located in the lower portion
        # below a vertical gap or followed by small-font lines.
        fn_start_idx = len(content_lines)
        for i in range(len(content_lines) - 1, -1, -1):
            l = content_lines[i]
            is_small = l.height <= body_h * 0.85
            is_fn_first = bool(re.match(r"^\d{1,2}\s+[A-Z“\"'(]", l.text)) and (
                l.height <= body_h * 0.99
                and (
                    (i + 1 < len(content_lines) and content_lines[i + 1].height <= body_h * 0.85)
                    or (i == len(content_lines) - 1 and i > 0 and (l.ymin - content_lines[i - 1].ymax) > line_step * 0.9)
                    or (i > 0 and (l.ymin - content_lines[i - 1].ymax) > line_step * 1.15 and l.ymin > ph * 0.55)
                )
            )
            if is_small or is_fn_first:
                # Guard against mistaking a blockquote in the middle of the page for footnotes
                if l.ymin < ph * 0.45 and fn_start_idx == len(content_lines):
                    break
                fn_start_idx = i
            else:
                break

        # Verify footnote block actually starts with a footnote number or continues a previous footnote
        fn_lines = content_lines[fn_start_idx:]
        body_lines = content_lines[:fn_start_idx]

        # If fn_lines doesn't start with a footnote number and there is no active cross-page footnote,
        # check whether it's actually a small-font blockquote or table rather than a footnote.
        if fn_lines and not re.match(r"^\d{1,2}\s+", fn_lines[0].text) and current_fn is None:
            # Treat as body (e.g., blockquote at page bottom)
            body_lines = content_lines
            fn_lines = []

        # Process footnote lines
        for fl in fn_lines:
            m_fn = re.match(r"^(\d{1,2})\s+(.*)$", fl.text)
            if m_fn and fl.xmin <= left_margin + 6:
                num = m_fn.group(1)
                rest = m_fn.group(2)
                entry = {
                    "id": f"fn{num}",
                    "number": num,
                    "page": printed_page,
                    "lines": [rest],
                }
                footnotes.append(entry)
                fn_by_num[num] = entry
                current_fn = entry
            elif current_fn is not None:
                current_fn["lines"].append(fl.text)

        # Check if footnote likely finished (ended with terminal punctuation)
        if current_fn is not None and fn_lines:
            last_txt = fn_lines[-1].text.strip()
            if re.search(r'[.?!)"”]$', last_txt):
                current_fn = None

        # Process body lines
        idx = 0
        just_deferred_table = False
        while idx < len(body_lines):
            l = body_lines[idx]
            prev_l = None if (idx == 0 or just_deferred_table) else body_lines[idx - 1]
            just_deferred_table = False
            txt = format_body_line_with_superscripts(l, body_h).strip()

            # Chapter number / title on first page (noticeably larger font)
            if page_idx == 0 and l.height >= body_h * 1.25:
                if not re.fullmatch(r"\d{1,2}", txt):
                    chapter_title_parts.append(txt)
                idx += 1
                continue

            # Table detection: starts with "Table X.Y"
            if re.match(r"^Table\s+\d+(?:\.\d+)?\b", txt, re.IGNORECASE):
                table_lines = [l.text.strip()]
                idx += 1
                while idx < len(body_lines):
                    tl = body_lines[idx]
                    ttxt = tl.text.strip()
                    gap = tl.ymin - body_lines[idx - 1].ymin
                    # Stop table if we hit a normal full-width body line after a vertical gap
                    if gap > line_step * 1.45 and abs(tl.height - body_h) <= 0.6 and (tl.xmax - tl.xmin) > (right_margin - left_margin) * 0.75:
                        break
                    table_lines.append(ttxt)
                    idx += 1
                    # Often tables end with Sources: ... followed by a gap
                    if re.match(r"^Sources?:", ttxt, re.IGNORECASE):
                        # consume continuation lines of source note
                        while idx < len(body_lines) and (body_lines[idx].ymin - body_lines[idx - 1].ymin) <= line_step * 1.25 and body_lines[idx].height <= body_h * 0.92:
                            table_lines.append(body_lines[idx].text.strip())
                            idx += 1
                        break
                table_block = {
                    "kind": "table",
                    "page_start": printed_page,
                    "page_end": printed_page,
                    "lines": table_lines,
                }
                # If a floating table interrupts an unfinished paragraph across a page break,
                # defer emitting the table until the active paragraph finishes.
                if active_para is not None and not re.search(r'(?:[.?!]["”’)\]]?|\[\^\d{1,2}\])$', active_para["lines"][-1].strip()):
                    pending_tables.append(table_block)
                    just_deferred_table = True
                else:
                    flush_para()
                    emit_block(table_block)
                continue

            # Section heading detection:
            # Either noticeably larger word font height, OR styled subheading line
            gap_above = (l.ymin - prev_l.ymin) if prev_l is not None else 999.0
            nxt_l = body_lines[idx + 1] if idx + 1 < len(body_lines) else None
            gap_below = (nxt_l.ymin - l.ymin) if nxt_l is not None else 999.0
            is_larger_heading = (
                l.height >= body_h * 1.08
                and len(txt) < 100
                and not txt.endswith(".")
                and not txt[0].islower()
                and gap_above > line_step * 1.15
            )
            is_styled_subheading = (
                l.xmin >= left_margin + 20
                and len(txt) < 80
                and not re.search(r"[.,;:]$", txt)
                and not txt[0].islower()
                and gap_above > line_step * 1.35
                and (nxt_l is None or nxt_l.xmin <= left_margin + 15)
                and gap_below > line_step * 1.25
            )
            if is_larger_heading or is_styled_subheading:
                flush_para()
                # If current_section has no paragraphs yet and is the initial "Introduction", rename it
                if len(sections) == 1 and not current_section["paragraphs"]:
                    current_section["title"] = txt
                    current_section["page_start"] = printed_page
                else:
                    current_section = {
                        "id": f"s{len(sections) + 1:02d}",
                        "title": txt,
                        "page_start": printed_page,
                        "paragraphs": [],
                    }
                    sections.append(current_section)
                idx += 1
                continue

            # Blockquote detection (slightly smaller font than body, e.g. 0.86..0.95 * body_h)
            is_blockquote = (body_h * 0.85 < l.height <= body_h * 0.95)
            kind = "blockquote" if is_blockquote else "paragraph"

            # Paragraph break heuristics
            is_indented = (l.xmin >= left_margin + 6) and (l.xmin <= left_margin + 28)
            has_para_gap = (prev_l is not None) and (gap_above > line_step * 1.35)
            prev_short_terminal = False
            if prev_l is not None:
                prev_txt = prev_l.text.strip()
                if prev_l.xmax < right_margin - 28 and re.search(r'(?:[.?!]["”’)\]]?|\.\d{1,2}|\[\^\d{1,2}\])$', prev_txt):
                    prev_short_terminal = True

            # Cross-page continuity check (idx == 0 on a new page)
            cross_page_new_para = False
            if idx == 0 and active_para is not None:
                prev_para_last = active_para["lines"][-1].strip()
                if is_indented:
                    cross_page_new_para = True
                elif active_para["kind"] != kind:
                    cross_page_new_para = True
                elif re.search(r'(?:[.?!]["”’)\]]?|\[\^\d{1,2}\])$', prev_para_last) and len(prev_para_last) < 55:
                    cross_page_new_para = True

            if active_para is None:
                active_para = {
                    "kind": kind,
                    "page_start": printed_page,
                    "page_end": printed_page,
                    "lines": [txt],
                }
            elif active_para["kind"] != kind or is_indented or has_para_gap or prev_short_terminal or cross_page_new_para:
                flush_para()
                active_para = {
                    "kind": kind,
                    "page_start": printed_page,
                    "page_end": printed_page,
                    "lines": [txt],
                }
            else:
                active_para["lines"].append(txt)
                active_para["page_end"] = printed_page

            idx += 1

    flush_para()

    if chapter_title_parts:
        meta["title"] = " ".join(chapter_title_parts)

    # Finalize footnotes text
    clean_footnotes = []
    for fn in footnotes:
        clean_footnotes.append(
            {
                "id": fn["id"],
                "number": fn["number"],
                "page": fn["page"],
                "text": join_lines(fn["lines"], plain_vocab, hyphen_vocab),
            }
        )

    # Keep only non-empty sections
    sections = [s for s in sections if s["paragraphs"]]
    for i, s in enumerate(sections, 1):
        s["id"] = f"s{i:02d}"

    # Verify footnote_refs against actual footnotes present
    valid_fn_nums = {fn["number"] for fn in clean_footnotes}
    for s in sections:
        for p in s["paragraphs"]:
            p["footnote_refs"] = [n for n in p["footnote_refs"] if n in valid_fn_nums]

    return {
        "meta": meta,
        "sections": sections,
        "footnotes": clean_footnotes,
    }


def extract_text_file(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*\n", raw.strip())
    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {
        "id": "s01",
        "title": "Introduction",
        "page_start": 1,
        "paragraphs": [],
    }
    sections.append(current_section)
    title = path.stem
    para_counter = 0

    for b in blocks:
        b = b.strip()
        if not b:
            continue
        m_h = re.match(r"^(#{1,3})\s+(.+)$", b)
        if m_h:
            level, htext = len(m_h.group(1)), m_h.group(2).strip()
            if level == 1 and para_counter == 0 and title == path.stem:
                title = htext
                continue
            if len(sections) == 1 and not current_section["paragraphs"]:
                current_section["title"] = htext
            else:
                current_section = {
                    "id": f"s{len(sections) + 1:02d}",
                    "title": htext,
                    "page_start": 1,
                    "paragraphs": [],
                }
                sections.append(current_section)
            continue

        para_counter += 1
        kind = "blockquote" if b.startswith(">") else "paragraph"
        text = re.sub(r"^>\s?", "", b, flags=re.MULTILINE) if kind == "blockquote" else b
        text = re.sub(r"\s*\n\s*", " ", text).strip()
        current_section["paragraphs"].append(
            {
                "id": f"p{para_counter:03d}",
                "kind": kind,
                "page_start": 1,
                "page_end": 1,
                "text": text,
                "footnote_refs": [],
            }
        )

    sections = [s for s in sections if s["paragraphs"]]
    return {
        "meta": {
            "title": title,
            "author": "",
            "source_file": path.name,
            "page_count": 1,
        },
        "sections": sections,
        "footnotes": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract verbatim source.json for html-guided-reader.")
    parser.add_argument("input", type=Path, help="Input PDF, Markdown, or text file")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output source.json path")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        return 1

    if args.input.suffix.lower() == ".pdf":
        data = extract_pdf(args.input)
    else:
        data = extract_text_file(args.input)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    total_p = sum(len(s["paragraphs"]) for s in data["sections"])
    print(
        f"Extracted {total_p} paragraphs across {len(data['sections'])} sections "
        f"and {len(data['footnotes'])} footnotes -> {args.output}"
    )
    for s in data["sections"]:
        print(f"  {s['id']} (p.{s['page_start']}): {s['title']} [{len(s['paragraphs'])} blocks]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
