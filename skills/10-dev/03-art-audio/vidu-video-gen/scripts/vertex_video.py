#!/usr/bin/env python3
"""
用 Vertex Veo 3.1 生成短视频。默认 veo-3.1-fast-generate-001，地域 us-central1。

单段只接受 4、6、8 秒。更长的单条、对口型走同目录的 Vidu 脚本（备选）。
背景音乐不走这里。鉴权读 ~/.config/vertex/config.json，通过 vertex-media 的代理和鉴权。
不传 storageUri，成片字节直接写到 --output。
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from pathlib import Path

from vertex_client import connect

FAST = "veo-3.1-fast-generate-001"
QUALITY = "veo-3.1-generate-001"
LITE = "veo-3.1-lite-generate-001"
MODELS = (FAST, QUALITY, LITE)


class VideoError(RuntimeError):
    pass


def _mime(path: Path, raw: bytes) -> str:
    if raw.startswith(b"\x89PNG"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp"
    return {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(path.suffix.lower(), "image/png")


def _image_blob(path: Path) -> dict:
    raw = path.expanduser().read_bytes()
    return {"bytesBase64Encoded": base64.b64encode(raw).decode("ascii"), "mimeType": _mime(path, raw)}


def _build(args) -> dict:
    if args.duration not in (4, 6, 8):
        raise VideoError("Veo 时长只能是 4、6 或 8 秒")
    if args.resolution in ("1080p", "4k") and args.duration != 8:
        raise VideoError("1080p 和 4k 只能是 8 秒")
    if args.model == LITE and args.resolution == "4k":
        raise VideoError("veo-3.1-lite 没有 4k")
    if args.reference and args.model == LITE:
        raise VideoError("lite 不接受参考图。换 veo-3.1-fast-generate-001 或 generate-001")
    if args.reference and (args.image or args.last_frame):
        raise VideoError("参考图不能和首帧、尾帧一起用")
    if args.last_frame and not args.image:
        raise VideoError("尾帧必须同时给首帧 --image")
    if args.reference and args.duration != 8:
        raise VideoError("参考图只支持 8 秒")

    instance = {"prompt": args.prompt}
    if args.image:
        instance["image"] = _image_blob(Path(args.image))
    if args.last_frame:
        instance["lastFrame"] = _image_blob(Path(args.last_frame))
    if args.reference:
        instance["referenceImages"] = [
            {"image": _image_blob(Path(path)), "referenceType": "asset"}
            for path in args.reference
        ]
    parameters = {
        "aspectRatio": args.aspect_ratio,
        "durationSeconds": args.duration,
        "sampleCount": 1,
        "resolution": args.resolution,
        "personGeneration": "allow_adult" if (args.image or args.last_frame or args.reference) else "allow_all",
    }
    if args.negative:
        parameters["negativePrompt"] = args.negative
    return {"instances": [instance], "parameters": parameters}


def _video_bytes(response: dict) -> bytes:
    videos = ((response.get("response") or {}).get("videos")) or []
    if not videos:
        filtered = (response.get("response") or {}).get("raiMediaFilteredCount")
        raise VideoError("没有视频。过滤数={}".format(filtered))
    item = videos[0]
    raw = item.get("bytesBase64Encoded") or item.get("videoBytes")
    if raw:
        return base64.b64decode(raw)
    if item.get("gcsUri"):
        raise VideoError("视频在 {}。本脚本不读 GCS，请去掉存储桶让接口直接返回字节".format(item["gcsUri"]))
    raise VideoError("视频字段未知: {}".format(sorted(item.keys())))


def generate(post, model: str, body: dict, timeout: int) -> bytes:
    started = post("predictLongRunning", body, 120)
    name = started.get("name")
    if not name:
        raise VideoError("没有 operation name: {}".format(list(started.keys())))
    print("operation {}".format(name.rsplit("/", 1)[-1]), flush=True)
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(10)
        state = post("fetchPredictOperation", {"operationName": name}, 60)
        if state.get("error"):
            raise VideoError(json.dumps(state["error"], ensure_ascii=False)[:500])
        if state.get("done"):
            return _video_bytes(state)
        print("  仍在生成", flush=True)
    raise VideoError("超过 {} 秒还没完成。operation={}".format(timeout, name))


def main() -> int:
    parser = argparse.ArgumentParser(description="用 Vertex Veo 3.1 生成短视频")
    parser.add_argument("--prompt", default="")
    parser.add_argument("--prompt-file", default="")
    parser.add_argument("--output", required=True)
    parser.add_argument("--model", default=FAST, choices=MODELS)
    parser.add_argument("--image", default="", help="首帧")
    parser.add_argument("--last-frame", default="", help="尾帧，必须和 --image 一起用")
    parser.add_argument("--reference", action="append", default=[], help="参考图，最多 3 张，时长必须 8 秒")
    parser.add_argument("--aspect-ratio", default="16:9", choices=("16:9", "9:16"))
    parser.add_argument("--duration", type=int, default=6)
    parser.add_argument("--resolution", default="720p", choices=("720p", "1080p", "4k"))
    parser.add_argument("--negative", default="")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.prompt_file:
        args.prompt = Path(args.prompt_file).expanduser().read_text(encoding="utf-8").strip()
    output = Path(args.output).expanduser()
    try:
        if not args.prompt:
            raise VideoError("需要 --prompt 或 --prompt-file")
        if len(args.reference) > 3:
            raise VideoError("参考图最多 3 张")
        body = _build(args)
        if args.dry_run:
            print("[dry-run] {} {}s {} -> {}".format(args.model, args.duration, args.aspect_ratio, output))
            print("  首帧={} 尾帧={} 参考图={}".format(bool(args.image), bool(args.last_frame), len(args.reference)))
            return 0
        if output.exists() and not args.force:
            print("跳过 {}（已存在，加 --force 覆盖）".format(output))
            return 0
        post = connect(args.model, "us-central1")
        print("生成 {}  model={}".format(output.name, args.model), flush=True)
        video = generate(post, args.model, body, args.timeout)
        if len(video) < 1000:
            raise VideoError("视频太小（{} 字节）".format(len(video)))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(video)
        side = output.with_suffix(".vertex.json")
        side.write_text(json.dumps({
            "model": args.model,
            "aspect_ratio": args.aspect_ratio,
            "duration": args.duration,
            "resolution": args.resolution,
            "bytes": len(video),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print("完成 {}  {} 字节".format(output, len(video)))
        return 0
    except VideoError as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
