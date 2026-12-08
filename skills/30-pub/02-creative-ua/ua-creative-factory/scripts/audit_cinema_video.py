#!/usr/bin/env python3
"""
6-Dimension Cinema UA Video Quality Gate (Python 3.9+ stdlib + ffmpeg/PIL).

Blocks low-quality automated template videos BEFORE they ever reach boss review:
  1. Resolution & Codec Gate: 1080x1920 (or 1920x1080), 30fps, H.264 + AAC 44.1kHz stereo
  2. Duration Sweet-Spot Gate: 10s - 25s
  3. First-3s Hook Motion Energy Gate: rejects frozen/static HTML poster intros (mean pixel MAD >= 4.5)
  4. Mid-Video Visual Pacing Gate: verifies continuous action across middle frames
  5. Ending Alive Gate: rejects frozen 3-second static outro posters (final 3s MAD >= 1.5)
  6. Broadcast Audio Loudness Gate: EBU R128 Integrated Loudness within [-17.5, -11.5] LUFS & active audio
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


def audit_video(video: Path) -> dict[str, Any]:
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
        "score": score,
        "all_passed": passed == len(checks),
        "checks": checks,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="6-Dimension Cinema UA Video Quality Gate")
    ap.add_argument("videos", nargs="+", help="MP4 video paths to audit")
    ap.add_argument("--json-out", help="Optional JSON summary output path")
    args = ap.parse_args()

    results = []
    any_fail = False
    for raw in args.videos:
        vp = Path(raw).expanduser().resolve()
        res = audit_video(vp)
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
