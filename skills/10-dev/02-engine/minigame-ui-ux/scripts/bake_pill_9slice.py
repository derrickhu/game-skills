#!/usr/bin/env python3
"""Studio Luxury 9-Slice Ornamental Pill & Plaque Baker (minigame-ui-ux).

Takes a vertically stacked 6-row hand-painted ornamental pill sheet (pure white
background, e.g. generated via vertex-media gemini-3.1-flash-image) and bakes
production-grade, halo-free, 100% symmetric, seamless-stretch 9-slice PNGs:

  pill_obsidian.png  (deep ink-navy enamel + antique gold filigree)
  pill_gold.png      (imperial amber-gold enamel + champagne gold filigree)
  pill_crimson.png   (cinnabar crimson enamel + antique gold filigree)
  pill_jade.png      (celadon emerald-jade enamel + antique gold filigree)
  pill_azure.png     (cerulean cobalt-azure enamel + antique gold filigree)
  pill_ivory.png     (warm pearl-ivory enamel + bronze-gold filigree)
  pill_neutral.png   (sculpted monochrome tintable fallback for legacy color tints)

Output specs:
  - Canvas size: 256 x 64 px (RGBA, 0 white halo)
  - 9-slice border (Unity L,B,R,T): (48, 0, 48, 0)  [use scale = height / 64]
  - PixiJS NineSlicePlane: left=48, top=0, right=48, bottom=0 (scale = h / 64)

Usage:
  /usr/bin/python3 bake_pill_9slice.py --sheet raw_pill_sheet.png --out assets/pill_kit [--proof /tmp/pill_proof.png]
"""
import argparse
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

os.environ["OMP_NUM_THREADS"] = "8"

NAMES = [
    "pill_obsidian",
    "pill_gold",
    "pill_crimson",
    "pill_jade",
    "pill_azure",
    "pill_ivory",
]

TARGET_W = 256
TARGET_H = 64
CAP_PX = 48  # 9-slice left & right border at 256x64 (protects rounded bezel + carved filigree clasp)


def detect_rows(img: Image.Image, expected: int = 6):
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    # Non-white mask: any pixel noticeably darker than pure white
    non_white = (arr.min(axis=2) < 238) | ((arr.max(axis=2) - arr.min(axis=2)) > 14)
    row_has = non_white.sum(axis=1) > (arr.shape[1] * 0.12)
    spans = []
    in_span = False
    start = 0
    for y, flag in enumerate(row_has):
        if flag and not in_span:
            start = y
            in_span = True
        elif not flag and in_span:
            if y - start > 30:
                spans.append((start, y))
            in_span = False
    if in_span and arr.shape[0] - start > 30:
        spans.append((start, arr.shape[0]))
    if len(spans) != expected:
        raise RuntimeError(f"Expected {expected} pill rows, detected {len(spans)}: {spans}")
    return spans


