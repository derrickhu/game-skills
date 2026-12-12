#!/usr/bin/env python3
"""Vidu 音频能力：语音合成 / 文生音效(BGM) / 对口型。

  vidu_audio.py tts --voice danya_xuejie --text "那一晚……" --out line.mp3 [--emotion sad --speed 1.0]
  vidu_audio.py sfx --prompt "heavy rain on a street" --duration 8 --out rain.wav
  vidu_audio.py lipsync --video-url https://... --audio-url https://... --out synced.mp4

计费（2026-10）：TTS 10 积分/500 字；音效 ≤5s 10、≤10s 20；对口型每 5 秒 20。
已存在的输出跳过，--force 覆盖。成功后同目录写 {stem}.vidu.json。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_video import (  # noqa: E402
    API_BASE,
    ViduError,
    _request,
    download_file,
    poll_task,
    redact_body,
    resolve_api_key,
    save_sidecar,
)


def _finish(api_key: str, created: dict, out: Path, timeout: int) -> dict:
    url = created.get("file_url")
    data = created
    if not url:
        task_id = created.get("task_id") or created.get("id")
        if not task_id:
            raise ViduError(f"返回里没有 task_id: {created}")
        data = poll_task(api_key, str(task_id), timeout, 3)
        creations = data.get("creations") or []
        url = data.get("file_url") or (creations[0].get("url") if creations else None)
    if not url:
        raise ViduError(f"成功但没有文件地址: {json.dumps(data, ensure_ascii=False)[:600]}")
    size = download_file(url, out)
    side = save_sidecar(out, {"task_id": data.get("task_id") or created.get("task_id") or created.get("id"), "credits": data.get("credits") or created.get("credits"),
                              "request": created.get("_body")})
    print(f"  已保存 {out} ({size / 1024:.0f} KB) sidecar={side.name}", flush=True)
    return data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("tts")
    t.add_argument("--text", required=True)
    t.add_argument("--voice", required=True)
    t.add_argument("--emotion", choices=("happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm"))
    t.add_argument("--speed", type=float)
    t.add_argument("--pitch", type=int)
    t.add_argument("--volume", type=int)

    s = sub.add_parser("sfx")
    s.add_argument("--prompt", required=True)
    s.add_argument("--duration", type=float, default=10)
    s.add_argument("--seed", type=int)

    l = sub.add_parser("lipsync")
    l.add_argument("--video-url", required=True)
    l.add_argument("--audio-url")
    l.add_argument("--text")
    l.add_argument("--voice")

    for p in (t, s, l):
        p.add_argument("--out", required=True)
        p.add_argument("--force", action="store_true")
        p.add_argument("--dry-run", action="store_true", help="仅预览，不访问密钥或网络")
        p.add_argument("--timeout", type=int, default=900)
        p.add_argument("--api-key")

    args = ap.parse_args(argv)
    out = Path(args.out).expanduser().resolve()
    if out.exists() and not args.force and not args.dry_run:
        print(f"  跳过（已存在）{out}")
        return 0
    if args.cmd == "tts":
        path = "/ent/v2/audio-tts"
        body = {"text": args.text, "voice_setting_voice_id": args.voice}
        for k, v in (("emotion", args.emotion), ("speed", args.speed), ("pitch", args.pitch), ("volume", args.volume)):
            if v is not None:
                body[f"voice_setting_{k}"] = v
    elif args.cmd == "sfx":
        if not 2 <= args.duration <= 10:
            ap.error("文生音频时长需为 2–10 秒")
        path = "/ent/v2/text2audio"
        body = {"model": "audio1.0", "prompt": args.prompt, "duration": args.duration}
        if args.seed is not None:
            body["seed"] = args.seed
    else:
        if not args.audio_url and not (args.text and args.voice):
            ap.error("对口型需要 --audio-url 或 --text 和 --voice")
        if args.audio_url and (args.text or args.voice):
            ap.error("已有音轨和文字配音不可混用")
        path = "/ent/v2/lip-sync"
        body = {"video_url": args.video_url}
        if args.audio_url:
            body["audio_url"] = args.audio_url
        if args.text:
            body["text"] = args.text
        if args.voice:
            body["voice_id"] = args.voice

    if args.dry_run:
        print(f"DRY-RUN POST {API_BASE}{path}")
        print(json.dumps(redact_body(body), ensure_ascii=False, indent=2))
        return 0

    try:
        api_key = resolve_api_key(args.api_key)
        out.parent.mkdir(parents=True, exist_ok=True)
        _status, created = _request("POST", API_BASE + path, api_key=api_key, body=body, timeout=120)
        created["_body"] = redact_body(body)
        _finish(api_key, created, out, args.timeout)
    except ViduError as e:
        print(f"失败: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
