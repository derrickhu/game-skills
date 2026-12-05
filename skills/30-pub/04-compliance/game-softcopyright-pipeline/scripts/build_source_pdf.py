#!/usr/bin/env python3
"""
Generic CPCC Software Copyright Source Code PDF Builder (60 pages: Front 30 + Back 30).
Driven 100% by a per-project JSON manifest.
"""

from __future__ import annotations

import json
import sys
import warnings
from fnmatch import fnmatch
from math import ceil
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
    strip_named_methods,
)

ensure_runtime_python(["fpdf", "fontTools", "pypdf"])

from fpdf import FPDF  # noqa: E402
from pypdf import PdfReader  # noqa: E402

warnings.filterwarnings("ignore", category=DeprecationWarning)


LEFT_MARGIN = 18.0
RIGHT_MARGIN = 15.0
TOP_MARGIN = 14.0
BOTTOM_MARGIN = 14.0
LINENO_COL_W = 13.0
CODE_MAX_W = 210.0 - LEFT_MARGIN - RIGHT_MARGIN - LINENO_COL_W - 2.0

HEADER_FONT_SIZE = 9.5
FOOTER_FONT_SIZE = 9.0
LINENO_FONT_SIZE = 7.2
CODE_FONT_SIZE = 8.4
LINE_HEIGHT = 4.55


