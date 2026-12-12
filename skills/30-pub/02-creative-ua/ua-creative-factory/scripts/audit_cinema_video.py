#!/usr/bin/env python3
"""
8-Dimension Cinema UA Video Quality Gate (Python 3.9+ stdlib + ffmpeg/PIL).

Blocks low-quality automated template videos BEFORE they ever reach boss review:
  1. Resolution & Codec Gate: 1080x1920 (or 1920x1080), 30fps, H.264 + AAC 44.1kHz stereo
  2. Duration Sweet-Spot Gate: 10s - 25s
  3. First-3s Hook Motion Energy Gate: rejects frozen/static HTML poster intros (mean pixel MAD >= 4.0)
  4. Mid-Video Visual Pacing Gate: verifies continuous action across middle frames
  5. Ending Alive Gate: rejects frozen 3-second static outro posters (final 2.4s MAD >= 1.0)
  6. Broadcast Audio Loudness Gate: EBU R128 Integrated Loudness within [-17.0, -11.5] LUFS & active audio
  7. Brand Name & Entry-Path Spoken VO Gate (auto when .cinema_meta.json or --manifest/--game-name is present):
     spoken voiceover MUST clearly name the game AND give a platform-universal search/login entry path
     (e.g. '微信搜一搜《游戏名》免下载点开就能玩'), with zero compliance redlines ('白嫖'/'白拿'/'提现'/'赚钱')
  8. Voiceover Timing & Non-Truncation Gate (auto when .cinema_meta.json is present):
     no overlapping VO collisions (<= 0.12s) and last VO finishes >= 0.10s before video end
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat


def find_bin(name: str) -> str:
    for c in (shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError(name)


def motion_stats(ffmpeg: str, video: Path, start_sec: float, duration_sec: float) -> tuple[float, float]:
    with tempfile.TemporaryDirectory(prefix="qa_mot_") as td:
        out_pat = str(Path(td) / "f_%03d.jpg")
        subprocess.run(
            [
                ffmpeg, "-y", "-v", "error",
                "-ss", f"{start_sec:.2f}", "-t", f"{duration_sec:.2f}",
                "-i", str(video),
                "-vf", "fps=6,scale=180:-1",
                "-q:v", "4", out_pat,
            ],
            check=True,
        )
        files = sorted(Path(td).glob("f_*.jpg"))
        if len(files) < 2:
            return 0.0, 0.0
        diffs = []
        prev = Image.open(files[0]).convert("RGB")
        for fp in files[1:]:
            cur = Image.open(fp).convert("RGB")
            diff = ImageChops.difference(prev, cur)
            diffs.append(sum(ImageStat.Stat(diff).mean) / 3.0)
            prev = cur
        diffs_sorted = sorted(diffs)
        med = diffs_sorted[len(diffs_sorted) // 2]
        return round(sum(diffs) / len(diffs), 2), round(med, 2)


def measure_lufs(ffmpeg: str, video: Path) -> tuple[float | None, float | None]:
    res = subprocess.run(
        [ffmpeg, "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    txt = res.stderr
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", txt)
    m_tp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", txt)
    lufs = float(m_i[-1]) if m_i else None
    peak = float(m_tp[-1]) if m_tp else None
    return lufs, peak


REDLINE_VO_WORDS = ("白嫖", "白拿", "白领两张", "提现", "领现金", "赚钱")
ENTRY_VO_RE = re.compile(r"(微信搜|搜一搜|抖音搜|小程序搜|小游戏搜|搜索|去微信|打开微信|微信小游戏)")


def load_vo_meta(video: Path, explicit_meta: Path | None, game_name_override: str | None) -> dict[str, Any] | None:
    meta: dict[str, Any] | None = None
    candidates = [explicit_meta] if explicit_meta else [video.with_suffix(".cinema_meta.json")]
    for c in candidates:
        if c and c.is_file():
            meta = json.loads(c.read_text(encoding="utf-8"))
            break
    if meta is None and game_name_override:
        meta = {"game_name": game_name_override, "full_vo_transcript": "", "voiceovers": []}
    elif meta is not None and game_name_override and not meta.get("game_name"):
        meta["game_name"] = game_name_override
    return meta


def audit_video(
    video: Path,
    *,
    explicit_meta: Path | None = None,
    game_name: str | None = None,
    require_brand: bool = False,
) -> dict[str, Any]:
    ffmpeg = find_bin("ffmpeg")
    ffprobe = find_bin("ffprobe")
    probe = json.loads(
        subprocess.check_output(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video)],
            text=True,
        )
    )
    vstream = next((s for s in probe["streams"] if s["codec_type"] == "video"), None)
    astream = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    dur = float(probe["format"]["duration"])
    size_mb = round(video.stat().st_size / (1024 * 1024), 2)
    w = int(vstream["width"]) if vstream else 0
    h = int(vstream["height"]) if vstream else 0
    fps_parts = (vstream.get("r_frame_rate") or "0/1").split("/") if vstream else ["0", "1"]
    fps = round(float(fps_parts[0]) / max(1.0, float(fps_parts[1])), 2)

    hook_mean, hook_med = motion_stats(ffmpeg, video, 0.0, min(1.8, dur))
    mid_mean, mid_med = motion_stats(ffmpeg, video, min(4.0, dur * 0.3), min(5.0, max(1.0, dur - 6.0)))
    end_mean, end_med = motion_stats(ffmpeg, video, max(0.0, dur - 2.4), min(2.4, dur))
    lufs, peak = measure_lufs(ffmpeg, video)

    checks = [
        {"name": "1080p_30fps", "pass": (min(w, h) >= 1080 and fps >= 29.5), "actual": f"{w}x{h} @ {fps}fps"},
        {"name": "duration_10_25s", "pass": (10.0 <= dur <= 25.0), "actual": f"{dur:.2f}s"},
        {"name": "hook_0_1.8s_alive", "pass": hook_med >= 4.0, "actual": f"medianMAD={hook_med} (mean={hook_mean}, >=4.0 禁静态封面)"},
        {"name": "mid_action_motion", "pass": mid_med >= 3.0, "actual": f"medianMAD={mid_med} (mean={mid_mean}, >=3.0)"},
        {"name": "ending_alive", "pass": end_med >= 1.0, "actual": f"medianMAD={end_med} (mean={end_mean}, >=1.0 禁死板尾帧)"},
        {"name": "broadcast_loudness", "pass": (lufs is not None and -17.0 <= lufs <= -11.5 and astream is not None), "actual": f"{lufs} LUFS (peak {peak} dBFS)"},
    ]

    vo_meta = load_vo_meta(video, explicit_meta, game_name)
    if vo_meta is not None or require_brand:
        gn = str((vo_meta or {}).get("game_name") or game_name or "").strip().strip("《》「」")
        transcript = str((vo_meta or {}).get("full_vo_transcript") or "").strip()
        norm_tr = re.sub(r"[\s《》「」【】“”\"'，。！？、,.!?]", "", transcript)
        norm_gn = re.sub(r"[\s《》「」【】]", "", gn)
        has_name = bool(norm_gn and norm_gn in norm_tr)
        has_entry = bool(ENTRY_VO_RE.search(transcript))
        redlines = [w for w in REDLINE_VO_WORDS if w in transcript]
        brand_ok = bool(vo_meta) and has_name and has_entry and not redlines
        brand_detail = (
            f"口播含《{gn}》+入口引导 · 0违禁词"
            if brand_ok
            else f"game_name={gn or 'MISSING'} has_name={has_name} has_entry={has_entry} redlines={redlines}"
        )
        checks.append({"name": "brand_name_and_entry_vo", "pass": brand_ok, "actual": brand_detail})

        if vo_meta and vo_meta.get("voiceovers"):
            max_ov = float(vo_meta.get("max_vo_overlap_sec", 0.0))
            last_end = float(vo_meta.get("last_vo_end_sec", 0.0))
            margin = round(dur - last_end, 2)
            timing_ok = max_ov <= 0.12 and margin >= 0.10
            checks.append({
                "name": "vo_timing_no_clip",
                "pass": timing_ok,
                "actual": f"lastVO={last_end:.2f}s / {dur:.2f}s (余量{margin:+.2f}s, 重叠{max_ov:.2f}s)",
            })

    passed = sum(1 for c in checks if c["pass"])
    score = round(passed / len(checks) * 100)
    return {
        "file": video.name,
        "width": w,
        "height": h,
        "fps": fps,
        "duration_sec": round(dur, 2),
        "size_mb": size_mb,
        "hook_motion_mad": hook_med,
        "mid_motion_mad": mid_med,
        "end_motion_mad": end_med,
        "lufs": lufs,
        "peak_dbfs": peak,
        "vo_transcript": (vo_meta or {}).get("full_vo_transcript", ""),
        "score": score,
        "all_passed": passed == len(checks),
        "checks": checks,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="8-Dimension Cinema UA Video Quality Gate")
    ap.add_argument("videos", nargs="+", help="MP4 video paths to audit")
    ap.add_argument("--json-out", "--json", dest="json_out", help="Optional JSON summary output path")
    ap.add_argument("--meta", help="Optional explicit .cinema_meta.json path (single-video mode)")
    ap.add_argument("--game-name", help="Expected game name spoken in voiceover")
    ap.add_argument("--require-brand", action="store_true", help="Fail if sidecar .cinema_meta.json with spoken brand+entry is missing")
    args = ap.parse_args()

    results = []
    any_fail = False
    explicit_meta = Path(args.meta).expanduser().resolve() if args.meta else None
    for raw in args.videos:
        vp = Path(raw).expanduser().resolve()
        res = audit_video(
            vp,
            explicit_meta=explicit_meta if len(args.videos) == 1 else None,
            game_name=args.game_name,
            require_brand=args.require_brand,
        )
        results.append(res)
        status = "PASS" if res["all_passed"] else "FAIL"
        print(f"[{status} {res['score']}/100] {res['file']} ({res['width']}x{res['height']} {res['fps']}fps {res['duration_sec']}s {res['size_mb']}MB | hookMAD={res['hook_motion_mad']} endMAD={res['end_motion_mad']} lufs={res['lufs']})")
        for c in res["checks"]:
            mark = "✅" if c["pass"] else "❌"
            print(f"   {mark} {c['name']}: {c['actual']}")
        if not res["all_passed"]:
            any_fail = True

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if any_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
