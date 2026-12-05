#!/usr/bin/env python3
"""
Generic CPCC Integrated Design Specification PDF Builder (玩法交互 + 实机截图 + 关键代码与源程序页码呼应).
Driven 100% by a per-project JSON manifest + doc_spec JSON.

Design aesthetic:
- Authentic plain Microsoft Word (.docx -> PDF) monochrome style: pure black text on white paper,
  zero colored text/accent bars/pastel boxes, standard 2-char Chinese first-line indent, plain black-grid
  tables, monochrome wireframe architecture diagram, plain bordered code listings.
- Automatic real-source symbol extraction & exact cross-reference resolution against the generated
  60-page Source Code PDF (`_build_source_report.json`), never fabricating page numbers.
"""

from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from sc_common import (  # noqa: E402
    ensure_runtime_python,
    get_songti_fonts,
    resolve_manifest_path,
    safe_bmp,
    strip_comments_by_ext,
)

ensure_runtime_python(["fpdf", "PIL", "fontTools", "pypdf"])

from fpdf import FPDF  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402

warnings.filterwarnings("ignore", category=DeprecationWarning)


# Standard symmetric A4 Word margins
PAGE_W = 210.0
PAGE_H = 297.0
LEFT_MARGIN = 22.0
RIGHT_MARGIN = 22.0
TOP_MARGIN = 15.0
BOTTOM_MARGIN = 15.0
CONTENT_W = PAGE_W - LEFT_MARGIN - RIGHT_MARGIN
CONTENT_TOP = TOP_MARGIN + 10.5
CONTENT_BOTTOM = PAGE_H - BOTTOM_MARGIN - 8.0

# Authentic Chinese Word typography (四号/小四/五号)
H1_SIZE = 14.0
H2_SIZE = 12.0
H3_SIZE = 10.5
BODY_SIZE = 10.5
TABLE_SIZE = 9.0
CODE_SIZE = 8.2
CAPTION_SIZE = 9.0
HEADER_SIZE = 9.0
FOOTER_SIZE = 9.0

LINE_H = 5.85
CODE_LINE_H = 4.25
TABLE_LINE_H = 4.85

# Strict monochrome black/white palette
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BORDER_BLACK = (30, 30, 30)

# CJK kinsoku: characters forbidden at the start / end of a line
NO_LINE_START = set("，。、；：！？）》】」』”’.,;:!?)]}%")
NO_LINE_END = set("（([【「『“‘")
_ASCII_WORD_CHAR_RE = re.compile(r"[A-Za-z0-9_./:+*-]")
_TOKEN_RE = re.compile(r"[A-Za-z0-9_./:+*-]+|\s+|.")
_INLINE_REF_RE = re.compile(r"\{ref:([^}#]+?)(?:#([^}]+))?\}")


def _symbol_match_score(line: str, symbol: str) -> int:
    esc = re.escape(symbol)
    # Exact route / handler string (e.g. "/save/push")
    if symbol.startswith("/") and (f'"{symbol}"' in line or f"'{symbol}'" in line):
        return 100
    # Declaration with parentheses (method / function) — ensure symbol is the declared name, not RHS of => or call
    m_call = re.search(rf"\b{esc}\s*(?:<[^>]+>)?\s*\(", line)
    if m_call:
        prefix = line[: m_call.start()]
        stripped = line.lstrip()
        # Exclude call sites on RHS of =>, =, return, member access foo.Symbol(, or statement ending with ';' without '=>'
        if "=>" in prefix or "=" in prefix or prefix.rstrip().endswith("."):
            return 25
        if stripped.endswith(";") and "=>" not in line:
            return 20
        if re.match(
            r"^(?:public|private|protected|internal|static|async|virtual|override|readonly|export|function|def|void|bool|int|float|double|long|string|IEnumerator)\b",
            stripped,
        ):
            return 95
        if stripped.startswith(symbol + "(") or ("{" in line):
            return 85
        return 60
    # Class / struct / enum / interface / const / field
    if re.search(rf"\b(?:class|struct|enum|interface|readonly|const|static)\b.*\b{esc}\b", line):
        return 90
    if re.search(rf"\b{esc}\s*=", line):
        return 75
    if symbol in line:
        return 30
    return 0


