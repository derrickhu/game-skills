#!/usr/bin/env python3
"""
Generic Real-Gameplay Promo Asset Renderer (Engine- & Project-Agnostic, Python 3.9+ stdlib).

Renders storefront covers, vertical/horizontal promo posters, 5:4 share cards,
video intro/outro/caption/stage graphics, or any custom HTML template via
Headless Chrome + ffmpeg Lanczos supersampling + optimal-Huffman binary-search
KB-bounded JPEG compression.

Zero Pillow dependency. Zero hardcoded project names, paths, or palettes.

Usage:
  python3 render_promo_assets.py promo_manifest.json --out-dir ./out
"""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_THEME: dict[str, str] = {
    "bg_top": "#4c130a",
    "bg_mid": "#8c2612",
    "bg_bot": "#1f0806",
    "accent_glow": "rgba(255, 196, 92, 0.42)",
    "pill_bg": "rgba(130, 24, 10, 0.90)",
    "pill_border": "#ffd875",
    "pill_text": "#fff6d6",
    "stroke_color": "#3a1406",
    "title_grad_top": "#ffffff",
    "title_grad_mid": "#fff1b0",
    "title_grad_bot": "#f0941d",
    "border_color": "rgba(255, 224, 146, 0.36)",
    "bezel_light": "#ffe291",
    "bezel_mid": "#c88d32",
    "bezel_dark": "#6e4514",
    "cta_top": "#ffe46b",
    "cta_bot": "#f29912",
    "cta_text": "#4a1604",
}

FONT_SEARCH_CANDIDATES: dict[str, list[str]] = {
    "serif_black": [
        "NotoSerifCJKsc-Black.otf",
        "SourceHanSerifCN-Heavy.otf",
        "NotoSerifSC-Black.otf",
        "NotoSerifCJKsc-Bold.otf",
    ],
    "sans_black": [
        "NotoSansCJKsc-Black.otf",
        "SourceHanSansCN-Heavy.otf",
        "NotoSansSC-Black.otf",
        "NotoSansCJKsc-Bold.otf",
    ],
    "sans_bold": [
        "NotoSansCJKsc-Bold.otf",
        "SourceHanSansCN-Bold.otf",
        "NotoSansSC-Bold.otf",
    ],
}


def find_chrome(override: str | None = None) -> str:
    candidates = [
        override,
        os.environ.get("CHROME_BIN"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError(
        "Headless Chrome/Chromium not found. Pass --chrome or set CHROME_BIN."
    )


def find_ffmpeg(override: str | None = None) -> str:
    candidates = [
        override,
        os.environ.get("FFMPEG_BIN"),
        shutil.which("ffmpeg"),
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError("ffmpeg not found. Pass --ffmpeg or install ffmpeg.")


def resolve_path(raw: str | None, base_dir: Path) -> Path | None:
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (base_dir / p).resolve()
    return p


def file_uri(p: Path | None) -> str:
    if p is None:
        return ""
    return p.resolve().as_uri()


def discover_font_file(filenames: list[str]) -> Path | None:
    search_dirs = [
        Path.home() / "Library" / "Fonts",
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
        Path("/usr/share/fonts"),
        Path.home() / ".local" / "share" / "fonts",
    ]
    for d in search_dirs:
        if not d.is_dir():
            continue
        for fname in filenames:
            direct = d / fname
            if direct.is_file():
                return direct
    return None


def build_fonts_css(fonts_cfg: dict[str, str], base_dir: Path) -> str:
    rules: list[str] = []
    mapping = [
        ("PromoDisplay", "display", "serif_black", 900),
        ("PromoSansBlack", "sans_black", "sans_black", 900),
        ("PromoSansBold", "sans_bold", "sans_bold", 700),
    ]
    for family, cfg_key, auto_key, weight in mapping:
        fp: Path | None = None
        if cfg_key in fonts_cfg and fonts_cfg[cfg_key]:
            fp = resolve_path(fonts_cfg[cfg_key], base_dir)
        if fp is None or not fp.is_file():
            fp = discover_font_file(FONT_SEARCH_CANDIDATES[auto_key])
        if fp and fp.is_file():
            rules.append(
                f"@font-face {{ font-family: '{family}'; src: url('{file_uri(fp)}'); font-weight: {weight}; }}"
            )
    return "\n".join(rules)


def merge_theme(global_theme: dict[str, str], item_theme: dict[str, str] | None) -> dict[str, str]:
    merged = dict(DEFAULT_THEME)
    merged.update(global_theme or {})
    if item_theme:
        merged.update(item_theme)
    return merged


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def headline_lines_html(lines: list[str] | str) -> str:
    if isinstance(lines, str):
        line_list = [x for x in lines.split("\n") if x]
    else:
        line_list = [str(x) for x in lines if x]
    out = []
    for ln in line_list:
        s = esc(ln)
        out.append(
            f'<span class="hl-line"><span class="hl-stroke">{s}</span><span class="hl-fill">{s}</span></span>'
        )
    return "\n".join(out)


def render_html_to_png(
    *,
    chrome: str,
    ffmpeg: str,
    html_content: str,
    out_png: Path,
    canvas_w: int,
    canvas_h: int,
    target_w: int,
    target_h: int,
    supersample: float,
    transparent: bool,
    work_dir: Path,
    tag: str,
) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    html_path = work_dir / f"_tpl_{tag}.html"
    raw_png = work_dir / f"_raw_{tag}.png"
    profile_dir = work_dir / "chrome_profile"
    html_path.write_text(html_content, encoding="utf-8")

    # macOS Chrome enforces a minimum headless window height; always open >= 900x600 and crop exact canvas.
    win_w = max(canvas_w + 40, 900)
    win_h = max(canvas_h + 40, 600)
    crop_w = round(canvas_w * supersample)
    crop_h = round(canvas_h * supersample)

    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={profile_dir}",
        "--allow-file-access-from-files",
        "--hide-scrollbars",
        f"--force-device-scale-factor={supersample}",
        f"--window-size={win_w},{win_h}",
        "--virtual-time-budget=4000",
    ]
    if transparent:
        cmd.append("--default-background-color=00000000")
    cmd += [f"--screenshot={raw_png}", file_uri(html_path)]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not raw_png.exists():
        raise RuntimeError(f"Chrome render failed for {tag}:\n{res.stderr}")

    vf_parts = [f"crop={crop_w}:{crop_h}:0:0"]
    if crop_w != target_w or crop_h != target_h:
        vf_parts.append(f"scale={target_w}:{target_h}:flags=lanczos")
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(raw_png), "-vf", ",".join(vf_parts), str(out_png)],
        check=True,
    )


