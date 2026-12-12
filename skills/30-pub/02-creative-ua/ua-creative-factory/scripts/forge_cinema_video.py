#!/usr/bin/env python3
"""
Cinema-Grade AI UA Short Video Forge Engine (v3.1 — Studio Universal, Python 3.9+ stdlib).

Replaces cheap static-HTML slideshows with 2026 Tier-1 mobile game creative craft:
  1. Zero-static-poster openings: native 1080x1920 Veo 3.1 AI animated cinema hooks (or instant action)
  2. Crisp 1080x1920 30fps rhythm-cut real gameplay with editorial camera juice (zoom-in, zoom-punch, micro-shake, flash-white cuts)
  3. Expressive multi-beat Chinese voiceover (Gemini 2.5 Pro TTS) with automatic sidechain BGM ducking (-10 dB under voice)
  4. TikTok/Douyin/Video-Channels kinetic pop-up subtitles synced to exact voice timestamps in platform safe zones
  5. Live-motion translucent glassmorphic CTA end-overlay (no dead frozen poster endings)
  6. Broadcast EBU R128 loudness mastering (-14 LUFS / -1.5 dBTP) + automatic 1fps inspection contact sheet

Usage:
  /usr/bin/python3 forge_cinema_video.py manifest.json
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def find_bin(name: str) -> str:
    for c in (os.environ.get(f"{name.upper()}_BIN"), shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError(f"{name} not found")


def find_chrome() -> str:
    for c in (
        os.environ.get("CHROME_BIN"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
    ):
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError("Headless Chrome not found")


def run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd[:12])}...\n{res.stderr[-1800:]}")
    return res.stdout


def probe_duration(ffprobe: str, media: Path) -> float:
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media)],
        text=True,
    ).strip()
    return float(out)


def resolve_path(raw: str | None, base_dir: Path) -> Path | None:
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (base_dir / p).resolve()


def file_uri(p: Path | None) -> str:
    return p.resolve().as_uri() if p else ""


def esc(s: Any) -> str:
    return html.escape(str(s or ""), quote=True)


def discover_fonts_css() -> str:
    rules = []
    candidates = [
        ("CineDisplay", ["NotoSerifCJKsc-Black.otf", "SourceHanSerifCN-Heavy.otf", "NotoSansCJKsc-Black.otf"], 900),
        ("CineBold", ["NotoSansCJKsc-Black.otf", "NotoSansCJKsc-Bold.otf", "SourceHanSansCN-Bold.otf"], 800),
    ]
    dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts")]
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


def render_transparent_png(chrome: str, ffmpeg: str, html_str: str, out_png: Path, w: int, h: int, work: Path, tag: str) -> Path:
    hf = work / f"ov_{tag}.html"
    raw = work / f"ov_raw_{tag}.png"
    hf.write_text(html_str, encoding="utf-8")
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={work / 'chrome_profile'}",
        "--allow-file-access-from-files",
        "--hide-scrollbars",
        "--default-background-color=00000000",
        f"--window-size={w + 40},{h + 40}",
        "--virtual-time-budget=3000",
        f"--screenshot={raw}",
        file_uri(hf),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not raw.exists():
        raise RuntimeError(f"Chrome render failed ({tag}): {res.stderr[-800:]}")
    run([ffmpeg, "-y", "-v", "error", "-i", str(raw), "-vf", f"crop={w}:{h}:0:0", str(out_png)])
    return out_png


def build_subtitle_png(
    *,
    chrome: str,
    ffmpeg: str,
    fonts_css: str,
    w: int,
    h: int,
    cue: dict[str, Any],
    work: Path,
    tag: str,
) -> Path:
    """
    Douyin / Video-Channels style kinetic pop-up subtitle positioned strictly in platform safe-zone:
      - y ~ 65%-74% (above bottom platform caption/anchor, below top HUD/battle focal point)
      - right padding kept clear of Douyin/Video-Channels right-rail engagement icons
    """
    text = str(cue.get("text") or "")
    highlight = str(cue.get("highlight") or "")
    badge = str(cue.get("badge") or "")
    style = str(cue.get("style") or "gold")  # gold | danger | hype
    top_px = int(cue.get("top_px", int(h * 0.68)))

    if style == "danger":
        hl_grad = "linear-gradient(180deg,#fff3a0,#ff7a30 55%,#ff2a18)"
        pill_bg = "linear-gradient(90deg,rgba(204,28,18,0.95),rgba(140,14,10,0.95))"
        pill_bd = "#ffd86b"
    elif style == "hype":
        hl_grad = "linear-gradient(180deg,#ffffff,#fff08a 45%,#ff9e00)"
        pill_bg = "linear-gradient(90deg,rgba(24,116,178,0.94),rgba(14,72,126,0.94))"
        pill_bd = "#9ee8ff"
    else:
        hl_grad = "linear-gradient(180deg,#ffffff,#ffef96 48%,#ffaa18)"
        pill_bg = "linear-gradient(90deg,rgba(180,40,14,0.94),rgba(120,22,8,0.94))"
        pill_bd = "#ffe282"

    def render_rich(line: str) -> str:
        if highlight and highlight in line:
            parts = line.split(highlight)
            out_parts = []
            for idx, p in enumerate(parts):
                if p:
                    out_parts.append(f'<span class="w">{esc(p)}</span>')
                if idx < len(parts) - 1:
                    out_parts.append(f'<span class="hl">{esc(highlight)}</span>')
            return "".join(out_parts)
        return f'<span class="w">{esc(line)}</span>'

    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    max_len = max((len(ln) for ln in lines), default=8)
    font_px = 68 if max_len <= 9 else (60 if max_len <= 12 else 52)
    lines_html = "".join(f'<div class="line">{render_rich(ln)}</div>' for ln in lines)
    badge_html = f'<div class="pill">{esc(badge)}</div>' if badge else ""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{w+40}px;height:{h+40}px;overflow:hidden;background:transparent;}}
    .stage{{position:relative;width:{w}px;height:{h}px;background:transparent;font-family:'CineBold','PingFang SC',sans-serif;}}
    .wrap{{
      position:absolute;left:50%;top:{top_px}px;transform:translateX(-50%);
      width:{int(w*0.86)}px;display:flex;flex-direction:column;align-items:center;gap:14px;text-align:center;
      padding-right:36px;
    }}
    .pill{{
      display:inline-block;padding:8px 26px;border-radius:999px;
      background:{pill_bg};border:2.5px solid {pill_bd};color:#fff8dc;
      font-size:30px;font-weight:900;letter-spacing:2px;
      box-shadow:0 8px 20px rgba(0,0,0,0.58);
    }}
    .line{{
      font-family:'CineDisplay','CineBold','PingFang SC',sans-serif;
      font-size:{font_px}px;line-height:1.18;font-weight:900;letter-spacing:1.5px;
      color:#ffffff;
      -webkit-text-stroke:12px #1c0804;paint-order:stroke fill;
      filter:drop-shadow(0 8px 14px rgba(0,0,0,0.88));
    }}
    .w{{color:#ffffff;}}
    .hl{{
      font-size:{int(font_px*1.16)}px;
      color:#ffe45c;
      -webkit-text-stroke:14px #2a0a02;paint-order:stroke fill;
    }}
    </style></head><body><div class="stage"><div class="wrap">{badge_html}{lines_html}</div></div></body></html>"""
    return render_transparent_png(chrome, ffmpeg, html_str, work / f"sub_{tag}.png", w, h, work, f"sub_{tag}")


