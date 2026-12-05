#!/usr/bin/env python3
"""
Shared utilities for game-softcopyright-pipeline:
- Automatic Python runtime selection (prefers interpreter with fpdf2/PIL/pypdf/fitz)
- macOS Songti SC Regular & Bold TTF extraction with cache
- Lexical comment & debug-method stripping for C#/TS/JS/Python/C++
- Forbidden term & secret leak scanner
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple


SONGTI_TTC = Path("/System/Library/Fonts/Supplemental/Songti.ttc")
SONGTI_REGULAR_FACE = 6  # Songti SC Regular
SONGTI_BOLD_FACE = 1     # Songti SC Bold

CANDIDATE_PYTHONS = [
    "/usr/bin/python3",
    "/opt/homebrew/bin/python3",
]


def ensure_runtime_python(required_modules: Sequence[str]) -> None:
    """Re-exec into a local Python with required PDF libraries if current interpreter lacks them."""
    if os.environ.get("SC_PYTHON_REEXEC") == "1":
        return
    missing = []
    for mod in required_modules:
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    if not missing:
        return

    cur_real = os.path.realpath(sys.executable)
    candidates = list(CANDIDATE_PYTHONS)
    # Also check project-local .venv if present near cwd
    cwd_venv = Path.cwd() / ".venv" / "bin" / "python"
    if cwd_venv.exists():
        candidates.insert(0, str(cwd_venv))

    for cand in candidates:
        if not os.path.exists(cand):
            continue
        if os.path.realpath(cand) == cur_real:
            continue
        env = os.environ.copy()
        env["SC_PYTHON_REEXEC"] = "1"
        # Probe quickly before exec
        import subprocess
        probe_code = ";".join(f"import {m}" for m in required_modules)
        res = subprocess.run([cand, "-c", probe_code], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode == 0:
            os.execve(cand, [cand, *sys.argv], env)

    sys.stderr.write(
        f"[softcopyright] Missing Python modules {missing} in {sys.executable}. "
        f"Install via: pip3 install fpdf2 pillow fonttools pypdf pymupdf\n"
    )
    sys.exit(2)


def get_songti_fonts() -> Tuple[str, str]:
    """Return (regular_ttf_path, bold_ttf_path) extracted from macOS Songti.ttc."""
    reg_out = Path("/tmp/sc_songti_regular.ttf")
    bold_out = Path("/tmp/sc_songti_bold.ttf")

    if SONGTI_TTC.exists():
        src_mtime = SONGTI_TTC.stat().st_mtime
        if not reg_out.exists() or reg_out.stat().st_mtime < src_mtime:
            from fontTools.ttLib import TTFont
            TTFont(str(SONGTI_TTC), fontNumber=SONGTI_REGULAR_FACE).save(str(reg_out))
        if not bold_out.exists() or bold_out.stat().st_mtime < src_mtime:
            from fontTools.ttLib import TTFont
            TTFont(str(SONGTI_TTC), fontNumber=SONGTI_BOLD_FACE).save(str(bold_out))
        return str(reg_out), str(bold_out)

    # Cross-platform fallback search
    fallbacks = [
        Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/arphic/uming.ttc"),
        Path("/System/Library/Fonts/STHeiti Medium.ttc"),
    ]
    for fb in fallbacks:
        if fb.exists():
            return str(fb), str(fb)
    raise FileNotFoundError("Cannot locate Songti.ttc or a fallback Chinese TTF font.")


_CHAR_REPLACEMENTS = {
    "\t": "    ",
    "\u200b": "",
    "\ufeff": "",
    "\u00a0": " ",
    "◀": "<",
    "▶": ">",
    "✦": "*",
    "★": "*",
    "☆": "*",
    "✓": "[OK]",
    "✗": "[X]",
    "○": "o",
    "●": "*",
    "•": "·",
    "→": "->",
    "←": "<-",
    "↑": "^",
    "↓": "v",
    "≤": "<=",
    "≥": ">=",
    "×": "x",
    "−": "-",
}


def safe_bmp(text: str, keep_math_unicode: bool = True) -> str:
    """Sanitize characters unsupported by Songti SC while preserving crisp CJK & ASCII."""
    out = text
    for k, v in _CHAR_REPLACEMENTS.items():
        if keep_math_unicode and k in ("×", "≤", "≥", "→", "←", "·", "−"):
            continue
        out = out.replace(k, v)
    return "".join(ch if ord(ch) <= 0xFFFF else "" for ch in out)


def strip_c_style_comments(source: str) -> str:
    """
    Lexical comment stripper for C#, TypeScript, JavaScript, C/C++, Java, HLSL.
    Strips //..., ///..., /* ... */ while preserving strings (single, double, template `, C# verbatim @"").
    """
    out: List[str] = []
    i = 0
    n = len(source)
    state = "normal"  # normal | sq | dq | vq | tpl | line | block

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""
        nxt2 = source[i + 2] if i + 2 < n else ""

        if state == "normal":
            if ch == "/" and nxt == "/":
                state = "line"
                i += 2
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 2
            elif (ch == "@" and nxt == '"') or (ch == "$" and nxt == "@" and nxt2 == '"') or (ch == "@" and nxt == "$" and nxt2 == '"'):
                if ch == "@" and nxt == '"':
                    out.append('@"')
                    i += 2
                else:
                    out.append(source[i : i + 3])
                    i += 3
                state = "vq"
            elif ch == "'":
                state = "sq"
                out.append(ch)
                i += 1
            elif ch == '"':
                state = "dq"
                out.append(ch)
                i += 1
            elif ch == "`":
                state = "tpl"
                out.append(ch)
                i += 1
            else:
                out.append(ch)
                i += 1
        elif state == "line":
            if ch == "\n":
                out.append("\n")
                state = "normal"
            i += 1
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "normal"
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
        elif state == "vq":
            out.append(ch)
            if ch == '"' and nxt == '"':
                out.append(nxt)
                i += 2
            elif ch == '"':
                state = "normal"
                i += 1
            else:
                i += 1
        elif state == "sq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
            elif ch == "'" or ch == "\n":
                state = "normal"
                i += 1
            else:
                i += 1
        elif state == "dq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
            elif ch == '"' or ch == "\n":
                state = "normal"
                i += 1
            else:
                i += 1
        elif state == "tpl":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
            elif ch == "`":
                state = "normal"
                i += 1
            else:
                i += 1

    return "".join(out)


def strip_hash_comments(source: str) -> str:
    """Simple lexical stripper for Python / GDScript # comments."""
    out: List[str] = []
    for line in source.splitlines():
        in_sq = False
        in_dq = False
        escaped = False
        cut = len(line)
        for idx, ch in enumerate(line):
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch == "#" and not in_sq and not in_dq:
                cut = idx
                break
        out.append(line[:cut])
    return "\n".join(out)