def compress_jpg_under_kb(
    ffmpeg: str, src_png: Path, dst_jpg: Path, max_kb: float | None
) -> tuple[int, float]:
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)

    def encode_at(q: float, out_path: Path) -> int:
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-i",
                str(src_png),
                "-map_metadata",
                "-1",
                "-q:v",
                f"{q:.2f}",
                "-huffman",
                "optimal",
                "-pix_fmt",
                "yuvj420p",
                str(out_path),
            ],
            check=True,
        )
        return out_path.stat().st_size

    if max_kb is None or max_kb <= 0:
        sz = encode_at(2.0, dst_jpg)
        return sz, 2.0

    limit_bytes = int(max_kb * 1024)
    # Try high quality first
    sz = encode_at(1.8, dst_jpg)
    if sz <= limit_bytes:
        return sz, 1.8

    # Binary search highest visual quality (lowest q) that strictly fits <= limit_bytes
    lo, hi = 1.8, 30.0
    best_q = hi
    best_bytes = encode_at(hi, dst_jpg)
    if best_bytes > limit_bytes:
        return best_bytes, hi

    tmp_probe = dst_jpg.with_suffix(".probe.jpg")
    try:
        for _ in range(10):
            mid = (lo + hi) / 2.0
            mid_sz = encode_at(mid, tmp_probe)
            if mid_sz <= limit_bytes:
                best_q = mid
                best_bytes = mid_sz
                shutil.copy2(tmp_probe, dst_jpg)
                hi = mid
            else:
                lo = mid
    finally:
        if tmp_probe.exists():
            tmp_probe.unlink()
    return best_bytes, best_q


# ==============================================================================
# Built-in Pluggable HTML/CSS Layout Templates (100% Data-Driven)
# ==============================================================================