def build_cta_overlay_png(
    *,
    chrome: str,
    ffmpeg: str,
    fonts_css: str,
    w: int,
    h: int,
    cta: dict[str, Any],
    base_dir: Path,
    work: Path,
    tag: str,
) -> Path:
    """Translucent glassmorphic gold-rimmed floating CTA overlay placed over live-motion background."""
    logo = resolve_path(cta.get("logo"), base_dir)
    hero = resolve_path(cta.get("hero_image"), base_dir)
    logo_html = f'<img class="logo" src="{file_uri(logo)}" />' if logo and logo.is_file() else ""
    hero_html = f'<img class="hero" src="{file_uri(hero)}" />' if hero and hero.is_file() else ""
    code = str(cta.get("gift_code") or "")
    reward_line = str(cta.get("reward_line") or "")
    how_line = str(cta.get("how_line") or "")
    btn_text = str(cta.get("cta_button") or "微信搜游戏名 免下载即玩 ▶")
    entry_line = str(cta.get("entry_line") or "")
    footer = str(cta.get("footer") or "")
    entry_html = f'<div class="entry">{esc(entry_line)}</div>' if entry_line else ""

    cta_style = str(cta.get("style") or "modal").strip().lower()
    if cta_style == "native_bar":
        # v4 业界顶级原生风：零黑屏遮罩，保留满屏高燃实机在背景持续播放，仅底部安全区悬浮极简通透搜索条
        icon_src = resolve_path(cta.get("icon") or cta.get("hero_image"), base_dir)
        icon_html = f'<img class="n-icon" src="{file_uri(icon_src)}" />' if icon_src and icon_src.is_file() else ""
        title_line = str(cta.get("entry_line") or btn_text or "微信搜「宋江别慌张」")
        sub_line = str(cta.get("footer") or reward_line or "免下载即点即玩 · 福利口令见置顶首评")
        pill_text = str(cta.get("pill_label") or "免下载秒开")
        bottom_px = int(cta.get("bottom_px") or 248)
        html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        {fonts_css}
        *{{box-sizing:border-box;margin:0;padding:0;}}
        html,body{{width:{w+40}px;height:{h+40}px;overflow:hidden;background:transparent;}}
        .stage{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:transparent;font-family:'CineBold','PingFang SC',sans-serif;}}
        .bar{{
          position:absolute;left:50%;bottom:{bottom_px}px;transform:translateX(-50%);
          width:880px;padding:20px 26px;border-radius:28px;
          background:linear-gradient(135deg,rgba(12,24,21,0.86),rgba(18,24,36,0.90));
          border:2.5px solid rgba(94,234,172,0.72);
          box-shadow:0 18px 46px rgba(0,0,0,0.62), inset 0 1px 0 rgba(255,255,255,0.16);
          display:flex;align-items:center;gap:20px;
        }}
        .n-icon{{
          width:90px;height:90px;border-radius:20px;object-fit:cover;flex-shrink:0;
          border:2.5px solid rgba(255,232,140,0.88);box-shadow:0 6px 16px rgba(0,0,0,0.45);
        }}
        .n-mid{{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;text-align:left;}}
        .n-title{{
          font-family:'CineDisplay','CineBold','PingFang SC',sans-serif;
          font-size:38px;font-weight:900;color:#ffffff;letter-spacing:1px;line-height:1.15;
          text-shadow:0 3px 10px rgba(0,0,0,0.75);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
        }}
        .n-sub{{
          font-size:24px;font-weight:700;color:#a7f3d0;letter-spacing:0.6px;line-height:1.25;
          white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
        }}
        .n-pill{{
          flex-shrink:0;padding:14px 24px;border-radius:999px;
          background:linear-gradient(180deg,#34d399,#059669);
          color:#042014;font-size:26px;font-weight:900;letter-spacing:1px;
          box-shadow:0 8px 20px rgba(5,150,105,0.45);white-space:nowrap;
        }}
        </style></head><body>
        <div class="stage">
          <div class="bar">
            {icon_html}
            <div class="n-mid">
              <div class="n-title">{esc(title_line)}</div>
              <div class="n-sub">{esc(sub_line)}</div>
            </div>
            <div class="n-pill">{esc(pill_text)}</div>
          </div>
        </div></body></html>"""
        return render_transparent_png(chrome, ffmpeg, html_str, work / f"cta_{tag}.png", w, h, work, f"cta_{tag}")

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {fonts_css}
    *{{box-sizing:border-box;margin:0;padding:0;}}
    html,body{{width:{w+40}px;height:{h+40}px;overflow:hidden;background:transparent;}}
    .stage{{
      position:relative;width:{w}px;height:{h}px;overflow:hidden;
      background:radial-gradient(circle at 50% 48%, rgba(28,10,6,0.52), rgba(10,4,3,0.82) 78%);
      font-family:'CineBold','PingFang SC',sans-serif;
    }}
    .panel{{
      position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);
      width:860px;padding:42px 44px 44px;border-radius:40px;
      background:linear-gradient(180deg,rgba(46,16,10,0.90),rgba(20,8,6,0.94));
      border:4px solid #ffe07d;
      box-shadow:0 26px 70px rgba(0,0,0,0.78), inset 0 0 36px rgba(255,200,90,0.16);
      display:flex;flex-direction:column;align-items:center;gap:20px;text-align:center;
    }}
    .logo{{width:520px;margin-top:-10px;filter:drop-shadow(0 10px 22px rgba(0,0,0,0.72));}}
    .tag{{
      padding:8px 28px;border-radius:999px;background:rgba(196,28,14,0.95);
      border:2.5px solid #ffe07d;color:#fff7d6;font-size:30px;font-weight:900;letter-spacing:2px;
    }}
    .code-row{{
      width:100%;padding:22px 30px;border-radius:26px;
      background:linear-gradient(180deg,#fff19c,#f29e12);
      border:4px solid #fffbe0;color:#461202;
      box-shadow:0 14px 30px rgba(0,0,0,0.55);
      display:flex;align-items:center;justify-content:center;gap:24px;
    }}
    .code-k{{font-size:34px;font-weight:900;opacity:0.86;}}
    .code-v{{font-size:74px;font-weight:900;letter-spacing:8px;line-height:1;}}
    .rew{{
      font-family:'CineDisplay','PingFang SC',sans-serif;
      font-size:50px;font-weight:900;color:#ffe680;
      -webkit-text-stroke:6px #280a03;paint-order:stroke fill;
    }}
    .how{{
      padding:12px 26px;border-radius:16px;background:rgba(255,225,130,0.12);
      border:1.5px solid rgba(255,220,128,0.45);color:#fff2cf;font-size:29px;font-weight:700;
    }}
    .entry{{
      padding:10px 28px;border-radius:999px;
      background:linear-gradient(180deg,rgba(20,148,72,0.92),rgba(11,104,50,0.96));
      border:2.5px solid #9ef8be;color:#f6fff9;font-size:31px;font-weight:900;letter-spacing:1.5px;
      box-shadow:0 8px 20px rgba(0,0,0,0.45);white-space:nowrap;
    }}
    .btn{{
      margin-top:4px;padding:19px 44px;border-radius:999px;
      background:linear-gradient(180deg,#ff6a2c,#c91d10);
      border:3.5px solid #ffe588;color:#fffdf0;font-size:37px;font-weight:900;letter-spacing:2px;
      box-shadow:0 12px 28px rgba(0,0,0,0.62);white-space:nowrap;
    }}
    .foot{{color:#ffebb8;font-size:25px;font-weight:700;letter-spacing:1.2px;}}
    .hero{{
      position:absolute;right:-14px;bottom:8px;width:168px;
      filter:drop-shadow(0 12px 22px rgba(0,0,0,0.75));
    }}
    </style></head><body>
    <div class="stage">
      <div class="panel">
        {logo_html}
        {entry_html}
        <div class="tag">🎁 视频专属开局福利</div>
        <div class="code-row"><span class="code-k">口令码</span><span class="code-v">{esc(code)}</span></div>
        <div class="rew">{esc(reward_line)}</div>
        <div class="how">{esc(how_line)}</div>
        <div class="btn">{esc(btn_text)}</div>
        <div class="foot">{esc(footer)}</div>
        {hero_html}
      </div>
    </div></body></html>"""
    return render_transparent_png(chrome, ffmpeg, html_str, work / f"cta_{tag}.png", w, h, work, f"cta_{tag}")


def encode_segment(
    *,
    ffmpeg: str,
    ffprobe: str,
    seg: dict[str, Any],
    base_dir: Path,
    out_mp4: Path,
    w: int,
    h: int,
    fps: int,
) -> float:
    src = resolve_path(seg["video_file"], base_dir)
    if not src or not src.is_file():
        raise FileNotFoundError(f"Missing video_file: {seg.get('video_file')}")
    st = float(seg.get("start_sec", 0.0))
    src_dur = probe_duration(ffprobe, src)
    dur = float(seg.get("duration_sec") or max(0.5, src_dur - st))
    dur = min(dur, max(0.4, src_dur - st))
    fx = str(seg.get("fx") or "clean")
    sharpen = bool(seg.get("sharpen", False))
    frames = max(2, round(dur * fps))

    # Build crisp 1080x1920 camera-motion filter
    if fx == "zoom_in":
        # Smooth push-in 1.0 -> 1.09 toward upper-center battlefield
        z_expr = f"1.00+0.09*min(1,on/{max(1, frames - 1)})"
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={fps},"
            f"scale=iw*1.16:ih*1.16:flags=lanczos,"
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})*0.42+((ih-{h})*0.18*sin(n*0.06)),"
            f"setsar=1"
        )
        # Simpler rock-solid smooth progressive crop zoom (zero zoompan jitter!)
        z_start, z_end = 1.00, 1.09
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={fps},"
            f"scale=w='trunc({w}*({z_start}+({z_end-z_start})*t/{dur:.3f})/2)*2':h='trunc({h}*({z_start}+({z_end-z_start})*t/{dur:.3f})/2)*2':eval=frame:flags=lanczos,"
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2,setsar=1"
        )
    elif fx == "zoom_punch":
        # High-energy impact punch: starts at 1.13x, eases to 1.02x with subtle micro-shake in first 0.55s
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={fps},"
            f"scale=w='trunc({w}*(1.02+0.11*exp(-t*4.0))/2)*2':h='trunc({h}*(1.02+0.11*exp(-t*4.0))/2)*2':eval=frame:flags=lanczos,"
            f"crop=w={w}:h={h}:x='(iw-{w})/2+if(lt(t,0.55),8*sin(t*48),0)':y='(ih-{h})/2+if(lt(t,0.55),6*cos(t*56),0)',setsar=1"
        )
    elif fx == "slow_glow":
        # Gentle slow breathing motion for live-motion CTA backdrop
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={fps},"
            f"scale=w='trunc({w}*(1.03+0.05*t/{dur:.3f})/2)*2':h='trunc({h}*(1.03+0.05*t/{dur:.3f})/2)*2':eval=frame:flags=lanczos,"
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2,gblur=sigma=2.2,setsar=1"
        )
    else:
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={fps},setsar=1"

    if sharpen:
        vf += ",unsharp=5:5:0.45:3:3:0.2"
    vf += ",format=yuv420p"

    in_args = (["-ss", f"{st:.3f}"] if st > 0 else []) + ["-i", str(src)]
    run([
        ffmpeg, "-y", "-v", "error", *in_args,
        "-t", f"{dur:.3f}",
        "-vf", vf,
        "-an", "-r", str(fps),
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])
    return probe_duration(ffprobe, out_mp4)


