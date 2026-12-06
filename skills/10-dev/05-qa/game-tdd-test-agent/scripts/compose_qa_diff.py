#!/usr/bin/env python3
"""
Cross-project Feature Visual QA Before/After Comparison Plate Compositor.

Generates crisp, high-contrast side-by-side comparison PNG plates with CJK
headers, version/state pills, frames, and captions for QA & Producer sign-off.
Zero project-specific hardcoding — works for any Unity/Tuanjie or PixiJS game.

Usage:
  1) JSON spec batch mode (recommended):
     python3 compose_qa_diff.py --spec plates.json

     plates.json example:
     {
       "out_dir": "/path/to/output",
       "plates": [
         {
           "out": "cmp_01_modal.png",
           "title": "Feature QA #1 · 核心决策弹窗前后对比（9:16）",
           "subtitle": "文字量直降 75% · 平权双选清晰直达",
           "target_h": 880,
           "panels": [
             {"path": "/tmp/before/modal.png", "badge": "BEFORE · v1.0.7", "color": "#843E3E", "caption": "旧版 10 行文字墙"},
             {"path": "/tmp/after/modal.png",  "badge": "AFTER · v1.0.8",  "color": "#267656", "caption": "新版平权双选卡"}
           ]
         }
       ]
     }

  2) Single-plate CLI mode:
     python3 compose_qa_diff.py \
       --out /tmp/cmp.png \
       --title "Feature QA · Before vs After" \
       --subtitle "9:16 Standard Resolution" \
       --panel "/tmp/before.png|BEFORE · v1.0.7|#843E3E|旧版基线" \
       --panel "/tmp/after.png|AFTER · v1.0.8|#267656|新版验收"
"""

import argparse
import json
import os
import sys
from typing import List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.stderr.write(
        "ERROR: Pillow (PIL) is required. On macOS try `/usr/bin/python3` or `pip install pillow`.\n"
    )
    sys.exit(2)


FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]

PRESET_COLORS = {
    "before": (132, 62, 62),
    "after": (38, 118, 86),
    "gold": (184, 122, 24),
    "blue": (52, 98, 152),
    "slate": (72, 86, 112),
}


def parse_color(val) -> Tuple[int, int, int]:
    if isinstance(val, (list, tuple)) and len(val) == 3:
        return (int(val[0]), int(val[1]), int(val[2]))
    if isinstance(val, str):
        key = val.strip().lower()
        if key in PRESET_COLORS:
            return PRESET_COLORS[key]
        h = key.lstrip("#")
        if len(h) == 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return PRESET_COLORS["slate"]


def pick_font_path(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and os.path.exists(explicit):
        return explicit
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def make_font_loader(font_path: Optional[str]):
    def _load(size: int):
        if font_path:
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                pass
        return ImageFont.load_default()
    return _load


def compose_plate(
    out_path: str,
    title: str,
    subtitle: str,
    panels: List[dict],
    target_h: int = 880,
    font_path: Optional[str] = None,
) -> str:
    if not panels:
        raise ValueError("panels cannot be empty")

    get_font = make_font_loader(pick_font_path(font_path))
    pad, gap = 28, 24
    header_h, col_top_h, col_bot_h = 92, 46, 52

    loaded = []
    for p in panels:
        img_path = p["path"]
        if not os.path.exists(img_path):
            raise FileNotFoundError(f"Panel image not found: {img_path}")
        im = Image.open(img_path).convert("RGB")
        w = int(round(im.width * (target_h / im.height)))
        if im.height != target_h:
            im = im.resize((w, target_h), Image.Resampling.LANCZOS)
        loaded.append((im, p.get("badge", ""), parse_color(p.get("color", "slate")), p.get("caption", "")))

    total_w = pad * 2 + sum(x[0].width for x in loaded) + gap * (len(loaded) - 1)
    total_h = header_h + col_top_h + target_h + col_bot_h + pad

    canvas = Image.new("RGB", (total_w, total_h), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)

    f_title = get_font(27)
    f_sub = get_font(16)
    f_badge = get_font(17)
    f_cap = get_font(15)

    draw.rectangle([0, 0, total_w, header_h], fill=(24, 30, 42))
    draw.line([0, header_h - 1, total_w, header_h - 1], fill=(64, 78, 102), width=2)
    draw.text((pad, 15), title, font=f_title, fill=(247, 241, 224))
    draw.text((pad, 54), subtitle, font=f_sub, fill=(176, 188, 208))

    x = pad
    y_top = header_h + 11
    y_img = header_h + col_top_h
    for im, badge, color, cap in loaded:
        pw = im.width
        if badge:
            bb = draw.textbbox((0, 0), badge, font=f_badge)
            pill_w = min(pw, (bb[2] - bb[0]) + 26)
            draw.rounded_rectangle([x, y_top, x + pill_w, y_top + 28], radius=6, fill=color)
            draw.text((x + 13, y_top + 4), badge, font=f_badge, fill=(255, 255, 255))

        draw.rectangle([x - 2, y_img - 2, x + pw + 1, y_img + target_h + 1], outline=(76, 92, 118), width=2)
        canvas.paste(im, (x, y_img))
        if cap:
            draw.text((x + 2, y_img + target_h + 13), cap, font=f_cap, fill=(216, 224, 236))
        x += pw + gap

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    canvas.save(out_path, "PNG", optimize=True)
    kb = os.path.getsize(out_path) // 1024
    print(f"[compose_qa_diff] Saved {out_path} ({total_w}x{total_h}, {kb}KB)")
    return out_path


def parse_cli_panel(spec: str) -> dict:
    parts = spec.split("|")
    if len(parts) < 2:
        raise ValueError(f"Invalid --panel format (expected path|badge[|color[|caption]]): {spec}")
    return {
        "path": parts[0].strip(),
        "badge": parts[1].strip(),
        "color": parts[2].strip() if len(parts) > 2 else "slate",
        "caption": parts[3].strip() if len(parts) > 3 else "",
    }


def main():
    ap = argparse.ArgumentParser(description="Compose Before/After Feature Visual QA comparison plates.")
    ap.add_argument("--spec", help="Path to JSON batch specification file")
    ap.add_argument("--out", help="Output PNG path (single-plate mode)")
    ap.add_argument("--title", default="Feature Visual QA · Before vs After")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--target-h", type=int, default=880)
    ap.add_argument("--font", help="Optional explicit TTF/TTC font path")
    ap.add_argument("--panel", action="append", default=[], help="Panel spec: path|badge|color|caption")
    args = ap.parse_args()

    if args.spec:
        with open(args.spec, "r", encoding="utf-8") as f:
            data = json.load(f)
        out_dir = data.get("out_dir", ".")
        font = args.font or data.get("font")
        for plate in data.get("plates", []):
            out_path = plate["out"]
            if not os.path.isabs(out_path):
                out_path = os.path.join(out_dir, out_path)
            compose_plate(
                out_path=out_path,
                title=plate.get("title", "Feature Visual QA"),
                subtitle=plate.get("subtitle", ""),
                panels=plate.get("panels", []),
                target_h=int(plate.get("target_h", args.target_h)),
                font_path=font,
            )
        return

    if not args.out or not args.panel:
        ap.error("Provide either --spec <json> or both --out <png> and --panel ...")

    compose_plate(
        out_path=args.out,
        title=args.title,
        subtitle=args.subtitle,
        panels=[parse_cli_panel(s) for s in args.panel],
        target_h=args.target_h,
        font_path=args.font,
    )


if __name__ == "__main__":
    main()