def extract_code_from_file(
    fp: Path,
    symbol: Optional[str] = None,
    anchor: Optional[str] = None,
    start_line: Optional[int] = None,
    end_line: Optional[int] = None,
    strip_comments: bool = True,
    max_lines: int = 28,
) -> List[str]:
    """Extract real code lines from a source file by symbol (brace-balanced), anchor, or line range."""
    try:
        raw_text = fp.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raw_text = fp.read_text(encoding="utf-8-sig")

    if start_line is not None and end_line is not None and not symbol and not anchor:
        all_lines = raw_text.splitlines()
        s = max(1, int(start_line)) - 1
        e = min(len(all_lines), int(end_line))
        slice_text = "\n".join(all_lines[s:e])
        if strip_comments:
            slice_text = strip_comments_by_ext(slice_text, fp.suffix)
        return [ln.rstrip("\r\n ") for ln in slice_text.splitlines() if ln.strip()]

    clean_text = strip_comments_by_ext(raw_text, fp.suffix) if strip_comments else raw_text
    lines = [ln.rstrip("\r\n ") for ln in clean_text.splitlines() if ln.strip()]
    if not lines:
        return []

    target_idx = -1
    if anchor:
        for i, ln in enumerate(lines):
            if anchor in ln:
                target_idx = i
                break
    elif symbol:
        best_score = 0
        for i, ln in enumerate(lines):
            sc = _symbol_match_score(ln, symbol)
            if sc > best_score:
                best_score = sc
                target_idx = i
                if sc >= 95:
                    break

    if target_idx < 0:
        raise ValueError(f"Could not locate symbol={symbol!r} / anchor={anchor!r} in {fp}")

    # Collect brace-balanced block starting from target_idx
    collected: List[str] = []
    depth = 0
    seen_open = False
    for i in range(target_idx, len(lines)):
        ln = lines[i]
        collected.append(ln)
        opens = ln.count("{")
        closes = ln.count("}")
        if opens > 0:
            seen_open = True
        depth += opens - closes
        if seen_open and depth <= 0:
            break
        if not seen_open and ln.rstrip().endswith(";") and len(collected) >= 1:
            # Handle single-statement field/array/expression member
            if "[" not in ln or "]" in ln:
                break
        if len(collected) >= max_lines + 6:
            break

    # Dedent uniformly based on minimum leading spaces
    non_empty = [ln for ln in collected if ln.strip()]
    min_indent = min((len(ln) - len(ln.lstrip(" ")) for ln in non_empty), default=0)
    dedented = [ln[min_indent:] if len(ln) >= min_indent else ln for ln in collected]

    if len(dedented) > max_lines:
        keep = max(4, max_lines - 1)
        dedented = dedented[:keep] + ["    ..."]

    return dedented


class SourceCrossRefIndex:
    """Maps source files, symbols, and code snippets to their exact page numbers in the 60-page Source PDF."""

    def __init__(self, source_report: Optional[Dict]):
        self.file_pages: Dict[str, Dict[str, int]] = {}
        self.files_index: Dict[str, List[List]] = {}
        self.verified_refs: List[Dict[str, str]] = []
        if source_report:
            self.file_pages = source_report.get("submitted_file_pages", {})
            self.files_index = source_report.get("submitted_files_index", {})

    @staticmethod
    def fmt_pages(p1: int, p2: int) -> str:
        return f"第{p1}页" if p1 == p2 else f"第{p1}-{p2}页"

    def find_file_pages(self, rel_file: str) -> Optional[Tuple[int, int]]:
        info = self.file_pages.get(rel_file)
        if not info:
            return None
        return int(info["first_page"]), int(info["last_page"])

    def find_symbol_pages(self, rel_file: str, symbol: str) -> Optional[Tuple[int, int]]:
        entries = self.files_index.get(rel_file)
        if not entries:
            return None
        best_idx = -1
        best_score = 0
        for idx, (_, txt) in enumerate(entries):
            sc = _symbol_match_score(txt, symbol)
            if sc > best_score:
                best_score = sc
                best_idx = idx
                if sc >= 95:
                    break
        if best_idx < 0:
            return None

        p_start = int(entries[best_idx][0])
        p_end = p_start
        depth = 0
        seen_open = False
        for j in range(best_idx, len(entries)):
            pg, txt = int(entries[j][0]), entries[j][1]
            p_end = pg
            opens = txt.count("{")
            closes = txt.count("}")
            if opens > 0:
                seen_open = True
            depth += opens - closes
            if seen_open and depth <= 0:
                break
            if not seen_open and txt.rstrip().endswith(";"):
                break
        return p_start, p_end

    def find_snippet_pages(self, rel_file: str, code_lines: List[str], symbol: Optional[str] = None) -> Optional[Tuple[int, int]]:
        if symbol:
            sym_res = self.find_symbol_pages(rel_file, symbol)
            if sym_res:
                return sym_res

        entries = self.files_index.get(rel_file)
        if not entries or not code_lines:
            return None

        needles = [safe_bmp(ln, keep_math_unicode=False).strip() for ln in code_lines if ln.strip() and ln.strip() != "..."]
        if not needles:
            return None

        first_needle = needles[0]
        hit_idx = -1
        for idx, (_, txt) in enumerate(entries):
            if txt == first_needle or (len(first_needle) >= 14 and first_needle in txt):
                hit_idx = idx
                break
        if hit_idx < 0:
            return None

        p_start = int(entries[hit_idx][0])
        p_end = p_start
        window_end = min(len(entries), hit_idx + len(needles) + 6)
        for ln_needle in needles[1:]:
            if len(ln_needle) < 4:
                continue
            for j in range(hit_idx, window_end):
                if entries[j][1] == ln_needle or (len(ln_needle) >= 14 and ln_needle in entries[j][1]):
                    p_end = max(p_end, int(entries[j][0]))
                    break
        return p_start, p_end

    def resolve_inline_refs(self, text: str) -> str:
        def _repl(m: re.Match) -> str:
            rel_file = m.group(1).strip()
            sym = m.group(2).strip() if m.group(2) else None
            if sym:
                span = self.find_symbol_pages(rel_file, sym)
                if not span:
                    raise ValueError(
                        f"Unresolved inline source reference {{ref:{rel_file}#{sym}}}: "
                        f"not found in submitted 60-page Source PDF."
                    )
                label = self.fmt_pages(*span)
                self.verified_refs.append({"target": f"{rel_file}#{sym}", "pages": label})
                return label
            span = self.find_file_pages(rel_file)
            if not span:
                raise ValueError(
                    f"Unresolved inline source reference {{ref:{rel_file}}}: "
                    f"file does not appear in submitted 60-page Source PDF."
                )
            label = self.fmt_pages(*span)
            self.verified_refs.append({"target": rel_file, "pages": label})
            return label

        return _INLINE_REF_RE.sub(_repl, text)