def concat_segments(
    ffmpeg: str,
    ffprobe: str,
    segs: list[tuple[Path, float, str, float]],  # (path, dur, trans_in, trans_dur)
    fps: int,
    out_mp4: Path,
) -> float:
    if len(segs) == 1:
        shutil.copy2(segs[0][0], out_mp4)
        return segs[0][1]
    inputs: list[str] = []
    for p, _, _, _ in segs:
        inputs += ["-i", str(p)]
    parts: list[str] = []
    cur = "[0:v]"
    cur_d = segs[0][1]
    for i in range(1, len(segs)):
        _, d, tr, td = segs[i]
        tr = tr or "fade"
        td = max(0.08, min(td, cur_d * 0.4, d * 0.4))
        off = max(0.05, cur_d - td)
        nxt = f"[v{i}]"
        parts.append(f"{cur}[{i}:v]xfade=transition={tr}:duration={td:.3f}:offset={off:.3f}{nxt}")
        cur = nxt
        cur_d = off + d
    run([
        ffmpeg, "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(parts),
        "-map", cur, "-r", str(fps),
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])
    return probe_duration(ffprobe, out_mp4)


def apply_timed_overlays(
    *,
    ffmpeg: str,
    base_mp4: Path,
    overlays: list[tuple[Path, float, float, float]],  # (png, start, end, fade_sec)
    out_mp4: Path,
    fps: int,
) -> None:
    if not overlays:
        shutil.copy2(base_mp4, out_mp4)
        return
    inputs = ["-i", str(base_mp4)]
    parts: list[str] = []
    cur = "[0:v]"
    for idx, (png, st, ed, fd) in enumerate(overlays, start=1):
        inputs += ["-loop", "1", "-t", f"{max(0.2, ed + 0.1):.3f}", "-i", str(png)]
        fd = max(0.06, min(fd, (ed - st) * 0.35))
        ov = f"[ov{idx}]"
        nxt = f"[v{idx}]"
        parts.append(
            f"[{idx}:v]format=rgba,"
            f"fade=t=in:st={st:.3f}:d={fd:.3f}:alpha=1,"
            f"fade=t=out:st={max(st + fd, ed - fd):.3f}:d={fd:.3f}:alpha=1{ov}"
        )
        parts.append(f"{cur}{ov}overlay=0:0:enable='between(t,{st:.3f},{ed:.3f})'{nxt}")
        cur = nxt
    parts.append(f"{cur}format=yuv420p[vout]")
    run([
        ffmpeg, "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(parts),
        "-map", "[vout]", "-r", str(fps),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-maxrate", "6500k", "-bufsize", "13000k", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def mix_broadcast_audio(
    *,
    ffmpeg: str,
    total_dur: float,
    bgm_cfg: dict[str, Any] | None,
    vo_list: list[dict[str, Any]],
    sfx_list: list[dict[str, Any]],
    veo_ambience: list[dict[str, Any]],
    base_dir: Path,
    out_m4a: Path,
) -> None:
    """
    4-layer broadcast mix:
      1. Expressive Voiceover stem (lead)
      2. BGM auto-ducked smoothly via sidechaincompress whenever VO speaks
      3. Optional Veo native ambience bed (softly mixed at -16dB during Act 1)
      4. Beat-synced SFX hits + final EBU R128 -14 LUFS loudness mastering
    """
    inputs: list[str] = []
    filters: list[str] = []
    idx = 0

    # 1) BGM stem
    bgm_p = resolve_path(bgm_cfg.get("file") if isinstance(bgm_cfg, dict) else None, base_dir)
    if bgm_p and bgm_p.is_file():
        bgm_vol = float(bgm_cfg.get("volume", 0.42))
        bgm_ss = float(bgm_cfg.get("start_sec", 0.0))
        inputs += ["-stream_loop", "-1"] + (["-ss", f"{bgm_ss:.2f}"] if bgm_ss > 0 else []) + ["-i", str(bgm_p)]
        filters.append(
            f"[{idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={bgm_vol:.2f},afade=t=in:st=0:d=0.25,afade=t=out:st={max(0.4, total_dur - 0.9):.3f}:d=0.9[bgm_raw]"
        )
    else:
        inputs += ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        filters.append(f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo[bgm_raw]")
    idx += 1

    # 2) Voiceover stem
    vo_labels: list[str] = []
    for v in vo_list:
        vp = resolve_path(v.get("file"), base_dir)
        if not vp or not vp.is_file():
            continue
        ms = max(0, int(round(float(v.get("start_sec", 0.0)) * 1000)))
        vol = float(v.get("volume", 1.25))
        inputs += ["-i", str(vp)]
        lbl = f"[vo{idx}]"
        filters.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={ms}|{ms},apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}{lbl}"
        )
        vo_labels.append(lbl)
        idx += 1

    if vo_labels:
        if len(vo_labels) == 1:
            filters.append(f"{vo_labels[0]}asplit=2[vo_mix][vo_sc]")
        else:
            filters.append(
                f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:duration=first:dropout_transition=0:normalize=0,"
                f"asplit=2[vo_mix][vo_sc]"
            )
        # Sidechain duck BGM cleanly (-10dB) whenever voiceover is active!
        filters.append(
            "[bgm_raw][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=260:makeup=1[bgm_ducked]"
        )
        mix_labels = ["[bgm_ducked]", "[vo_mix]"]
    else:
        mix_labels = ["[bgm_raw]"]

    # 3) Optional Veo native audio ambience
    for amb in veo_ambience:
        ap = resolve_path(amb.get("file"), base_dir)
        if not ap or not ap.is_file():
            continue
        dur = float(amb.get("duration_sec", 5.5))
        vol = float(amb.get("volume", 0.28))
        inputs += ["-i", str(ap)]
        lbl = f"[amb{idx}]"
        filters.append(
            f"[{idx}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,volume={vol:.2f},"
            f"afade=t=out:st={max(0.2, dur - 0.5):.3f}:d=0.5,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}{lbl}"
        )
        mix_labels.append(lbl)
        idx += 1

    # 4) Beat-synced SFX
    for ev in sfx_list:
        sp = resolve_path(ev.get("file"), base_dir)
        if not sp or not sp.is_file():
            continue
        ms = int(round(float(ev.get("start_sec", 0.0)) * 1000))
        if ms < 0:
            ms = max(0, int(total_dur * 1000) + ms)
        if ms >= int(total_dur * 1000):
            continue
        vol = float(ev.get("volume", 0.85))
        inputs += ["-i", str(sp)]
        lbl = f"[sfx{idx}]"
        filters.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={ms}|{ms},apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}{lbl}"
        )
        mix_labels.append(lbl)
        idx += 1

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.92:level=disabled,atrim=0:{total_dur:.3f}[aout]"
    )
    run([
        ffmpeg, "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
        str(out_m4a),
    ])


