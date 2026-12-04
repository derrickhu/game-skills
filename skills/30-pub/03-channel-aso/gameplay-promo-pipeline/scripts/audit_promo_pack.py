#!/usr/bin/env python3
"""
Declarative Platform Operational Media & Copy Compliance Auditor (Python 3.9+ stdlib).

Validates a game's promotional pack (covers, portrait/landscape posters, share cards,
promo videos, and platform copy strings) against declarative platform profiles in
platform_specs.json (wechat_mp, taptap, douyin, steam, or custom spec JSON).

Usage:
  python3 audit_promo_pack.py --profile wechat_mp --manifest audit_manifest.json
  python3 audit_promo_pack.py --list-profiles
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_SPEC_FILE = Path(__file__).resolve().parent / "platform_specs.json"


def find_ffprobe(override: str | None = None) -> str:
    candidates = [
        override,
        os.environ.get("FFPROBE_BIN"),
        shutil.which("ffprobe"),
        "/opt/homebrew/bin/ffprobe",
        "/usr/local/bin/ffprobe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError("ffprobe not found. Pass --ffprobe or install ffmpeg.")


def parse_fps(rate_str: str | None) -> float:
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        d = float(den)
        return float(num) / d if d > 0 else 0.0
    return float(rate_str)


def probe_media(ffprobe: str, path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [
            ffprobe,
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = info.get("format", {})
    fps_avg = parse_fps(v_stream.get("avg_frame_rate"))
    fps_r = parse_fps(v_stream.get("r_frame_rate"))
    return {
        "width": int(v_stream.get("width", 0) or 0),
        "height": int(v_stream.get("height", 0) or 0),
        "v_codec": str(v_stream.get("codec_name", "") or "").lower(),
        "pix_fmt": str(v_stream.get("pix_fmt", "") or "").lower(),
        "fps": fps_avg if fps_avg > 0 else fps_r,
        "a_codec": str(a_stream.get("codec_name", "") or "").lower(),
        "duration": float(fmt.get("duration", 0.0) or 0.0),
        "size_bytes": path.stat().st_size,
    }


def resolve_files(spec_val: Any, base_dir: Path) -> list[Path]:
    if not spec_val:
        return []
    raw_list = [spec_val] if isinstance(spec_val, str) else list(spec_val)
    out: list[Path] = []
    for item in raw_list:
        p = Path(item).expanduser()
        if not p.is_absolute():
            p = (base_dir / p).resolve()
        out.append(p)
    return out


def check_aspect(w: int, h: int, aspect_str: str, tol: float = 0.03) -> bool:
    if w <= 0 or h <= 0 or ":" not in aspect_str:
        return True
    aw, ah = aspect_str.split(":", 1)
    expected = float(aw) / float(ah)
    actual = float(w) / float(h)
    return abs(actual - expected) / expected <= tol


def main() -> int:
    ap = argparse.ArgumentParser(description="Declarative platform promo asset & copy compliance auditor")
    ap.add_argument("--spec-file", default=str(DEFAULT_SPEC_FILE), help="Path to platform_specs.json")
    ap.add_argument("--profile", help="Platform profile name (e.g., wechat_mp, taptap, douyin, steam)")
    ap.add_argument("--manifest", help="Path to audit_manifest.json listing images, videos, and copy")
    ap.add_argument("--base-dir", help="Base directory for relative file paths (default: manifest dir)")
    ap.add_argument("--ffprobe", help="Explicit ffprobe binary path")
    ap.add_argument("--list-profiles", action="store_true", help="List available platform spec profiles and exit")
    args = ap.parse_args()

    spec_data = json.loads(Path(args.spec_file).expanduser().resolve().read_text(encoding="utf-8"))
    profiles = spec_data.get("profiles") or {}

    if args.list_profiles:
        for pid, pcfg in profiles.items():
            print(f"- {pid}: {pcfg.get('label', '')} (verified: {pcfg.get('verified_at', '-')})")
        return 0

    if not args.profile or not args.manifest:
        ap.error("--profile and --manifest are required (or use --list-profiles)")
    if args.profile not in profiles:
        print(f"ERROR: Unknown profile '{args.profile}'. Available: {', '.join(profiles.keys())}", file=sys.stderr)
        return 1

    profile = profiles[args.profile]
    manifest_path = Path(args.manifest).expanduser().resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = Path(args.base_dir).expanduser().resolve() if args.base_dir else manifest_path.parent
    ffprobe = find_ffprobe(args.ffprobe)

    errors: list[str] = []
    warnings: list[str] = []
    rows: list[str] = []

    # 1. Image slots
    img_inputs = manifest.get("images") or {}
    for slot_id, rule in (profile.get("image_slots") or {}).items():
        files = resolve_files(img_inputs.get(slot_id), base_dir)
        min_cnt = int(rule.get("min_count", 0))
        if len(files) < min_cnt:
            errors.append(f"[image:{slot_id}] {rule['label']}: found {len(files)} file(s), required >= {min_cnt}")
            rows.append(f"| 图片 · {rule['label']} | *(缺失)* | - | - | ❌ 少于 {min_cnt} 张 |")
            continue
        for fp in files:
            if not fp.is_file():
                errors.append(f"[image:{slot_id}] file not found: {fp}")
                rows.append(f"| 图片 · {rule['label']} | `{fp.name}` | - | - | ❌ 文件不存在 |")
                continue
            ext = fp.suffix.lower().lstrip(".")
            meta = probe_media(ffprobe, fp)
            kb = meta["size_bytes"] / 1024.0
            slot_errs: list[str] = []
            if rule.get("formats") and ext not in rule["formats"]:
                slot_errs.append(f"格式 `{ext}` 不在允许列表 {rule['formats']}")
            if rule.get("width") and meta["width"] != int(rule["width"]):
                slot_errs.append(f"宽 {meta['width']} != {rule['width']}")
            if rule.get("height") and meta["height"] != int(rule["height"]):
                slot_errs.append(f"高 {meta['height']} != {rule['height']}")
            if rule.get("max_kb") and meta["size_bytes"] > float(rule["max_kb"]) * 1024:
                slot_errs.append(f"体积 {kb:.1f}KB > {rule['max_kb']}KB")
            for e in slot_errs:
                errors.append(f"[image:{slot_id}] {fp.name}: {e}")
            status = "✅ PASS" if not slot_errs else "❌ " + "；".join(slot_errs)
            rows.append(
                f"| 图片 · {rule['label']} | `{fp.name}` | `{meta['width']}×{meta['height']}` ({ext.upper()}) | `{kb:.1f} KB` | {status} |"
            )

    # 2. Video slots
    vid_inputs = manifest.get("videos") or {}
    for slot_id, rule in (profile.get("video_slots") or {}).items():
        files = resolve_files(vid_inputs.get(slot_id), base_dir)
        if not files:
            continue
        for fp in files:
            if not fp.is_file():
                errors.append(f"[video:{slot_id}] file not found: {fp}")
                rows.append(f"| 视频 · {rule['label']} | `{fp.name}` | - | - | ❌ 文件不存在 |")
                continue
            meta = probe_media(ffprobe, fp)
            mb = meta["size_bytes"] / (1024 * 1024)
            slot_errs = []
            slot_warns = []
            if rule.get("min_width") and meta["width"] < int(rule["min_width"]):
                slot_errs.append(f"宽 {meta['width']} < {rule['min_width']}")
            if rule.get("min_height") and meta["height"] < int(rule["min_height"]):
                slot_errs.append(f"高 {meta['height']} < {rule['min_height']}")
            if rule.get("aspect") and not check_aspect(meta["width"], meta["height"], rule["aspect"]):
                slot_errs.append(f"宽高比 {meta['width']}×{meta['height']} 不符 {rule['aspect']}")
            if rule.get("min_duration_sec") and meta["duration"] < float(rule["min_duration_sec"]):
                slot_errs.append(f"时长 {meta['duration']:.2f}s < {rule['min_duration_sec']}s")
            if rule.get("max_duration_sec") and meta["duration"] > float(rule["max_duration_sec"]):
                slot_errs.append(f"时长 {meta['duration']:.2f}s > {rule['max_duration_sec']}s")
            if rule.get("min_fps") and meta["fps"] < float(rule["min_fps"]):
                slot_errs.append(f"帧率 {meta['fps']:.1f}fps < {rule['min_fps']}fps")
            elif rule.get("warn_below_fps") and meta["fps"] < float(rule["warn_below_fps"]):
                slot_warns.append(f"帧率 {meta['fps']:.1f}fps < {rule['warn_below_fps']}fps（建议实机锁定 30fps）")
            if rule.get("video_codecs") and meta["v_codec"] not in rule["video_codecs"]:
                slot_errs.append(f"视频编码 `{meta['v_codec']}` 需为 {rule['video_codecs']}")
            if rule.get("audio_codecs") and meta["a_codec"] not in rule["audio_codecs"]:
                slot_errs.append(f"音频编码 `{meta['a_codec'] or '无音轨'}` 需为 {rule['audio_codecs']}")
            if rule.get("max_mb") and mb > float(rule["max_mb"]):
                slot_errs.append(f"体积 {mb:.2f}MB > {rule['max_mb']}MB")
            for e in slot_errs:
                errors.append(f"[video:{slot_id}] {fp.name}: {e}")
            for w in slot_warns:
                warnings.append(f"[video:{slot_id}] {fp.name}: {w}")
            if slot_errs:
                status = "❌ " + "；".join(slot_errs)
            elif slot_warns:
                status = "⚠️ " + "；".join(slot_warns)
            else:
                status = "✅ PASS"
            rows.append(
                f"| 视频 · {rule['label']} | `{fp.name}` | `{meta['width']}×{meta['height']}` · `{meta['fps']:.1f}fps` · `{meta['duration']:.2f}s` | `{mb:.2f} MB` ({meta['v_codec']}/{meta['a_codec']}) | {status} |"
            )

    # 3. Copy length budgets (exact character count including punctuation)
    copy_inputs = manifest.get("copy") or {}
    for copy_id, rule in (profile.get("copy_limits") or {}).items():
        if copy_id not in copy_inputs:
            continue
        val = copy_inputs[copy_id]
        items = list(val) if isinstance(val, list) else [str(val)]
        max_c = int(rule["max_chars"])
        min_c = int(rule.get("min_chars", 1))
        for idx, text in enumerate(items, start=1):
            t = str(text)
            n = len(t)
            tag = f"{rule['label']} #{idx}" if isinstance(val, list) else rule["label"]
            if n > max_c:
                errors.append(f"[copy:{copy_id}] {tag}: {n}/{max_c} 字超限 -> '{t}'")
                rows.append(f"| 文案 · {tag} | `{t}` | `{n}/{max_c} 字` | - | ❌ 超限 |")
            elif n < min_c:
                warnings.append(f"[copy:{copy_id}] {tag}: {n} 字过短（建议 >= {min_c} 字）")
                rows.append(f"| 文案 · {tag} | `{t}` | `{n}/{max_c} 字` | - | ⚠️ 偏短 |")
            else:
                rows.append(f"| 文案 · {tag} | `{t}` | `{n}/{max_c} 字` | - | ✅ PASS |")

    print(f"# 渠道运营素材合规校验报告（`{args.profile}` · {profile.get('label', '')}）\n")
    print("| 物料位 | 文件 / 文案 | 规格实测 | 体积 / 编码 | 结果 |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(r)
    print(f"\n- 错误：**`{len(errors)}`** | 告警：**`{len(warnings)}`**")
    for e in errors:
        print(f"  - ERROR: {e}")
    for w in warnings:
        print(f"  - WARN : {w}")
    if not errors:
        print("\n✅ 全部硬规格与字数红线校验通过！")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