class DocPDF(FPDF):
    def __init__(
        self,
        header_text: str,
        applicant_name: str,
        pics_dir: Path,
        project_root: Path,
        xref: SourceCrossRefIndex,
    ):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.header_text = header_text
        self.applicant_name = applicant_name
        self.pics_dir = pics_dir
        self.project_root = project_root
        self.xref = xref
        self.set_left_margin(LEFT_MARGIN)
        self.set_right_margin(RIGHT_MARGIN)
        self.set_top_margin(CONTENT_TOP)
        self.set_auto_page_break(auto=True, margin=BOTTOM_MARGIN + 8.0)
        self.missing_images: List[Tuple[str, str]] = []
        self.embedded_images: List[Dict[str, str]] = []
        self.code_blocks_meta: List[Dict[str, str]] = []

    def header(self):
        self.set_font("Songti", "", HEADER_SIZE)
        self.set_text_color(*BLACK)
        self.set_xy(LEFT_MARGIN, TOP_MARGIN)
        self.cell(0, 5.2, self.header_text, new_x="LEFT", new_y="TOP")

        page_str = str(self.page_no())
        tw = self.get_string_width(page_str)
        self.set_xy(PAGE_W - RIGHT_MARGIN - tw, TOP_MARGIN)
        self.cell(tw, 5.2, page_str, new_x="LEFT", new_y="TOP")

        line_y = TOP_MARGIN + 6.4
        self.set_draw_color(*BLACK)
        self.set_line_width(0.25)
        self.line(LEFT_MARGIN, line_y, PAGE_W - RIGHT_MARGIN, line_y)
        self.set_y(CONTENT_TOP)

    def footer(self):
        self.set_xy(LEFT_MARGIN, PAGE_H - BOTTOM_MARGIN)
        self.set_font("Songti", "", FOOTER_SIZE)
        self.set_text_color(*BLACK)
        self.cell(CONTENT_W, 5.0, self.applicant_name, align="C")

    def need_space(self, h: float) -> None:
        if self.get_y() + h > CONTENT_BOTTOM:
            self.add_page()

    def wrap_lines(
        self,
        text: str,
        max_w: float,
        font_style: str = "",
        font_size: float = BODY_SIZE,
        preserve_leading_spaces: bool = False,
    ) -> List[str]:
        """Smart CJK/ASCII line wrapper: keeps ASCII identifiers intact & enforces CJK kinsoku."""
        self.set_font("Songti", font_style, font_size)
        text = safe_bmp(str(text))
        out_lines: List[str] = []

        for para in text.split("\n"):
            if para == "":
                out_lines.append("")
                continue

            lead = ""
            body_para = para
            if preserve_leading_spaces:
                m_lead = re.match(r"^[ \u3000]+", para)
                if m_lead:
                    lead = m_lead.group(0)
                    body_para = para[len(lead):]

            tokens = _TOKEN_RE.findall(body_para)
            cur = lead
            for tok in tokens:
                if not cur and tok.isspace():
                    continue
                cand = cur + tok
                if self.get_string_width(cand) <= max_w:
                    cur = cand
                    continue

                if len(tok) == 1 and tok in NO_LINE_START:
                    if self.get_string_width(cand) <= max_w + 3.2:
                        cur = cand
                        continue
                    cut = len(cur)
                    while cut > 0 and cur[cut - 1] in NO_LINE_START:
                        cut -= 1
                    if cut > 0:
                        if _ASCII_WORD_CHAR_RE.match(cur[cut - 1]):
                            while cut > 0 and _ASCII_WORD_CHAR_RE.match(cur[cut - 1]):
                                cut -= 1
                        else:
                            cut -= 1
                    while cut > 0 and cur[cut - 1] in NO_LINE_END:
                        cut -= 1
                    if cut > 0:
                        out_lines.append(cur[:cut].rstrip())
                        cur = cur[cut:] + tok
                        continue

                if cur:
                    cut = len(cur)
                    while cut > 0 and cur[cut - 1] in NO_LINE_END:
                        cut -= 1
                    if 0 < cut < len(cur):
                        carry = cur[cut:]
                        out_lines.append(cur[:cut].rstrip())
                        cur = carry
                        if not tok.isspace() and self.get_string_width(cur + tok) <= max_w:
                            cur = cur + tok
                            continue
                    else:
                        out_lines.append(cur.rstrip())
                        cur = ""

                if tok.isspace():
                    continue

                if self.get_string_width(tok) > max_w:
                    piece = ""
                    for ch in tok:
                        if self.get_string_width(piece + ch) <= max_w:
                            piece += ch
                        else:
                            if piece:
                                out_lines.append(piece)
                            piece = ch
                    cur = piece
                else:
                    cur = tok

            if cur or not out_lines:
                out_lines.append(cur.rstrip())

        return out_lines or [""]

    def write_cover_banner(
        self,
        full_name: str,
        version: str,
        doc_title: str,
        subtitle: str,
        meta_rows: List[List[str]],
    ) -> None:
        """Plain Microsoft Word title block: pure black text, single black hairline rule, plain grid table."""
        self.ln(4.0)
        self.set_font("Songti", "B", 16.0)
        self.set_text_color(*BLACK)
        self.set_x(LEFT_MARGIN)
        self.cell(CONTENT_W, 8.5, safe_bmp(f"{full_name} {version}"), align="C", new_x="LMARGIN", new_y="NEXT")

        self.ln(1.5)
        self.set_font("Songti", "B", 14.0)
        self.set_text_color(*BLACK)
        self.set_x(LEFT_MARGIN)
        self.cell(CONTENT_W, 7.5, safe_bmp(doc_title), align="C", new_x="LMARGIN", new_y="NEXT")

        if subtitle:
            self.ln(1.0)
            self.set_font("Songti", "", 10.0)
            self.set_text_color(*BLACK)
            self.set_x(LEFT_MARGIN)
            self.cell(CONTENT_W, 5.5, safe_bmp(subtitle), align="C", new_x="LMARGIN", new_y="NEXT")

        self.ln(2.5)
        y_rule = self.get_y()
        self.set_draw_color(*BLACK)
        self.set_line_width(0.4)
        self.line(LEFT_MARGIN, y_rule, PAGE_W - RIGHT_MARGIN, y_rule)
        self.ln(4.0)

        if meta_rows:
            resolved_rows = [[self.xref.resolve_inline_refs(c) for c in row] for row in meta_rows]
            self.write_table(["文档属性", "说明"], resolved_rows, [0.25, 0.75])

    def write_h1(self, text: str) -> None:
        self.need_space(30.0)
        self.ln(4.2)
        self.set_font("Songti", "B", H1_SIZE)
        self.set_text_color(*BLACK)
        self.set_x(LEFT_MARGIN)
        self.cell(CONTENT_W, 8.0, safe_bmp(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1.6)

    def write_h2(self, text: str) -> None:
        self.need_space(24.0)
        self.ln(3.0)
        self.set_font("Songti", "B", H2_SIZE)
        self.set_text_color(*BLACK)
        self.set_x(LEFT_MARGIN)
        self.cell(CONTENT_W, 7.2, safe_bmp(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1.0)

    def write_h3(self, text: str) -> None:
        self.need_space(18.0)
        self.ln(2.0)
        self.set_font("Songti", "B", H3_SIZE)
        self.set_text_color(*BLACK)
        self.set_x(LEFT_MARGIN)
        self.cell(CONTENT_W, 6.2, safe_bmp(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(0.6)

    def write_paragraph(self, text: str, indent: float = 0.0, first_indent: bool = True) -> None:
        resolved = self.xref.resolve_inline_refs(text)
        if first_indent and indent == 0.0 and not resolved.startswith("　　"):
            resolved = "　　" + resolved
        lines = self.wrap_lines(
            resolved,
            CONTENT_W - indent,
            "",
            BODY_SIZE,
            preserve_leading_spaces=first_indent,
        )
        self.set_font("Songti", "", BODY_SIZE)
        self.set_text_color(*BLACK)
        if len(lines) >= 2:
            self.need_space(LINE_H * 2 + 1.0)
        for ln in lines:
            self.need_space(LINE_H + 0.5)
            self.set_x(LEFT_MARGIN + indent)
            self.cell(CONTENT_W - indent, LINE_H, ln, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.0)

    def write_bullets(self, items: List[str]) -> None:
        """Plain Word numbered/indented paragraphs without decorative dots."""
        for idx_item, raw_item in enumerate(items, start=1):
            item = self.xref.resolve_inline_refs(raw_item)
            has_prefix = bool(re.match(r"^(?:[（(]\d+[）)]|\d+[）).、]|[-—])", item))
            rendered = ("　　" + item) if has_prefix else f"　　{idx_item}）{item}"
            lines = self.wrap_lines(rendered, CONTENT_W, "", BODY_SIZE, preserve_leading_spaces=True)
            self.need_space(min(2, len(lines)) * LINE_H + 0.8)
            self.set_font("Songti", "", BODY_SIZE)
            self.set_text_color(*BLACK)
            for ln in lines:
                self.need_space(LINE_H + 0.5)
                self.set_x(LEFT_MARGIN)
                self.cell(CONTENT_W, LINE_H, ln, new_x="LMARGIN", new_y="NEXT")
            self.ln(0.5)
        self.ln(0.6)

    def write_arch_layers(self, title: str, layers: List[Dict[str, str]], caption: str = "") -> None:
        """Pure black-and-white Word/Visio wireframe layered architecture diagram with auto-wrapped cards."""
        arrow_h = 6.6
        card_w = CONTENT_W - 4.0
        card_x = LEFT_MARGIN + 2.0
        pad_x = 3.0
        cap_text = caption or title
        cap_h = 6.0 if cap_text else 0.0

        measured_cards: List[Tuple[str, List[str], float, str]] = []
        for layer in layers:
            l_title = safe_bmp(layer.get("title", ""))
            d_lines = self.wrap_lines(layer.get("detail", ""), card_w - pad_x * 2, "", 8.4)
            c_h = 2.0 + 5.0 + len(d_lines) * 4.4 + 2.2
            measured_cards.append((l_title, d_lines, c_h, layer.get("arrow", "")))

        total_h = sum(c[2] for c in measured_cards) + max(0, len(measured_cards) - 1) * arrow_h + cap_h + 4.0
        self.need_space(total_h)
        self.ln(2.0)

        cur_y = self.get_y()
        for idx, (l_title, d_lines, card_h, arrow_label) in enumerate(measured_cards):
            self.set_draw_color(*BLACK)
            self.set_line_width(0.28)
            self.rect(card_x, cur_y, card_w, card_h, style="D")

            self.set_font("Songti", "B", 9.5)
            self.set_text_color(*BLACK)
            self.set_xy(card_x + pad_x, cur_y + 1.8)
            self.cell(card_w - pad_x * 2, 5.0, l_title, align="C")

            self.set_font("Songti", "", 8.4)
            self.set_text_color(*BLACK)
            dy = cur_y + 7.2
            for dl in d_lines:
                self.set_xy(card_x + pad_x, dy)
                self.cell(card_w - pad_x * 2, 4.4, dl, align="C")
                dy += 4.4

            cur_y += card_h
            if idx < len(measured_cards) - 1:
                cx = LEFT_MARGIN + CONTENT_W / 2.0
                self.set_draw_color(*BLACK)
                self.set_line_width(0.28)
                self.line(cx, cur_y + 0.5, cx, cur_y + arrow_h - 0.8)
                self.line(cx - 1.2, cur_y + arrow_h - 2.3, cx, cur_y + arrow_h - 0.7)
                self.line(cx + 1.2, cur_y + arrow_h - 2.3, cx, cur_y + arrow_h - 0.7)

                if arrow_label:
                    self.set_font("Songti", "", 8.2)
                    self.set_text_color(*BLACK)
                    self.set_xy(cx + 3.0, cur_y + 1.0)
                    self.cell(card_w / 2.0 - 4.0, 4.4, safe_bmp(arrow_label))
                cur_y += arrow_h

        self.set_y(cur_y + 2.0)
        if cap_text:
            self.set_font("Songti", "", CAPTION_SIZE)
            self.set_text_color(*BLACK)
            self.set_x(LEFT_MARGIN)
            self.cell(CONTENT_W, 4.8, safe_bmp(cap_text), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2.2)

    def write_diagram(self, title: str, lines: List[str]) -> None:
        pad = 2.8
        box_h = len(lines) * CODE_LINE_H + pad * 2
        self.need_space(box_h + 10.0)
        self.ln(1.5)
        y0 = self.get_y()
        self.set_draw_color(*BLACK)
        self.set_line_width(0.25)
        self.rect(LEFT_MARGIN, y0, CONTENT_W, box_h, style="D")

        cur_y = y0 + pad
        self.set_font("Songti", "", CODE_SIZE)
        self.set_text_color(*BLACK)
        for line in lines:
            self.set_xy(LEFT_MARGIN + 3.0, cur_y)
            self.cell(CONTENT_W - 6.0, CODE_LINE_H, safe_bmp(line), new_x="LMARGIN", new_y="NEXT")
            cur_y += CODE_LINE_H
        self.set_y(y0 + box_h + 1.8)
        if title:
            self.set_font("Songti", "", CAPTION_SIZE)
            self.set_text_color(*BLACK)
            self.set_x(LEFT_MARGIN)
            self.cell(CONTENT_W, 4.6, safe_bmp(title), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2.0)

    def write_code_block(
        self,
        title: str,
        lines: List[str],
        rel_file: str = "",
        source_pages: Optional[Tuple[int, int]] = None,
    ) -> None:
        """Plain Word bordered code listing (white fill, crisp 0.22mm black border, pure black text)."""
        if not lines:
            return
        self.ln(1.0)
        inner_pad_x = 2.6
        inner_pad_y = 1.6
        code_w = CONTENT_W - inner_pad_x * 2

        wrapped: List[str] = []
        for raw in lines:
            expanded = raw.replace("\t", "    ")
            lead = len(expanded) - len(expanded.lstrip(" "))
            cont_prefix = " " * min(lead + 4, 14)
            self.set_font("Songti", "", CODE_SIZE)
            safe = safe_bmp(expanded, keep_math_unicode=False)
            if self.get_string_width(safe) <= code_w:
                wrapped.append(safe)
            else:
                cur = ""
                for ch in safe:
                    if self.get_string_width(cur + ch) <= code_w:
                        cur += ch
                    else:
                        wrapped.append(cur)
                        cur = cont_prefix + ch
                if cur:
                    wrapped.append(cur)

        # Build clean Word code caption
        caption = self.xref.resolve_inline_refs(title) if title else rel_file
        if source_pages and "源程序文档" not in caption and "第" not in caption:
            span_txt = self.xref.fmt_pages(*source_pages)
            if caption.endswith("）"):
                caption = f"{caption[:-1]}，对应源程序文档{span_txt}）"
            else:
                caption = f"{caption}（对应源程序文档{span_txt}）"

        cap_lines = self.wrap_lines(caption, CONTENT_W, "B", 9.0) if caption else []
        cap_total_h = len(cap_lines) * 4.8 + (0.5 if cap_lines else 0.0)
        full_block_h = cap_total_h + len(wrapped) * CODE_LINE_H + inner_pad_y * 2 + 1.0
        avail_here = CONTENT_BOTTOM - self.get_y()
        # Keep short/medium code blocks (<= 24 lines) intact on one page if they don't fit here;
        # otherwise require at least 8 lines on the current page to avoid tiny stub splits.
        if len(wrapped) <= 24 and full_block_h <= (CONTENT_BOTTOM - CONTENT_TOP):
            if avail_here < full_block_h:
                self.add_page()
        else:
            min_head = cap_total_h + min(8, len(wrapped)) * CODE_LINE_H + inner_pad_y * 2 + 1.0
            self.need_space(min_head)

        if cap_lines:
            self.set_font("Songti", "B", 9.0)
            self.set_text_color(*BLACK)
            self.set_x(LEFT_MARGIN)
            for cl in cap_lines:
                self.cell(CONTENT_W, 4.8, cl, new_x="LMARGIN", new_y="NEXT")
            self.ln(0.5)

        # Render in page-safe framed chunks, avoiding 1-3 line orphan tails on next page
        idx = 0
        while idx < len(wrapped):
            avail = CONTENT_BOTTOM - self.get_y() - inner_pad_y * 2 - 0.5
            max_rows = int(avail // CODE_LINE_H)
            if max_rows < 4:
                self.add_page()
                avail = CONTENT_BOTTOM - self.get_y() - inner_pad_y * 2 - 0.5
                max_rows = max(4, int(avail // CODE_LINE_H))

            remaining = len(wrapped) - idx
            if remaining > max_rows and (remaining - max_rows) <= 3 and max_rows > 6:
                take = max_rows - (4 - (remaining - max_rows))
            else:
                take = min(remaining, max_rows)

            chunk = wrapped[idx : idx + take]
            idx += len(chunk)

            y0 = self.get_y()
            box_h = len(chunk) * CODE_LINE_H + inner_pad_y * 2
            self.set_draw_color(*BORDER_BLACK)
            self.set_line_width(0.22)
            self.rect(LEFT_MARGIN, y0, CONTENT_W, box_h, style="D")

            self.set_font("Songti", "", CODE_SIZE)
            self.set_text_color(*BLACK)
            cur_y = y0 + inner_pad_y
            for ln in chunk:
                self.set_xy(LEFT_MARGIN + inner_pad_x, cur_y)
                self.cell(code_w, CODE_LINE_H, ln)
                cur_y += CODE_LINE_H

            self.set_y(y0 + box_h)
            if idx < len(wrapped):
                self.add_page()

        self.ln(2.0)
        self.code_blocks_meta.append(
            {
                "file": rel_file,
                "caption": caption,
                "lines": str(len(lines)),
                "source_pages": self.xref.fmt_pages(*source_pages) if source_pages else "工程完整源码",
            }
        )

    def write_table(
        self,
        headers: List[str],
        rows: List[List[str]],
        col_ratios: Optional[List[float]] = None,
        caption: str = "",
    ) -> None:
        """Classic Microsoft Word black-and-white grid table (white cells, black borders, bold header)."""
        self.ln(1.2)
        n = len(headers)
        if col_ratios and len(col_ratios) == n:
            total = sum(col_ratios)
            col_w = [CONTENT_W * (r / total) for r in col_ratios]
        else:
            col_w = [CONTENT_W / n] * n

        pad_x = 2.0
        pad_y = 1.5

        resolved_rows = [[self.xref.resolve_inline_refs(c) for c in r] for r in rows]

        def measure_row(cells: List[str], style: str) -> Tuple[List[List[str]], float]:
            wrapped = [self.wrap_lines(c, col_w[i] - pad_x * 2, style, TABLE_SIZE) for i, c in enumerate(cells)]
            h = max(len(ls) for ls in wrapped) * TABLE_LINE_H + pad_y * 2
            return wrapped, h

        def draw_measured(wrapped: List[List[str]], row_h: float, style: str, bottom_thick: bool = False) -> None:
            y0 = self.get_y()
            x = LEFT_MARGIN
            self.set_draw_color(*BORDER_BLACK)
            self.set_line_width(0.22)
            self.set_font("Songti", style, TABLE_SIZE)
            self.set_text_color(*BLACK)
            for i, lines in enumerate(wrapped):
                self.rect(x, y0, col_w[i], row_h, style="D")
                self.set_xy(x + pad_x, y0 + pad_y)
                for ln in lines:
                    self.cell(col_w[i] - pad_x * 2, TABLE_LINE_H, ln, new_x="LEFT", new_y="NEXT")
                    self.set_x(x + pad_x)
                x += col_w[i]
            if bottom_thick:
                self.set_line_width(0.35)
                self.line(LEFT_MARGIN, y0 + row_h, LEFT_MARGIN + CONTENT_W, y0 + row_h)
            self.set_y(y0 + row_h)

        hdr_wrapped, hdr_h = measure_row(headers, "B")
        first_row_h = measure_row(resolved_rows[0], "")[1] if resolved_rows else 0.0
        cap_h = 5.4 if caption else 0.0
        self.need_space(cap_h + hdr_h + first_row_h + 2.0)

        if caption:
            self.set_font("Songti", "B", 9.2)
            self.set_text_color(*BLACK)
            self.set_x(LEFT_MARGIN)
            self.cell(CONTENT_W, 5.0, safe_bmp(caption), align="C", new_x="LMARGIN", new_y="NEXT")
            self.ln(0.4)

        draw_measured(hdr_wrapped, hdr_h, "B", bottom_thick=True)

        for row in resolved_rows:
            rw, rh = measure_row(row, "")
            if self.get_y() + rh > CONTENT_BOTTOM:
                self.add_page()
                draw_measured(hdr_wrapped, hdr_h, "B", bottom_thick=True)
            draw_measured(rw, rh, "")
        self.ln(2.0)

    def _resolve_pic(self, filename: str) -> Path:
        p = Path(filename)
        if p.is_absolute():
            return p
        return self.pics_dir / filename

    def write_image(self, filename: str, caption: str, max_h: float = 92.0) -> None:
        img_path = self._resolve_pic(filename)
        if not img_path.exists():
            self.missing_images.append((str(img_path), caption))
            return
        with Image.open(img_path) as im:
            iw, ih = im.size
        max_w = CONTENT_W * 0.50 if ih >= iw else CONTENT_W * 0.88
        ratio = min(max_w / iw, max_h / ih)
        dw, dh = iw * ratio, ih * ratio
        cap_lines = self.wrap_lines(caption, CONTENT_W * 0.88, "", CAPTION_SIZE) if caption else []
        cap_h = len(cap_lines) * 4.5 + (2.0 if cap_lines else 0.0)
        self.need_space(dh + cap_h + 5.0)
        self.ln(1.6)

        x = LEFT_MARGIN + (CONTENT_W - dw) / 2.0
        y = self.get_y()
        self.image(str(img_path), x=x, y=y, w=dw, h=dh)
        self.set_draw_color(*BORDER_BLACK)
        self.set_line_width(0.2)
        self.rect(x, y, dw, dh, style="D")
        self.set_y(y + dh + 1.6)

        if cap_lines:
            self.set_font("Songti", "", CAPTION_SIZE)
            self.set_text_color(*BLACK)
            for cl in cap_lines:
                self.set_x(LEFT_MARGIN)
                self.cell(CONTENT_W, 4.5, cl, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2.0)
        self.embedded_images.append({"file": img_path.name, "caption": caption})

    def write_image_pair(self, items: List[Dict[str, str]], max_h: float = 88.0) -> None:
        if len(items) == 1:
            self.write_image(items[0]["file"], items[0].get("caption", ""), max_h=max_h)
            return

        left_item, right_item = items[0], items[1]
        p_l = self._resolve_pic(left_item["file"])
        p_r = self._resolve_pic(right_item["file"])
        missing = False
        if not p_l.exists():
            self.missing_images.append((str(p_l), left_item.get("caption", "")))
            missing = True
        if not p_r.exists():
            self.missing_images.append((str(p_r), right_item.get("caption", "")))
            missing = True
        if missing:
            return

        gap = 8.0
        col_w = (CONTENT_W - gap) / 2.0
        dims = []
        for p in (p_l, p_r):
            with Image.open(p) as im:
                iw, ih = im.size
            ratio = min((col_w - 4.0) / iw, max_h / ih)
            dims.append((iw * ratio, ih * ratio))

        row_img_h = max(dims[0][1], dims[1][1])
        cap_l = self.wrap_lines(left_item.get("caption", ""), col_w - 2.0, "", CAPTION_SIZE)
        cap_r = self.wrap_lines(right_item.get("caption", ""), col_w - 2.0, "", CAPTION_SIZE)
        cap_h = max(len(cap_l), len(cap_r)) * 4.5 + 2.0

        self.need_space(row_img_h + cap_h + 5.5)
        self.ln(1.6)
        y0 = self.get_y()

        for idx, (p, (dw, dh), cap_lines, item) in enumerate(
            [(p_l, dims[0], cap_l, left_item), (p_r, dims[1], cap_r, right_item)]
        ):
            col_x = LEFT_MARGIN + idx * (col_w + gap)
            img_x = col_x + (col_w - dw) / 2.0
            img_y = y0 + (row_img_h - dh) / 2.0
            self.image(str(p), x=img_x, y=img_y, w=dw, h=dh)
            self.set_draw_color(*BORDER_BLACK)
            self.set_line_width(0.2)
            self.rect(img_x, img_y, dw, dh, style="D")

            self.set_font("Songti", "", CAPTION_SIZE)
            self.set_text_color(*BLACK)
            cy = y0 + row_img_h + 1.6
            for cl in cap_lines:
                self.set_xy(col_x + 1.0, cy)
                self.cell(col_w - 2.0, 4.5, cl, align="C")
                cy += 4.5
            self.embedded_images.append({"file": p.name, "caption": item.get("caption", "")})

        self.set_y(y0 + row_img_h + cap_h + 2.0)


def render_blocks(pdf: DocPDF, blocks: List[Dict]) -> None:
    for blk in blocks:
        btype = blk.get("type", "")
        if btype == "h1":
            pdf.write_h1(blk["text"])
        elif btype == "h2":
            pdf.write_h2(blk["text"])
        elif btype == "h3":
            pdf.write_h3(blk["text"])
        elif btype == "p":
            pdf.write_paragraph(
                blk["text"],
                indent=float(blk.get("indent", 0.0)),
                first_indent=bool(blk.get("first_indent", True)),
            )
        elif btype == "bullets":
            pdf.write_bullets(blk["items"])
        elif btype == "table":
            pdf.write_table(
                blk["headers"],
                blk["rows"],
                blk.get("col_ratios"),
                caption=blk.get("caption", ""),
            )
        elif btype == "arch_layers":
            pdf.write_arch_layers(blk.get("title", ""), blk["layers"], caption=blk.get("caption", ""))
        elif btype == "diagram":
            pdf.write_diagram(blk.get("title", ""), blk["lines"])
        elif btype == "code":
            rel_file = str(blk.get("file", "")).strip()
            symbol = blk.get("symbol")
            anchor = blk.get("anchor")
            lines = blk.get("lines")
            if not lines and rel_file:
                fp = pdf.project_root / rel_file
                lines = extract_code_from_file(
                    fp,
                    symbol=symbol,
                    anchor=anchor,
                    start_line=blk.get("start_line"),
                    end_line=blk.get("end_line"),
                    strip_comments=bool(blk.get("strip_comments", True)),
                    max_lines=int(blk.get("max_lines", 24)),
                )
            source_pages = None
            if rel_file and blk.get("cross_ref", True):
                source_pages = pdf.xref.find_snippet_pages(rel_file, lines or [], symbol=symbol)
            pdf.write_code_block(
                blk.get("title", rel_file),
                lines or [],
                rel_file=rel_file,
                source_pages=source_pages,
            )
        elif btype == "image":
            pdf.write_image(blk["file"], blk.get("caption", ""), max_h=float(blk.get("max_h", 92.0)))
        elif btype == "image_pair":
            pdf.write_image_pair(blk["items"], max_h=float(blk.get("max_h", 88.0)))
        elif btype == "page_break":
            pdf.add_page()
        else:
            raise ValueError(f"Unknown block type in doc_spec: {btype}")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 build_doc_pdf.py <manifest.json> [--allow-missing]")
        sys.exit(1)

    manifest_path = Path(sys.argv[1]).resolve()
    allow_missing = "--allow-missing" in sys.argv[2:]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    project_root = resolve_manifest_path(manifest_path, manifest.get("project_root"), manifest_path.parent.parent)
    out_dir = resolve_manifest_path(manifest_path, manifest.get("output_dir"), project_root / "softcopyright")
    out_dir.mkdir(parents=True, exist_ok=True)
    pics_dir = resolve_manifest_path(manifest_path, manifest.get("pics_dir"), out_dir / "pics")

    full_name = manifest["software_full_name"]
    short_name = manifest["software_short_name"]
    version = manifest.get("software_version", "V1.0.0")
    applicant = manifest.get("applicant_name", "深圳幸运呱科技有限公司")

    doc_cfg = manifest.get("doc", {})
    doc_type = doc_cfg.get("doc_type", "设计说明书")
    header_text = f"{full_name} {version} {doc_type}"
    out_pdf = out_dir / f"软著文档-{short_name}-{version}.pdf"

    if "doc_spec_path" in doc_cfg:
        spec_path = Path(doc_cfg["doc_spec_path"])
        if not spec_path.is_absolute():
            spec_path = manifest_path.parent / spec_path
        doc_spec = json.loads(spec_path.read_text(encoding="utf-8"))
    else:
        doc_spec = doc_cfg

    src_report_path = out_dir / "_build_source_report.json"
    src_report = json.loads(src_report_path.read_text(encoding="utf-8")) if src_report_path.exists() else None
    xref = SourceCrossRefIndex(src_report)

    reg_ttf, bold_ttf = get_songti_fonts()
    pdf = DocPDF(header_text, applicant, pics_dir, project_root, xref)
    pdf.add_font("Songti", "", reg_ttf)
    pdf.add_font("Songti", "B", bold_ttf)
    pdf.add_page()

    pdf.write_cover_banner(
        full_name,
        version,
        doc_type,
        doc_spec.get("subtitle", ""),
        doc_spec.get("meta_rows", []),
    )
    render_blocks(pdf, doc_spec.get("blocks", []))

    if pdf.missing_images and not allow_missing:
        print("[build_doc_pdf] ERROR: Missing real-game screenshots (zero-placeholder rule):")
        for p, cap in pdf.missing_images:
            print(f"  - {p}  ({cap})")
        sys.exit(1)

    pdf.output(str(out_pdf))
    verified_pages = len(PdfReader(str(out_pdf)).pages)

    cross_linked_code = sum(1 for c in pdf.code_blocks_meta if c["source_pages"].startswith("第"))
    report = {
        "output_pdf": str(out_pdf),
        "software_full_name": full_name,
        "software_short_name": short_name,
        "software_version": version,
        "doc_type": doc_type,
        "header_text": header_text,
        "total_pages": verified_pages,
        "page_count": verified_pages,
        "embedded_image_count": len(pdf.embedded_images),
        "embedded_images": pdf.embedded_images,
        "missing_image_count": len(pdf.missing_images),
        "code_block_count": len(pdf.code_blocks_meta),
        "cross_linked_code_count": cross_linked_code,
        "code_blocks": pdf.code_blocks_meta,
        "inline_source_refs": xref.verified_refs,
    }
    report_path = out_dir / "_build_doc_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 64)
    print(f"  软著设计说明书 PDF 生成成功: {out_pdf.name}")
    print("=" * 64)
    print(f"  软件全称:       {full_name} {version}")
    print(f"  总页数:         {verified_pages} 页（<=60 页可整本提交）")
    print(f"  已嵌实机截图:   {len(pdf.embedded_images)} 张（缺失 {len(pdf.missing_images)} 张）")
    print(f"  嵌入关键代码:   {len(pdf.code_blocks_meta)} 段（其中 {cross_linked_code} 段已精确对应源程序 PDF 页码）")
    print(f"  正文页码呼应:   {len(xref.verified_refs)} 处")
    print(f"  输出路径:       {out_pdf}")
    print("=" * 64)


if __name__ == "__main__":
    main()
