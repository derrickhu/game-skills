#!/usr/bin/env python3
"""
Vidu 视频生成：文生 / 图生 / 参考生 / 首尾帧。
创建任务 → 轮询 → 下载 mp4（生成物 URL 仅 24h）。

用法见同目录 ../SKILL.md。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.vidu.cn"
UA = "vidu-video-gen/1.0"
DEFAULT_MODEL = "viduq3-turbo"
DEFAULT_DURATION = 5
DEFAULT_RESOLUTION = "720p"
DEFAULT_ASPECT = "16:9"
POLL_INTERVAL = 10
POLL_TIMEOUT = 900
PROMPT_MAX = 5000

MODES = ("text", "image", "reference", "start-end")

Q3_PREFIXES = ("viduq3",)

# 文/图/首尾帧 Q3 每秒积分（即时）。参考生 turbo 另算。
CREDITS_PER_SEC = {
    ("viduq3-turbo", "text", "540p"): 7,
    ("viduq3-turbo", "text", "720p"): 12,
    ("viduq3-turbo", "text", "1080p"): 13,
    ("viduq3-pro", "text", "540p"): 9,
    ("viduq3-pro", "text", "720p"): 20,
    ("viduq3-pro", "text", "1080p"): 24,
    ("viduq3-turbo", "reference", "540p"): 4,
    ("viduq3-turbo", "reference", "720p"): 10,
    ("viduq3-turbo", "reference", "1080p"): 13,
    ("viduq3", "reference", "720p"): 12,
    ("viduq3", "reference", "1080p"): 15,
    ("viduq3-mix", "reference", "720p"): 24,
    ("viduq3-mix", "reference", "1080p"): 29,
}

IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


class ViduError(RuntimeError):
    pass


def skill_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def resolve_api_key(explicit: str | None) -> str:
    if explicit:
        return explicit.strip()
    env = os.environ.get("VIDU_API_KEY", "").strip()
    if env:
        return env
    local = Path.home() / ".config" / "dk-skills" / "vidu-video-gen" / "api_key.local"
    if local.is_file():
        key = local.read_text(encoding="utf-8").strip()
        if key:
            return key
    raise ViduError(
        "缺少 Vidu API key。任选其一：\n"
        "  1. export VIDU_API_KEY=xxx\n"
        f"  2. 写入 {local}\n"
        "  3. --api-key xxx\n"
        "控制台：https://platform.vidu.cn/"
    )


def _opener() -> urllib.request.OpenerDirector:
    if os.environ.get("VIDU_NO_PROXY", "").strip().lower() in ("1", "true", "yes"):
        return urllib.request.build_opener(urllib.request.ProxyHandler({}))
    proxy = (
        os.environ.get("VIDU_PROXY")
        or os.environ.get("HTTPS_PROXY")
        or os.environ.get("https_proxy")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("http_proxy")
    )
    if proxy:
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy, "https": proxy})
        )
    return urllib.request.build_opener()


def _request(
    method: str,
    url: str,
    *,
    api_key: str | None = None,
    body: dict | None = None,
    timeout: int = 60,
    retries: int = 3,
) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    # A timed-out creation request may already have consumed credits.
    if method == "POST":
        retries = 1
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Token {api_key}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    opener = _opener()
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with opener.open(req, timeout=timeout) as resp:
                raw = resp.read()
                if not raw:
                    return resp.status, {}
                text = raw.decode("utf-8", errors="replace")
                try:
                    return resp.status, json.loads(text)
                except json.JSONDecodeError:
                    return resp.status, {"raw": text}
        except urllib.error.HTTPError as e:
            raw = e.read() if e.fp else b""
            text = raw.decode("utf-8", errors="replace")
            try:
                payload = json.loads(text) if text else {}
            except json.JSONDecodeError:
                payload = {"raw": text[:800]}
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                wait = 15 if e.code == 429 else 5 * (attempt + 1)
                print(f"  HTTP {e.code}，{wait}s 后重试…", flush=True)
                time.sleep(wait)
                last_err = e
                continue
            reason = payload.get("reason") or payload.get("err_code") or e.reason
            msg = payload.get("message") or text[:400]
            raise ViduError(f"HTTP {e.code} {reason}: {msg}") from e
        except urllib.error.URLError as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            raise ViduError(f"网络错误: {e.reason}") from e
    raise ViduError(f"请求失败: {last_err}")


def download_file(url: str, dest: Path, timeout: int = 300) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    opener = _opener()
    with opener.open(req, timeout=timeout) as resp, tmp.open("wb") as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
    size = tmp.stat().st_size
    if size <= 0:
        tmp.unlink(missing_ok=True)
        raise ViduError(f"下载为空: {url}")
    tmp.replace(dest)
    return size


def encode_image(src: str, base: Path) -> str:
    s = src.strip()
    if s.startswith(("http://", "https://", "data:")):
        return s
    path = Path(s)
    if not path.is_absolute():
        path = (base / path).resolve()
    if not path.is_file():
        raise ViduError(f"图片不存在: {path}")
    mime = IMAGE_MIME.get(path.suffix.lower())
    if not mime:
        raise ViduError(f"不支持的图片格式 {path.suffix}（需要 png/jpg/jpeg/webp）")
    raw = path.read_bytes()
    if len(raw) > 20 * 1024 * 1024:
        raise ViduError(f"图片过大（{len(raw) / 1048576:.1f}MB），POST body 上限约 20MB: {path}")
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def parse_subject(spec: str, base: Path) -> dict:
    """name=girl,image=a.png 或 name=girl,images=a.png|b.png"""
    parts: dict[str, str] = {}
    for chunk in spec.split(","):
        if "=" not in chunk:
            raise ViduError(f"--subject 格式错误（需要 name=xx,image=yy）: {spec}")
        k, v = chunk.split("=", 1)
        parts[k.strip()] = v.strip()
    name = parts.get("name")
    if not name:
        raise ViduError(f"--subject 缺少 name: {spec}")
    images: list[str] = []
    if parts.get("image"):
        images.append(encode_image(parts["image"], base))
    if parts.get("images"):
        for p in parts["images"].split("|"):
            if p.strip():
                images.append(encode_image(p.strip(), base))
    if not images and not parts.get("server_id"):
        raise ViduError(f"--subject 需要 image/images 或 server_id: {spec}")
    out: dict[str, Any] = {"name": name}
    if images:
        out["images"] = images
    if parts.get("server_id"):
        out["server_id"] = parts["server_id"]
    if parts.get("voice_id"):
        out["voice_id"] = parts["voice_id"]
    return out


def read_prompt(args: argparse.Namespace, base: Path) -> str:
    if args.prompt_file:
        p = Path(args.prompt_file)
        if not p.is_absolute():
            p = (base / p).resolve()
        text = p.read_text(encoding="utf-8").strip()
        if not text:
            raise ViduError(f"提示词文件为空: {p}")
        return text
    return (args.prompt or "").strip()


def infer_mode(args: argparse.Namespace) -> str:
    if args.mode:
        return args.mode
    n = len(args.image or [])
    if args.subject:
        return "reference"
    if n == 0:
        return "text"
    if n == 1:
        return "image"
    return "reference"


def is_q3(model: str) -> bool:
    return model.startswith(Q3_PREFIXES)


def estimate_credits(mode: str, model: str, duration: int, resolution: str, off_peak: bool) -> int | None:
    key_mode = "reference" if mode == "reference" else "text"
    per = CREDITS_PER_SEC.get((model, key_mode, resolution))
    if per is None and mode != "reference":
        per = CREDITS_PER_SEC.get((model, "text", resolution))
    if per is None:
        return None
    if off_peak:
        per = max(1, (per + 1) // 2)
    return per * max(1, duration)


def redact_body(body: dict) -> dict:
    def _short(v: Any) -> Any:
        if isinstance(v, str) and v.startswith(("http://", "https://")):
            return "<URL>"
        if isinstance(v, str) and v.startswith("data:"):
            return f"data:…({len(v)} chars)"
        if isinstance(v, list):
            return [_short(x) for x in v]
        if isinstance(v, dict):
            return {k: _short(x) for k, x in v.items()}
        return v

    return _short(body)  # type: ignore[return-value]


def build_body(args: argparse.Namespace, prompt: str, images: list[str], subjects: list[dict]) -> tuple[str, dict]:
    mode = infer_mode(args)
    model = args.model or DEFAULT_MODEL
    duration = args.duration if args.duration is not None else DEFAULT_DURATION
    if len(prompt) > PROMPT_MAX:
        raise ViduError(f"提示词超过 {PROMPT_MAX} 字符（当前 {len(prompt)}）")

    audio = args.audio
    if audio is None:
        audio = is_q3(model) or model.startswith("viduq4")
    if model == DEFAULT_MODEL and not (3 if mode == "reference" else 1) <= duration <= 16:
        raise ViduError("Q3 turbo 参考生支持 3–16 秒，其他模式支持 1–16 秒")
    if subjects and (images or mode != "reference"):
        raise ViduError("--subject 仅用于参考生，不能与 --image 混用")
    if args.audio_type and (not audio or mode not in ("image", "reference")):
        raise ViduError("--audio-type 仅用于开启音频的图生或参考生")

    common: dict[str, Any] = {
        "model": model,
        "duration": duration,
        "resolution": args.resolution,
        "watermark": bool(args.watermark),
    }
    if args.seed:
        common["seed"] = args.seed
    if args.payload:
        common["payload"] = args.payload
    if args.off_peak:
        common["off_peak"] = True
    if args.callback_url:
        common["callback_url"] = args.callback_url
    if args.movement_amplitude:
        common["movement_amplitude"] = args.movement_amplitude

    if mode == "text":
        if not prompt:
            raise ViduError("文生视频需要 --prompt 或 --prompt-file")
        if images or subjects:
            raise ViduError("文生视频不要传 --image / --subject；改用 --mode image 或 reference")
        path = "/ent/v2/text2video"
        body = {
            **common,
            "prompt": prompt,
            "aspect_ratio": args.aspect_ratio,
            "audio": audio,
        }
        if args.style:
            body["style"] = args.style
        if args.bgm:
            body["bgm"] = True
        return path, body

    if mode == "image":
        if len(images) != 1:
            raise ViduError(f"图生视频需要正好 1 张 --image（当前 {len(images)}）")
        path = "/ent/v2/img2video"
        body = {**common, "images": images, "audio": audio}
        if prompt:
            body["prompt"] = prompt
        if args.bgm:
            body["bgm"] = True
        if args.audio_type:
            body["audio_type"] = args.audio_type
        if args.is_rec:
            body["is_rec"] = True
        return path, body

    if mode == "start-end":
        if len(images) != 2:
            raise ViduError(f"首尾帧需要正好 2 张 --image（先首后尾，当前 {len(images)}）")
        path = "/ent/v2/start-end2video"
        body = {**common, "images": images, "audio": audio}
        if prompt:
            body["prompt"] = prompt
        if args.bgm:
            body["bgm"] = True
        if args.is_rec:
            body["is_rec"] = True
        return path, body

    if mode == "reference":
        if len(images) > 7:
            raise ViduError("参考生最多 7 张 --image")
        if not prompt:
            raise ViduError("参考生视频需要 --prompt 或 --prompt-file")
        path = "/ent/v2/reference2video"
        body = {
            **common,
            "prompt": prompt,
            "aspect_ratio": args.aspect_ratio,
            "audio": audio,
        }
        if subjects:
            body["subjects"] = subjects
        elif images:
            body["images"] = images
        else:
            raise ViduError("参考生视频需要 --image 或 --subject")
        if args.bgm:
            body["bgm"] = True
        if args.audio_type:
            body["audio_type"] = args.audio_type
        return path, body

    raise ViduError(f"未知 mode: {mode}")


def poll_task(api_key: str, task_id: str, timeout: int, interval: int) -> dict:
    url = f"{API_BASE}/ent/v2/tasks/{task_id}/creations"
    deadline = time.time() + timeout
    last_state = ""
    while time.time() < deadline:
        _status, data = _request("GET", url, api_key=api_key, timeout=30)
        state = str(data.get("state") or "")
        if state != last_state:
            print(f"  任务 {task_id} 状态: {state}", flush=True)
            last_state = state
        else:
            print(f"  … {state}", flush=True)
        if state == "success":
            return data
        if state == "failed":
            err = data.get("err_code") or data.get("reason") or "failed"
            raise ViduError(f"任务失败 {err}: {json.dumps(data, ensure_ascii=False)[:800]}")
        time.sleep(interval)
    raise ViduError(
        f"等待超时（{timeout}s）。可稍后恢复：\n"
        f"  python3 {skill_dir()}/scripts/generate_video.py --task-id {task_id} --output <mp4>"
    )


def save_sidecar(output: Path, payload: dict) -> Path:
    side = output.with_suffix(".vidu.json")
    side.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return side


def take_creation(data: dict) -> dict:
    creations = data.get("creations") or []
    if not creations:
        raise ViduError(f"success 但没有 creations: {data}")
    return creations[0]


def fetch_credits(api_key: str, detail: bool = True) -> dict:
    q = "true" if detail else "false"
    _status, data = _request(
        "GET", f"{API_BASE}/ent/v2/credits?show_detail={q}", api_key=api_key, timeout=30
    )
    return data


def print_credits(data: dict) -> None:
    remains = data.get("remains") or data.get("remaining_credits") or []
    if not remains:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print("积分余量：")
    for row in remains:
        typ = row.get("type", "?")
        left = row.get("credit_remain", "?")
        lim = row.get("concurrency_limit", "?")
        cur = row.get("current_concurrency", "?")
        q = row.get("queue_count", "?")
        extra = f"  排队 {q}" if q not in ("?", None, "") else ""
        print(f"  {typ}: {left}  并发 {cur}/{lim}{extra}")
    packages = data.get("packages") or []
    if packages:
        print("资源包：")
        for p in packages:
            print(
                f"  {p.get('name', p.get('id'))} [{p.get('type')}] "
                f"{p.get('credit_remain')}/{p.get('credit_amount')} "
                f"至 {p.get('valid_to', '')}"
            )


def resolve_output(raw: str, base: Path) -> Path:
    p = Path(raw)
    if not p.is_absolute():
        p = (base / p).resolve()
    return p


def run_one(
    args: argparse.Namespace,
    api_key: str,
    *,
    prompt: str,
    images_raw: list[str],
    subjects_raw: list[str],
    output: Path,
    base: Path,
    name: str = "",
) -> dict:
    if output.exists() and not args.force and not args.dry_run:
        print(f"跳过（已存在，--force 覆盖）: {output}")
        return {"skipped": True, "output": str(output)}

    images = [encode_image(x, base) for x in images_raw]
    subjects = [parse_subject(x, base) for x in subjects_raw]
    mode = infer_mode(args)
    path, body = build_body(args, prompt, images, subjects)
    model = body["model"]
    duration = int(body["duration"])
    resolution = str(body.get("resolution") or DEFAULT_RESOLUTION)
    est = estimate_credits(mode, model, duration, resolution, bool(args.off_peak))

    label = f"{name} " if name else ""
    print(
        f"{label}mode={mode} model={model} {duration}s {resolution} "
        f"aspect={body.get('aspect_ratio', '-')} audio={body.get('audio')}",
        flush=True,
    )
    if est is not None:
        yuan = est * 0.03125
        print(f"  估算积分 ≈ {est}（约 {yuan:.2f} 元，以服务端 credits 为准）", flush=True)

    if args.dry_run:
        print(f"  DRY-RUN POST {API_BASE}{path}", flush=True)
        print(json.dumps(redact_body(body), ensure_ascii=False, indent=2), flush=True)
        return {"dry_run": True, "path": path, "body": redact_body(body), "estimate": est}

    output.parent.mkdir(parents=True, exist_ok=True)
    if not os.access(output.parent, os.W_OK):
        raise ViduError(f"输出目录不可写: {output.parent}")
    created: dict
    task_id = args.task_id
    try:
        if not task_id:
            print(f"  POST {path}", flush=True)
            _status, created = _request("POST", API_BASE + path, api_key=api_key, body=body, timeout=120)
            task_id = created.get("task_id") or created.get("id")
            if not task_id:
                raise ViduError(f"创建任务未返回 task_id: {created}")
            print(
                f"  task_id={task_id} state={created.get('state')} "
                f"credits={created.get('credits', '?')}",
                flush=True,
            )
        else:
            created = {"task_id": task_id, "resumed": True}

        if args.no_wait:
            print(f"  --no-wait，稍后：--task-id {task_id} --output {output}")
            return {"task_id": task_id, "state": created.get("state", "created"), "output": str(output)}

        data = poll_task(api_key, task_id, args.poll_timeout, args.poll_interval)
        item = take_creation(data)
        url = item.get("url")
        if not url:
            raise ViduError(f"没有视频 url: {item}")

        size = download_file(url, output)
        result = {
            "task_id": task_id,
            "state": data.get("state"),
            "credits": data.get("credits", created.get("credits")),
            "creation_id": item.get("id"),
            "output": str(output),
            "bytes": size,
            "mode": mode,
            "model": model,
            "duration": duration,
            "resolution": resolution,
            "aspect_ratio": body.get("aspect_ratio"),
            "prompt": prompt,
            "cover": None,
        }
        if args.cover:
            cover_url = item.get("cover_url")
            if cover_url:
                if args.cover is True or args.cover in ("", "auto"):
                    cover_path = output.with_suffix(".cover.jpg")
                else:
                    cover_path = resolve_output(str(args.cover), base)
                csize = download_file(cover_url, cover_path)
                result["cover"] = str(cover_path)
                result["cover_bytes"] = csize

        side = save_sidecar(output, result)
        print(f"  已保存 {output} ({size / 1048576:.2f} MB)  sidecar={side.name}", flush=True)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return result
    except KeyboardInterrupt:
        tid = task_id or "?"
        print(
            f"\n已中断。恢复下载：\n"
            f"  python3 {skill_dir()}/scripts/generate_video.py --task-id {tid} --output {output}",
            file=sys.stderr,
        )
        raise


def load_manifest(path: Path) -> tuple[dict, list[dict]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    defaults = data.get("defaults") or {}
    items = data.get("videos") or data.get("items") or []
    if not items:
        raise ViduError("清单里没有 videos")
    return defaults, items


def apply_item_to_args(args: argparse.Namespace, defaults: dict, item: dict) -> argparse.Namespace:
    merged = {**defaults, **item}
    ns = argparse.Namespace(**vars(args))
    if merged.get("mode"):
        ns.mode = merged["mode"]
    if merged.get("model"):
        ns.model = merged["model"]
    if "duration" in merged:
        ns.duration = int(merged["duration"])
    if merged.get("resolution"):
        ns.resolution = merged["resolution"]
    if merged.get("aspect_ratio"):
        ns.aspect_ratio = merged["aspect_ratio"]
    if "audio" in merged:
        ns.audio = bool(merged["audio"])
    if "audio_type" in merged:
        ns.audio_type = merged["audio_type"]
    if merged.get("style"):
        ns.style = merged["style"]
    return ns


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Vidu 文生/图生/参考/首尾帧视频生成")
    ap.add_argument("--mode", choices=MODES, help="不传则按图片数量推断")
    ap.add_argument("--prompt", help="文本提示词")
    ap.add_argument("--prompt-file", help="从文件读提示词")
    ap.add_argument("--image", action="append", default=None, help="本地路径或 URL，可重复")
    ap.add_argument(
        "--subject",
        action="append",
        default=None,
        help="参考生命名主体：name=girl,image=a.png",
    )
    ap.add_argument("--output", "-o", help="输出 mp4 路径")
    ap.add_argument("--model", default=None, help=f"默认 {DEFAULT_MODEL}")
    ap.add_argument("--duration", type=int, default=None)
    ap.add_argument("--resolution", default=DEFAULT_RESOLUTION, choices=("360p", "540p", "720p", "1080p"))
    ap.add_argument("--aspect-ratio", default=DEFAULT_ASPECT, dest="aspect_ratio")
    ap.add_argument("--style", choices=("general", "anime"), help="仅 Q1 文生效")
    ap.add_argument("--movement-amplitude", dest="movement_amplitude", choices=("auto", "small", "medium", "large"))
    ap.add_argument("--seed", type=int, default=0)
    audio = ap.add_mutually_exclusive_group()
    audio.add_argument("--audio", dest="audio", action="store_true", default=None, help="音画同出（Q3 默认开）")
    audio.add_argument("--no-audio", dest="audio", action="store_false", help="静音片")
    ap.add_argument("--audio-type", dest="audio_type", choices=("all", "speech_only", "sound_effect_only"))
    ap.add_argument("--bgm", action="store_true", help="Q1/Q2 预设 BGM（Q3 无效）")
    ap.add_argument("--off-peak", action="store_true", dest="off_peak", help="错峰，更便宜，最多 48h")
    ap.add_argument("--watermark", action="store_true")
    ap.add_argument("--is-rec", action="store_true", dest="is_rec", help="用官方推荐提示词（多耗积分）")
    ap.add_argument("--payload", default="")
    ap.add_argument("--callback-url", dest="callback_url", default="")
    ap.add_argument("--cover", nargs="?", const="auto", default=None, help="同时下载封面；可跟路径")
    ap.add_argument("--task-id", dest="task_id", help="恢复已有任务")
    ap.add_argument("--cancel", action="store_true")
    ap.add_argument("--credits", action="store_true", help="查询积分后退出")
    ap.add_argument("--no-wait", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true", help="成功后打印结果 JSON")
    ap.add_argument("--manifest", help="批量清单 JSON")
    ap.add_argument("--only", help="清单中只跑这些 name，逗号分隔")
    ap.add_argument("--api-key", dest="api_key")
    ap.add_argument("--poll-interval", type=int, default=POLL_INTERVAL)
    ap.add_argument("--poll-timeout", type=int, default=POLL_TIMEOUT, help="秒，错峰可加大")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.dry_run and (args.credits or args.cancel or args.task_id):
            raise ViduError("--dry-run 仅用于预览生成请求，不查询、取消或恢复远端任务")
        if args.task_id and args.manifest:
            raise ViduError("--task-id 不能与 --manifest 混用")
        api_key = "" if args.dry_run else resolve_api_key(args.api_key)

        if args.credits:
            print_credits(fetch_credits(api_key))
            return 0

        if args.cancel:
            if not args.task_id:
                raise ViduError("--cancel 需要 --task-id")
            _status, data = _request(
                "POST",
                f"{API_BASE}/ent/v2/tasks/{args.task_id}/cancel",
                api_key=api_key,
                body={},
                timeout=30,
            )
            print(json.dumps(data or {"cancelled": args.task_id}, ensure_ascii=False))
            return 0

        if args.manifest:
            man = Path(args.manifest).resolve()
            base = man.parent
            defaults, items = load_manifest(man)
            only = {x.strip() for x in args.only.split(",")} if args.only else None
            ok = skip = fail = 0
            for i, item in enumerate(items, 1):
                name = item.get("name") or f"item{i}"
                if only and name not in only:
                    continue
                ns = apply_item_to_args(args, defaults, item)
                prompt = item.get("prompt") or ""
                pf = item.get("prompt_file") or defaults.get("prompt_file")
                if pf:
                    ns.prompt_file = pf
                    ns.prompt = item.get("prompt")
                    prompt = read_prompt(ns, base)
                ns.image = item.get("images", defaults.get("images")) or []
                ns.subject = item.get("subjects", defaults.get("subjects")) or []
                out = item.get("output")
                if not out:
                    raise ViduError(f"{name} 缺少 output")
                print(f"[{i}/{len(items)}] {name}")
                try:
                    r = run_one(
                        ns,
                        api_key,
                        prompt=prompt,
                        images_raw=ns.image,
                        subjects_raw=ns.subject,
                        output=resolve_output(out, base),
                        base=base,
                        name=name,
                    )
                    if r.get("skipped"):
                        skip += 1
                    else:
                        ok += 1
                except ViduError as e:
                    print(f"  失败: {e}", file=sys.stderr)
                    fail += 1
            print(f"\n完成: {ok} 成功 / {skip} 跳过 / {fail} 失败")
            return 1 if fail else 0

        if args.task_id and args.output:
            out = resolve_output(args.output, Path.cwd())
            print(f"恢复任务 {args.task_id} → {out}")
            data = poll_task(api_key, args.task_id, args.poll_timeout, args.poll_interval)
            item = take_creation(data)
            url = item.get("url")
            if not url:
                raise ViduError(f"没有视频 url: {item}")
            if out.exists() and not args.force:
                print(f"跳过（已存在，--force 覆盖）: {out}")
                return 0
            size = download_file(url, out)
            result = {
                "task_id": args.task_id,
                "state": data.get("state"),
                "credits": data.get("credits"),
                "output": str(out),
                "bytes": size,
                "creation_id": item.get("id"),
            }
            save_sidecar(out, result)
            print(f"已保存 {out} ({size / 1048576:.2f} MB)")
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        if not args.output:
            raise ViduError("需要 --output（或 --credits / --cancel / --manifest）")
        base = Path.cwd()
        prompt = read_prompt(args, base)
        run_one(
            args,
            api_key,
            prompt=prompt,
            images_raw=list(args.image or []),
            subjects_raw=list(args.subject or []),
            output=resolve_output(args.output, base),
            base=base,
        )
        return 0
    except ViduError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
