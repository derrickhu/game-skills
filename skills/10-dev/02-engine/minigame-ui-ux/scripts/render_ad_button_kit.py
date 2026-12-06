#!/usr/bin/env python3
"""
工作室全项目通用：商业级 4× 超采样激励视频广告按钮 & 视频角标套件生成器
（供 Unity uGUI 与 PixiJS 小游戏直接复用，彻底淘汰灰暗发黑的 🎬 系统 Emoji 与冷灰死板按钮！）

输出至 <minigame-ui-ux>/assets/ad_kit/：
  - icon_ad_video_white.png  (96x96)   高亮白金立体视频播放徽章（用于翡翠绿/玫瑰粉/紫金视频按钮）
  - icon_ad_video_gold.png   (96x96)   暖棕鎏金立体视频播放徽章（用于暖金双倍/浅底视频按钮）
  - ui_btn_ad_emerald.png    (240x112, 9-slice 44,42,44,48) 通用高饱和翡翠绿激励视频 3D 按钮（免费复活/道具/补给）
  - ui_btn_ad_gold.png       (240x112, 9-slice 44,42,44,48) 通用耀金双倍奖励激励视频 3D 按钮（双倍领奖/翻倍暴击）
  - ui_btn_ad_purple.png     (240x112, 9-slice 44,42,44,48) 通用星光紫激励视频 3D 按钮（扭蛋/抽奖/额外次数）
  - ui_btn_soft_cream.png    (240x112, 9-slice 44,42,44,48) 暖瓷杏仁奶油待赚态 3D 按钮（替代商店/工坊“金币不足”的死灰按钮）

用法：
  python3 scripts/render_ad_button_kit.py [--out-dir <target_dir>]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:
    if sys.executable != "/usr/bin/python3" and Path("/usr/bin/python3").exists():
        raise SystemExit(subprocess.call(["/usr/bin/python3", __file__, *sys.argv[1:]]))
    raise

SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUT = SKILL_DIR / "assets" / "ad_kit"
SS = 4


def rgb(hex_str: str) -> np.ndarray:
    return np.array([int(hex_str[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def blend(dst: np.ndarray, col: np.ndarray, mask: np.ndarray) -> np.ndarray:
    m = np.clip(mask, 0.0, 1.0)[:, :, None]
    return dst * (1.0 - m) + col * m


def downsample(rgba: np.ndarray, bw: int, bh: int) -> Image.Image:
    im = Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), "RGBA")
    return im.resize((bw, bh), Image.Resampling.LANCZOS)


def sdf_rrect(x: np.ndarray, y: np.ndarray, cx: float, cy: float, hw: float, hh: float, r: float) -> np.ndarray:
    dx = np.abs(x - cx) - (hw - r)
    dy = np.abs(y - cy) - (hh - r)
    return np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0)) + np.minimum(np.maximum(dx, dy), 0.0) - r


def sdf_segment(x: np.ndarray, y: np.ndarray, ax: float, ay: float, bx: float, by: float) -> np.ndarray:
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy + 1e-6
    t = np.clip(((x - ax) * vx + (y - ay) * vy) / l2, 0.0, 1.0)
    return np.hypot(x - (ax + t * vx), y - (ay + t * vy))


def sdf_triangle_right(x: np.ndarray, y: np.ndarray, ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> np.ndarray:
    # Signed distance to CCW/CW triangle (negative inside)
    e0 = sdf_segment(x, y, ax, ay, bx, by)
    e1 = sdf_segment(x, y, bx, by, cx, cy)
    e2 = sdf_segment(x, y, cx, cy, ax, ay)
    d = np.minimum(np.minimum(e0, e1), e2)
    s0 = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
    s1 = (cx - bx) * (y - by) - (cy - by) * (x - bx)
    s2 = (ax - cx) * (y - cy) - (ay - cy) * (x - cx)
    inside = ((s0 >= 0) & (s1 >= 0) & (s2 >= 0)) | ((s0 <= 0) & (s1 <= 0) & (s2 <= 0))
    return np.where(inside, -d, d)


def soft_shadow(alpha01: np.ndarray, dx: int, dy: int, blur_r: float, opacity: float, shadow_col: np.ndarray) -> np.ndarray:
    h, w = alpha01.shape
    sh = Image.fromarray(np.clip(alpha01 * 255.0, 0, 255).astype(np.uint8), "L")
    shifted = Image.new("L", (w, h), 0)
    shifted.paste(sh, (dx, dy))
    blurred = shifted.filter(ImageFilter.GaussianBlur(radius=blur_r))
    ba = (np.array(blurred, dtype=np.float32) / 255.0) * opacity
    out = np.zeros((h, w, 4), dtype=np.float32)
    out[:, :, :3] = shadow_col[None, None, :]
    out[:, :, 3] = ba * 255.0
    return out


def composite_over(bg: np.ndarray, fg: np.ndarray) -> np.ndarray:
    fa = fg[:, :, 3:4] / 255.0
    ba = bg[:, :, 3:4] / 255.0
    oa = fa + ba * (1.0 - fa)
    safe_oa = np.maximum(oa, 1e-5)
    oc = (fg[:, :, :3] * fa + bg[:, :, :3] * ba * (1.0 - fa)) / safe_oa
    out = np.zeros_like(bg)
    out[:, :, :3] = oc
    out[:, :, 3:4] = oa * 255.0
    return out


BUTTON_PALETTES = {
    "ui_btn_ad_emerald": ("88F7BE", "22CB78", "0EA058", "08703D", "054224"),
    "ui_btn_ad_gold":    ("FFF5A8", "FFC53D", "ED8F12", "B86006", "5E2E02"),
    "ui_btn_ad_purple":  ("E8C4FF", "A562F5", "7735CD", "501D98", "2E0E5C"),
    "ui_btn_soft_cream": ("FFFDF9", "F8EBDC", "EAD6C4", "CEAFA0", "825954"),
}


def make_3d_button(palette: tuple[str, str, str, str, str]) -> Image.Image:
    bw, bh = 240, 112
    w, h = bw * SS, bh * SS
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5 - 6.0 * SS
    hw, hh, r = (bw * 0.5 - 8.0) * SS, (bh * 0.5 - 14.0) * SS, 36.0 * SS

    c_top, c_mid, c_bot, c_lip, c_stroke = [rgb(hex_c) for hex_c in palette]
    d_lip = sdf_rrect(x, y, cx, cy + 8.5 * SS, hw, hh, r)
    d_face = sdf_rrect(x, y, cx, cy, hw, hh, r)
    a_all = np.clip(0.5 - np.minimum(d_lip, d_face), 0.0, 1.0)
    sh = soft_shadow(a_all, 0, int(5.5 * SS), 4.5 * SS, 0.25, rgb("321A24"))

    fg = np.zeros((h, w, 4), dtype=np.float32)
    fg[:, :, :3] = c_stroke
    fg[:, :, 3] = a_all * 255.0

    fg[:, :, :3] = blend(fg[:, :, :3], c_lip, np.clip(0.5 - (d_lip + 3.0 * SS), 0.0, 1.0))
    fg[:, :, :3] = blend(fg[:, :, :3], c_stroke, np.clip(0.5 - d_face, 0.0, 1.0) * 0.55)
    face_in = np.clip(0.5 - (d_face + 2.8 * SS), 0.0, 1.0)

    yn = np.clip((y - (cy - hh)) / (2.0 * hh), 0.0, 1.0)
    t1 = np.clip(yn / 0.48, 0.0, 1.0)[:, :, None]
    t2 = np.clip((yn - 0.48) / 0.52, 0.0, 1.0)[:, :, None]
    grad = np.where(yn[:, :, None] <= 0.48, c_top * (1.0 - t1) + c_mid * t1, c_mid * (1.0 - t2) + c_bot * t2)
    fg[:, :, :3] = blend(fg[:, :, :3], grad, face_in)

    # Smooth upper specular varnish (stretches horizontally with zero seams!)
    varnish = face_in * np.clip((0.46 - yn) * 10.0, 0.0, 1.0) * (0.14 + 0.16 * (1.0 - yn / 0.46))
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), varnish)

    # Crisp top inner crescent rim highlight
    d_down = sdf_rrect(x, y, cx, cy + 3.0 * SS, hw - 2.8 * SS, hh - 2.8 * SS, r - 2.8 * SS)
    top_rim = face_in * np.clip(d_down + 0.5, 0.0, 1.0) * np.clip(1.0 - yn * 2.5, 0.0, 1.0) * 0.85
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), top_rim)

    # Signature top-left glossy jelly capsule inside 44px 9-slice corner
    g1 = sdf_segment(x, y, 22.0 * SS, 20.0 * SS, 33.0 * SS, 18.0 * SS) - 3.6 * SS
    g2 = np.hypot(x - 16.0 * SS, y - 27.0 * SS) - 2.8 * SS
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), np.clip(0.6 - g1, 0.0, 1.0) * 0.78 * face_in)
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), np.clip(0.6 - g2, 0.0, 1.0) * 0.65 * face_in)

    return downsample(composite_over(sh, fg), bw, bh)


def make_video_badge_icon(variant: str) -> Image.Image:
    """
    Studio-universal 4x supersampled AAA glossy Rewarded-Video badge icon (128x128).
    Replaces flat/blocky play icons and dark grey emoji across ALL Unity & PixiJS games:
    sleek chamfered porcelain cinema screen + glossy diagonal clapper sheen +
    3D convex jewel play triangle + concave 4-point diamond star glint.
    """
    bw, bh = 128, 128
    w, h = bw * SS, bh * SS
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) * 0.5 - 2.0 * SS, (h - 1) * 0.5 + 3.0 * SS

    # Sleek rounded 4:3 glossy cinema screen chassis
    hw, hh, r = 46.0 * SS, 35.0 * SS, 15.0 * SS
    d_lip = sdf_rrect(x, y, cx, cy + 5.2 * SS, hw, hh, r)
    d_body = sdf_rrect(x, y, cx, cy, hw, hh, r)
    a_all = np.clip(0.5 - np.minimum(d_lip, d_body), 0.0, 1.0)
    sh = soft_shadow(a_all, 0, int(5.0 * SS), 5.5 * SS, 0.28, rgb("2E1420"))

    if variant == "gold":
        c_stroke = rgb("7A3B08")
        c_lip = rgb("D8841E")
        c_top, c_bot = rgb("FFFDF7"), rgb("FDEAC6")
        c_bar_top, c_bar_bot = rgb("F7B442"), rgb("DC7E12")
        c_play_top, c_play_mid, c_play_bot = rgb("FFBF40"), rgb("F57E12"), rgb("CC4E06")
        c_play_sh = rgb("9E4A06")
        c_spark_halo = rgb("FFD452")
    else:
        c_stroke = rgb("135B3A")
        c_lip = rgb("C8D9CE")
        c_top, c_bot = rgb("FFFFFF"), rgb("EAF9F2")
        c_bar_top, c_bar_bot = rgb("4FE39B"), rgb("17AF68")
        c_play_top, c_play_mid, c_play_bot = rgb("58F2A6"), rgb("1AC974"), rgb("0C8F4E")
        c_play_sh = rgb("0A6638")
        c_spark_halo = rgb("FFE36E")

    fg = np.zeros((h, w, 4), dtype=np.float32)
    fg[:, :, :3] = c_stroke
    fg[:, :, 3] = a_all * 255.0

    # Refined thin crisp outline (2.2px, never clunky) + 3D bottom lip
    fg[:, :, :3] = blend(fg[:, :, :3], c_lip, np.clip(0.5 - (d_lip + 2.2 * SS), 0.0, 1.0))
    body_in = np.clip(0.5 - (d_body + 2.2 * SS), 0.0, 1.0)
    yn = np.clip((y - (cy - hh)) / (2.0 * hh), 0.0, 1.0)
    fg[:, :, :3] = blend(
        fg[:, :, :3],
        c_top[None, None, :] * (1.0 - yn[:, :, None]) + c_bot[None, None, :] * yn[:, :, None],
        body_in,
    )

    # Sleek top cinema clapper header strip with angled jewel sheen stripes
    bar_bottom_y = cy - hh + 17.0 * SS
    bar_mask = body_in * np.clip((bar_bottom_y - y) * 0.65, 0.0, 1.0)
    yn_bar = np.clip((y - (cy - hh)) / (17.0 * SS), 0.0, 1.0)
    bar_col = c_bar_top[None, None, :] * (1.0 - yn_bar[:, :, None]) + c_bar_bot[None, None, :] * yn_bar[:, :, None]
    fg[:, :, :3] = blend(fg[:, :, :3], bar_col, bar_mask)
    # Angled clapper stripes inside header strip
    stripe_phase = ((x - cx) + (y - (cy - hh)) * 0.72) / (19.0 * SS)
    stripe_frac = stripe_phase - np.floor(stripe_phase)
    stripe_m = bar_mask * np.clip((0.42 - np.abs(stripe_frac - 0.5)) * 12.0, 0.0, 1.0) * 0.42
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), stripe_m)
    # Hairline gloss separator below clapper bar
    sep_m = body_in * np.clip(1.4 * SS - np.abs(y - bar_bottom_y), 0.0, 1.0) * 0.25
    fg[:, :, :3] = blend(fg[:, :, :3], c_stroke, sep_m)

    # Diagonal translucent glass specular glaze over upper-left of screen
    diag = (x - cx) * 0.36 + (y - cy) * 0.93
    glaze_m = body_in * np.clip((-diag - 2.0 * SS) / (10.0 * SS), 0.0, 1.0) * 0.22
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), glaze_m)

    # Crisp top inner crescent rim highlight
    d_down = sdf_rrect(x, y, cx, cy + 2.8 * SS, hw - 2.2 * SS, hh - 2.2 * SS, r - 2.2 * SS)
    top_rim = body_in * np.clip(d_down + 0.5, 0.0, 1.0) * np.clip(1.0 - yn * 2.8, 0.0, 1.0) * 0.68
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), top_rim)

    # Centered plump 3D rounded Play jewel (shifted smoothly below clapper bar)
    py_c = cy + 7.5 * SS
    px_c = cx + 2.5 * SS
    d_tri = sdf_triangle_right(
        x, y,
        px_c - 12.5 * SS, py_c - 13.0 * SS,
        px_c + 14.0 * SS, py_c,
        px_c - 12.5 * SS, py_c + 13.0 * SS,
    ) - 4.4 * SS
    d_tri_sh = sdf_triangle_right(
        x, y - 3.2 * SS,
        px_c - 12.5 * SS, py_c - 13.0 * SS,
        px_c + 14.0 * SS, py_c,
        px_c - 12.5 * SS, py_c + 13.0 * SS,
    ) - 4.4 * SS

    # Soft contact drop-shadow under play jewel
    fg[:, :, :3] = blend(fg[:, :, :3], c_play_sh, np.clip(1.5 - d_tri_sh / (2.0 * SS), 0.0, 1.0) * 0.30 * body_in)

    # Sculpted 3-stop jewel fill with soft inner specular highlight (no ugly heavy dark stroke!)
    tri_in = np.clip(0.5 - d_tri, 0.0, 1.0) * body_in
    tyn = np.clip((y - (py_c - 16.0 * SS)) / (32.0 * SS), 0.0, 1.0)
    t1 = np.clip(tyn / 0.45, 0.0, 1.0)[:, :, None]
    t2 = np.clip((tyn - 0.45) / 0.55, 0.0, 1.0)[:, :, None]
    tri_grad = np.where(
        tyn[:, :, None] <= 0.45,
        c_play_top * (1.0 - t1) + c_play_mid * t1,
        c_play_mid * (1.0 - t2) + c_play_bot * t2,
    )
    # Soft beveled rim shading around edge of play jewel
    bevel_edge = tri_in * np.clip((d_tri + 3.0 * SS) / (3.0 * SS), 0.0, 1.0) * 0.34
    fg[:, :, :3] = blend(fg[:, :, :3], tri_grad, tri_in)
    fg[:, :, :3] = blend(fg[:, :, :3], c_play_sh, bevel_edge)
    # Plump glossy upper sheen on play jewel
    tri_gloss = tri_in * np.clip((-d_tri - 1.5 * SS) / (3.0 * SS), 0.0, 1.0) * np.clip((0.46 - tyn) * 5.0, 0.0, 1.0) * 0.42
    fg[:, :, :3] = blend(fg[:, :, :3], rgb("FFFFFF"), tri_gloss)

    # True curved concave 4-point diamond star glint at top-right (ZERO chunky pixel cross!)
    sx, sy = cx + 41.0 * SS, cy - 30.0 * SS
    adx = np.abs(x - sx) / (19.0 * SS)
    ady = np.abs(y - sy) / (19.0 * SS)
    star_curve = np.power(adx + 1e-5, 0.52) + np.power(ady + 1e-5, 0.52)
    halo_m = np.clip((1.18 - star_curve) * 2.2, 0.0, 1.0) * 0.88
    core_m = np.clip((0.76 - star_curve) * 4.2, 0.0, 1.0)

    out = composite_over(sh, fg)
    halo_layer = np.zeros_like(out)
    halo_layer[:, :, :3] = c_spark_halo[None, None, :]
    halo_layer[:, :, 3] = halo_m * 255.0
    out = composite_over(out, halo_layer)

    core_layer = np.zeros_like(out)
    core_layer[:, :, :3] = rgb("FFFFFF")[None, None, :]
    core_layer[:, :, 3] = core_m * 255.0
    out = composite_over(out, core_layer)

    return downsample(out, bw, bh)


def main() -> None:
    ap = argparse.ArgumentParser(description="Render studio-universal 4x Rewarded Video Ad Button & Icon kit.")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="Output directory")
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    assets: dict[str, Image.Image] = {
        "icon_ad_video_white": make_video_badge_icon("white"),
        "icon_ad_video_gold": make_video_badge_icon("gold"),
    }
    for name, pal in BUTTON_PALETTES.items():
        assets[name] = make_3d_button(pal)

    total = 0
    for name, im in assets.items():
        p = out_dir / f"{name}.png"
        im.save(p, format="PNG", optimize=True)
        sz = p.stat().st_size
        total += sz
        print(f"Saved {p.name} ({im.size[0]}x{im.size[1]}): {sz} bytes")
    print(f"Total Ad Button Kit: {len(assets)} files, {total / 1024:.1f} KB -> {out_dir}")


if __name__ == "__main__":
    main()