class SourcePDF(FPDF):
    def __init__(self, header_text: str, applicant_name: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.header_text = header_text
        self.applicant_name = applicant_name
        self.set_auto_page_break(auto=False)

    def header(self):
        self.set_font("Songti", "", HEADER_FONT_SIZE)
        self.set_text_color(0, 0, 0)
        self.set_xy(LEFT_MARGIN, TOP_MARGIN)
        self.cell(0, 5.5, self.header_text, new_x="LEFT", new_y="TOP")

        page_str = str(self.page_no())
        tw = self.get_string_width(page_str)
        self.set_xy(210.0 - RIGHT_MARGIN - tw, TOP_MARGIN)
        self.cell(tw, 5.5, page_str, new_x="LEFT", new_y="TOP")

        line_y = TOP_MARGIN + 6.5
        self.set_draw_color(40, 40, 40)
        self.set_line_width(0.35)
        self.line(LEFT_MARGIN, line_y, 210.0 - RIGHT_MARGIN, line_y)

    def footer(self):
        footer_y = 297.0 - BOTTOM_MARGIN
        self.set_xy(LEFT_MARGIN, footer_y)
        self.set_font("Songti", "", FOOTER_FONT_SIZE)
        self.set_text_color(40, 40, 40)
        self.cell(210.0 - LEFT_MARGIN - RIGHT_MARGIN, 5.0, self.applicant_name, align="C")


def is_excluded(rel_posix: str, exclude_files: set, exclude_globs: List[str]) -> bool:
    name = Path(rel_posix).name
    if name in exclude_files or rel_posix in exclude_files:
        return True
    parts = set(Path(rel_posix).parts)
    if parts & {"node_modules", "Editor", "Tests", "Library", "Temp", "Builds", "Packages", ".git"}:
        return True
    for pat in exclude_globs:
        if fnmatch(rel_posix, pat) or fnmatch(name, pat):
            return True
    return False


def collect_source_files(project_root: Path, src_cfg: Dict) -> List[Path]:
    exts = {e.lower() for e in src_cfg.get("extensions", [".cs", ".ts", ".js"])}
    include_roots = src_cfg.get("include_roots", ["Assets/Scripts", "src", "cloudfunctions"])
    exclude_files = set(src_cfg.get("exclude_files", []))
    exclude_globs = list(src_cfg.get("exclude_globs", []))

    front_rel = [str(Path(p).as_posix()) for p in src_cfg.get("front_priority", [])]
    tail_rel = [str(Path(p).as_posix()) for p in src_cfg.get("tail_priority", [])]

    all_discovered: Dict[str, Path] = {}
    for root_rel in include_roots:
        root_dir = project_root / root_rel
        if not root_dir.exists():
            continue
        for fp in sorted(root_dir.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in exts:
                continue
            rel = fp.relative_to(project_root).as_posix()
            if is_excluded(rel, exclude_files, exclude_globs):
                continue
            all_discovered[rel] = fp

    ordered: List[Path] = []
    seen = set()

    for rel in front_rel:
        if rel in all_discovered and rel not in seen:
            ordered.append(all_discovered[rel])
            seen.add(rel)

    tail_set = set(tail_rel)
    for rel in sorted(all_discovered.keys()):
        if rel not in seen and rel not in tail_set:
            ordered.append(all_discovered[rel])
            seen.add(rel)

    for rel in tail_rel:
        if rel in all_discovered and rel not in seen:
            ordered.append(all_discovered[rel])
            seen.add(rel)

    return ordered


def wrap_code_lines(
    files: List[Path],
    project_root: Path,
    measurer: SourcePDF,
    strip_comments: bool,
    exclude_methods: List[str],
    term_replacements: List[Tuple[str, str]],
    drop_line_substrings: List[str],
) -> Tuple[List[Tuple[Optional[int], str, str, str]], int]:
    """Return visual_lines of (raw_line_no_or_None, rendered_chunk, rel_file, full_stripped_line) and raw_count."""
    measurer.set_font("Songti", "", CODE_FONT_SIZE)
    visual_lines: List[Tuple[Optional[int], str, str, str]] = []
    raw_count = 0

    def split_width(s: str) -> List[str]:
        if measurer.get_string_width(s) <= CODE_MAX_W:
            return [s]
        indent = len(s) - len(s.lstrip(" "))
        cont_prefix = " " * min(indent + 4, 16)
        parts: List[str] = []
        cur = ""
        for ch in s:
            if measurer.get_string_width(cur + ch) <= CODE_MAX_W:
                cur += ch
            else:
                parts.append(cur)
                cur = cont_prefix + ch
        if cur:
            parts.append(cur)
        return parts

    for fp in files:
        rel_posix = fp.relative_to(project_root).as_posix()
        try:
            text = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = fp.read_text(encoding="utf-8-sig")

        if strip_comments:
            text = strip_comments_by_ext(text, fp.suffix)
        if exclude_methods:
            text = strip_named_methods(text, exclude_methods)

        for raw in text.splitlines():
            line = raw.rstrip("\r\n ")
            if not line.strip():
                continue
            if any(sub in line for sub in drop_line_substrings):
                continue
            for old, new in term_replacements:
                line = line.replace(old, new)
            raw_count += 1
            safe = safe_bmp(line, keep_math_unicode=False)
            chunks = split_width(safe)
            for idx, chunk in enumerate(chunks):
                visual_lines.append((raw_count if idx == 0 else None, chunk, rel_posix, safe.strip()))

    return visual_lines, raw_count


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 build_source_pdf.py <manifest.json>")
        sys.exit(1)

    manifest_path = Path(sys.argv[1]).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    project_root = resolve_manifest_path(manifest_path, manifest.get("project_root"), manifest_path.parent.parent)
    out_dir = resolve_manifest_path(manifest_path, manifest.get("output_dir"), project_root / "softcopyright")
    out_dir.mkdir(parents=True, exist_ok=True)

    full_name = manifest["software_full_name"]
    short_name = manifest["software_short_name"]
    version = manifest.get("software_version", "V1.0.0")
    applicant = manifest.get("applicant_name", "深圳幸运呱科技有限公司")

    src_cfg = manifest.get("source", {})
    lines_per_page = int(src_cfg.get("lines_per_page", 52))
    front_pages = int(src_cfg.get("front_pages", 30))
    back_pages = int(src_cfg.get("back_pages", 30))
    strip_comments = bool(src_cfg.get("strip_comments", True))
    exclude_methods = list(src_cfg.get("exclude_method_names", []))
    drop_subs = list(src_cfg.get("drop_line_substrings", []))
    term_replacements = [tuple(pair) for pair in src_cfg.get("term_replacements", [])]

    header_suffix = src_cfg.get("header_suffix", " 源程序")
    header_text = f"{full_name} {version}{header_suffix}"
    out_pdf = out_dir / f"软著源程序-{short_name}-{version}.pdf"

    files = collect_source_files(project_root, src_cfg)
    if not files:
        print(f"[build_source_pdf] No source files found under {project_root}")
        sys.exit(1)

    reg_ttf, _ = get_songti_fonts()
    measurer = SourcePDF(header_text, applicant)
    measurer.add_font("Songti", "", reg_ttf)

    visual_lines, raw_count = wrap_code_lines(
        files, project_root, measurer, strip_comments, exclude_methods, term_replacements, drop_subs
    )

    cap = (front_pages + back_pages) * lines_per_page
    if len(visual_lines) <= cap:
        selected = visual_lines
        extract_mode = "全量提交（不足60页）"
    else:
        selected = visual_lines[: front_pages * lines_per_page] + visual_lines[-back_pages * lines_per_page :]
        extract_mode = f"前 {front_pages} 页 + 后 {back_pages} 页"

    total_pages = max(1, ceil(len(selected) / lines_per_page))
    pdf = SourcePDF(header_text, applicant)
    pdf.add_font("Songti", "", reg_ttf)

    start_y = TOP_MARGIN + 9.5
    seq = 1
    submitted_file_pages: Dict[str, Dict[str, int]] = {}
    submitted_files_index: Dict[str, List[List]] = {}
    for p_idx in range(total_pages):
        page_no = p_idx + 1
        pdf.add_page()
        chunk = selected[p_idx * lines_per_page : (p_idx + 1) * lines_per_page]
        for row_i, (raw_no, code, rel_file, full_stripped) in enumerate(chunk):
            y = start_y + row_i * LINE_HEIGHT
            pdf.set_font("Songti", "", LINENO_FONT_SIZE)
            pdf.set_text_color(115, 115, 115)
            num_s = str(seq)
            seq += 1
            lw = pdf.get_string_width(num_s)
            pdf.set_xy(LEFT_MARGIN + LINENO_COL_W - lw - 1.2, y)
            pdf.cell(lw, LINE_HEIGHT, num_s)

            pdf.set_font("Songti", "", CODE_FONT_SIZE)
            pdf.set_text_color(0, 0, 0)
            pdf.set_xy(LEFT_MARGIN + LINENO_COL_W + 0.8, y)
            pdf.cell(CODE_MAX_W, LINE_HEIGHT, code)

            fp_info = submitted_file_pages.get(rel_file)
            if fp_info is None:
                submitted_file_pages[rel_file] = {
                    "first_page": page_no,
                    "last_page": page_no,
                    "visual_lines": 1,
                }
            else:
                fp_info["last_page"] = page_no
                fp_info["visual_lines"] += 1

            if raw_no is not None:
                submitted_files_index.setdefault(rel_file, []).append([page_no, full_stripped])

    pdf.output(str(out_pdf))
    verified_pages = len(PdfReader(str(out_pdf)).pages)
    total_visual_pages = ceil(len(visual_lines) / lines_per_page)

    report = {
        "output_pdf": str(out_pdf),
        "software_full_name": full_name,
        "software_short_name": short_name,
        "software_version": version,
        "applicant_name": applicant,
        "header_text": header_text,
        "file_count": len(files),
        "raw_code_lines": raw_count,
        "lines_per_page": lines_per_page,
        "total_visual_pages": total_visual_pages,
        "submitted_pages": verified_pages,
        "extract_mode": extract_mode,
        "first_line": selected[0][1] if selected else "",
        "p30_last_line": selected[front_pages * lines_per_page - 1][1] if len(selected) >= front_pages * lines_per_page else "",
        "p31_first_line": selected[front_pages * lines_per_page][1] if len(selected) > front_pages * lines_per_page else "",
        "last_line": selected[-1][1] if selected else "",
        "included_files": [f.relative_to(project_root).as_posix() for f in files],
        "submitted_file_pages": submitted_file_pages,
        "submitted_files_index": submitted_files_index,
    }
    report_path = out_dir / "_build_source_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 64)
    print(f"  软著源程序 PDF 生成成功: {out_pdf.name}")
    print("=" * 64)
    print(f"  软件全称:       {full_name} {version}")
    print(f"  纳入源码文件:   {len(files)} 个")
    print(f"  纯代码总行数:   {raw_count} 行（登记表「源程序量」填此数）")
    print(f"  折行后总页数:   {total_visual_pages} 页（每页 {lines_per_page} 行）")
    print(f"  提交页数:       {verified_pages} 页（{extract_mode}）")
    print(f"  第 1 页首行:    {report['first_line'][:72]}")
    print(f"  第 60 页末行:   {report['last_line'][:72]}")
    print("  源程序页码分布:")
    for rel_file, info in submitted_file_pages.items():
        p_span = f"第 {info['first_page']} 页" if info["first_page"] == info["last_page"] else f"第 {info['first_page']}-{info['last_page']} 页"
        print(f"    {p_span:>12s}  {rel_file}")
    print("=" * 64)
    if verified_pages != total_pages:
        sys.exit(1)


if __name__ == "__main__":
    main()
