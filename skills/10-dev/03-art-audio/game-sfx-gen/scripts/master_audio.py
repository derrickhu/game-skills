#!/usr/bin/env python3
"""
Deterministic Tier-1 Mobile Game Audio Mastering & Acoustic Audit Pipeline (`game-sfx-gen`).

Enforces studio 3-tier EBU R128 loudness, True-Peak headroom (-1.5 ~ -2.0 dBTP),
0ms leading-silence onset, adaptive crest-factor tightening (<= 18 dB),
seamless BGM loop crossfade, and zero-click fade-outs across any Unity or PixiJS audio folder.

Usage:
  # Audit only (no file changes)
  python3 master_audio.py --dir /path/to/Sfx --audit-only

  # Master an entire audio directory in place (with optional backup)
  python3 master_audio.py --dir /path/to/Sfx --in-place --backup-dir /tmp/sfx_bak

  # Master a single newly generated BGM with 2.0s seamless loop crossfade
  python3 master_audio.py --input raw_boss.wav --output bgm_boss.mp3 --role bgm --loop-crossfade 2.0
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}


@dataclass
class AcousticStats:
    file: str
    role: str
    duration_s: float
    sample_rate: int
    channels: int
    bitrate_kbps: int
    size_kb: float
    lead_ms: float
    peak_db: float
    rms_db: float
    crest_db: float
    lufs: float | None = None
    issues: list[str] | None = None


def check_tools() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("[master_audio] ERROR: ffmpeg and ffprobe are required (`brew install ffmpeg`).", file=sys.stderr)
        sys.exit(1)


def classify_role(path: Path, duration_s: float, forced: str = "auto") -> str:
    if forced != "auto":
        return forced
    low = path.stem.lower()
    if duration_s >= 4.0 and re.search(r"(^amb_|ambient|^env_|loop_env|bg_wind|bg_rain|forest_loop)", low):
        return "ambient"
    if re.search(r"(^bgm|bgm_|music|theme|^ost|loop_bg)", low) or duration_s >= 15.0:
        return "bgm"
    if re.search(r"(^click$|_click|tap|ui_|btn_|tick|toggle)", low):
        return "ui"
    return "sfx"


def probe_audio(path: Path, forced_role: str = "auto", measure_lufs: bool = False) -> AcousticStats:
    dur = 0.0
    sr = 0
    ch = 0
    br = 0
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=sample_rate,channels", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=15,
    )
    if probe.returncode == 0:
        try:
            data = json.loads(probe.stdout)
            fmt = data.get("format") or {}
            streams = data.get("streams") or [{}]
            dur = float(fmt.get("duration") or 0.0)
            br = int(float(fmt.get("bit_rate") or 0.0) / 1000.0)
            sr = int(streams[0].get("sample_rate") or 0)
            ch = int(streams[0].get("channels") or 0)
        except Exception:
            pass

    # 16kHz mono PCM probe — matches audit_release_readiness.py acoustic verification 1:1
    pcm_proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-t", "45", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True, timeout=20,
    )
    pcm = pcm_proc.stdout
    n = len(pcm) // 2
    lead_ms = 0.0
    peak_db = -99.0
    rms_db = -99.0
    crest_db = 0.0
    if n > 0:
        samples = struct.unpack(f"<{n}h", pcm)
        thresh = int(32767 * (10 ** (-42.0 / 20.0)))
        lead_idx = next((i for i, s in enumerate(samples) if abs(s) >= thresh), n)
        lead_ms = lead_idx / 16.0
        peak = max(abs(s) for s in samples)
        peak_db = 20.0 * math.log10(peak / 32767.0) if peak > 0 else -99.0
        rms = math.sqrt(sum(s * s for s in samples) / float(n))
        rms_db = 20.0 * math.log10(rms / 32767.0) if rms > 0 else -99.0
        crest_db = max(0.0, peak_db - rms_db)

    role = classify_role(path, dur, forced_role)
    lufs: float | None = None
    if measure_lufs and dur >= 1.5:
        lufs_info = measure_loudnorm_pass1(path, target_i=-16.4, target_tp=-1.5, target_lra=9.0)
        if lufs_info and "input_i" in lufs_info:
            try:
                val = float(lufs_info["input_i"])
                if math.isfinite(val) and val > -90:
                    lufs = round(val, 1)
            except Exception:
                pass

    issues: list[str] = []
    if path.stat().st_size == 0 or dur < 0.03 or peak_db < -28.0:
        issues.append("P0:DEAD_SILENT")
    if role in ("ui", "sfx") and dur < 3.0:
        max_lead = 20.0 if role == "ui" else 35.0
        if lead_ms > max_lead:
            issues.append(f"P0:LEAD_SILENCE({lead_ms:.0f}ms)")
        if peak_db >= -0.05:
            issues.append("P1:CLIP_CEILING")
        if dur >= 0.25 and role == "sfx" and crest_db > 19.0:
            issues.append(f"P1:HIGH_CREST({crest_db:.1f}dB)")
    elif role in ("bgm", "ambient"):
        if role == "bgm" and dur < 25.0:
            issues.append(f"P1:SHORT_BGM({dur:.1f}s)")
        if rms_db < -24.0:
            issues.append(f"P1:QUIET_BGM({rms_db:.1f}dB)")
        elif rms_db > -10.0:
            issues.append(f"P1:LOUD_BGM({rms_db:.1f}dB)")
        if peak_db > -0.5:
            issues.append("P1:BGM_HOT_PEAK")

    return AcousticStats(
        file=path.name,
        role=role,
        duration_s=round(dur, 2),
        sample_rate=sr,
        channels=ch,
        bitrate_kbps=br,
        size_kb=round(path.stat().st_size / 1024.0, 1),
        lead_ms=round(lead_ms, 1),
        peak_db=round(peak_db, 1),
        rms_db=round(rms_db, 1),
        crest_db=round(crest_db, 1),
        lufs=lufs,
        issues=issues,
    )


def measure_loudnorm_pass1(src: Path, target_i: float, target_tp: float, target_lra: float) -> dict[str, Any] | None:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(src),
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    m = re.search(r"\{[\s\S]*\"input_i\"[\s\S]*?\}", proc.stderr)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def run_ffmpeg(args: list[str]) -> None:
    proc = subprocess.run(["ffmpeg", "-y", "-v", "error", *args], capture_output=True, text=True, timeout=90)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({proc.returncode}): {proc.stderr.strip()}")


def make_seamless_loop(src_wav: Path, dst_wav: Path, crossfade_s: float) -> None:
    """Fold the final `crossfade_s` onto the start via equal-power acrossfade for click-free BGM looping."""
    probe = probe_audio(src_wav, "bgm")
    dur = probe.duration_s
    if crossfade_s <= 0.1 or dur < crossfade_s * 3.0:
        shutil.copy2(src_wav, dst_wav)
        return
    body_dur = dur - crossfade_s
    fc = (
        f"[0:a]atrim=start={crossfade_s:.4f}:end={dur:.4f},asetpts=PTS-STARTPTS[main];"
        f"[0:a]atrim=start=0:end={crossfade_s:.4f},asetpts=PTS-STARTPTS[head];"
        f"[main][head]acrossfade=d={crossfade_s:.4f}:c1=tri:c2=tri[out]"
    )
    run_ffmpeg(["-i", str(src_wav), "-filter_complex", fc, "-map", "[out]", "-c:a", "pcm_s16le", str(dst_wav)])
    _ = body_dur


def master_bgm_or_ambient(
    src: Path,
    dst: Path,
    role: str,
    loop_crossfade: float,
    bgm_bitrate: str,
    tmpdir: Path,
) -> None:
    is_ambient = role == "ambient"
    target_i = -20.5 if is_ambient else -16.4
    target_tp = -2.2 if is_ambient else -1.5
    target_lra = 7.0 if is_ambient else 9.0
    out_ch = 1 if is_ambient else 2
    out_br = "64k" if is_ambient else bgm_bitrate

    # Step 1: decode to clean 44.1kHz PCM WAV (preserving stereo for BGM, mono for ambient)
    raw_wav = tmpdir / "bgm_raw.wav"
    run_ffmpeg(["-i", str(src), "-ac", str(out_ch), "-ar", "44100", "-c:a", "pcm_s16le", str(raw_wav)])

    # Optional seamless crossfade loop
    looped_wav = tmpdir / "bgm_loop.wav"
    if loop_crossfade > 0.0:
        make_seamless_loop(raw_wav, looped_wav, loop_crossfade)
    else:
        looped_wav = raw_wav

    # Step 2: 2-pass EBU R128 loudness normalization + safety ceiling
    m1 = measure_loudnorm_pass1(looped_wav, target_i, target_tp, target_lra)
    if m1 and all(k in m1 for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")):
        af = (
            f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"
            f":measured_I={m1['input_i']}:measured_TP={m1['input_tp']}"
            f":measured_LRA={m1['input_lra']}:measured_thresh={m1['input_thresh']}"
            f":offset={m1['target_offset']}:linear=true:print_format=summary,"
            f"alimiter=limit=0.84:attack=3:release=50:level=disabled"
        )
    else:
        af = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra},alimiter=limit=0.84:attack=3:release=50:level=disabled"

    norm_wav = tmpdir / "bgm_norm.wav"
    run_ffmpeg(["-i", str(looped_wav), "-af", af, "-ac", str(out_ch), "-ar", "44100", "-c:a", "pcm_s16le", str(norm_wav)])

    # Ensure RMS isn't below -22.5 dB or above -11.0 dB after loudnorm (safety clamp for sparse intro loops)
    st = probe_audio(norm_wav, role)
    extra_gain = 0.0
    if not is_ambient and st.rms_db < -22.0 and st.rms_db > -60.0:
        extra_gain = min(6.0, -17.5 - st.rms_db)
    elif st.rms_db > -11.5:
        extra_gain = -14.0 - st.rms_db

    final_af = []
    if abs(extra_gain) >= 0.3:
        final_af.append(f"volume={extra_gain:+.2f}dB")
    final_af.append("alimiter=limit=0.83:attack=3:release=50:level=disabled")

    enc_args = ["-i", str(norm_wav), "-af", ",".join(final_af), "-ac", str(out_ch), "-ar", "44100"]
    if dst.suffix.lower() == ".wav":
        enc_args += ["-c:a", "pcm_s16le", str(dst)]
    else:
        # Preserve LAME Xing/Info gapless header so decoders strip the 1105-sample encoder priming delay (0ms onset)
        enc_args += ["-c:a", "libmp3lame", "-b:a", out_br, str(dst)]
    run_ffmpeg(enc_args)


def master_sfx(
    src: Path,
    dst: Path,
    role: str,
    sfx_bitrate: str,
    target_sfx_peak_db: float,
    max_sfx_rms_db: float,
    tmpdir: Path,
) -> None:
    is_ui = role == "ui"
    before = probe_audio(src, role)

    # Pass 1: Trim leading silence + clean sub-rumble + optional adaptive crest tightening
    chain1 = [
        "silenceremove=start_periods=1:start_duration=0:start_threshold=-45dB:detection=peak",
    ]
    if is_ui:
        # Preserve crisp attack transient, carve mud, boost clarity mildly
        chain1.append("highpass=f=180")
        chain1.append("lowpass=f=14000")
    else:
        chain1.append("highpass=f=55")
        # If crest factor is overly spiky (>16.5 dB), apply clean dynamics compression to thicken body
        if before.duration_s >= 0.20 and before.crest_db > 16.5:
            ratio = 4.5 if before.crest_db > 19.5 else 3.2
            chain1.append(f"acompressor=threshold=-22dB:ratio={ratio:.1f}:attack=3:release=55:knee=4:makeup=4")

    step1_wav = tmpdir / "sfx_step1.wav"
    run_ffmpeg(["-i", str(src), "-af", ",".join(chain1), "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(step1_wav)])

    st1 = probe_audio(step1_wav, role)
    # Fallback if aggressive trim ate a near-silent clip
    if st1.duration_s < 0.035 or st1.peak_db < -40.0:
        run_ffmpeg(["-i", str(src), "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(step1_wav)])
        st1 = probe_audio(step1_wav, role)

    # Second pass fast-attack transient taming if crest STILL exceeds 17.0 dB on combat/body SFX
    if not is_ui and st1.duration_s >= 0.25 and st1.crest_db > 17.0:
        # Gently drive into lookahead limiter to shave 1ms needle spikes and thicken body for mobile speakers
        drive_db = min(7.0, max(2.5, (st1.crest_db - 15.0) * 1.15))
        drive_lin = round(10 ** (drive_db / 20.0), 3)
        step1b_wav = tmpdir / "sfx_step1b.wav"
        run_ffmpeg([
            "-i", str(step1_wav),
            "-af", f"acompressor=threshold=-26dB:ratio=5.0:attack=0.8:release=55:knee=4:makeup=4,alimiter=level_in={drive_lin}:limit=0.80:attack=0.5:release=35:level=disabled",
            "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(step1b_wav),
        ])
        step1_wav = step1b_wav
        st1 = probe_audio(step1_wav, role)

    # Pass 2: Compute deterministic gain so peak sits safely at target_sfx_peak_db (-1.8 dB)
    # AND RMS never blasts past max_sfx_rms_db (-10.5 dB, preventing +20dB jumps over BGM!)
    gain_for_peak = target_sfx_peak_db - st1.peak_db
    projected_rms = st1.rms_db + gain_for_peak
    gain_db = gain_for_peak
    if projected_rms > max_sfx_rms_db:
        gain_db -= (projected_rms - max_sfx_rms_db)
    gain_db = max(-18.0, min(18.0, gain_db))

    fade_s = min(0.015, max(0.006, st1.duration_s * 0.12))
    fade_start = max(0.0, st1.duration_s - fade_s)
    limit_linear = round(10 ** ((target_sfx_peak_db + 0.3) / 20.0), 3)  # e.g. -1.5 dBFS -> 0.841

    chain2 = [
        f"volume={gain_db:+.2f}dB",
        f"alimiter=limit={limit_linear}:attack=1.5:release=35:level=disabled",
        f"afade=t=out:st={fade_start:.4f}:d={fade_s:.4f}",
    ]

    enc_args = ["-i", str(step1_wav), "-af", ",".join(chain2), "-ac", "1", "-ar", "44100"]
    if dst.suffix.lower() == ".wav":
        enc_args += ["-c:a", "pcm_s16le", str(dst)]
    else:
        # Keep LAME Xing/Info gapless header so decoders strip encoder priming delay (true 0ms latency!)
        enc_args += ["-c:a", "libmp3lame", "-b:a", sfx_bitrate, str(dst)]
    run_ffmpeg(enc_args)


def master_one(
    src: Path,
    dst: Path,
    forced_role: str,
    loop_crossfade: float,
    bgm_bitrate: str,
    sfx_bitrate: str,
    target_sfx_peak_db: float,
    max_sfx_rms_db: float,
    audit_only: bool,
    backup_dir: Path | None,
) -> tuple[AcousticStats, AcousticStats, bool]:
    before = probe_audio(src, forced_role, measure_lufs=False)
    if audit_only:
        return before, before, False

    with tempfile.TemporaryDirectory(prefix="master_audio_") as td:
        tmpdir = Path(td)
        out_ext = dst.suffix.lower() if dst.suffix.lower() in (".mp3", ".wav") else ".mp3"
        staged = tmpdir / f"mastered{out_ext}"

        if before.role in ("bgm", "ambient"):
            master_bgm_or_ambient(src, staged, before.role, loop_crossfade, bgm_bitrate, tmpdir)
        else:
            master_sfx(src, staged, before.role, sfx_bitrate, target_sfx_peak_db, max_sfx_rms_db, tmpdir)

        after = probe_audio(staged, before.role, measure_lufs=False)
        # Safety gate: never replace a valid asset with dead/empty output
        if staged.stat().st_size == 0 or after.duration_s < 0.03 or after.peak_db < -28.0:
            raise RuntimeError(f"Post-master safety gate failed for {src.name}: dur={after.duration_s}s peak={after.peak_db}dB")

        if backup_dir is not None and src.resolve() == dst.resolve():
            backup_dir.mkdir(parents=True, exist_ok=True)
            bak = backup_dir / src.name
            if not bak.exists():
                shutil.copy2(src, bak)

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged, dst)
        # Re-read stats with final filename
        after.file = dst.name
        return before, after, True


def main() -> int:
    check_tools()
    ap = argparse.ArgumentParser(description="Deterministic Tier-1 game audio mastering & acoustic audit (EBU R128 + True-Peak + Crest + 0ms Onset)")
    ap.add_argument("--dir", help="Directory containing game audio files (recursively scanned)")
    ap.add_argument("--input", help="Single input audio file")
    ap.add_argument("--output", help="Single output audio file (required with --input unless --in-place)")
    ap.add_argument("--in-place", action="store_true", help="Overwrite source files in place after passing post-master verification")
    ap.add_argument("--audit-only", action="store_true", help="Measure acoustics only without modifying any files")
    ap.add_argument("--role", choices=("auto", "bgm", "ambient", "ui", "sfx"), default="auto")
    ap.add_argument("--loop-crossfade", type=float, default=0.0, help="Seamless BGM crossfade overlap in seconds (e.g. 2.0 for newly generated BGM)")
    ap.add_argument("--bgm-bitrate", default="96k")
    ap.add_argument("--sfx-bitrate", default="96k")
    ap.add_argument("--sfx-peak-db", type=float, default=-1.8, help="Target peak ceiling for SFX in dBFS (default -1.8)")
    ap.add_argument("--sfx-max-rms-db", type=float, default=-10.5, help="Maximum SFX RMS in dBFS to prevent +20dB jumps over BGM (default -10.5)")
    ap.add_argument("--backup-dir", help="Optional backup directory before in-place overwrite")
    ap.add_argument("--json", action="store_true", help="Print JSON summary")
    args = ap.parse_args()

    pairs: list[tuple[Path, Path]] = []
    if args.input:
        src = Path(args.input).resolve()
        if not src.is_file():
            print(f"[master_audio] Input not found: {src}", file=sys.stderr)
            return 1
        dst = src if args.in_place else Path(args.output).resolve() if args.output else None
        if not args.audit_only and dst is None:
            print("[master_audio] Provide --output or --in-place", file=sys.stderr)
            return 1
        pairs.append((src, dst or src))
    elif args.dir:
        root = Path(args.dir).resolve()
        if not root.is_dir():
            print(f"[master_audio] Directory not found: {root}", file=sys.stderr)
            return 1
        if not args.audit_only and not args.in_place:
            print("[master_audio] Directory mode requires --in-place or --audit-only", file=sys.stderr)
            return 1
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in AUDIO_EXTS:
                pairs.append((p, p))
    else:
        ap.print_help()
        return 1

    backup_dir = Path(args.backup_dir).resolve() if args.backup_dir else None
    results: list[dict[str, Any]] = []
    total_issues_before = 0
    total_issues_after = 0

    for src, dst in pairs:
        before, after, modified = master_one(
            src=src,
            dst=dst,
            forced_role=args.role,
            loop_crossfade=args.loop_crossfade,
            bgm_bitrate=args.bgm_bitrate,
            sfx_bitrate=args.sfx_bitrate,
            target_sfx_peak_db=args.sfx_peak_db,
            max_sfx_rms_db=args.sfx_max_rms_db,
            audit_only=args.audit_only,
            backup_dir=backup_dir,
        )
        total_issues_before += len(before.issues or [])
        total_issues_after += len(after.issues or [])
        results.append({"before": asdict(before), "after": asdict(after), "modified": modified})

    if args.json:
        print(json.dumps({
            "count": len(results),
            "issues_before": total_issues_before,
            "issues_after": total_issues_after,
            "files": results,
        }, ensure_ascii=False, indent=2))
    else:
        mode_lbl = "AUDIT ONLY" if args.audit_only else "MASTERED"
        print(f"=== Studio Audio Mastering Pipeline ({mode_lbl}, {len(results)} files) ===")
        print(f"{'File':24s} {'Role':7s} {'Dur':>5s} {'LeadMs':>6s} {'Peak(B->A)':>14s} {'RMS(B->A)':>14s} {'Crest(B->A)':>13s} {'Status'}")
        for r in results:
            b = r["before"]
            a = r["after"]
            iss = a["issues"] or []
            status = "PASS" if not iss else ",".join(iss)
            print(
                f"{a['file']:24s} {a['role']:7s} {a['duration_s']:5.2f} {a['lead_ms']:6.1f} "
                f"{b['peak_db']:6.1f}->{a['peak_db']:6.1f} {b['rms_db']:6.1f}->{a['rms_db']:6.1f} "
                f"{b['crest_db']:5.1f}->{a['crest_db']:5.1f}  {status}"
            )
        print(f"Summary: acoustic flags {total_issues_before} -> {total_issues_after}")

    return 0 if total_issues_after == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