def strip_comments_by_ext(source: str, ext: str) -> str:
    ext = ext.lower()
    if ext in (".cs", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cpp", ".cc", ".c", ".h", ".hpp", ".java", ".hlsl", ".shader"):
        return strip_c_style_comments(source)
    if ext in (".py", ".gd"):
        return strip_hash_comments(source)
    return source


def strip_named_methods(source: str, method_names: Sequence[str]) -> str:
    """
    Remove brace-delimited C#/TS/JS methods whose signature matches any name in method_names
    (e.g. automated capture runners or debug/GM helpers inside runtime files).
    """
    if not method_names:
        return source
    patterns = [re.compile(rf"\b{re.escape(name)}\s*\(") for name in method_names]
    lines = source.splitlines()
    result: List[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        matched = any(p.search(line) for p in patterns)
        if matched and not line.strip().startswith(("return ", "if ", "else ", "StartCoroutine(", "//")):
            # Verify this looks like a method declaration (either has '{' or next non-empty line starts with '{' or '=>')
            if "=>" in line and line.strip().endswith(";"):
                i += 1
                continue
            brace_depth = line.count("{") - line.count("}")
            j = i + 1
            if brace_depth == 0:
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and lines[j].strip().startswith("{"):
                    brace_depth += lines[j].count("{") - lines[j].count("}")
                    j += 1
                else:
                    # Not a declaration (probably a call site) -> keep it
                    result.append(line)
                    i += 1
                    continue
            while j < n and brace_depth > 0:
                brace_depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            i = j
            continue
        result.append(line)
        i += 1

    return "\n".join(result)


SECRET_PATTERNS = [
    ("32-hex secret", re.compile(r"(?i)(?:secret|appsecret|apikey|api_key|private_key|password)\s*[:=]\s*['\"][0-9a-f]{24,}['\"]")),
    ("OpenAI/DeepSeek key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("TencentCloud SecretId", re.compile(r"\bAKID[A-Za-z0-9]{16,}\b")),
    ("Private Key PEM", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Personal macOS/Linux path", re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/")),
]


def resolve_manifest_path(manifest_path: Path, raw_value: str | None, default: Path) -> Path:
    """Resolve a path from manifest.json relative to manifest_path.parent if not absolute."""
    if not raw_value:
        return default.resolve()
    p = Path(raw_value)
    if p.is_absolute():
        return p.resolve()
    return (manifest_path.parent / p).resolve()


def scan_compliance_hits(text: str, forbidden_terms: Iterable[str]) -> List[Tuple[str, str]]:
    """Return list of (category, matched_snippet) violations."""
    hits: List[Tuple[str, str]] = []
    for term in forbidden_terms:
        if not term:
            continue
        if term in text:
            hits.append(("forbidden_term", term))
    for label, regex in SECRET_PATTERNS:
        for m in regex.finditer(text):
            hits.append((label, m.group(0)[:60]))
    return hits