def remove_bg_birefnet(crop: Image.Image, session) -> Image.Image:
    from rembg import remove
    out = remove(crop, session=session)
    rgba = np.asarray(out.convert("RGBA"), dtype=np.float32)
    # Clean faint alpha dust (<12 -> 0) and de-fringe residual white border halo
    a = rgba[:, :, 3]
    a[a < 12.0] = 0.0
    # Un-premultiply faint white bleed on semi-transparent outer edge (0 < a < 220)
    edge = (a > 0.0) & (a < 230.0)
    if edge.any():
        af = a[edge] / 255.0
        for c in range(3):
            # Subtract white background contribution and clamp cleanly
            val = (rgba[:, :, c][edge] - (1.0 - af) * 255.0) / np.maximum(af, 0.18)
            rgba[:, :, c][edge] = np.clip(val, 0.0, 255.0)
    rgba[:, :, 3] = a
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def bake_single_pill(rgba_img: Image.Image, target_w=TARGET_W, target_h=TARGET_H, cap_px=CAP_PX) -> Image.Image:
    # 1. Trim strictly to opaque bounding box
    bbox = rgba_img.getbbox()
    if not bbox:
        raise RuntimeError("Empty pill crop after background removal")
    trimmed = rgba_img.crop(bbox)
    tw, th = trimmed.size

    # 2. Enforce exact horizontal symmetry using left half mirrored onto right half
    arr = np.asarray(trimmed, dtype=np.float32)
    mid_x = tw // 2
    left = arr[:, :mid_x, :]
    right = arr[:, tw - mid_x:, :]
    # Average left and horizontally-flipped right for ultra-clean optical symmetry
    sym_left = 0.5 * (left + right[:, ::-1, :])
    if tw % 2 == 1:
        sym = np.concatenate([sym_left, arr[:, mid_x:mid_x + 1, :], sym_left[:, ::-1, :]], axis=1)
    else:
        sym = np.concatenate([sym_left, sym_left[:, ::-1, :]], axis=1)

    # 3. Scale proportionally so height == target_h (leave 1px vertical anti-alias margin top & bottom)
    inner_h = target_h - 2
    scale = inner_h / float(th)
    scaled_w = max(target_w, int(round(tw * scale)))
    scaled_img = Image.fromarray(np.clip(sym, 0, 255).astype(np.uint8), "RGBA").resize(
        (scaled_w, inner_h), Image.Resampling.LANCZOS
    )
    sarr = np.asarray(scaled_img, dtype=np.float32)

    # 4. Build exact (target_h x target_w) 9-slice with razor-sharp endcaps and seamless center stretch band
    # Take the clean endcap [0 : cap_px - 14] and smooth 14px luminance feather ending exactly at cap_px
    keep = max(32, cap_px - 14)
    blend = cap_px - keep
    center_slice = np.median(sarr[:, scaled_w // 2 - 14:scaled_w // 2 + 14, :], axis=1, keepdims=True)
    # Build output canvas with 1px transparent top/bottom padding so Unity clamping never smears edge pixels
    out = np.zeros((target_h, target_w, 4), dtype=np.float32)
    core = np.zeros((inner_h, target_w, 4), dtype=np.float32)

    # Fill entire middle with pure uniform center vertical profile (zero stretch seams!)
    core[:, :, :] = center_slice

    # Copy left cap [0 : keep] verbatim, then smoothstep feather [keep : keep + blend] into center_slice
    core[:, :keep, :] = sarr[:, :keep, :]
    for i in range(blend):
        u = (i + 1) / float(blend + 1)
        t = u * u * (3.0 - 2.0 * u)  # smoothstep
        x = keep + i
        core[:, x, :] = sarr[:, x, :] * (1.0 - t) + center_slice[:, 0, :] * t

    # Mirror exact left half onto right half for mathematical 100% symmetry
    half = target_w // 2
    core[:, target_w - half:, :] = core[:, :half, :][:, ::-1, :]

    # Clean tiny alpha dust on outer 1px
    core[:, :, 3] = np.where(core[:, :, 3] < 8.0, 0.0, core[:, :, 3])
    out[1:1 + inner_h, :, :] = core
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def make_neutral_tintable(ivory_img: Image.Image) -> Image.Image:
    """Create a bright sculpted silver-white tintable pill for legacy colored Art.Pill calls."""
    arr = np.asarray(ivory_img, dtype=np.float32).copy()
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Lift luminance so multiplying by UI colors stays vivid and never muddy, while preserving bevel shading
    lifted = np.clip(lum * 1.06 + 18.0, 0.0, 255.0)
    # Keep slightly brighter rim highlight and clean bevel contrast
    for c in range(3):
        arr[:, :, c] = lifted
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def nine_slice_render(pill: Image.Image, w: int, h: int, cap_px: int = CAP_PX) -> Image.Image:
    """Simulate Unity Image.Type.Sliced with pixelsPerUnitMultiplier = 64 / h."""
    scale = h / float(pill.height)
    cap_w = max(8, int(round(cap_px * scale)))
    if cap_w * 2 >= w:
        return pill.resize((w, h), Image.Resampling.LANCZOS)
    left = pill.crop((0, 0, cap_px, pill.height)).resize((cap_w, h), Image.Resampling.LANCZOS)
    right = pill.crop((pill.width - cap_px, 0, pill.width, pill.height)).resize((cap_w, h), Image.Resampling.LANCZOS)
    mid = pill.crop((cap_px, 0, pill.width - cap_px, pill.height)).resize((w - 2 * cap_w, h), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(left, (0, 0))
    out.paste(mid, (cap_w, 0))
    out.paste(right, (w - cap_w, 0))
    return out


def make_proof(pills: dict, out_path: str):
    # Dark slate canvas to verify zero white halo + 3 stretch widths
    W, H = 1280, 740
    canvas = Image.new("RGBA", (W, H), (22, 32, 46, 255))
    draw = ImageDraw.Draw(canvas)
    y = 28
    for name, img in pills.items():
        draw.text((24, y + 18), name, fill=(220, 232, 248, 255))
        # Narrow tag 140x36
        p1 = nine_slice_render(img, 140, 36)
        canvas.alpha_composite(p1, (180, y + 14))
        # Medium HUD pill 290x48
        p2 = nine_slice_render(img, 290, 48)
        canvas.alpha_composite(p2, (350, y + 8))
        # Wide banner pill 560x64
        p3 = nine_slice_render(img, 560, 64)
        canvas.alpha_composite(p3, (670, y))
        y += 96
    canvas.save(out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", required=True, help="Path to 6-row pill sheet PNG on white bg")
    ap.add_argument("--out", required=True, help="Output directory for baked 9-slice pill PNGs")
    ap.add_argument("--proof", default="", help="Optional dark-slate stretch proof contact sheet PNG")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    sheet = Image.open(args.sheet).convert("RGB")
    spans = detect_rows(sheet, len(NAMES))
    print(f"Detected {len(spans)} rows: {spans}")

    from rembg import new_session
    session = new_session("birefnet-general", providers=["CPUExecutionProvider"])

    baked = {}
    for name, (y0, y1) in zip(NAMES, spans):
        pad = 14
        cy0 = max(0, y0 - pad)
        cy1 = min(sheet.height, y1 + pad)
        crop = sheet.crop((0, cy0, sheet.width, cy1))
        cutout = remove_bg_birefnet(crop, session)
        pill = bake_single_pill(cutout)
        dst = os.path.join(args.out, f"{name}.png")
        pill.save(dst, optimize=True)
        baked[name] = pill
        print(f"  baked {dst} ({pill.size[0]}x{pill.size[1]}, {os.path.getsize(dst)} B)")

    neutral = make_neutral_tintable(baked["pill_ivory"])
    ndst = os.path.join(args.out, "pill_neutral.png")
    neutral.save(ndst, optimize=True)
    baked["pill_neutral"] = neutral
    print(f"  baked {ndst} ({neutral.size[0]}x{neutral.size[1]}, {os.path.getsize(ndst)} B)")

    if args.proof:
        make_proof(baked, args.proof)
        print(f"  wrote proof -> {args.proof}")


if __name__ == "__main__":
    main()
