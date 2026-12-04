#!/usr/bin/env python3
"""
Generic Smooth 30fps Real-Gameplay Promo Video Composer (Engine- & Project-Agnostic, Python 3.9+ stdlib).

Composes silky-smooth constant-FPS H.264 + AAC MP4 promo videos from:
  - Lockstep image sequences (e.g., Unity Time.captureFramerate=30 ReadPixels or Web canvas dumps)
  - OR existing MP4/MOV real-gameplay captures

Supports portrait promo, landscape branded stage (mounting portrait footage into a
configurable rounded frame), native landscape promo, and 0-second pure-gameplay mode,
with strict duration-window validation (e.g., WeChat 10-20s).

Usage:
  python3 compose_promo_video.py video_manifest.json --out-dir ./out/video
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def find_bin(name: str, override: str | None = None) -> str:
    env_key = f"{name.upper()}_BIN"
    candidates = [
        override,
        os.environ.get(env_key),
        shutil.which(name),
        f"/opt/homebrew/bin/{name}",
        f"/usr/local/bin/{name}",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise FileNotFoundError(f"{name} not found. Pass --{name} or install ffmpeg.")


def resolve_path(raw: str | None, base_dir: Path) -> Path | None:
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (base_dir / p).resolve()
    return p


def run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")


def probe_duration(ffprobe: str, media: Path) -> float:
    out = subprocess.check_output(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media),
        ],
        text=True,
    ).strip()
    return float(out)


def make_zoom_card(
    *,
    ffmpeg: str,
    img: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    dur: float,
    z_start: float,
    z_end: float,
) -> float:
    """Animate a static title/outro PNG smoothly with zoompan (NOTE: never pass -loop 1 with zoompan)."""
    frames = max(2, round(dur * fps))
    dz = (z_end - z_start) / max(1, frames - 1)
    sw, sh = width * 2, height * 2
    vf = (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={sw}:{sh},"
        f"zoompan=z='{z_start:.4f}+({dz:.6f})*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={width}x{height}:fps={fps},"
        f"setsar=1,format=yuv420p"
    )
    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            str(img),
            "-vf",
            vf,
            "-t",
            f"{dur:.3f}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ]
    )
    return frames / float(fps)


def encode_clip(
    *,
    ffmpeg: str,
    ffprobe: str,
    clip: dict[str, Any],
    base_dir: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    include_overlay: bool,
) -> float:
    top_zoom = float(clip.get("top_zoom", 1.0))
    if top_zoom > 1.0:
        sw, sh = round(width * top_zoom), round(height * top_zoom)
        scale_crop = f"scale={sw}:{sh}:flags=lanczos,crop={width}:{height}:(iw-{width})/2:0,setsar=1"
    else:
        scale_crop = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={width}:{height},setsar=1"
        )
    if clip.get("crop"):
        scale_crop = f"crop={clip['crop']},{scale_crop}"

    overlay = resolve_path(clip.get("overlay"), base_dir) if include_overlay else None
    if overlay and not overlay.is_file():
        raise FileNotFoundError(f"Overlay image not found: {overlay}")
    cap_in = float(clip.get("overlay_fade_in", 0.12))
    cap_end = float(clip.get("overlay_fade_out_at", 2.0))

    if clip.get("frame_pattern"):
        pat_raw = str(clip["frame_pattern"])
        pat_path = Path(pat_raw).expanduser()
        if not pat_path.is_absolute():
            pat_path = base_dir / pat_path
        src_fps = int(clip.get("source_fps", fps))
        start_num = int(clip.get("start_frame", 0))

        # Count available matching frames
        glob_pat = str(pat_path).replace("%04d", "*").replace("%05d", "*").replace("%03d", "*").replace("%d", "*")
        avail = len(glob.glob(glob_pat))
        if avail <= 0:
            raise FileNotFoundError(f"No frames matched pattern: {pat_path}")
        if clip.get("max_frames"):
            use_frames = min(avail, int(clip["max_frames"]))
        elif clip.get("duration_sec"):
            use_frames = min(avail, max(1, round(float(clip["duration_sec"]) * src_fps)))
        else:
            use_frames = avail
        dur = use_frames / float(src_fps)

        in_args = ["-framerate", str(src_fps)]
        if start_num > 0:
            in_args += ["-start_number", str(start_num)]
        in_args += ["-i", str(pat_path)]
        limit_args = ["-frames:v", str(round(dur * fps))]
    elif clip.get("video_file"):
        vf_path = resolve_path(clip["video_file"], base_dir)
        if not vf_path or not vf_path.is_file():
            raise FileNotFoundError(f"Source video not found: {clip.get('video_file')}")
        start_sec = float(clip.get("start_sec", 0.0))
        src_dur = probe_duration(ffprobe, vf_path)
        dur = min(float(clip["duration_sec"]), max(0.2, src_dur - start_sec)) if clip.get("duration_sec") else max(0.2, src_dur - start_sec)
        in_args = []
        if start_sec > 0:
            in_args += ["-ss", f"{start_sec:.3f}"]
        in_args += ["-i", str(vf_path)]
        limit_args = ["-t", f"{dur:.3f}"]
    else:
        raise ValueError(f"Clip must specify either 'frame_pattern' or 'video_file': {clip}")

    if overlay:
        fc = (
            f"[0:v]{scale_crop},fps={fps}[base];"
            f"[1:v]scale={width}:{height},format=rgba,"
            f"fade=t=in:st={cap_in:.2f}:d=0.22:alpha=1,"
            f"fade=t=out:st={cap_end:.2f}:d=0.30:alpha=1[ov];"
            f"[base][ov]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                *in_args,
                "-loop",
                "1",
                "-t",
                f"{dur:.3f}",
                "-i",
                str(overlay),
                "-filter_complex",
                fc,
                "-map",
                "[v]",
                *limit_args,
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ]
        )
    else:
        run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                *in_args,
                "-vf",
                f"{scale_crop},fps={fps},format=yuv420p",
                *limit_args,
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ]
        )
    return probe_duration(ffprobe, out_mp4)


def xfade_chain(
    *,
    ffmpeg: str,
    ffprobe: str,
    clips: list[tuple[Path, float]],
    transitions: list[str],
    xf_dur: float,
    fps: int,
    out_mp4: Path,
) -> float:
    if len(clips) == 1:
        shutil.copy2(clips[0][0], out_mp4)
        return clips[0][1]

    inputs: list[str] = []
    for p, _ in clips:
        inputs += ["-i", str(p)]
    fc_parts: list[str] = []
    cur = "[0:v]"
    cur_dur = clips[0][1]
    for i in range(1, len(clips)):
        tr = transitions[i - 1] if i - 1 < len(transitions) else "fade"
        offset = max(0.05, cur_dur - xf_dur)
        nxt = f"[v{i}]"
        fc_parts.append(f"{cur}[{i}:v]xfade=transition={tr}:duration={xf_dur:.3f}:offset={offset:.3f}{nxt}")
        cur = nxt
        cur_dur = offset + clips[i][1]
    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            cur,
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ]
    )
    return probe_duration(ffprobe, out_mp4)


def build_audio(
    *,
    ffmpeg: str,
    total_dur: float,
    audio_cfg: dict[str, Any] | None,
    base_dir: Path,
    out_m4a: Path,
) -> None:
    audio_cfg = audio_cfg or {}
    bgm_cfg = audio_cfg.get("bgm")
    sfx_list = audio_cfg.get("sfx") or []

    bgm_path = resolve_path(bgm_cfg.get("file") if isinstance(bgm_cfg, dict) else bgm_cfg, base_dir) if bgm_cfg else None
    if bgm_path and bgm_path.is_file():
        bgm_vol = float(bgm_cfg.get("volume", 0.60)) if isinstance(bgm_cfg, dict) else 0.60
        fade_in = float(bgm_cfg.get("fade_in", 0.25)) if isinstance(bgm_cfg, dict) else 0.25
        fade_out = float(bgm_cfg.get("fade_out", 1.0)) if isinstance(bgm_cfg, dict) else 1.0
        inputs = ["-stream_loop", "-1", "-i", str(bgm_path)]
        filters = [
            f"[0:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={bgm_vol:.2f},"
            f"afade=t=in:st=0:d={fade_in:.2f},"
            f"afade=t=out:st={max(0.3, total_dur - fade_out):.3f}:d={fade_out:.2f}[bgm]"
        ]
    else:
        # Compliant stereo AAC silent bed so platforms requiring AAC always pass
        inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        filters = ["[0:a]aformat=sample_rates=44100:channel_layouts=stereo[bgm]"]

    mix_labels = ["[bgm]"]
    next_idx = 1
    for ev in sfx_list:
        sf = resolve_path(ev.get("file"), base_dir)
        if not sf or not sf.is_file():
            continue
        raw_ms = int(ev.get("delay_ms", 0))
        delay_ms = int(total_dur * 1000) + raw_ms if raw_ms < 0 else raw_ms
        if delay_ms < 0 or delay_ms >= int(total_dur * 1000):
            continue
        vol = float(ev.get("volume", 0.90))
        inputs += ["-i", str(sf)]
        filters.append(
            f"[{next_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={delay_ms}|{delay_ms}[s{next_idx}]"
        )
        mix_labels.append(f"[s{next_idx}]")
        next_idx += 1

    if len(mix_labels) == 1:
        filters.append(f"[bgm]atrim=0:{total_dur:.3f}[aout]")
    else:
        filters.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
            f"alimiter=limit=0.92,atrim=0:{total_dur:.3f}[aout]"
        )

    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[aout]",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(out_m4a),
        ]
    )


def mount_landscape_stage(
    *,
    ffmpeg: str,
    stage_bg: Path,
    src_video: Path,
    src_audio: Path,
    slot: dict[str, Any],
    width: int,
    height: int,
    fps: int,
    dur: float,
    crf: int,
    maxrate: str,
    bufsize: str,
    out_mp4: Path,
) -> None:
    sx, sy = int(slot["x"]), int(slot["y"])
    sw, sh = int(slot["w"]), int(slot["h"])
    r = int(slot.get("radius", 18))
    if r > 0:
        vid_chain = (
            f"[1:v]scale={sw}:{sh}:flags=lanczos,format=rgba,"
            f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
            f"a='if(lt(X,{r})*lt(Y,{r})*gt(hypot({r}-X,{r}-Y),{r}),0,"
            f"if(gt(X,W-{r})*lt(Y,{r})*gt(hypot(X-(W-{r}),{r}-Y),{r}),0,"
            f"if(lt(X,{r})*gt(Y,H-{r})*gt(hypot({r}-X,Y-(H-{r})),{r}),0,"
            f"if(gt(X,W-{r})*gt(Y,H-{r})*gt(hypot(X-(W-{r}),Y-(H-{r})),{r}),0,255))))'[vid];"
        )
    else:
        vid_chain = f"[1:v]scale={sw}:{sh}:flags=lanczos[vid];"

    fc = f"{vid_chain}[0:v]scale={width}:{height}[bg];[bg][vid]overlay={sx}:{sy}:shortest=1,format=yuv420p[vout]"
    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-loop",
            "1",
            "-t",
            f"{dur:.3f}",
            "-i",
            str(stage_bg),
            "-i",
            str(src_video),
            "-i",
            str(src_audio),
            "-filter_complex",
            fc,
            "-map",
            "[vout]",
            "-map",
            "2:a:0",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level",
            "4.0",
            "-preset",
            "medium",
            "-crf",
            str(crf),
            "-maxrate",
            maxrate,
            "-bufsize",
            bufsize,
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "copy",
            "-shortest",
            str(out_mp4),
        ]
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Generic smooth 30fps gameplay promo video composer")
    ap.add_argument("manifest", help="Path to video_manifest.json")
    ap.add_argument("--out-dir", help="Output directory (overrides manifest.out_dir)")
    ap.add_argument("--base-dir", help="Base directory for relative paths (default: manifest dir)")
    ap.add_argument("--work-dir", help="Scratch directory for intermediate clips")
    ap.add_argument("--only", help="Comma-separated target IDs to build")
    ap.add_argument("--ffmpeg", help="Explicit ffmpeg binary path")
    ap.add_argument("--ffprobe", help="Explicit ffprobe binary path")
    args = ap.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = Path(args.base_dir).expanduser().resolve() if args.base_dir else (
        resolve_path(data.get("base_dir"), manifest_path.parent) or manifest_path.parent
    )
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (
        resolve_path(data.get("out_dir"), manifest_path.parent) or (manifest_path.parent / "out")
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = find_bin("ffmpeg", args.ffmpeg)
    ffprobe = find_bin("ffprobe", args.ffprobe)
    only_ids = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None

    tmp_ctx = None
    if args.work_dir:
        work_dir = Path(args.work_dir).expanduser().resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="promo_video_")
        work_dir = Path(tmp_ctx.name)

    built_tracks: dict[str, tuple[Path, Path, float]] = {}  # id -> (silent_mp4, audio_m4a, dur)
    errors: list[str] = []

    try:
        for target in data.get("targets") or []:
            tid = target["id"]
            if only_ids and tid not in only_ids:
                continue
            mode = target.get("mode", "portrait")
            fps = int(target.get("fps", 30))
            crf = int(target.get("crf", 21))
            maxrate = str(target.get("maxrate", "3600k"))
            bufsize = str(target.get("bufsize", "7200k"))
            out_rel = Path(target["output"])
            dst = out_rel if out_rel.is_absolute() else (out_dir / out_rel)
            dst.parent.mkdir(parents=True, exist_ok=True)

            if mode == "landscape_stage":
                width = int(target.get("width", 1280))
                height = int(target.get("height", 720))
                stage_bg = resolve_path(target["stage_bg"], base_dir)
                if not stage_bg or not stage_bg.is_file():
                    raise FileNotFoundError(f"stage_bg not found: {target.get('stage_bg')}")
                src_tid = target.get("source_target")
                if src_tid and src_tid in built_tracks:
                    v_silent, a_track, dur = built_tracks[src_tid]
                elif target.get("source_video"):
                    sv = resolve_path(target["source_video"], base_dir)
                    if not sv or not sv.is_file():
                        raise FileNotFoundError(f"source_video not found: {target.get('source_video')}")
                    v_silent = sv
                    dur = probe_duration(ffprobe, sv)
                    a_track = work_dir / f"{tid}_audio.m4a"
                    if target.get("audio"):
                        build_audio(ffmpeg=ffmpeg, total_dur=dur, audio_cfg=target.get("audio"), base_dir=base_dir, out_m4a=a_track)
                    else:
                        run([ffmpeg, "-y", "-v", "error", "-i", str(sv), "-vn", "-c:a", "aac", "-b:a", "128k", str(a_track)])
                else:
                    raise ValueError(f"landscape_stage target '{tid}' needs source_target or source_video")

                mount_landscape_stage(
                    ffmpeg=ffmpeg,
                    stage_bg=stage_bg,
                    src_video=v_silent,
                    src_audio=a_track,
                    slot=target["slot"],
                    width=width,
                    height=height,
                    fps=fps,
                    dur=dur,
                    crf=crf,
                    maxrate=maxrate,
                    bufsize=bufsize,
                    out_mp4=dst,
                )
            else:
                is_pure = mode == "pure_gameplay"
                default_w, default_h = (1280, 720) if mode == "landscape_native" else (720, 1280)
                width = int(target.get("width", default_w))
                height = int(target.get("height", default_h))
                segments: list[tuple[Path, float]] = []

                intro = None if is_pure else target.get("intro")
                if intro:
                    img = resolve_path(intro["image"], base_dir)
                    if not img or not img.is_file():
                        raise FileNotFoundError(f"intro image not found: {intro.get('image')}")
                    p_in = work_dir / f"{tid}_intro.mp4"
                    d_in = make_zoom_card(
                        ffmpeg=ffmpeg,
                        img=img,
                        out_mp4=p_in,
                        width=width,
                        height=height,
                        fps=fps,
                        dur=float(intro.get("duration_sec", 1.2)),
                        z_start=float(intro.get("zoom_start", 1.07)),
                        z_end=float(intro.get("zoom_end", 1.00)),
                    )
                    segments.append((p_in, d_in))

                for idx, clip in enumerate(target.get("clips") or []):
                    p_clip = work_dir / f"{tid}_clip_{idx:02d}.mp4"
                    d_clip = encode_clip(
                        ffmpeg=ffmpeg,
                        ffprobe=ffprobe,
                        clip=clip,
                        base_dir=base_dir,
                        out_mp4=p_clip,
                        width=width,
                        height=height,
                        fps=fps,
                        include_overlay=not is_pure,
                    )
                    segments.append((p_clip, d_clip))

                outro = None if is_pure else target.get("outro")
                if outro:
                    img = resolve_path(outro["image"], base_dir)
                    if not img or not img.is_file():
                        raise FileNotFoundError(f"outro image not found: {outro.get('image')}")
                    p_out = work_dir / f"{tid}_outro.mp4"
                    d_out = make_zoom_card(
                        ffmpeg=ffmpeg,
                        img=img,
                        out_mp4=p_out,
                        width=width,
                        height=height,
                        fps=fps,
                        dur=float(outro.get("duration_sec", 1.9)),
                        z_start=float(outro.get("zoom_start", 1.00)),
                        z_end=float(outro.get("zoom_end", 1.05)),
                    )
                    segments.append((p_out, d_out))

                if not segments:
                    raise ValueError(f"Target '{tid}' produced 0 segments")

                v_silent = work_dir / f"{tid}_silent.mp4"
                dur = xfade_chain(
                    ffmpeg=ffmpeg,
                    ffprobe=ffprobe,
                    clips=segments,
                    transitions=list(target.get("transitions") or ["fade"]),
                    xf_dur=float(target.get("xfade_sec", 0.22)),
                    fps=fps,
                    out_mp4=v_silent,
                )
                a_track = work_dir / f"{tid}_audio.m4a"
                build_audio(
                    ffmpeg=ffmpeg,
                    total_dur=dur,
                    audio_cfg=target.get("audio"),
                    base_dir=base_dir,
                    out_m4a=a_track,
                )
                built_tracks[tid] = (v_silent, a_track, dur)

                run(
                    [
                        ffmpeg,
                        "-y",
                        "-v",
                        "error",
                        "-i",
                        str(v_silent),
                        "-i",
                        str(a_track),
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-c:v",
                        "libx264",
                        "-profile:v",
                        "high",
                        "-level",
                        "4.0",
                        "-preset",
                        "medium",
                        "-crf",
                        str(crf),
                        "-maxrate",
                        maxrate,
                        "-bufsize",
                        bufsize,
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart",
                        "-c:a",
                        "copy",
                        "-shortest",
                        str(dst),
                    ]
                )

            final_dur = probe_duration(ffprobe, dst)
            mb = dst.stat().st_size / (1024 * 1024)
            min_d = target.get("min_duration_sec")
            max_d = target.get("max_duration_sec")
            dur_ok = True
            if min_d is not None and final_dur < float(min_d):
                dur_ok = False
                errors.append(f"[{tid}] duration {final_dur:.2f}s < min_duration_sec={min_d}s")
            if max_d is not None and final_dur > float(max_d):
                dur_ok = False
                errors.append(f"[{tid}] duration {final_dur:.2f}s > max_duration_sec={max_d}s")
            tag = "OK" if dur_ok else "DURATION_FAIL"
            print(f"[{tag}] {tid} -> {dst} ({final_dur:.2f}s, {mb:.2f} MB, {fps}fps)")

        if errors:
            for e in errors:
                print(f"ERROR: {e}", file=sys.stderr)
            return 1
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
