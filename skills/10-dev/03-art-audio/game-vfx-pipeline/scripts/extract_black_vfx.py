#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""业界顶级 2D 手绘纯黑底特效无黑边光学透明提取工具（game-vfx-pipeline）.

功能：
  1. 将纯黑 (#000000) 底布的 2x2 / 1x1 / MxN 手绘或 AI 特效母图切分；
  2. 执行暗部噪底清除 + 光学通道透明度计算 + 安全反预乘色彩还原（彻底消除亮底黑边）；
  3. 自动紧裁并保留发光安全边距，缩放至目标 max-dim；
  4. 可选将全部提取结果直接叠到明亮战斗地面截图上，生成直观的零黑边 QA 验收拼贴图。

用法示例：
  python3 extract_black_vfx.py \
    --input sheet_fire.jpg \
    --output ./out_fx \
    --names fx_fire_orb,fx_fire_burst,fx_fire_slash,fx_fire_vortex \
    --grid 2x2 \
    --solid-names fx_fire_orb \
    --max-dim 384 \
    --qa-bg ./battle_floor.jpg \
    --qa-out ./vfx_qa_sunlit.jpg
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw


def extract_optical_alpha(
    tile_rgb: Image.Image,
    black_floor: float = 0.036,
    alpha_gamma: float = 0.80,
    solid_boost: float = 1.20,
    max_dim: int = 384,
    pad: int = 6,
) -> Image.Image:
    """从纯黑底布精准提取零黑边透明特效 PNG，自动紧裁留柔光边距。"""
    arr = np.asarray(tile_rgb.convert("RGB"), np.float32) / 255.0

    # 1. Clean dark JPEG compression dust
    clean = np.clip((arr - black_floor) / max(1e-5, 1.0 - black_floor), 0.0, 1.0)

    # 2. Optical luminance/chroma alpha (preserves wispy flame, lightning & ice vapor)
    cmax = np.max(clean, axis=2)
    alpha = np.clip((cmax ** alpha_gamma) * solid_boost, 0.0, 1.0)
    alpha = np.where(cmax < 0.012, 0.0, alpha)

    # 3. Safe un-premultiply RGB so edges stay 100% saturated over bright sunlit floors
    denom = np.maximum(cmax, 0.16)[..., None]
    unpremul = np.clip(clean / denom, 0.0, 1.0)
    hi = np.clip((cmax - 0.65) / 0.35, 0.0, 1.0)[..., None]
    rgb = unpremul * (1.0 - hi * 0.5) + clean * (hi * 0.5)

    rgba = np.dstack([rgb, alpha])
    ys, xs = np.where(alpha > 0.04)
    if len(xs) > 0:
        h, w = alpha.shape
        x0 = max(0, int(xs.min()) - pad)
        y0 = max(0, int(ys.min()) - pad)
        x1 = min(w, int(xs.max()) + pad + 1)
        y1 = min(h, int(ys.max()) + pad + 1)
        rgba = rgba[y0:y1, x0:x1]

    out = Image.fromarray((np.clip(rgba, 0.0, 1.0) * 255.0).astype(np.uint8), "RGBA")
    if max_dim > 0 and max(out.width, out.height) > max_dim:
        sc = max_dim / float(max(out.width, out.height))
        out = out.resize(
            (max(8, int(round(out.width * sc))), max(8, int(round(out.height * sc)))),
            Image.Resampling.LANCZOS,
        )
    return out


def parse_grid(grid_str: str) -> Tuple[int, int]:
    parts = grid_str.lower().split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid --grid '{grid_str}', expected CxR like 2x2 or 1x1")
    cols, rows = int(parts[0]), int(parts[1])
    if cols < 1 or rows < 1:
        raise ValueError("Grid cols and rows must be >= 1")
    return cols, rows


def build_qa_sheet(
    items: List[Tuple[str, Image.Image]],
    qa_out: Path,
    qa_bg: Path | None = None,
    cell: int = 240,
) -> None:
    cols = min(4, max(1, len(items)))
    rows = (len(items) + cols - 1) // cols
    w, h = cols * cell, rows * cell

    if qa_bg and qa_bg.exists():
        bg_im = Image.open(qa_bg).convert("RGB")
        # Crop lower-middle floor area for realistic bright ground check
        bw, bh = bg_im.size
        crop = bg_im.crop((int(bw * 0.15), int(bh * 0.40), int(bw * 0.85), int(bh * 0.95)))
        canvas = crop.resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        # Bright sunlit stone checkerboard fallback
        canvas = Image.new("RGBA", (w, h), (195, 206, 184, 255))
        dr_bg = ImageDraw.Draw(canvas)
        for y in range(0, h, 24):
            for x in range(0, w, 24):
                if ((x // 24) + (y // 24)) % 2 == 0:
                    dr_bg.rectangle((x, y, x + 23, y + 23), fill=(176, 190, 166, 255))

    dr = ImageDraw.Draw(canvas)
    for idx, (name, png) in enumerate(items):
        r, c = idx // cols, idx % cols
        ox, oy = c * cell, r * cell
        sc = min((cell - 22) / max(1, png.width), (cell - 32) / max(1, png.height))
        rz = png.resize(
            (max(4, int(png.width * sc)), max(4, int(png.height * sc))),
            Image.Resampling.LANCZOS,
        )
        canvas.alpha_composite(rz, (ox + (cell - rz.width) // 2, oy + 24 + (cell - 28 - rz.height) // 2))
        dr.rectangle((ox, oy, ox + cell - 1, oy + cell - 1), outline=(45, 62, 68, 190), width=1)
        dr.rectangle((ox + 2, oy + 2, ox + min(cell - 3, 190), oy + 21), fill=(16, 24, 30, 200))
        dr.text((ox + 6, oy + 5), name[:26], fill=(255, 242, 196, 255))

    qa_out.parent.mkdir(parents=True, exist_ok=True)
    if qa_out.suffix.lower() in (".jpg", ".jpeg"):
        canvas.convert("RGB").save(qa_out, quality=92)
    else:
        canvas.save(qa_out)
    print(f"[QA] Saved bright-floor verification sheet -> {qa_out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract zero-halo optical-alpha 2D VFX PNGs from black-canvas sheets.")
    parser.add_argument("--input", required=True, help="Path to pure-black-background VFX image sheet")
    parser.add_argument("--output", required=True, help="Output directory for transparent VFX PNGs")
    parser.add_argument("--names", required=True, help="Comma-separated output basenames in row-major order")
    parser.add_argument("--grid", default="2x2", help="Grid layout ColsxRows (default: 2x2)")
    parser.add_argument("--solid-names", default="", help="Comma-separated names or substrings using solid boost (arrows/spears/crystals)")
    parser.add_argument("--black-floor", type=float, default=0.036, help="Dark JPEG noise floor threshold (default: 0.036)")
    parser.add_argument("--max-dim", type=int, default=384, help="Max width/height in px (0 keeps native, default: 384)")
    parser.add_argument("--qa-bg", default="", help="Optional bright battle floor image for zero-halo QA composite")
    parser.add_argument("--qa-out", default="", help="Optional QA composite output image path")
    args = parser.parse_args()

    src = Path(args.input).resolve()
    out_dir = Path(args.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cols, rows = parse_grid(args.grid)
    names = [n.strip() for n in args.names.split(",") if n.strip()]
    if len(names) > cols * rows:
        raise SystemExit(f"Too many --names ({len(names)}) for grid {cols}x{rows}")
    solid_tokens = [s.strip() for s in args.solid_names.split(",") if s.strip()]

    im = Image.open(src).convert("RGB")
    cw, ch = im.width // cols, im.height // rows

    extracted: List[Tuple[str, Image.Image]] = []
    for idx, name in enumerate(names):
        r, c = idx // cols, idx % cols
        x0, y0 = c * cw, r * ch
        x1 = im.width if c == cols - 1 else (c + 1) * cw
        y1 = im.height if r == rows - 1 else (r + 1) * ch
        crop = im.crop((x0, y0, x1, y1))

        is_solid = any(tok in name for tok in solid_tokens)
        png = extract_optical_alpha(
            crop,
            black_floor=args.black_floor,
            alpha_gamma=0.72 if is_solid else 0.80,
            solid_boost=1.32 if is_solid else 1.20,
            max_dim=args.max_dim,
        )
        dst = out_dir / f"{name}.png"
        png.save(dst, optimize=True)
        extracted.append((name, png))
        print(f"[OK] {name:26s} {png.size[0]:3d}x{png.size[1]:3d}  {dst.stat().st_size // 1024:3d} KB -> {dst}")

    if args.qa_out:
        qa_bg = Path(args.qa_bg).resolve() if args.qa_bg else None
        build_qa_sheet(extracted, Path(args.qa_out).resolve(), qa_bg=qa_bg)


if __name__ == "__main__":
    main()