def tpl_clean_cover(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    w = int(item.get("width", 650))
    h = int(item.get("height", 250))
    bg_art = resolve_path(item.get("bg_image"), base_dir)
    bg_shot = resolve_path(item.get("gameplay_shot"), base_dir)
    bg_shot_style = item.get("gameplay_shot_style", "")
    # Zero text, zero logo, zero black mask; subjects placed center-to-right to clear left safe zone
    subjects_html = []
    for idx, subj in enumerate(item.get("subjects") or []):
        sp = resolve_path(subj.get("image"), base_dir)
        if not sp:
            continue
        style = (
            f"position:absolute;"
            f"left:{subj.get('left', 320)}px;"
            f"bottom:{subj.get('bottom', -8)}px;"
            f"width:{subj.get('width', 180)}px;"
            f"z-index:{subj.get('z', 10 + idx)};"
        )
        if subj.get("flip_x"):
            style += "transform:scaleX(-1);"
        subjects_html.append(
            f'<img src="{file_uri(sp)}" style="{style}filter:drop-shadow(0 8px 14px rgba(0,0,0,0.52));" />'
        )
    bg_layer = (
        f'<img class="bg-art" src="{file_uri(bg_art)}" />'
        if bg_art
        else ""
    )
    shot_layer = (
        f'<img class="bg-shot" src="{file_uri(bg_shot)}" style="{esc(bg_shot_style)}" />'
        if bg_shot
        else ""
    )
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:#000;}}
    .cover{{position:relative;width:{w}px;height:{h}px;overflow:hidden;
      background:linear-gradient(115deg,{theme['bg_top']} 0%,{theme['bg_mid']} 55%,{theme['bg_bot']} 100%);}}
    .bg-art{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0.45;filter:saturate(1.2);}}
    .bg-shot{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;}}
    .glow{{position:absolute;right:40px;top:-80px;width:440px;height:440px;
      background:radial-gradient(circle,{theme['accent_glow']} 0%,rgba(0,0,0,0) 68%);z-index:4;}}
    .rays{{position:absolute;right:20px;top:-110px;width:520px;height:520px;
      background:repeating-conic-gradient(from 0deg,rgba(255,240,180,0.10) 0deg 9deg,rgba(255,240,180,0) 9deg 22deg);
      -webkit-mask-image:radial-gradient(circle,rgba(0,0,0,0.9),rgba(0,0,0,0) 68%);z-index:5;}}
    </style></head><body><div class="cover">
      {bg_layer}{shot_layer}<div class="glow"></div><div class="rays"></div>
      {"".join(subjects_html)}
    </div></body></html>"""
    return html_str, w, h


def tpl_vertical_poster(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    # Native 1080x1920 design grid, Lanczos scaled to item.width x item.height (e.g. 720x1280)
    cw, ch = 1080, 1920
    logo = resolve_path(item.get("logo"), base_dir)
    bg_art = resolve_path(item.get("bg_image"), base_dir)
    main_shot = resolve_path(item.get("main_shot"), base_dir)
    inset_shot = resolve_path(item.get("inset_shot"), base_dir)
    hero_l = resolve_path(item.get("hero_left"), base_dir)
    hero_r = resolve_path(item.get("hero_right"), base_dir)

    show_logo = bool(logo and item.get("show_logo", False))
    header_top = "32px" if show_logo else "46px"
    hl_size = f"{int(item.get('headline_size', 92 if show_logo else 90))}px"
    phone_top = "518px" if show_logo else "478px"
    phone_h = "1314px" if show_logo else "1352px"

    logo_html = f'<div class="logo-wrap"><img class="game-logo" src="{file_uri(logo)}" /></div>' if show_logo else ""
    pill_text = item.get("pill", "")
    pill_html = (
        f'<div class="pill"><span class="dot"></span><span>{esc(pill_text)}</span><span class="dot"></span></div>'
        if pill_text
        else ""
    )
    subtitle_text = item.get("subtitle", "")
    sub_html = f'<div class="subtitle">{esc(subtitle_text)}</div>' if subtitle_text else ""
    badge_text = item.get("corner_badge", "")
    badge_html = f'<div class="corner-badge">{esc(badge_text)}</div>' if badge_text else ""
    inset_html = ""
    if inset_shot:
        inset_html = f"""
        <div class="inset-card">
          <div class="inset-inner"><img src="{file_uri(inset_shot)}" style="{esc(item.get('inset_shot_style',''))}" /></div>
          <div class="inset-tag">{esc(item.get('inset_label',''))}</div>
        </div>"""
    hero_l_html = f'<img class="pop-hero pop-left" src="{file_uri(hero_l)}" />' if hero_l else ""
    flip_cls = "flip-x" if item.get("hero_right_flip") else ""
    hero_r_html = f'<img class="pop-hero pop-right {flip_cls}" src="{file_uri(hero_r)}" />' if hero_r else ""
    bg_html = f'<img class="bg-art" src="{file_uri(bg_art)}" />' if bg_art else ""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:1120px;height:1960px;overflow:hidden;background:#000;}}
    .poster{{position:relative;width:{cw}px;height:{ch}px;overflow:hidden;
      background:linear-gradient(180deg,{theme['bg_top']} 0%,{theme['bg_mid']} 48%,{theme['bg_bot']} 100%);
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .bg-art{{position:absolute;inset:-30px;width:1140px;height:1980px;object-fit:cover;opacity:0.24;filter:blur(10px) saturate(1.25);}}
    .bg-glow{{position:absolute;left:50%;top:340px;transform:translateX(-50%);width:1180px;height:1180px;
      background:radial-gradient(circle,{theme['accent_glow']} 0%,rgba(0,0,0,0) 68%);}}
    .rays{{position:absolute;left:50%;top:380px;transform:translateX(-50%);width:1400px;height:1400px;
      background:repeating-conic-gradient(from 0deg,rgba(255,236,175,0.08) 0deg 8deg,rgba(255,236,175,0) 8deg 20deg);
      -webkit-mask-image:radial-gradient(circle,rgba(0,0,0,0.9) 0%,rgba(0,0,0,0) 68%);}}
    .frame-border{{position:absolute;inset:22px;border:2px solid {theme['border_color']};border-radius:26px;pointer-events:none;z-index:25;}}
    .header{{position:absolute;left:0;right:0;top:{header_top};display:flex;flex-direction:column;align-items:center;text-align:center;z-index:12;}}
    .logo-wrap{{margin-bottom:10px;}}
    .game-logo{{width:420px;height:auto;filter:drop-shadow(0 8px 14px rgba(15,8,4,0.55));}}
    .pill{{display:inline-flex;align-items:center;gap:12px;padding:9px 32px;border-radius:999px;
      background:{theme['pill_bg']};border:2px solid {theme['pill_border']};color:{theme['pill_text']};
      font-size:28px;font-weight:700;letter-spacing:3px;box-shadow:0 6px 18px rgba(0,0,0,0.35);margin-bottom:16px;}}
    .pill .dot{{width:9px;height:9px;background:{theme['pill_border']};transform:rotate(45deg);display:inline-block;}}
    .headline{{font-family:'PromoDisplay','Songti SC',serif;font-size:{hl_size};line-height:1.12;letter-spacing:4px;font-weight:900;}}
    .hl-line{{position:relative;display:block;}}
    .hl-stroke{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:15px {theme['stroke_color']};text-shadow:0 10px 18px rgba(12,4,2,0.72);z-index:1;}}
    .hl-fill{{position:relative;background:linear-gradient(180deg,{theme['title_grad_top']} 0%,{theme['title_grad_mid']} 38%,{theme['title_grad_bot']} 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;z-index:2;}}
    .subtitle{{margin-top:14px;font-size:32px;font-weight:700;color:#fff7e4;letter-spacing:2px;
      text-shadow:0 3px 10px rgba(0,0,0,0.65);padding:8px 28px;background:rgba(14,10,8,0.38);
      border-radius:12px;border:1px solid {theme['border_color']};}}
    .phone-wrap{{position:absolute;left:50%;top:{phone_top};transform:translateX(-50%);height:{phone_h};aspect-ratio:9/16;z-index:10;}}
    .phone-glow{{position:absolute;inset:-18px;border-radius:56px;background:linear-gradient(135deg,rgba(255,225,130,0.48),rgba(255,145,50,0.22),rgba(255,232,160,0.48));filter:blur(22px);z-index:1;}}
    .phone-bezel{{position:relative;width:100%;height:100%;padding:14px;border-radius:46px;
      background:linear-gradient(155deg,{theme['bezel_light']} 0%,{theme['bezel_mid']} 34%,{theme['bezel_dark']} 68%,{theme['bezel_light']} 100%);
      box-shadow:0 26px 56px rgba(0,0,0,0.65),inset 0 2px 3px rgba(255,255,255,0.65);z-index:2;}}
    .phone-screen{{width:100%;height:100%;border-radius:34px;overflow:hidden;background:#141923;border:3px solid #1e140b;position:relative;}}
    .phone-screen img{{width:100%;height:100%;object-fit:cover;display:block;}}
    .inset-card{{position:absolute;right:34px;top:720px;width:312px;padding:9px;border-radius:24px;
      background:linear-gradient(150deg,{theme['bezel_light']},{theme['bezel_mid']});box-shadow:0 16px 36px rgba(0,0,0,0.58);transform:rotate(3deg);z-index:16;}}
    .inset-inner{{width:100%;height:278px;border-radius:17px;overflow:hidden;border:2px solid #2b180b;background:#1a1f28;}}
    .inset-inner img{{width:100%;height:100%;object-fit:cover;display:block;}}
    .inset-tag{{margin-top:7px;text-align:center;font-size:24px;font-weight:900;color:#3a1604;letter-spacing:1.5px;}}
    .corner-badge{{position:absolute;left:62px;top:486px;padding:10px 26px;border-radius:16px;
      background:linear-gradient(135deg,#e53924 0%,#b51810 100%);border:3px solid #ffe08a;color:#fff9e0;
      font-size:28px;font-weight:900;letter-spacing:2px;box-shadow:0 10px 24px rgba(0,0,0,0.5);transform:rotate(-6deg);z-index:18;}}
    .pop-hero{{position:absolute;bottom:24px;z-index:18;filter:drop-shadow(0 12px 18px rgba(10,5,2,0.65));}}
    .pop-left{{left:-16px;width:298px;}}
    .pop-right{{right:-16px;width:298px;}}
    .flip-x{{transform:scaleX(-1);}}
    .bot-anchor{{position:absolute;left:0;right:0;bottom:0;height:140px;background:linear-gradient(180deg,rgba(16,10,8,0) 0%,rgba(16,10,8,0.62) 100%);z-index:14;}}
    </style></head><body><div class="poster">
      {bg_html}<div class="bg-glow"></div><div class="rays"></div><div class="frame-border"></div>
      <div class="header">{logo_html}{pill_html}<div class="headline">{headline_lines_html(item.get('headline', []))}</div>{sub_html}</div>
      <div class="phone-wrap"><div class="phone-glow"></div><div class="phone-bezel"><div class="phone-screen">
        <img src="{file_uri(main_shot)}" style="{esc(item.get('main_shot_style',''))}" />
      </div></div></div>
      {badge_html}{inset_html}<div class="bot-anchor"></div>{hero_l_html}{hero_r_html}
    </div></body></html>"""
    return html_str, cw, ch


