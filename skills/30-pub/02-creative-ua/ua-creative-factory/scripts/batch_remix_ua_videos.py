#!/usr/bin/env python3
"""
3x3 Modular UA Video Batch Factory (Engine- & Project-Agnostic, Python 3.9+ stdlib).

Batch-produces high-CTR vertical (9:16) UA ad & Video-Channels short videos by
combining modular:
  - Hooks (0-3s attention grabbers: live clip, AI MiniMax-H3 clip, or auto-rendered kinetic card)
  - Mids  (3-14s silky 30fps live gameplay clips with optional auto-rendered transparent caption banner)
  - CTAs  (14-18s closing call-to-action card)
  - Audio (BGM + optional TTS voiceover + timed SFX)

Automatically assigns deterministic `creative_id` to every output video and emits
`creative_registry.json` & `creative_registry.csv` ready for `game-analysis /api/publishing/creatives`.

Usage:
  python3 batch_remix_ua_videos.py ua_factory_manifest.json --out-dir ./out/ua_videos
"""
from __future__ import annotations

import argparse
import csv
import glob
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_THEME = {
    "bg_top": "#4c130a",
    "bg_mid": "#8c2612",
    "bg_bot": "#1a0705",
    "pill_bg": "rgba(180, 26, 14, 0.94)",
    "pill_border": "#ffe07d",
    "pill_text": "#fff8dc",
    "stroke_color": "#360c04",
    "title_top": "#ffffff",
    "title_mid": "#fff0a8",
    "title_bot": "#ff9e18",
    "cta_top": "#ffe46b",
    "cta_bot": "#f29912",
    "cta_text": "#4a1604",
}


def find_bin(name: str, override: str | None = None) -> str:
    env_key = f"{name.upper()}_BIN"
    for c in (override, os.environ.get(env_key), shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError(f"{name} not found. Install ffmpeg or pass --{name}.")


def find_chrome(override: str | None = None) -> str:
    for c in (
        override,
        os.environ.get("CHROME_BIN"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
    ):
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError("Headless Chrome/Chromium not found. Pass --chrome or set CHROME_BIN.")


def resolve_path(raw: str | None, base_dir: Path) -> Path | None:
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (base_dir / p).resolve()


def file_uri(p: Path | None) -> str:
    return p.resolve().as_uri() if p else ""


def esc(v: Any) -> str:
    return html.escape(str(v or ""), quote=True)


def run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")


def probe_duration(ffprobe: str, media: Path) -> float:
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media)],
        text=True,
    ).strip()
    return float(out)


def discover_fonts_css() -> str:
    rules = []
    candidates = [
        ("UADisplay", ["NotoSerifCJKsc-Black.otf", "SourceHanSerifCN-Heavy.otf", "NotoSansCJKsc-Black.otf"], 900),
        ("UABold", ["NotoSansCJKsc-Black.otf", "NotoSansCJKsc-Bold.otf", "SourceHanSansCN-Bold.otf"], 700),
    ]
    dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/usr/share/fonts")]
    for fam, names, wt in candidates:
        found = None
        for d in dirs:
            if not d.is_dir():
                continue
            for n in names:
                if (d / n).is_file():
                    found = d / n
                    break
            if found:
                break
        if found:
            rules.append(f"@font-face{{font-family:'{fam}';src:url('{file_uri(found)}');font-weight:{wt};}}")
    return "\n".join(rules)