def inspect_and_guard_voiceovers(
    *,
    ffprobe: str,
    cfg: dict[str, Any],
    vo_list: list[dict[str, Any]],
    total_dur: float,
    base_dir: Path,
    strict: bool,
) -> dict[str, Any]:
    """
    Studio Voiceover & Brand-Recall Guard:
      1. Probes every VO stem duration and rejects overlapping clips (> 0.12s) or clipped endings (> total_dur - 0.10s).
      2. When `game_name` is declared, verifies spoken VO transcripts explicitly speak BOTH the game name
         AND a platform-universal search/login entry path (not WeChat-Channels-only '点左下角'), with zero redline words.
    """
    entries: list[dict[str, Any]] = []
    max_overlap = 0.0
    max_overflow = 0.0
    prev_end = -1.0
    for v in vo_list:
        vp = resolve_path(v.get("file"), base_dir)
        if not vp or not vp.is_file():
            raise FileNotFoundError(f"Missing voiceover file: {v.get('file')}")
        st = float(v.get("start_sec", 0.0))
        dur = probe_duration(ffprobe, vp)
        ed = st + dur
        if prev_end >= 0:
            ov = prev_end - st
            if ov > max_overlap:
                max_overlap = ov
        if ed - total_dur > max_overflow:
            max_overflow = ed - total_dur
        prev_end = max(prev_end, ed)
        entries.append({
            "file": str(vp),
            "start_sec": round(st, 3),
            "duration_sec": round(dur, 3),
            "end_sec": round(ed, 3),
            "transcript": str(v.get("transcript") or "").strip(),
        })

    game_name = str(cfg.get("game_name") or "").strip().strip("《》「」")
    entry_guide = str(cfg.get("entry_guide") or "").strip()
    full_transcript = " ".join(e["transcript"] for e in entries if e["transcript"]).strip()

    errors: list[str] = []
    if max_overlap > 0.12:
        errors.append(f"Voiceover clips overlap by {max_overlap:.2f}s (> 0.12s limit); adjust start_sec to prevent vocal collision.")
    if max_overflow > -0.10 and entries:
        last_end = max(e["end_sec"] for e in entries)
        if last_end > total_dur - 0.10:
            errors.append(
                f"Last voiceover ends at {last_end:.2f}s vs total video {total_dur:.2f}s (needs >= 0.10s tail margin to avoid mid-word cutoff)."
            )

    if game_name:
        if not full_transcript:
            errors.append(f"game_name='{game_name}' is set, so audio.voiceovers[].transcript must be populated for brand-recall verification.")
        else:
            norm_tr = re.sub(r"[\s《》「」【】“”\"'，。！？、,.!?]", "", full_transcript)
            norm_gn = re.sub(r"[\s《》「」【】]", "", game_name)
            if norm_gn not in norm_tr:
                errors.append(f"Spoken voiceover NEVER says game name '{game_name}'! Viewers won't know what game this is.")
            if not re.search(r"(微信搜|搜一搜|抖音搜|小程序搜|小游戏搜|搜索|去微信|打开微信|微信小游戏)", full_transcript):
                errors.append("Spoken voiceover lacks a clear search/login entry path (e.g. '微信搜一搜《游戏名》免下载点开就能玩'). Never rely solely on '点左下角'.")
            bad_words = [w for w in ("白嫖", "白拿", "白领两张", "提现", "领现金", "赚钱") if w in full_transcript]
            if bad_words:
                errors.append(f"Spoken voiceover contains compliance-risk words: {bad_words}")

    for e in entries:
        print(f"  [vo] {e['start_sec']:5.2f}s -> {e['end_sec']:5.2f}s ({e['duration_sec']:.2f}s) {Path(e['file']).name}")

    if errors:
        for msg in errors:
            print(f"  [VO-GUARD] {msg}", file=sys.stderr)
        if strict:
            raise RuntimeError("Voiceover / Brand Recall Guard failed:\n  - " + "\n  - ".join(errors))

    return {
        "game_name": game_name,
        "entry_guide": entry_guide,
        "total_dur_sec": round(total_dur, 3),
        "cta_button": str((cfg.get("cta_overlay") or {}).get("cta_button") or ""),
        "voiceovers": entries,
        "full_vo_transcript": full_transcript,
        "max_vo_overlap_sec": round(max(0.0, max_overlap), 3),
        "last_vo_end_sec": round(max((e["end_sec"] for e in entries), default=0.0), 3),
        "vo_tail_margin_sec": round(total_dur - max((e["end_sec"] for e in entries), default=0.0), 3),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Cinema-Grade AI UA Video Forge v3.1")
    ap.add_argument("manifest", help="Path to cinema manifest JSON")
    ap.add_argument("--allow-vo-warnings", action="store_true", help="Warn instead of failing closed on VO timing/brand checks")
    args = ap.parse_args()

    mpath = Path(args.manifest).expanduser().resolve()
    cfg = json.loads(mpath.read_text(encoding="utf-8"))
    base_dir = resolve_path(cfg.get("base_dir"), mpath.parent) or mpath.parent
    out_mp4 = resolve_path(cfg["output"], base_dir)
    assert out_mp4 is not None
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    w = int(cfg.get("width", 1080))
    h = int(cfg.get("height", 1920))
    fps = int(cfg.get("fps", 30))

    ffmpeg = find_bin("ffmpeg")
    ffprobe = find_bin("ffprobe")
    chrome = find_chrome()
    fonts_css = discover_fonts_css()

    with tempfile.TemporaryDirectory(prefix="forge_cinema_") as td:
        work = Path(td)

        # 1) Encode all video segments cleanly with editorial camera juice
        encoded: list[tuple[Path, float, str, float]] = []
        for idx, seg in enumerate(cfg["segments"]):
            sp = work / f"seg_{idx:02d}.mp4"
            d = encode_segment(ffmpeg=ffmpeg, ffprobe=ffprobe, seg=seg, base_dir=base_dir, out_mp4=sp, w=w, h=h, fps=fps)
            encoded.append((sp, d, str(seg.get("transition_in") or "fade"), float(seg.get("transition_sec", 0.22))))
            print(f"  [seg {idx:02d}] {d:.2f}s fx={seg.get('fx','clean')} ({Path(seg['video_file']).name})")

        # 2) Concatenate segments with crisp editorial transitions
        base_video = work / "base_concat.mp4"
        total_dur = concat_segments(ffmpeg, ffprobe, encoded, fps, base_video)
        print(f"  [concat] total video duration = {total_dur:.2f}s")

        # 2.5) Guard VO timing (no overlap, no truncation) + spoken brand name & entry path
        audio_cfg = cfg.get("audio") or {}
        vo_meta = inspect_and_guard_voiceovers(
            ffprobe=ffprobe,
            cfg=cfg,
            vo_list=audio_cfg.get("voiceovers") or [],
            total_dur=total_dur,
            base_dir=base_dir,
            strict=not args.allow_vo_warnings,
        )

        # 3) Render kinetic safe-zone subtitles & live-motion translucent CTA overlay
        overlays: list[tuple[Path, float, float, float]] = []
        for idx, cue in enumerate(cfg.get("subtitles") or []):
            png = build_subtitle_png(chrome=chrome, ffmpeg=ffmpeg, fonts_css=fonts_css, w=w, h=h, cue=cue, work=work, tag=f"{idx:02d}")
            st = float(cue["start_sec"])
            ed = min(total_dur - 0.05, float(cue["end_sec"]))
            if ed > st + 0.15:
                overlays.append((png, st, ed, 0.10))

        cta_cfg = cfg.get("cta_overlay")
        if cta_cfg:
            cta_png = build_cta_overlay_png(chrome=chrome, ffmpeg=ffmpeg, fonts_css=fonts_css, w=w, h=h, cta=cta_cfg, base_dir=base_dir, work=work, tag="end")
            cta_st = float(cta_cfg.get("start_sec", max(0.0, total_dur - 3.6)))
            overlays.append((cta_png, cta_st, total_dur, 0.28))

        vid_with_ov = work / "vid_ov.mp4"
        apply_timed_overlays(ffmpeg=ffmpeg, base_mp4=base_video, overlays=overlays, out_mp4=vid_with_ov, fps=fps)

        # 4) Mix 4-layer broadcast audio (-14 LUFS + sidechain BGM ducking)
        aud_m4a = work / "mix.m4a"
        mix_broadcast_audio(
            ffmpeg=ffmpeg,
            total_dur=total_dur,
            bgm_cfg=audio_cfg.get("bgm"),
            vo_list=audio_cfg.get("voiceovers") or [],
            sfx_list=audio_cfg.get("sfx") or [],
            veo_ambience=audio_cfg.get("veo_ambience") or [],
            base_dir=base_dir,
            out_m4a=aud_m4a,
        )

        # 5) Final mux (+faststart for instant streaming in browser & WeChat)
        run([
            ffmpeg, "-y", "-v", "error",
            "-i", str(vid_with_ov), "-i", str(aud_m4a),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "copy",
            "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ])

        # 6) Export crisp cover JPG & 1fps visual QA contact sheet
        cover_out = resolve_path(cfg.get("cover_output"), base_dir)
        if cover_out:
            cover_out.parent.mkdir(parents=True, exist_ok=True)
            cover_t = float(cfg.get("cover_sec", 1.2))
            run([ffmpeg, "-y", "-v", "error", "-ss", f"{cover_t:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(cover_out)])

        sheet_out = resolve_path(cfg.get("sheet_output"), base_dir)
        if sheet_out:
            sheet_out.parent.mkdir(parents=True, exist_ok=True)
            cols = 6
            rows = max(2, math.ceil(total_dur / cols))
            run([ffmpeg, "-y", "-v", "error", "-i", str(out_mp4), "-vf", f"fps=1,scale=270:-1,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", str(sheet_out)])

    final_dur = probe_duration(ffprobe, out_mp4)
    vo_meta["video_file"] = out_mp4.name
    vo_meta["final_dur_sec"] = round(final_dur, 3)
    meta_out = out_mp4.with_suffix(".cinema_meta.json")
    meta_out.write_text(json.dumps(vo_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[OK] Cinema video -> {out_mp4} ({w}x{h} @ {fps}fps, {final_dur:.2f}s, {mb:.2f} MB) | meta -> {meta_out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
