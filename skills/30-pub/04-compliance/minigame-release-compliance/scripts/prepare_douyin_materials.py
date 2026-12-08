#!/usr/bin/env python3
"""Prepare and validate Douyin Mini Game registration & qualification materials.

Capabilities:
1. Render electronic Software Copyright PDF to crisp PNG (<= 5 MB) via Ghostscript (`gs`).
2. Validate or resize/crop a game icon to exact 600x600 RGB PNG/JPG (<= 6 MB, no rounded transparent corners).
3. Fail-closed validate Douyin form copy lengths & forbidden characters/words:
   - name (4..30 bytes, 1 CJK = 2)
   - short_intro (<= 60 bytes, 1 CJK = 2)
   - long_intro (120..300 chars; warns if double-byte exceeds 300; rejects cross-platform words like "微信")
   - right_age fields (<= 50/100 bytes; rejects '/', '|', spaces, and trailing punctuation on background/plot/gameplay/theme)

Zero secrets, zero hardcoded paths. Uses Python stdlib + optional Pillow & Ghostscript.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAX_ICON_BYTES = 6 * 1024 * 1024
MAX_CERT_BYTES = 5 * 1024 * 1024
FORBIDDEN_PLATFORM_WORDS = ("微信", "朋友圈", "视频号", "公众号")
RIGHT_AGE_STRICT_FIELDS = ("background", "plot", "gameplay", "theme")
RIGHT_AGE_TRAILING_PUNCT = set("。.,，!！?？;；:：、")


def cjk_bytes(text: str) -> int:
    return sum(2 if ord(ch) > 127 else 1 for ch in text)


def render_softcopyright_pdf(pdf_path: Path, out_png: Path, dpi: int = 200) -> dict:
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Softcopyright PDF not found: {pdf_path}")
    gs_bin = shutil.which("gs")
    if not gs_bin:
        raise RuntimeError("Ghostscript (`gs`) is not installed in PATH.")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    current_dpi = dpi
    while current_dpi >= 96:
        cmd = [
            gs_bin,
            "-q",
            "-dNOPAUSE",
            "-dBATCH",
            "-dFirstPage=1",
            "-dLastPage=1",
            "-sDEVICE=png16m",
            f"-r{current_dpi}",
            f"-sOutputFile={out_png}",
            str(pdf_path),
        ]
        subprocess.run(cmd, check=True)
        size = out_png.stat().st_size
        if size <= MAX_CERT_BYTES:
            return {
                "path": str(out_png),
                "dpi": current_dpi,
                "bytes": size,
                "ok": True,
            }
        current_dpi -= 30
    raise RuntimeError(
        f"Rendered certificate still exceeds 5 MB even at low DPI: {out_png}"
    )


def process_icon(icon_path: Path, out_icon: Path, resize: bool = False) -> dict:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Pillow (`PIL`) is required for icon inspection/resizing. Try `/usr/bin/python3` or install pillow."
        ) from exc

    if not icon_path.is_file():
        raise FileNotFoundError(f"Icon not found: {icon_path}")

    img = Image.open(icon_path)
    issues: list[str] = []

    # Check corner transparency (rounded corners are rejected by Douyin review)
    if img.mode in ("RGBA", "LA") or ("transparency" in img.info):
        rgba = img.convert("RGBA")
        w, h = rgba.size
        corners = [
            rgba.getpixel((0, 0))[3],
            rgba.getpixel((w - 1, 0))[3],
            rgba.getpixel((0, h - 1))[3],
            rgba.getpixel((w - 1, h - 1))[3],
        ]
        if any(a < 250 for a in corners):
            issues.append(
                f"Transparent corner pixels detected (alpha={corners}); Douyin forbids rounded-corner icons."
            )

    w, h = img.size
    if resize:
        # Center-crop to square and resize to exact 600x600 RGB
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        cropped = img.crop((left, top, left + side, top + side))
        if cropped.mode != "RGB":
            bg = Image.new("RGB", cropped.size, (255, 255, 255))
            if cropped.mode in ("RGBA", "LA"):
                bg.paste(cropped, mask=cropped.split()[-1])
            else:
                bg.paste(cropped)
            cropped = bg
        final_img = cropped.resize((600, 600), Image.Resampling.LANCZOS)
        out_icon.parent.mkdir(parents=True, exist_ok=True)
        final_img.save(out_icon, "PNG", optimize=True)
        w, h = final_img.size
        target_path = out_icon
    else:
        target_path = icon_path
        if (w, h) != (600, 600):
            issues.append(f"Icon size is {w}x{h}, expected exact 600x600.")

    size = target_path.stat().st_size
    if size > MAX_ICON_BYTES:
        issues.append(f"Icon file size {size} bytes exceeds 6 MB limit.")

    return {
        "path": str(target_path),
        "width": w,
        "height": h,
        "bytes": size,
        "issues": issues,
        "ok": len(issues) == 0,
    }


def validate_copy(payload: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    name = str(payload.get("name", "")).strip()
    if name:
        nb = cjk_bytes(name)
        if not (4 <= nb <= 30):
            errors.append(f"name '{name}' length is {nb} bytes (expected 4..30, 1 CJK=2).")
        if re.search(r"[^\u4e00-\u9fffA-Za-z0-9]", name):
            errors.append(f"name '{name}' contains unsupported special characters.")

    short_intro = str(payload.get("short_intro", "")).strip()
    if short_intro:
        sb = cjk_bytes(short_intro)
        if sb > 60:
            errors.append(
                f"short_intro is {sb}/60 bytes (1 CJK=2; max ~30 Chinese chars)."
            )
        for bad in FORBIDDEN_PLATFORM_WORDS:
            if bad in short_intro:
                errors.append(f"short_intro contains cross-platform word '{bad}'.")

    long_intro = str(payload.get("long_intro", "")).strip()
    if long_intro:
        lc = len(long_intro)
        lb = cjk_bytes(long_intro)
        if lc < 120 or lc > 300:
            errors.append(f"long_intro char count is {lc} (expected 120..300).")
        if lb > 300:
            warnings.append(
                f"long_intro double-byte length is {lb} (>300); keeping 130..148 CJK chars is safest under both counters."
            )
        for bad in FORBIDDEN_PLATFORM_WORDS:
            if bad in long_intro:
                errors.append(f"long_intro contains cross-platform word '{bad}'.")

    reg_no = str(payload.get("softcopyright_reg_no", "")).strip()
    if reg_no and not re.fullmatch(r"\d{4}SR\d+", reg_no):
        errors.append(
            f"softcopyright_reg_no '{reg_no}' does not match standard format YYYYSRxxxxxxx."
        )

    right_age = payload.get("right_age")
    if isinstance(right_age, dict):
        tier = str(right_age.get("tier", "")).strip()
        if tier and tier not in ("8+", "12+", "16+"):
            errors.append(f"right_age.tier '{tier}' must be one of 8+, 12+, 16+.")

        for field, limit in (
            ("type", 50),
            ("background", 50),
            ("plot", 50),
            ("gameplay", 50),
            ("theme", 50),
            ("value", 100),
        ):
            val = str(right_age.get(field, "")).strip()
            if not val:
                continue
            vb = cjk_bytes(val)
            if vb > limit:
                warnings.append(
                    f"right_age.{field} is {vb}/{limit} double-byte chars ({len(val)} chars); keep <= {limit // 2} CJK chars to stay safe."
                )
            if len(val) > limit:
                errors.append(f"right_age.{field} is {len(val)}/{limit} chars.")
            if field in RIGHT_AGE_STRICT_FIELDS:
                if any(ch in val for ch in ("/", "|", " ")):
                    errors.append(
                        f"right_age.{field} contains forbidden char ('/', '|', or space)."
                    )
                if val[-1] in RIGHT_AGE_TRAILING_PUNCT:
                    errors.append(
                        f"right_age.{field} ends with punctuation '{val[-1]}'; Douyin forbids trailing punctuation here."
                    )

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prepare & validate Douyin Mini Game registration and qualification assets."
    )
    parser.add_argument("--softcopyright-pdf", type=Path, help="Input electronic softcopyright PDF")
    parser.add_argument("--icon", type=Path, help="Input game icon image")
    parser.add_argument(
        "--resize-icon",
        action="store_true",
        help="Center-crop and resize --icon to exact 600x600 RGB PNG in --out-dir",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("./douyin-assets"),
        help="Output directory for prepared PNGs",
    )
    parser.add_argument(
        "--check-json",
        type=Path,
        help="JSON file containing name, short_intro, long_intro, softcopyright_reg_no, right_age",
    )
    parser.add_argument("--dpi", type=int, default=200, help="Initial DPI for PDF rendering (default 200)")
    args = parser.parse_args()

    report: dict = {"status": "ok"}
    has_error = False

    if args.softcopyright_pdf:
        res = render_softcopyright_pdf(
            args.softcopyright_pdf, args.out_dir / "softcopyright.png", dpi=args.dpi
        )
        report["softcopyright"] = res

    if args.icon:
        res = process_icon(
            args.icon, args.out_dir / "icon_600x600.png", resize=args.resize_icon
        )
        report["icon"] = res
        if not res["ok"]:
            has_error = True

    if args.check_json:
        payload = json.loads(args.check_json.read_text(encoding="utf-8"))
        errors, warnings = validate_copy(payload)
        report["copy_validation"] = {
            "errors": errors,
            "warnings": warnings,
            "ok": len(errors) == 0,
        }
        if errors:
            has_error = True

    if has_error:
        report["status"] = "failed"

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