def render_html_png(
    *,
    chrome: str,
    ffmpeg: str,
    html_str: str,
    out_png: Path,
    w: int,
    h: int,
    transparent: bool,
    work_dir: Path,
    tag: str,
) -> Path:
    html_file = work_dir / f"_ua_{tag}.html"
    raw_png = work_dir / f"_ua_raw_{tag}.png"
    html_file.write_text(html_str, encoding="utf-8")
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={work_dir / 'chrome_profile'}",
        "--allow-file-access-from-files",
        "--hide-scrollbars",
        f"--window-size={max(w + 40, 900)},{max(h + 40, 600)}",
        "--virtual-time-budget=3500",
    ]
    if transparent:
        cmd.append("--default-background-color=00000000")
    cmd += [f"--screenshot={raw_png}", file_uri(html_file)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not raw_png.exists():
        raise RuntimeError(f"Chrome render failed for {tag}:\n{res.stderr}")
    run([ffmpeg, "-y", "-v", "error", "-i", str(raw_png), "-vf", f"crop={w}:{h}:0:0", str(out_png)])
    return out_png


def make_overlay_png(
    *,
    chrome: str,
    ffmpeg: str,
    fonts_css: str,
    theme: dict[str, str],
    w: int,
    h: int,
    badge: str,
    headline: str,
    subline: str,
    top_px: int,
    work_dir: Path,
    tag: str,
) -> Path:
    badge_html = f'<div class="badge">{esc(badge)}</div>' if badge else ""
    sub_html = f'<div class="sub">{esc(subline)}</div>' if subline else ""
    raw_lines = [x.strip() for x in str(headline or "").split("\n") if x.strip()]
    max_len = max((len(x) for x in raw_lines), default=8)
    # Auto-fit font size to prevent orphan single-character line wraps on 720px portrait canvases
    if max_len <= 9:
        font_px = 46
    elif max_len <= 12:
        font_px = 38
    elif max_len <= 15:
        font_px = 33
    else:
        font_px = 28
    lines_html = "".join(
        f'<span class="ln"><span class="ls">{esc(x)}</span><span class="lf">{esc(x)}</span></span>'
        for x in raw_lines
    )
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:transparent;}}
    .s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:transparent;font-family:'UABold','PingFang SC',sans-serif;}}
    .wrap{{position:absolute;left:50%;top:{top_px}px;transform:translateX(-50%);width:{int(w*0.94)}px;display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center;}}
    .badge{{padding:7px 22px;border-radius:999px;background:{theme['pill_bg']};border:2.5px solid {theme['pill_border']};color:{theme['pill_text']};font-size:24px;font-weight:900;letter-spacing:2px;box-shadow:0 6px 16px rgba(0,0,0,0.55);}}
    .box{{padding:12px 24px;border-radius:20px;background:rgba(20,10,8,0.74);border:2.5px solid {theme['pill_border']};box-shadow:0 10px 26px rgba(0,0,0,0.62);}}
    .ln{{font-family:'UADisplay','Songti SC',serif;font-size:{font_px}px;line-height:1.18;letter-spacing:1.5px;white-space:nowrap;position:relative;display:block;}}
    .ls{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:8px {theme['stroke_color']};text-shadow:0 5px 10px rgba(0,0,0,0.75);}}
    .lf{{position:relative;background:linear-gradient(180deg,{theme['title_top']},{theme['title_mid']} 42%,{theme['title_bot']});-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
    .sub{{padding:6px 20px;border-radius:999px;background:rgba(16,14,18,0.86);border:1.5px solid {theme['pill_border']};color:#ffedb5;font-size:23px;font-weight:700;}}
    </style></head><body><div class="s"><div class="wrap">{badge_html}<div class="box">{lines_html}</div>{sub_html}</div></div></body></html>"""
    return render_html_png(
        chrome=chrome, ffmpeg=ffmpeg, html_str=html_str, out_png=work_dir / f"ov_{tag}.png", w=w, h=h, transparent=True, work_dir=work_dir, tag=f"ov_{tag}"
    )


def make_card_png(
    *,
    chrome: str,
    ffmpeg: str,
    fonts_css: str,
    theme: dict[str, str],
    w: int,
    h: int,
    card: dict[str, Any],
    base_dir: Path,
    work_dir: Path,
    tag: str,
    is_cta: bool,
) -> Path:
    bg = resolve_path(card.get("bg_image"), base_dir)
    logo = resolve_path(card.get("logo"), base_dir)
    hero = resolve_path(card.get("hero_image"), base_dir)
    bg_html = f'<img class="bg" src="{file_uri(bg)}" />' if bg and bg.is_file() else ""
    logo_html = f'<img class="logo" src="{file_uri(logo)}" />' if logo and logo.is_file() else ""
    hero_html = f'<img class="hero" src="{file_uri(hero)}" />' if hero and hero.is_file() else ""
    lines = card.get("headline") or []
    if isinstance(lines, str):
        lines = [x for x in lines.split("\n") if x]
    hl_html = "".join(
        f'<span class="ln"><span class="ls">{esc(x)}</span><span class="lf">{esc(x)}</span></span>' for x in lines
    )
    badge = card.get("badge", "")
    badge_html = f'<div class="badge">{esc(badge)}</div>' if badge else ""
    sub = card.get("subline", "")
    sub_html = f'<div class="sub">{esc(sub)}</div>' if sub else ""
    cta_btn = card.get("cta_button", "立即试玩 ▶") if is_cta else ""
    btn_html = f'<div class="btn">{esc(cta_btn)}</div>' if cta_btn else ""
    foot = card.get("footer", "")
    foot_html = f'<div class="foot">{esc(foot)}</div>' if foot else ""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{max(w+40,900)}px;height:{max(h+40,600)}px;overflow:hidden;background:#000;}}
    .s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:linear-gradient(180deg,{theme['bg_top']},{theme['bg_mid']} 52%,{theme['bg_bot']});font-family:'UABold','PingFang SC',sans-serif;}}
    .bg{{position:absolute;inset:-20px;width:{w+40}px;height:{h+40}px;object-fit:cover;opacity:0.42;filter:blur(5px) saturate(1.25);}}
    .rays{{position:absolute;left:50%;top:420px;transform:translateX(-50%);width:1080px;height:1080px;background:repeating-conic-gradient(from 0deg,rgba(255,240,175,0.14) 0deg 9deg,rgba(255,240,175,0) 9deg 20deg);-webkit-mask-image:radial-gradient(circle,rgba(0,0,0,1),rgba(0,0,0,0) 68%);}}
    .top{{position:absolute;left:0;right:0;top:{100 if logo_html else 170}px;display:flex;flex-direction:column;align-items:center;gap:14px;text-align:center;z-index:12;padding:0 28px;}}
    .logo{{width:{int(w*0.66)}px;filter:drop-shadow(0 10px 18px rgba(0,0,0,0.6));}}
    .badge{{padding:8px 26px;border-radius:999px;background:{theme['pill_bg']};border:2.5px solid {theme['pill_border']};color:{theme['pill_text']};font-size:28px;font-weight:900;letter-spacing:2px;}}
    .ln{{font-family:'UADisplay','Songti SC',serif;font-size:{66 if is_cta else 76}px;line-height:1.15;letter-spacing:3px;position:relative;display:block;}}
    .ls{{position:absolute;inset:0;color:transparent;-webkit-text-stroke:13px {theme['stroke_color']};text-shadow:0 8px 16px rgba(0,0,0,0.78);}}
    .lf{{position:relative;background:linear-gradient(180deg,{theme['title_top']},{theme['title_mid']} 40%,{theme['title_bot']});-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
    .sub{{padding:8px 24px;border-radius:14px;background:rgba(16,10,8,0.65);border:1.5px solid {theme['pill_border']};color:#fff4d2;font-size:26px;font-weight:700;}}
    .hero{{position:absolute;left:50%;bottom:{240 if is_cta else 110}px;transform:translateX(-50%);width:{int(w*0.52)}px;z-index:10;filter:drop-shadow(0 14px 22px rgba(0,0,0,0.65));}}
    .cta-wrap{{position:absolute;left:0;right:0;bottom:78px;display:flex;flex-direction:column;align-items:center;gap:14px;z-index:14;}}
    .btn{{padding:20px 64px;border-radius:999px;background:linear-gradient(180deg,{theme['cta_top']},{theme['cta_bot']});border:4px solid #fff7cf;color:{theme['cta_text']};font-size:40px;font-weight:900;letter-spacing:4px;box-shadow:0 12px 26px rgba(0,0,0,0.58);}}
    .foot{{color:#ffebb5;font-size:24px;font-weight:700;letter-spacing:2px;text-shadow:0 3px 8px rgba(0,0,0,0.8);}}
    </style></head><body><div class="s">{bg_html}<div class="rays"></div><div class="top">{logo_html}{badge_html}{hl_html}{sub_html}</div>{hero_html}<div class="cta-wrap">{btn_html}{foot_html}</div></body></html>"""
    return render_html_png(
        chrome=chrome, ffmpeg=ffmpeg, html_str=html_str, out_png=work_dir / f"card_{tag}.png", w=w, h=h, transparent=False, work_dir=work_dir, tag=f"card_{tag}"
    )


def make_zoom_mp4(ffmpeg: str, img: Path, out_mp4: Path, w: int, h: int, fps: int, dur: float, z0: float, z1: float) -> float:
    frames = max(2, round(dur * fps))
    dz = (z1 - z0) / max(1, frames - 1)
    vf = (
        f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase:flags=lanczos,crop={w*2}:{h*2},"
        f"zoompan=z='{z0:.4f}+({dz:.6f})*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps},"
        f"setsar=1,format=yuv420p"
    )
    run([ffmpeg, "-y", "-v", "error", "-i", str(img), "-vf", vf, "-t", f"{dur:.3f}", "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4)])
    return frames / float(fps)


def encode_media_segment(
    *,
    ffmpeg: str,
    ffprobe: str,
    seg: dict[str, Any],
    base_dir: Path,
    out_mp4: Path,
    w: int,
    h: int,
    fps: int,
    overlay_png: Path | None,
) -> float:
    top_zoom = float(seg.get("top_zoom", 1.0))
    if top_zoom > 1.0:
        sw, sh = round(w * top_zoom), round(h * top_zoom)
        scale_crop = f"scale={sw}:{sh}:flags=lanczos,crop={w}:{h}:(iw-{w})/2:0,setsar=1"
    else:
        scale_crop = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"

    if seg.get("frame_pattern"):
        pat = Path(seg["frame_pattern"]).expanduser()
        if not pat.is_absolute():
            pat = base_dir / pat
        src_fps = int(seg.get("source_fps", fps))
        glob_pat = str(pat).replace("%04d", "*").replace("%05d", "*").replace("%03d", "*").replace("%d", "*")
        avail = len(glob.glob(glob_pat))
        if avail <= 0:
            raise FileNotFoundError(f"No frames matched: {pat}")
        max_f = int(seg.get("max_frames") or round(float(seg.get("duration_sec", avail / src_fps)) * src_fps))
        use_f = min(avail, max_f)
        dur = use_f / float(src_fps)
        in_args = ["-framerate", str(src_fps), "-i", str(pat)]
        lim_args = ["-frames:v", str(round(dur * fps))]
    elif seg.get("video_file"):
        vp = resolve_path(seg["video_file"], base_dir)
        if not vp or not vp.is_file():
            raise FileNotFoundError(f"Video not found: {seg.get('video_file')}")
        st = float(seg.get("start_sec", 0.0))
        src_dur = probe_duration(ffprobe, vp)
        dur = min(float(seg["duration_sec"]), max(0.3, src_dur - st)) if seg.get("duration_sec") else max(0.3, src_dur - st)
        in_args = (["-ss", f"{st:.3f}"] if st > 0 else []) + ["-i", str(vp)]
        lim_args = ["-t", f"{dur:.3f}"]
    else:
        raise ValueError(f"Segment needs frame_pattern or video_file: {seg}")

    if overlay_png and overlay_png.is_file():
        ov_end = min(dur - 0.15, float(seg.get("overlay_duration_sec", dur)))
        fc = (
            f"[0:v]{scale_crop},fps={fps}[base];"
            f"[1:v]scale={w}:{h},format=rgba,fade=t=in:st=0.05:d=0.18:alpha=1,"
            f"fade=t=out:st={max(0.4, ov_end - 0.25):.2f}:d=0.25:alpha=1[ov];"
            f"[base][ov]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run([ffmpeg, "-y", "-v", "error", *in_args, "-loop", "1", "-t", f"{dur:.3f}", "-i", str(overlay_png), "-filter_complex", fc, "-map", "[v]", *lim_args, "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4)])
    else:
        run([ffmpeg, "-y", "-v", "error", *in_args, "-vf", f"{scale_crop},fps={fps},format=yuv420p", *lim_args, "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4)])
    return probe_duration(ffprobe, out_mp4)


def concat_xfade(ffmpeg: str, ffprobe: str, segs: list[tuple[Path, float]], xf: float, fps: int, out_mp4: Path) -> float:
    if len(segs) == 1:
        shutil.copy2(segs[0][0], out_mp4)
        return segs[0][1]
    inputs: list[str] = []
    for p, _ in segs:
        inputs += ["-i", str(p)]
    parts: list[str] = []
    cur = "[0:v]"
    cur_d = segs[0][1]
    for i in range(1, len(segs)):
        off = max(0.05, cur_d - xf)
        nxt = f"[v{i}]"
        parts.append(f"{cur}[{i}:v]xfade=transition=fade:duration={xf:.2f}:offset={off:.3f}{nxt}")
        cur = nxt
        cur_d = off + segs[i][1]
    run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(parts), "-map", cur, "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", str(out_mp4)])
    return probe_duration(ffprobe, out_mp4)


def mix_audio(ffmpeg: str, total_dur: float, bgm_cfg: dict[str, Any] | None, voice_path: Path | None, sfx_list: list[dict[str, Any]], base_dir: Path, out_m4a: Path) -> None:
    bgm_p = resolve_path(bgm_cfg.get("file") if isinstance(bgm_cfg, dict) else bgm_cfg, base_dir) if bgm_cfg else None
    if bgm_p and bgm_p.is_file():
        vol = float(bgm_cfg.get("volume", 0.45 if voice_path else 0.62)) if isinstance(bgm_cfg, dict) else 0.55
        inputs = ["-stream_loop", "-1", "-i", str(bgm_p)]
        filters = [f"[0:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=44100:channel_layouts=stereo,volume={vol:.2f},afade=t=in:st=0:d=0.2,afade=t=out:st={max(0.4,total_dur-0.8):.3f}:d=0.8[bgm]"]
    else:
        inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        filters = ["[0:a]aformat=sample_rates=44100:channel_layouts=stereo[bgm]"]

    labels = ["[bgm]"]
    idx = 1
    if voice_path and voice_path.is_file():
        inputs += ["-i", str(voice_path)]
        filters.append(f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.15[vo]")
        labels.append("[vo]")
        idx += 1

    for ev in sfx_list:
        sp = resolve_path(ev.get("file"), base_dir)
        if not sp or not sp.is_file():
            continue
        raw_ms = int(ev.get("delay_ms", 0))
        ms = int(total_dur * 1000) + raw_ms if raw_ms < 0 else raw_ms
        if ms < 0 or ms >= int(total_dur * 1000):
            continue
        inputs += ["-i", str(sp)]
        filters.append(f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={float(ev.get('volume',0.9)):.2f},adelay={ms}|{ms}[s{idx}]")
        labels.append(f"[s{idx}]")
        idx += 1

    if len(labels) == 1:
        filters.append(f"[bgm]atrim=0:{total_dur:.3f}[aout]")
    else:
        filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.92,atrim=0:{total_dur:.3f}[aout]")
    run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(out_m4a)])


def main() -> int:
    ap = argparse.ArgumentParser(description="3x3 Modular UA Video Batch Factory + Creative Gene Registry")
    ap.add_argument("manifest", help="Path to ua_factory_manifest.json")
    ap.add_argument("--out-dir", help="Output directory (overrides manifest.out_dir)")
    ap.add_argument("--base-dir", help="Base directory for relative paths")
    ap.add_argument("--limit", type=int, default=0, help="Optional max number of combinations to render")
    ap.add_argument("--chrome", help="Explicit Chrome binary path")
    ap.add_argument("--ffmpeg", help="Explicit ffmpeg binary path")
    ap.add_argument("--ffprobe", help="Explicit ffprobe binary path")
    args = ap.parse_args()

    mpath = Path(args.manifest).expanduser().resolve()
    data = json.loads(mpath.read_text(encoding="utf-8"))
    base_dir = Path(args.base_dir).expanduser().resolve() if args.base_dir else (resolve_path(data.get("base_dir"), mpath.parent) or mpath.parent)
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (resolve_path(data.get("out_dir"), mpath.parent) or (mpath.parent / "ua_out"))
    out_dir.mkdir(parents=True, exist_ok=True)

    game_key = str(data.get("game_key") or "game").strip()
    batch_tag = str(data.get("batch_tag") or "b1").strip()
    w = int(data.get("width", 720))
    h = int(data.get("height", 1280))
    fps = int(data.get("fps", 30))
    xf = float(data.get("xfade_sec", 0.18))
    theme = {**DEFAULT_THEME, **(data.get("theme") or {})}

    ffmpeg = find_bin("ffmpeg", args.ffmpeg)
    ffprobe = find_bin("ffprobe", args.ffprobe)
    chrome: str | None = None
    fonts_css = discover_fonts_css()

    def need_chrome() -> str:
        nonlocal chrome
        if chrome is None:
            chrome = find_chrome(args.chrome)
        return chrome

    with tempfile.TemporaryDirectory(prefix="ua_factory_") as td:
        work = Path(td)
        # Pre-render reusable modular hook, mid, and CTA segments once (O(H + M + C) instead of O(H*M*C)!)
        hook_clips: dict[str, tuple[Path, float, dict[str, Any]]] = {}
        for hk in data.get("hooks") or []:
            hid = hk["id"]
            hp = work / f"hook_{hid}.mp4"
            if hk.get("frame_pattern") or hk.get("video_file"):
                ov = None
                if hk.get("headline"):
                    ov = make_overlay_png(
                        chrome=need_chrome(), ffmpeg=ffmpeg, fonts_css=fonts_css, theme=theme, w=w, h=h,
                        badge=hk.get("badge", ""), headline=hk["headline"], subline=hk.get("subline", ""),
                        top_px=int(hk.get("top_px", 150)), work_dir=work, tag=f"hk_{hid}",
                    )
                hdur = encode_media_segment(ffmpeg=ffmpeg, ffprobe=ffprobe, seg=hk, base_dir=base_dir, out_mp4=hp, w=w, h=h, fps=fps, overlay_png=ov)
            else:
                card_img = resolve_path(hk.get("image"), base_dir)
                if not card_img:
                    card_img = make_card_png(
                        chrome=need_chrome(), ffmpeg=ffmpeg, fonts_css=fonts_css, theme=theme, w=w, h=h,
                        card=hk.get("card") or hk, base_dir=base_dir, work_dir=work, tag=f"hk_{hid}", is_cta=False,
                    )
                hdur = make_zoom_mp4(ffmpeg, card_img, hp, w, h, fps, float(hk.get("duration_sec", 2.6)), 1.08, 1.00)
            hook_clips[hid] = (hp, hdur, hk)

        mid_clips: dict[str, tuple[Path, float, dict[str, Any]]] = {}
        for md in data.get("mids") or []:
            mid_id = md["id"]
            sub_segs: list[tuple[Path, float]] = []
            ov = None
            if md.get("banner_title"):
                ov = make_overlay_png(
                    chrome=need_chrome(), ffmpeg=ffmpeg, fonts_css=fonts_css, theme=theme, w=w, h=h,
                    badge=md.get("badge", "● 实机画面"), headline=md["banner_title"], subline=md.get("banner_sub", ""),
                    top_px=int(md.get("top_px", 110)), work_dir=work, tag=f"mid_{mid_id}",
                )
            raw_clips = md.get("clips") or [md]
            for ci, c in enumerate(raw_clips):
                cp = work / f"mid_{mid_id}_{ci}.mp4"
                cd = encode_media_segment(ffmpeg=ffmpeg, ffprobe=ffprobe, seg=c, base_dir=base_dir, out_mp4=cp, w=w, h=h, fps=fps, overlay_png=ov if ci == 0 else None)
                sub_segs.append((cp, cd))
            mp = work / f"mid_{mid_id}.mp4"
            mdur = concat_xfade(ffmpeg, ffprobe, sub_segs, xf, fps, mp)
            mid_clips[mid_id] = (mp, mdur, md)

        cta_clips: dict[str, tuple[Path, float, dict[str, Any]]] = {}
        for ct in data.get("ctas") or []:
            cid = ct["id"]
            cp = work / f"cta_{cid}.mp4"
            img = resolve_path(ct.get("image"), base_dir)
            if not img:
                img = make_card_png(
                    chrome=need_chrome(), ffmpeg=ffmpeg, fonts_css=fonts_css, theme=theme, w=w, h=h,
                    card=ct.get("card") or ct, base_dir=base_dir, work_dir=work, tag=f"cta_{cid}", is_cta=True,
                )
            cdur = make_zoom_mp4(ffmpeg, img, cp, w, h, fps, float(ct.get("duration_sec", 2.2)), 1.00, 1.06)
            cta_clips[cid] = (cp, cdur, ct)

        # Assemble Cartesian product (or explicit combos)
        explicit = data.get("combos")
        pairs: list[tuple[str, str, str]] = []
        if explicit:
            for item in explicit:
                pairs.append((item["hook"], item["mid"], item["cta"]))
        else:
            for hid in hook_clips:
                for mid_id in mid_clips:
                    for cid in cta_clips:
                        pairs.append((hid, mid_id, cid))
        if args.limit > 0:
            pairs = pairs[: args.limit]

        audio_cfg = data.get("audio") or {}
        registry: list[dict[str, Any]] = []

        for hid, mid_id, cid in pairs:
            hp, hdur, hmeta = hook_clips[hid]
            mp, mdur, mmeta = mid_clips[mid_id]
            cp, cdur, cmeta = cta_clips[cid]
            creative_id = f"{game_key}_{hid}_{mid_id}_{cid}_{batch_tag}"
            silent = work / f"s_{creative_id}.mp4"
            total_dur = concat_xfade(ffmpeg, ffprobe, [(hp, hdur), (mp, mdur), (cp, cdur)], xf, fps, silent)

            vo_path = resolve_path(hmeta.get("voiceover") or audio_cfg.get("voiceover"), base_dir)
            sfx = list(audio_cfg.get("sfx") or []) + list(mmeta.get("sfx") or [])
            aud = work / f"a_{creative_id}.m4a"
            mix_audio(ffmpeg, total_dur, audio_cfg.get("bgm"), vo_path, sfx, base_dir, aud)

            out_mp4 = out_dir / f"{creative_id}.mp4"
            run([
                ffmpeg, "-y", "-v", "error", "-i", str(silent), "-i", str(aud),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0",
                "-preset", "medium", "-crf", "21", "-maxrate", "3400k", "-bufsize", "6800k",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "copy", "-shortest",
                str(out_mp4),
            ])
            final_dur = probe_duration(ffprobe, out_mp4)
            mb = round(out_mp4.stat().st_size / (1024 * 1024), 2)
            rec = {
                "creative_id": creative_id,
                "game_key": game_key,
                "hook_type": str(hmeta.get("hook_type") or "custom"),
                "hook_id": hid,
                "mid_id": mid_id,
                "cta_id": cid,
                "angle": str(hmeta.get("angle") or hmeta.get("headline") or hid),
                "format": f"{w}x{h}_video",
                "duration_sec": round(final_dur, 2),
                "voice_type": "tts_or_vo" if vo_path else "bgm_sfx_only",
                "creator_id": "",
                "status": "draft",
                "file": out_mp4.name,
                "size_mb": mb,
            }
            registry.append(rec)
            print(f"[OK] {creative_id}.mp4 ({final_dur:.2f}s, {mb:.2f} MB, hook={rec['hook_type']})")

    reg_json = out_dir / "creative_registry.json"
    reg_json.write_text(json.dumps({"game_key": game_key, "batch_tag": batch_tag, "creatives": registry}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    reg_csv = out_dir / "creative_registry.csv"
    if registry:
        with reg_csv.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(registry[0].keys()))
            writer.writeheader()
            writer.writerows(registry)

    print(f"Done: generated {len(registry)} UA video(s) + creative_registry.json/csv in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