def tpl_horizontal_poster(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    # Native 1920x1080 design grid, Lanczos scaled to item.width x item.height (e.g. 1280x720)
    cw, ch = 1920, 1080
    layout = item.get("layout", "dual_phone")  # dual_phone (portrait games) or single_wide (landscape games)
    logo = resolve_path(item.get("logo"), base_dir)
    bg_art = resolve_path(item.get("bg_image"), base_dir)
    show_logo = bool(logo and item.get("show_logo", False))
    hero_a = resolve_path(item.get("hero_a"), base_dir)
    hero_b = resolve_path(item.get("hero_b"), base_dir)

    chips = item.get("chips") or []
    chips_html = "".join(f'<span class="chip"><span class="chip-gem"></span>{esc(c)}</span>' for c in chips)
    logo_html = f'<img class="game-logo" src="{file_uri(logo)}" />' if show_logo else ""
    pill_text = item.get("pill", "")
    pill_html = (
        f'<div class="pill"><span class="dot"></span><span>{esc(pill_text)}</span><span class="dot"></span></div>'
        if pill_text
        else ""
    )
    sub_html = f'<div class="subtitle">{esc(item.get("subtitle",""))}</div>' if item.get("subtitle") else ""
    bg_html = f'<img class="bg-art" src="{file_uri(bg_art)}" />' if bg_art else ""

    left_top = "40px" if show_logo else "68px"
    hl_size = "96px" if show_logo else "106px"
    hero_a_w = "290px" if show_logo else "342px"
    hero_b_w = "286px" if show_logo else "332px"
    hero_b_left = "286px" if show_logo else "318px"
    flip_cls = "flip-x" if item.get("hero_b_flip") else ""
    heroes_html = ""
    if hero_a or hero_b:
        ha = f'<img class="hero-a" src="{file_uri(hero_a)}" />' if hero_a else ""
        hb = f'<img class="hero-b {flip_cls}" src="{file_uri(hero_b)}" />' if hero_b else ""
        heroes_html = f'<div class="hero-duo">{ha}{hb}</div>'

    if layout == "single_wide":
        ms = resolve_path(item.get("main_shot") or item.get("primary_shot"), base_dir)
        stage_html = f"""
        <div class="wide-stage">
          <div class="wide-card"><div class="phone-screen">
            <img src="{file_uri(ms)}" style="{esc(item.get('main_shot_style',''))}" />
          </div></div>
        </div>"""
    else:
        ps = resolve_path(item.get("primary_shot"), base_dir)
        ss = resolve_path(item.get("secondary_shot") or item.get("primary_shot"), base_dir)
        stage_html = f"""
        <div class="phones-stage">
          <div class="phone-card phone-secondary"><div class="phone-screen">
            <img src="{file_uri(ss)}" style="{esc(item.get('secondary_shot_style',''))}" />
          </div></div>
          <div class="phone-card phone-primary"><div class="phone-screen">
            <img src="{file_uri(ps)}" style="{esc(item.get('primary_shot_style',''))}" />
          </div></div>
        </div>"""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:1960px;height:1120px;overflow:hidden;background:#000;}}
    .poster{{position:relative;width:{cw}px;height:{ch}px;overflow:hidden;
      background:linear-gradient(125deg,{theme['bg_top']} 0%,{theme['bg_mid']} 52%,{theme['bg_bot']} 100%);
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .bg-art{{position:absolute;inset:-30px;width:1980px;height:1140px;object-fit:cover;opacity:0.22;filter:blur(10px) saturate(1.25);}}
    .bg-glow{{position:absolute;right:120px;top:-120px;width:1260px;height:1260px;background:radial-gradient(circle,{theme['accent_glow']} 0%,rgba(0,0,0,0) 68%);}}
    .rays{{position:absolute;right:60px;top:-160px;width:1400px;height:1400px;
      background:repeating-conic-gradient(from 0deg,rgba(255,236,175,0.08) 0deg 8deg,rgba(255,236,175,0) 8deg 20deg);
      -webkit-mask-image:radial-gradient(circle,rgba(0,0,0,0.9) 0%,rgba(0,0,0,0) 68%);}}
    .frame-border{{position:absolute;inset:22px;border:2px solid {theme['border_color']};border-radius:26px;pointer-events:none;z-index:25;}}
    .left-col{{position:absolute;left:78px;top:{left_top};width:820px;z-index:14;display:flex;flex-direction:column;align-items:flex-start;}}
    .game-logo{{width:310px;height:auto;margin-bottom:10px;filter:drop-shadow(0 8px 14px rgba(15,8,4,0.55));}}
    .pill{{display:inline-flex;align-items:center;gap:10px;padding:9px 26px;border-radius:999px;
      background:{theme['pill_bg']};border:2px solid {theme['pill_border']};color:{theme['pill_text']};
      font-size:26px;font-weight:700;letter-spacing:3px;box-shadow:0 6px 18px rgba(0,0,0,0.35);margin-bottom:16px;}}
    .pill .dot{{width:9px;height:9px;background:{theme['pill_border']};transform:rotate(45deg);display:inline-block;}}
    .headline{{font-family:'PromoDisplay','Songti SC',serif;font-size:{hl_size};line-height:1.12;letter-spacing:4px;font-weight:900;}}
    .hl-line{{position:relative;display:block;}}
    .hl-stroke{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:15px {theme['stroke_color']};text-shadow:0 10px 18px rgba(12,4,2,0.72);z-index:1;}}
    .hl-fill{{position:relative;background:linear-gradient(180deg,{theme['title_grad_top']} 0%,{theme['title_grad_mid']} 38%,{theme['title_grad_bot']} 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;z-index:2;}}
    .subtitle{{margin-top:16px;font-size:31px;font-weight:700;color:#fff7e4;letter-spacing:2px;text-shadow:0 3px 10px rgba(0,0,0,0.6);}}
    .chips{{margin-top:20px;display:flex;gap:15px;flex-wrap:wrap;}}
    .chip{{display:inline-flex;align-items:center;gap:10px;padding:10px 22px;border-radius:14px;
      background:rgba(18,12,8,0.56);border:2px solid rgba(255,218,130,0.56);color:#ffeeb8;font-size:25px;font-weight:700;letter-spacing:1.5px;}}
    .chip-gem{{width:9px;height:9px;background:linear-gradient(135deg,#fff2a8,#f59c24);transform:rotate(45deg);display:inline-block;}}
    .hero-duo{{position:absolute;left:68px;bottom:22px;width:740px;height:410px;z-index:16;pointer-events:none;}}
    .hero-a{{position:absolute;left:10px;bottom:0;width:{hero_a_w};filter:drop-shadow(0 12px 18px rgba(10,5,2,0.62));z-index:2;}}
    .hero-b{{position:absolute;left:{hero_b_left};bottom:0;width:{hero_b_w};filter:drop-shadow(0 12px 18px rgba(10,5,2,0.62));z-index:1;}}
    .flip-x{{transform:scaleX(-1);}}
    .phones-stage{{position:absolute;right:62px;top:48px;width:984px;height:984px;z-index:12;}}
    .phone-card{{position:absolute;aspect-ratio:9/16;padding:12px;border-radius:40px;
      background:linear-gradient(155deg,{theme['bezel_light']} 0%,{theme['bezel_mid']} 34%,{theme['bezel_dark']} 68%,{theme['bezel_light']} 100%);
      box-shadow:0 26px 56px rgba(0,0,0,0.66),inset 0 2px 3px rgba(255,255,255,0.62);}}
    .phone-secondary{{right:6px;top:56px;height:868px;transform:rotate(3.6deg);z-index:1;filter:brightness(0.97);}}
    .phone-primary{{left:10px;top:12px;height:956px;transform:rotate(-2.2deg);z-index:3;}}
    .wide-stage{{position:absolute;right:64px;top:150px;width:980px;height:660px;z-index:12;}}
    .wide-card{{width:100%;height:100%;padding:14px;border-radius:32px;
      background:linear-gradient(155deg,{theme['bezel_light']},{theme['bezel_mid']} 38%,{theme['bezel_dark']} 72%,{theme['bezel_light']});
      box-shadow:0 26px 56px rgba(0,0,0,0.66);transform:rotate(-1.2deg);}}
    .phone-screen{{width:100%;height:100%;border-radius:26px;overflow:hidden;background:#141923;border:3px solid #1e140b;}}
    .phone-screen img{{width:100%;height:100%;object-fit:cover;display:block;}}
    </style></head><body><div class="poster">
      {bg_html}<div class="bg-glow"></div><div class="rays"></div><div class="frame-border"></div>
      <div class="left-col">{logo_html}{pill_html}<div class="headline">{headline_lines_html(item.get('headline', []))}</div>{sub_html}<div class="chips">{chips_html}</div></div>
      {heroes_html}{stage_html}
    </div></body></html>"""
    return html_str, cw, ch


def tpl_share_card(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    w = int(item.get("width", 500))
    h = int(item.get("height", 400))
    variant = item.get("variant", "bottom_left")
    bg_shot = resolve_path(item.get("bg_shot"), base_dir)
    hero_l = resolve_path(item.get("hero_left"), base_dir)
    hero_r = resolve_path(item.get("hero_right"), base_dir)
    tag = item.get("tag", "")
    cta = item.get("cta", "")
    flip_cls = "flip-x" if item.get("hero_right_flip") else ""

    hl_html = headline_lines_html(item.get("headline", []))
    hero_l_html = f'<img class="hero-l" src="{file_uri(hero_l)}" />' if hero_l else ""
    hero_r_html = f'<img class="hero-r {flip_cls}" src="{file_uri(hero_r)}" />' if hero_r else ""

    if variant == "top_center":
        text_block = f'<div class="top-text">{hl_html}</div>' + (f'<div class="bot-bar">{esc(cta)}</div>' if cta else "")
        tag_html = ""
    elif variant == "bottom_center":
        tag_html = f'<div class="top-tag">{esc(tag)}</div>' if tag else ""
        text_block = f'<div class="bot-center">{hl_html}' + (f'<div class="sub-line">{esc(cta)}</div>' if cta else "") + "</div>"
    else:
        tag_html = f'<div class="sos-pill">{esc(tag)}</div>' if tag else ""
        text_block = f'<div class="bot-left">{hl_html}' + (f'<div class="cta-pill">{esc(cta)}</div>' if cta else "") + "</div>"

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:#000;}}
    .card{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{theme['bg_bot']};
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .bg-shot{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(1.14) contrast(1.05);}}
    .scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(18,10,8,0.45) 0%,rgba(18,10,8,0.06) 38%,rgba(18,10,8,0.12) 58%,rgba(16,6,4,0.90) 100%);}}
    .border{{position:absolute;inset:8px;border:3px solid {theme['pill_border']};border-radius:14px;pointer-events:none;z-index:15;opacity:0.85;}}
    .sos-pill{{position:absolute;left:18px;top:16px;padding:6px 16px;border-radius:999px;background:{theme['pill_bg']};
      border:2px solid {theme['pill_border']};color:{theme['pill_text']};font-size:18px;font-weight:900;letter-spacing:1.5px;z-index:12;}}
    .top-tag{{position:absolute;left:50%;top:14px;transform:translateX(-50%);padding:5px 18px;border-radius:999px;
      background:{theme['pill_bg']};border:2px solid {theme['pill_border']};color:{theme['pill_text']};font-size:17px;font-weight:900;white-space:nowrap;z-index:12;}}
    .top-text{{position:absolute;left:0;right:0;top:18px;text-align:center;z-index:12;}}
    .bot-left{{position:absolute;left:20px;bottom:20px;width:320px;z-index:13;}}
    .bot-center{{position:absolute;left:0;right:0;bottom:16px;text-align:center;z-index:13;}}
    .hl-line{{font-family:'PromoDisplay','Songti SC',serif;font-size:{int(item.get('headline_size',42))}px;line-height:1.12;letter-spacing:2px;position:relative;display:block;}}
    .hl-stroke{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:8px {theme['stroke_color']};text-shadow:0 5px 10px rgba(0,0,0,0.75);}}
    .hl-fill{{position:relative;background:linear-gradient(180deg,{theme['title_grad_top']} 0%,{theme['title_grad_mid']} 42%,{theme['title_grad_bot']} 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
    .cta-pill{{margin-top:6px;display:inline-block;padding:4px 12px;border-radius:8px;background:{theme['pill_bg']};
      border:1.5px solid {theme['pill_border']};color:{theme['pill_text']};font-size:17px;font-weight:900;}}
    .bot-bar{{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);padding:6px 20px;border-radius:999px;
      background:linear-gradient(135deg,{theme['cta_top']},{theme['cta_bot']});border:2px solid #fff0a6;color:{theme['cta_text']};
      font-size:18px;font-weight:900;white-space:nowrap;box-shadow:0 5px 14px rgba(0,0,0,0.55);z-index:14;}}
    .sub-line{{margin-top:4px;font-size:16px;font-weight:700;color:#ffeeb8;text-shadow:0 2px 6px rgba(0,0,0,0.8);}}
    .hero-l{{position:absolute;left:-12px;bottom:0;width:160px;z-index:11;filter:drop-shadow(0 6px 10px rgba(0,0,0,0.65));}}
    .hero-r{{position:absolute;right:-10px;bottom:0;width:185px;z-index:11;filter:drop-shadow(0 6px 10px rgba(0,0,0,0.65));}}
    .flip-x{{transform:scaleX(-1);}}
    </style></head><body><div class="card">
      <img class="bg-shot" src="{file_uri(bg_shot)}" style="{esc(item.get('bg_shot_style',''))}" />
      <div class="scrim"></div><div class="border"></div>
      {tag_html}{hero_l_html}{hero_r_html}{text_block}
    </div></body></html>"""
    return html_str, w, h


def tpl_video_caption(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    w = int(item.get("width", 720))
    h = int(item.get("height", 1280))
    top_px = int(item.get("top_px", 114))
    badge = item.get("badge", "● 实机演示")
    title = item.get("title", "")
    sub = item.get("subtitle", "")
    badge_html = f'<div class="badge-live">{esc(badge)}</div>' if badge else ""
    sub_html = f'<div class="s2">{esc(sub)}</div>' if sub else ""
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:transparent;}}
    .s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:transparent;
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .badge-live{{position:absolute;right:18px;top:18px;padding:6px 14px;border-radius:10px;background:rgba(16,12,10,0.68);
      border:1.5px solid {theme['pill_border']};color:{theme['pill_text']};font-size:18px;font-weight:700;letter-spacing:1.5px;}}
    .ribbon{{position:absolute;left:50%;top:{top_px}px;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:6px;width:{int(w*0.94)}px;}}
    .box{{padding:10px 30px;border-radius:16px;background:linear-gradient(135deg,{theme['pill_bg']},{theme['bg_bot']});
      border:2.5px solid {theme['pill_border']};box-shadow:0 8px 22px rgba(0,0,0,0.58);text-align:center;}}
    .t{{font-family:'PromoDisplay','Songti SC',serif;font-size:38px;letter-spacing:2px;color:{theme['title_grad_mid']};text-shadow:0 3px 6px rgba(0,0,0,0.75);}}
    .s2{{padding:4px 18px;border-radius:999px;background:rgba(16,14,18,0.82);border:1.5px solid {theme['pill_border']};color:#ffe9a6;font-size:22px;font-weight:700;}}
    </style></head><body><div class="s">{badge_html}<div class="ribbon"><div class="box"><div class="t">{esc(title)}</div></div>{sub_html}</div></div></body></html>"""
    return html_str, w, h


def tpl_video_card(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path, is_outro: bool) -> tuple[str, int, int]:
    w = int(item.get("width", 720))
    h = int(item.get("height", 1280))
    bg = resolve_path(item.get("bg_image"), base_dir)
    logo = resolve_path(item.get("logo"), base_dir)
    bg_html = f'<img class="bg" src="{file_uri(bg)}" />' if bg else ""
    logo_html = f'<img class="logo" src="{file_uri(logo)}" />' if logo else ""

    chars_html = []
    for idx, ch in enumerate(item.get("characters") or []):
        cp = resolve_path(ch.get("image"), base_dir)
        if not cp:
            continue
        style = (
            f"position:absolute;bottom:{ch.get('bottom', 130)}px;"
            f"width:{ch.get('width', 260)}px;z-index:{ch.get('z', 8 + idx)};"
        )
        if "left" in ch:
            style += f"left:{ch['left']}px;"
        elif "right" in ch:
            style += f"right:{ch['right']}px;"
        else:
            style += "left:50%;transform:translateX(-50%);"
        if ch.get("flip_x"):
            style += "transform:scaleX(-1);"
        chars_html.append(f'<img src="{file_uri(cp)}" style="{style}filter:drop-shadow(0 10px 16px rgba(0,0,0,0.6));" />')

    if is_outro:
        cta_btn = item.get("cta_button", "立即体验 ▶")
        footer = item.get("footer", "")
        main_html = f"""
        <div class="cta-box">
          <div class="hl-outro">{headline_lines_html(item.get('headline', []))}</div>
          <div class="btn">{esc(cta_btn)}</div>
          {f'<div class="sub-foot">{esc(footer)}</div>' if footer else ''}
        </div>"""
    else:
        sub = item.get("subtitle", "")
        footer = item.get("footer", "◆ 全程游戏实机画面录制 ◆")
        main_html = f"""
        <div class="hl-wrap">
          {headline_lines_html(item.get('headline', []))}
          {f'<div class="sub">{esc(sub)}</div>' if sub else ''}
        </div>
        {f'<div class="bot">{esc(footer)}</div>' if footer else ''}"""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:#000;}}
    .s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;
      background:linear-gradient(180deg,{theme['bg_top']},{theme['bg_mid']} 50%,{theme['bg_bot']});
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .bg{{position:absolute;inset:-20px;width:{w+40}px;height:{h+40}px;object-fit:cover;opacity:0.38;filter:blur(6px) saturate(1.2);}}
    .rays{{position:absolute;left:50%;top:420px;transform:translateX(-50%);width:1080px;height:1080px;
      background:repeating-conic-gradient(from 0deg,rgba(255,240,175,0.14) 0deg 9deg,rgba(255,240,175,0) 9deg 20deg);
      -webkit-mask-image:radial-gradient(circle,rgba(0,0,0,1),rgba(0,0,0,0) 68%);}}
    .logo{{position:absolute;left:50%;top:108px;transform:translateX(-50%);width:{int(w*0.74)}px;filter:drop-shadow(0 10px 18px rgba(0,0,0,0.65));z-index:10;}}
    .hl-wrap{{position:absolute;left:0;right:0;top:330px;text-align:center;z-index:12;}}
    .hl-line{{font-family:'PromoDisplay','Songti SC',serif;font-size:{int(item.get('headline_size', 52 if is_outro else 82))}px;line-height:1.15;letter-spacing:4px;position:relative;display:block;}}
    .hl-stroke{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:{10 if is_outro else 14}px {theme['stroke_color']};text-shadow:0 10px 18px rgba(0,0,0,0.75);}}
    .hl-fill{{position:relative;background:linear-gradient(180deg,{theme['title_grad_top']} 0%,{theme['title_grad_mid']} 40%,{theme['title_grad_bot']} 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
    .sub{{margin-top:16px;display:inline-block;padding:8px 28px;border-radius:999px;background:{theme['pill_bg']};
      border:2px solid {theme['pill_border']};color:{theme['pill_text']};font-size:28px;font-weight:900;letter-spacing:2px;}}
    .bot{{position:absolute;left:0;right:0;bottom:34px;text-align:center;color:#ffebb5;font-size:24px;letter-spacing:4px;font-weight:700;z-index:12;text-shadow:0 3px 8px rgba(0,0,0,0.8);}}
    .cta-box{{position:absolute;left:0;right:0;bottom:135px;display:flex;flex-direction:column;align-items:center;gap:18px;z-index:12;text-align:center;}}
    .btn{{padding:20px 64px;border-radius:999px;background:linear-gradient(180deg,{theme['cta_top']},{theme['cta_bot']});
      border:4px solid #fff7cf;color:{theme['cta_text']};font-size:40px;font-weight:900;letter-spacing:4px;box-shadow:0 12px 28px rgba(0,0,0,0.55);}}
    .sub-foot{{color:#ffebb8;font-size:24px;letter-spacing:2px;font-weight:700;}}
    </style></head><body><div class="s">{bg_html}<div class="rays"></div>{logo_html}{"".join(chars_html)}{main_html}</div></body></html>"""
    return html_str, w, h


def tpl_video_stage_h(item: dict[str, Any], theme: dict[str, str], fonts_css: str, base_dir: Path) -> tuple[str, int, int]:
    w = int(item.get("width", 1280))
    h = int(item.get("height", 720))
    bg = resolve_path(item.get("bg_image"), base_dir)
    logo = resolve_path(item.get("logo"), base_dir)
    hero_a = resolve_path(item.get("hero_a"), base_dir)
    hero_b = resolve_path(item.get("hero_b"), base_dir)
    slot = item.get("slot") or {"x": 782, "y": 34, "w": 368, "h": 652, "bezel_pad": 14}
    pad = int(slot.get("bezel_pad", 14))
    fx, fy = int(slot["x"]) - pad, int(slot["y"]) - pad
    fw, fh = int(slot["w"]) + pad * 2, int(slot["h"]) + pad * 2

    bg_html = f'<img class="bg" src="{file_uri(bg)}" />' if bg else ""
    logo_html = f'<img class="logo" src="{file_uri(logo)}" />' if logo else ""
    pill_html = f'<div><span class="pill">{esc(item.get("pill",""))}</span></div>' if item.get("pill") else ""
    sub_html = f'<div class="sub">{esc(item.get("subtitle",""))}</div>' if item.get("subtitle") else ""
    ha_html = f'<img class="ha" src="{file_uri(hero_a)}" />' if hero_a else ""
    flip_cls = "flip-x" if item.get("hero_b_flip") else ""
    hb_html = f'<img class="hb {flip_cls}" src="{file_uri(hero_b)}" />' if hero_b else ""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:#000;}}
    .s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;
      background:linear-gradient(125deg,{theme['bg_top']},{theme['bg_mid']} 50%,{theme['bg_bot']});
      font-family:'PromoSansBold','PingFang SC','Microsoft YaHei',sans-serif;}}
    .bg{{position:absolute;inset:-20px;width:{w+40}px;height:{h+40}px;object-fit:cover;opacity:0.25;filter:blur(10px) saturate(1.25);}}
    .rays{{position:absolute;right:120px;top:-120px;width:960px;height:960px;
      background:repeating-conic-gradient(from 0deg,rgba(255,236,175,0.09) 0deg 8deg,rgba(255,236,175,0) 8deg 20deg);
      -webkit-mask-image:radial-gradient(circle,rgba(0,0,0,0.95),rgba(0,0,0,0) 68%);}}
    .border{{position:absolute;inset:14px;border:2px solid {theme['border_color']};border-radius:18px;}}
    .left{{position:absolute;left:56px;top:44px;width:{max(420, fx - 100)}px;z-index:10;}}
    .logo{{width:320px;filter:drop-shadow(0 8px 14px rgba(0,0,0,0.55));margin-bottom:10px;}}
    .pill{{display:inline-block;padding:7px 22px;border-radius:999px;background:{theme['pill_bg']};border:2px solid {theme['pill_border']};
      color:{theme['pill_text']};font-size:20px;font-weight:700;letter-spacing:2px;margin-bottom:14px;}}
    .hl-line{{font-family:'PromoDisplay','Songti SC',serif;font-size:64px;line-height:1.12;letter-spacing:3px;position:relative;display:block;}}
    .hl-stroke{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:11px {theme['stroke_color']};text-shadow:0 8px 14px rgba(0,0,0,0.7);}}
    .hl-fill{{position:relative;background:linear-gradient(180deg,{theme['title_grad_top']},{theme['title_grad_mid']} 40%,{theme['title_grad_bot']});
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
    .sub{{margin-top:12px;color:#fff4dc;font-size:23px;letter-spacing:1.5px;text-shadow:0 2px 8px rgba(0,0,0,0.65);}}
    .heroes{{position:absolute;left:46px;bottom:14px;width:540px;height:285px;z-index:10;}}
    .ha{{position:absolute;left:8px;bottom:0;width:236px;filter:drop-shadow(0 8px 12px rgba(0,0,0,0.6));z-index:2;}}
    .hb{{position:absolute;left:212px;bottom:0;width:228px;filter:drop-shadow(0 8px 12px rgba(0,0,0,0.6));z-index:1;}}
    .flip-x{{transform:scaleX(-1);}}
    .phone-frame{{position:absolute;left:{fx}px;top:{fy}px;width:{fw}px;height:{fh}px;border-radius:30px;
      background:linear-gradient(155deg,{theme['bezel_light']},{theme['bezel_mid']} 34%,{theme['bezel_dark']} 68%,{theme['bezel_light']});
      box-shadow:0 18px 40px rgba(0,0,0,0.65);}}
    .phone-slot{{position:absolute;left:{pad}px;top:{pad}px;width:{int(slot['w'])}px;height:{int(slot['h'])}px;border-radius:20px;background:#10141c;}}
    </style></head><body><div class="s">
      {bg_html}<div class="rays"></div><div class="border"></div>
      <div class="left">{logo_html}{pill_html}{headline_lines_html(item.get('headline', []))}{sub_html}</div>
      <div class="heroes">{ha_html}{hb_html}</div>
      <div class="phone-frame"><div class="phone-slot"></div></div>
    </div></body></html>"""
    return html_str, w, h


def render_item(
    item: dict[str, Any],
    *,
    global_theme: dict[str, str],
    fonts_css: str,
    base_dir: Path,
    out_dir: Path,
    work_dir: Path,
    chrome: str,
    ffmpeg: str,
) -> None:
    item_id = item["id"]
    kind = item["type"]
    theme = merge_theme(global_theme, item.get("theme"))
    out_rel = Path(item["output"])
    dst = out_rel if out_rel.is_absolute() else (out_dir / out_rel)

    transparent = bool(item.get("transparent", kind == "video_caption"))
    if kind == "clean_cover":
        html_str, cw, ch = tpl_clean_cover(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 2.0))
    elif kind == "vertical_poster":
        html_str, cw, ch = tpl_vertical_poster(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "horizontal_poster":
        html_str, cw, ch = tpl_horizontal_poster(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "share_card":
        html_str, cw, ch = tpl_share_card(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 2.0))
    elif kind == "video_caption":
        html_str, cw, ch = tpl_video_caption(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "video_intro":
        html_str, cw, ch = tpl_video_card(item, theme, fonts_css, base_dir, is_outro=False)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "video_outro":
        html_str, cw, ch = tpl_video_card(item, theme, fonts_css, base_dir, is_outro=True)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "video_stage_h":
        html_str, cw, ch = tpl_video_stage_h(item, theme, fonts_css, base_dir)
        supersample = float(item.get("supersample", 1.0))
    elif kind == "custom_html":
        hp = resolve_path(item["html_file"], base_dir)
        if not hp or not hp.is_file():
            raise FileNotFoundError(f"custom_html file not found: {item.get('html_file')}")
        html_str = hp.read_text(encoding="utf-8")
        cw = int(item.get("canvas_width", item["width"]))
        ch = int(item.get("canvas_height", item["height"]))
        supersample = float(item.get("supersample", 1.0))
    else:
        raise ValueError(f"Unknown item type: {kind}")

    target_w = int(item.get("width", cw))
    target_h = int(item.get("height", ch))
    tmp_png = work_dir / f"{item_id}.png"

    render_html_to_png(
        chrome=chrome,
        ffmpeg=ffmpeg,
        html_content=html_str,
        out_png=tmp_png,
        canvas_w=cw,
        canvas_h=ch,
        target_w=target_w,
        target_h=target_h,
        supersample=supersample,
        transparent=transparent,
        work_dir=work_dir,
        tag=item_id,
    )

    ext = dst.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        max_kb = item.get("max_kb")
        sz, q = compress_jpg_under_kb(ffmpeg, tmp_png, dst, float(max_kb) if max_kb else None)
        status = "OK" if (not max_kb or sz <= float(max_kb) * 1024) else "OVER_LIMIT"
        limit_str = f"/{max_kb}KB" if max_kb else ""
        print(f"[{status}] {item_id} -> {dst} ({target_w}x{target_h}, {sz/1024:.1f}KB{limit_str}, q={q:.2f})")
        if status != "OK":
            raise RuntimeError(f"Asset {item_id} exceeded max_kb={max_kb} KB ({sz/1024:.1f} KB)")
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_png, dst)
        sz = dst.stat().st_size
        print(f"[OK] {item_id} -> {dst} ({target_w}x{target_h}, {sz/1024:.1f}KB)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generic HTML/Chrome/ffmpeg operational promo asset renderer")
    ap.add_argument("manifest", help="Path to promo_manifest.json")
    ap.add_argument("--out-dir", help="Output root directory (overrides manifest.out_dir)")
    ap.add_argument("--base-dir", help="Base directory for resolving relative asset paths (default: manifest dir)")
    ap.add_argument("--work-dir", help="Scratch directory for intermediate HTML/PNG files")
    ap.add_argument("--only", help="Comma-separated item IDs to render")
    ap.add_argument("--chrome", help="Explicit Chrome/Chromium binary path")
    ap.add_argument("--ffmpeg", help="Explicit ffmpeg binary path")
    args = ap.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = Path(args.base_dir).expanduser().resolve() if args.base_dir else (
        resolve_path(data.get("base_dir"), manifest_path.parent) or manifest_path.parent
    )
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (
        resolve_path(data.get("out_dir"), manifest_path.parent) or (manifest_path.parent / "out")
    )

    chrome = find_chrome(args.chrome)
    ffmpeg = find_ffmpeg(args.ffmpeg)
    fonts_css = build_fonts_css(data.get("fonts") or {}, base_dir)
    global_theme = data.get("theme") or {}
    only_ids = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None

    tmp_ctx = None
    if args.work_dir:
        work_dir = Path(args.work_dir).expanduser().resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="promo_render_")
        work_dir = Path(tmp_ctx.name)

    try:
        items = data.get("items") or []
        rendered = 0
        for item in items:
            if only_ids and item.get("id") not in only_ids:
                continue
            render_item(
                item,
                global_theme=global_theme,
                fonts_css=fonts_css,
                base_dir=base_dir,
                out_dir=out_dir,
                work_dir=work_dir,
                chrome=chrome,
                ffmpeg=ffmpeg,
            )
            rendered += 1
        print(f"Done: rendered {rendered} asset(s) into {out_dir}")
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
