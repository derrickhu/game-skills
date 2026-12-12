#!/usr/bin/env python3
"""Generate an image, music, video, or speech clip through Vertex.

Reads ~/.config/vertex/config.json. Token and API calls go through the
configured proxy (local Clash mixed port). Do not bypass it.
"""
import argparse
import base64
import io
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import wave

try:
    import requests
except ImportError:
    requests = None

CONFIG_PATH = os.path.expanduser("~/.config/vertex/config.json")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FLOW_FALLBACK_SCRIPT = os.path.join(SCRIPT_DIR, "flow_fallback.mjs")
VIDU_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "vidu-video-gen", "scripts"))
VIDU_VIDEO_SCRIPT = os.path.join(VIDU_DIR, "generate_video.py")
VIDU_AUDIO_SCRIPT = os.path.join(VIDU_DIR, "vidu_audio.py")
VIDU_KEY_FILE = os.path.expanduser("~/.config/dk-skills/vidu-video-gen/api_key.local")
DEFAULTS = {
    "image": "gemini-2.5-flash-image",
    "music": "lyria-002",
    "video": "veo-3.1-generate-001",
    "speech": "gemini-3.1-flash-tts-preview",
}
SPEECH_FALLBACK = "gemini-2.5-flash-tts"

EDGE_VOICE_MAP_ZH = {
    "kore": "zh-CN-YunxiNeural",
    "puck": "zh-CN-YunxiNeural",
    "fenrir": "zh-CN-YunjianNeural",
    "charon": "zh-CN-YunjianNeural",
    "orus": "zh-CN-YunyangNeural",
    "aoede": "zh-CN-XiaoyiNeural",
    "leda": "zh-CN-XiaoxiaoNeural",
    "zephyr": "zh-CN-XiaoxiaoNeural",
}
EDGE_VOICE_MAP_EN = {
    "kore": "en-US-AndrewNeural",
    "fenrir": "en-US-BrianNeural",
    "aoede": "en-US-AvaNeural",
    "zephyr": "en-US-EmmaNeural",
}

QUOTA_ERROR_PATTERNS = (
    "spend cap",
    "spending cap",
    "resource_exhausted",
    "quota",
    "billing_disabled",
    "rate limit",
    "http 429",
    "http 403",
)


def is_quota_or_cap_error(err_text):
    low = str(err_text or "").lower()
    if "http 403" in low and any(k in low for k in ("cap", "quota", "billing", "disabled", "limit", "exceeded", "permission")):
        return True
    return any(p in low for p in QUOTA_ERROR_PATTERNS if p != "http 403")


def resolve_edge_voice(voice_name, language):
    v = (voice_name or "").strip()
    if v.endswith("Neural"):
        return v
    lang = (language or "zh-CN").lower()
    if lang.startswith("zh"):
        return EDGE_VOICE_MAP_ZH.get(v.lower(), "zh-CN-YunxiNeural")
    if lang.startswith("ja"):
        return "ja-JP-NanamiNeural"
    return EDGE_VOICE_MAP_EN.get(v.lower(), "en-US-AvaNeural")


def strip_speech_direction(prompt, explicit_rate=""):
    """Strip Vertex-style acting direction prefixes (e.g. '用激动的语气说：...') for edge-tts."""
    text = (prompt or "").strip()
    rate = (explicit_rate or "").strip()
    m = re.match(r"^(?:请)?(?:用|以)[^：:\n]{1,36}(?:说|念|读|播报|朗读|讲述)?[：:]\s*(.+)$", text, flags=re.DOTALL)
    if m:
        prefix = text[: m.start(1)]
        text = m.group(1).strip()
        if not rate:
            if any(k in prefix for k in ("快", "激动", "热血", "高燃", "紧迫", "兴奋", "炸裂")):
                rate = "+10%"
            elif any(k in prefix for k in ("慢", "低沉", "平静", "温柔", "舒缓")):
                rate = "-6%"
    # Remove enclosing quotes if the stripped speech was wrapped in quotation marks
    if len(text) >= 2 and ((text[0] == "「" and text[-1] == "」") or (text[0] == "“" and text[-1] == "”") or (text[0] == '"' and text[-1] == '"')):
        text = text[1:-1].strip()
    return text, (rate or "+4%")


def _find_edge_tts_python_or_bin():
    """Find a working edge_tts runner even if invoked via /usr/bin/python3 without edge_tts installed."""
    import glob
    import shutil

    exe = shutil.which("edge-tts")
    if exe:
        return ("bin", exe)
    for pattern in (
        os.path.expanduser("~/Library/Python/*/bin/edge-tts"),
        "/opt/homebrew/bin/edge-tts",
        "/usr/local/bin/edge-tts",
    ):
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches and os.access(matches[0], os.X_OK):
            return ("bin", matches[0])
    for py in ("/opt/homebrew/bin/python3", "/usr/local/bin/python3"):
        if os.access(py, os.X_OK):
            chk = subprocess.run([py, "-c", "import edge_tts"], capture_output=True, check=False)
            if chk.returncode == 0:
                return ("py", py)
    return (None, None)


def generate_speech_edge_tts(cfg, args, prompt):
    import tempfile

    clean_text, rate = strip_speech_direction(prompt, getattr(args, "voice_rate", ""))
    if not clean_text:
        raise SystemExit("speech prompt is empty after stripping acting prefix")
    edge_voice = resolve_edge_voice(args.voice, args.language)
    proxy = cfg.get("proxy") if _proxy_reachable(cfg.get("proxy") or "") else None
    print(
        "  [fallback:edge-tts] voice={} rate={} proxy={}".format(edge_voice, rate, proxy or "direct"),
        flush=True,
    )

    with tempfile.TemporaryDirectory(prefix="edge_tts_") as td:
        tmp_mp3 = os.path.join(td, "speech.mp3")
        tmp_wav = os.path.join(td, "speech.wav")

        try:
            import asyncio
            import edge_tts

            async def _synth():
                kwargs = {"voice": edge_voice, "rate": rate}
                if proxy:
                    kwargs["proxy"] = proxy
                comm = edge_tts.Communicate(clean_text, **kwargs)
                await comm.save(tmp_mp3)

            asyncio.run(_synth())
        except ImportError:
            mode, runner = _find_edge_tts_python_or_bin()
            if not runner:
                raise SystemExit(
                    "edge-tts 未安装，无法执行中文免费配音保底。请运行: python3 -m pip install --user --break-system-packages edge-tts"
                )
            cmd = (
                [runner, "--voice", edge_voice, "--rate", rate, "--text", clean_text, "--write-media", tmp_mp3]
                if mode == "bin"
                else [runner, "-m", "edge_tts", "--voice", edge_voice, "--rate", rate, "--text", clean_text, "--write-media", tmp_mp3]
            )
            if proxy:
                cmd.extend(["--proxy", proxy])
            subprocess.run(cmd, check=True)

        if args.output.lower().endswith(".mp3"):
            with open(tmp_mp3, "rb") as f:
                return f.read(), "audio/mpeg"

        subprocess.run(
            ["ffmpeg", "-y", "-i", tmp_mp3, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp_wav],
            check=True,
            capture_output=True,
        )
        with open(tmp_wav, "rb") as f:
            return f.read(), "audio/wav"


def run_flow_fallback(cfg, args, prompt):
    if not os.path.exists(FLOW_FALLBACK_SCRIPT):
        raise SystemExit("Google Flow fallback script missing: " + FLOW_FALLBACK_SCRIPT)
    cmd = [
        "node",
        FLOW_FALLBACK_SCRIPT,
        args.kind,
        "--prompt",
        prompt,
        "--output",
        args.output,
        "--aspect-ratio",
        args.aspect_ratio,
    ]
    flow_model = getattr(args, "flow_model", "") or args.model
    if flow_model:
        cmd.extend(["--model", flow_model])
    if args.image:
        cmd.extend(["--image", args.image])
    if args.kind == "video" and args.resolution:
        cmd.extend(["--resolution", args.resolution])
    if cfg.get("proxy"):
        cmd.extend(["--proxy", cfg["proxy"]])
    if getattr(args, "flow_headed", False):
        cmd.append("--headed")

    print("  [fallback:google-flow] launching {}".format(" ".join(cmd[:3])), flush=True)
    proc = subprocess.run(cmd, check=False)
    if proc.returncode == 41:
        raise SystemExit(
            "Google Flow 登录态未初始化或已过期。请在终端运行一次并完成登录:\n"
            "  node {} login".format(FLOW_FALLBACK_SCRIPT)
        )
    if proc.returncode == 42:
        raise SystemExit(
            "Google Flow 触发了人机验证，请手动在 Chrome 中完成验证后重试（脚本绝不绕过验证码）。"
        )
    if proc.returncode != 0:
        raise SystemExit("Google Flow fallback exited with code {}".format(proc.returncode))
    if not os.path.exists(args.output) or os.path.getsize(args.output) < 1024:
        raise SystemExit("Google Flow fallback finished without valid output file: " + args.output)
    return os.path.getsize(args.output)


def has_vidu_key():
    return bool(os.environ.get("VIDU_API_KEY") or os.path.exists(VIDU_KEY_FILE))


def run_vidu_video(args, prompt):
    if not os.path.exists(VIDU_VIDEO_SCRIPT):
        raise SystemExit("Vidu video script missing: " + VIDU_VIDEO_SCRIPT)
    if not has_vidu_key():
        raise SystemExit("Vidu API key not found (set VIDU_API_KEY or ~/.config/dk-skills/vidu-video-gen/api_key.local)")
    vidu_model = getattr(args, "vidu_model", "") or "viduq3-turbo"
    dur = max(1, min(16, int(args.duration or 5)))
    res = args.resolution if args.resolution in ("540p", "720p", "1080p") else "720p"
    cmd = [
        sys.executable,
        VIDU_VIDEO_SCRIPT,
        "--prompt",
        prompt,
        "--model",
        vidu_model,
        "--duration",
        str(dur),
        "--resolution",
        res,
        "--aspect-ratio",
        args.aspect_ratio,
        "--output",
        args.output,
        "--force",
    ]
    if args.image:
        cmd.extend(["--image", args.image])
    print("  [provider:vidu] model={} duration={}s res={} ratio={}".format(vidu_model, dur, res, args.aspect_ratio), flush=True)
    # Vidu is a China-hosted API (api.vidu.cn); unset proxy so local Clash doesn't interfere
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    proc = subprocess.run(cmd, env=env, check=False)
    if proc.returncode != 0:
        raise SystemExit("Vidu video generation failed with code {}".format(proc.returncode))
    if not os.path.exists(args.output) or os.path.getsize(args.output) < 1024:
        raise SystemExit("Vidu video finished without valid output file: " + args.output)
    return os.path.getsize(args.output)


def run_vidu_speech(args, prompt):
    import tempfile

    if not os.path.exists(VIDU_AUDIO_SCRIPT):
        raise SystemExit("Vidu audio script missing: " + VIDU_AUDIO_SCRIPT)
    if not has_vidu_key():
        raise SystemExit("Vidu API key not found (set VIDU_API_KEY or ~/.config/dk-skills/vidu-video-gen/api_key.local)")
    clean_text, _ = strip_speech_direction(prompt, getattr(args, "voice_rate", ""))
    voice = args.voice if args.voice and args.voice != "Kore" else "badao_shaoye"
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    with tempfile.TemporaryDirectory(prefix="vidu_tts_") as td:
        tmp_mp3 = os.path.join(td, "vidu_tts.mp3")
        tmp_wav = os.path.join(td, "vidu_tts.wav")
        cmd = [
            sys.executable,
            VIDU_AUDIO_SCRIPT,
            "tts",
            "--voice",
            voice,
            "--text",
            clean_text,
            "--out",
            tmp_mp3,
            "--force",
        ]
        print("  [provider:vidu-tts] voice={}".format(voice), flush=True)
        subprocess.run(cmd, env=env, check=True)
        if args.output.lower().endswith(".mp3"):
            with open(tmp_mp3, "rb") as f:
                return f.read(), "audio/mpeg"
        subprocess.run(
            ["ffmpeg", "-y", "-i", tmp_mp3, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp_wav],
            check=True,
            capture_output=True,
        )
        with open(tmp_wav, "rb") as f:
            return f.read(), "audio/wav"


def _proxy_reachable(proxy_url):
    try:
        u = urllib.parse.urlparse(proxy_url)
        host = u.hostname or "127.0.0.1"
        port = u.port or 80
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except OSError:
        return False


def _detect_local_clash_proxy():
    try:
        out = subprocess.run(
            ["/usr/sbin/scutil", "--proxy"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        ).stdout or ""
        for en, hk, pk in (
            ("HTTPEnable", "HTTPProxy", "HTTPPort"),
            ("HTTPSEnable", "HTTPSProxy", "HTTPSPort"),
        ):
            if re.search(rf"{en}\s*:\s*1\b", out):
                hm = re.search(rf"{hk}\s*:\s*(\S+)", out)
                pm = re.search(rf"{pk}\s*:\s*(\d+)", out)
                if hm and pm and hm.group(1) in ("127.0.0.1", "localhost"):
                    cand = "http://{}:{}".format(hm.group(1), pm.group(1))
                    if _proxy_reachable(cand):
                        return cand
    except Exception:
        pass
    return None


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = json.load(f)
    if cfg.get("mode") != "service_account":
        raise SystemExit("Vertex 配置 mode 不是 service_account: " + CONFIG_PATH)
    cfg["credentials_file"] = os.path.expanduser(
        cfg.get("credentials_file") or "~/.config/vertex/sa.json"
    )
    cfg["project_id"] = cfg.get("project_id") or "game-uitra-api"
    cfg["location"] = cfg.get("location") or "us-central1"
    proxy = cfg.get("proxy") or "http://127.0.0.1:7897"
    if not _proxy_reachable(proxy):
        detected = _detect_local_clash_proxy()
        if detected:
            proxy = detected
    cfg["proxy"] = proxy
    return cfg


def session_for(proxy):
    if requests is None:
        raise SystemExit("需要 Python 包 requests")
    os.environ.pop("NO_PROXY", None)
    os.environ.pop("no_proxy", None)
    os.environ["HTTPS_PROXY"] = proxy
    os.environ["HTTP_PROXY"] = proxy
    os.environ["https_proxy"] = proxy
    os.environ["http_proxy"] = proxy
    s = requests.Session()
    s.trust_env = False
    s.proxies = {"http": proxy, "https": proxy}
    return s


def access_token(session, sa_path):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request

    creds = service_account.Credentials.from_service_account_file(
        sa_path, scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    creds.refresh(Request(session=session))
    return creds.token


GLOBAL_IMAGE_MODELS = {
    "gemini-3-pro-image",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-nano-banana-2.1",
}


def publisher_url(cfg, model, method):
    loc = "global" if model in GLOBAL_IMAGE_MODELS else cfg["location"]
    host = "aiplatform.googleapis.com" if loc == "global" else "{}-aiplatform.googleapis.com".format(loc)
    return (
        "https://{host}/v1/projects/{proj}/locations/{loc}"
        "/publishers/google/models/{model}:{method}"
    ).format(host=host, proj=cfg["project_id"], loc=loc, model=model, method=method)


def post_json(session, url, token, body, timeout):
    response = session.post(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        },
        timeout=timeout,
    )
    if response.status_code >= 400:
        snippet = (response.text or "")[:800]
        raise urllib.error.HTTPError(
            url,
            response.status_code,
            response.reason,
            None,
            io.BytesIO(snippet.encode("utf-8", errors="replace")),
        )
    return response.json()


def call(session, cfg, url, body, timeout):
    last = None
    for attempt in range(3):
        try:
            token = access_token(session, cfg["credentials_file"])
            return post_json(session, url, token, body, timeout)
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                pass
            last = "HTTP {} {}".format(e.code, detail)
            if e.code == 429 and attempt < 2:
                print("  rate limited, waiting 30s...", flush=True)
                time.sleep(30)
                continue
            if e.code in (502, 503) and attempt < 2:
                print("  server busy, waiting 20s...", flush=True)
                time.sleep(20)
                continue
            break
        except Exception as e:
            last = type(e).__name__
            if attempt < 2:
                print("  retrying ({})...".format(last), flush=True)
                time.sleep(5)
                continue
            break
    raise SystemExit(last or "request failed")


def read_prompt(args):
    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            return f.read().strip()
    return (args.prompt or "").strip()


def read_image(path):
    if not path:
        return None
    with open(path, "rb") as f:
        data = f.read()
    ext = os.path.splitext(path)[1].lower()
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(
        ext, "image/png"
    )
    return data, mime


def b64_inline(result):
    for cand in result.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data") or {}
            if inline.get("data"):
                return base64.b64decode(inline["data"]), inline.get("mimeType") or ""
    return None, ""


def generate_image(session, cfg, args, prompt):
    model = args.model or DEFAULTS["image"]
    parts = []
    image = read_image(args.image)
    if image:
        raw, mime = image
        parts.append({
            "inlineData": {"mimeType": mime, "data": base64.b64encode(raw).decode()}
        })
    parts.append({"text": prompt})
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": args.aspect_ratio},
        },
    }
    url = publisher_url(cfg, model, "generateContent")
    result = call(session, cfg, url, body, 180)
    data, _mime = b64_inline(result)
    if data:
        return data
    body["generationConfig"].pop("imageConfig", None)
    print("  retrying without imageConfig...", flush=True)
    result = call(session, cfg, url, body, 180)
    data, _mime = b64_inline(result)
    if not data:
        raise SystemExit("image response had no inline data")
    return data


def generate_music(session, cfg, args, prompt):
    model = args.model or DEFAULTS["music"]
    if model == "lyria-002":
        instance = {"prompt": prompt}
        if args.negative:
            instance["negative_prompt"] = args.negative
        body = {"instances": [instance], "parameters": {}}
        result = call(session, cfg, publisher_url(cfg, model, "predict"), body, 180)
        preds = result.get("predictions") or []
        if not preds:
            raise SystemExit("lyria-002 returned no predictions")
        audio = preds[0].get("audioContent") or preds[0].get("bytesBase64Encoded")
        if not audio:
            raise SystemExit("lyria-002 prediction had no audio")
        return base64.b64decode(audio), preds[0].get("mimeType") or "audio/wav"
    content = [{"type": "text", "text": prompt}]
    image = read_image(args.image)
    if image:
        raw, mime = image
        content.append({
            "type": "image",
            "mime_type": mime,
            "data": base64.b64encode(raw).decode(),
        })
    body = {
        "model": model,
        "store": False,
        "response_modalities": ["audio", "text"],
        "input": [{"type": "user_input", "content": content}],
    }
    url = (
        "https://aiplatform.googleapis.com/v1/projects/{proj}/locations/global/interactions"
    ).format(proj=cfg["project_id"])
    result = call(session, cfg, url, body, 300)
    for _ in range(8):
        if result.get("status") in (None, "completed", "failed", "cancelled"):
            break
        time.sleep(5)
        token = access_token(session, cfg["credentials_file"])
        response = session.get(
            url + "/" + result["id"],
            headers={"Authorization": "Bearer " + token},
            timeout=60,
        )
        result = response.json()
    if result.get("status") not in (None, "completed"):
        raise SystemExit("lyria status " + str(result.get("status")))
    audio = None
    mime = "audio/mpeg"
    for step in result.get("steps") or []:
        for part in step.get("content") or []:
            if part.get("type") == "text" and part.get("text"):
                print(part["text"][:500], flush=True)
            if part.get("type") == "audio" and part.get("data"):
                audio = base64.b64decode(part["data"])
                mime = part.get("mime_type") or mime
    if not audio:
        raise SystemExit("lyria interaction had no audio")
    return audio, mime


def generate_video(session, cfg, args, prompt):
    model = args.model or DEFAULTS["video"]
    instance = {"prompt": prompt}
    image = read_image(args.image)
    if image:
        raw, mime = image
        instance["image"] = {
            "bytesBase64Encoded": base64.b64encode(raw).decode(),
            "mimeType": mime,
        }
    body = {
        "instances": [instance],
        "parameters": {
            "sampleCount": 1,
            "aspectRatio": args.aspect_ratio,
            "durationSeconds": args.duration,
            "resolution": args.resolution,
        },
    }
    url = publisher_url(cfg, model, "predictLongRunning")
    op = call(session, cfg, url, body, 120)
    name = op.get("name")
    if not name:
        raise SystemExit("video request returned no operation")
    print("  operation started", flush=True)
    poll = publisher_url(cfg, model, "fetchPredictOperation")
    deadline = time.time() + 600
    while time.time() < deadline:
        result = call(session, cfg, poll, {"operationName": name}, 60)
        if result.get("done"):
            if result.get("error"):
                raise SystemExit("video error " + json.dumps(result["error"])[:400])
            response = result.get("response") or {}
            videos = response.get("videos") or response.get("generatedVideos") or []
            if not videos:
                raise SystemExit("video finished with no videos")
            video = videos[0]
            encoded = video.get("bytesBase64Encoded") or video.get("videoBytes")
            if encoded:
                return base64.b64decode(encoded)
            uri = video.get("gcsUri") or ""
            raise SystemExit("video is in Cloud Storage, not bytes: " + uri)
        print("  video still running...", flush=True)
        time.sleep(15)
    raise SystemExit("video timed out after 10 minutes")


def generate_speech(session, cfg, args, prompt):
    model = args.model or DEFAULTS["speech"]
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "speechConfig": {
                "languageCode": args.language,
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": args.voice}
                },
            }
        },
    }
    try:
        result = call(session, cfg, publisher_url(cfg, model, "generateContent"), body, 180)
    except SystemExit as e:
        if model == DEFAULTS["speech"] and "404" in str(e):
            print("  {} missing, falling back to {}".format(model, SPEECH_FALLBACK), flush=True)
            model = SPEECH_FALLBACK
            result = call(session, cfg, publisher_url(cfg, model, "generateContent"), body, 180)
        else:
            raise
    data, mime = b64_inline(result)
    if not data:
        raise SystemExit("speech response had no audio")
    return data, mime or "audio/L16"


def write_output(path, data, mime):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    audio_mime = mime or ""
    is_pcm = "L16" in audio_mime or audio_mime in ("audio/pcm", "")
    is_wav = audio_mime in ("audio/wav", "audio/x-wav") or data[:4] == b"RIFF"
    is_mp3 = "mpeg" in audio_mime or "mp3" in audio_mime or data[:3] == b"ID3"
    if path.lower().endswith(".wav") and is_pcm and not is_wav:
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(data)
        return
    if is_mp3 or is_wav or not path.lower().endswith(".wav"):
        with open(path, "wb") as f:
            f.write(data)
        return
    with open(path, "wb") as f:
        f.write(data)


def main():
    ap = argparse.ArgumentParser(description="Vertex image, music, video, or speech")
    ap.add_argument("kind", choices=sorted(DEFAULTS))
    ap.add_argument("--prompt", default="")
    ap.add_argument("--prompt-file")
    ap.add_argument("--output", "-o", required=True)
    ap.add_argument("--model", default="")
    ap.add_argument("--aspect-ratio", default="1:1")
    ap.add_argument("--image", help="Reference image for image, Lyria 3, or Veo")
    ap.add_argument("--negative", default="", help="lyria-002 negative prompt")
    ap.add_argument("--duration", type=int, default=8, help="Veo seconds: 4, 6, or 8")
    ap.add_argument("--resolution", default="720p", help="Veo: 720p, 1080p, or 4k")
    ap.add_argument("--voice", default="Kore")
    ap.add_argument("--language", default="zh-CN")
    ap.add_argument("--voice-rate", default="", help="Optional rate for edge-tts fallback, e.g. +8%%")
    ap.add_argument(
        "--provider",
        choices=("auto", "vertex", "flow", "vidu", "edge-tts"),
        default="auto",
        help="auto (default): Vertex primary; on 403/429 cap falls back to configured video_fallback (flow/vidu) or edge-tts (speech)",
    )
    ap.add_argument("--flow-model", default="", help="Override Google Flow model (e.g. 'Veo 3.1 - Lite', 'Omni 1.2 Flash', 'Nano Banana 3')")
    ap.add_argument("--vidu-model", default="", help="Override Vidu model (default: viduq3-turbo)")
    ap.add_argument("--flow-headed", action="store_true", help="Show browser window when running Google Flow fallback")
    args = ap.parse_args()
    prompt = read_prompt(args)
    if not prompt:
        raise SystemExit("provide --prompt or --prompt-file")
    if args.kind == "video" and args.aspect_ratio == "1:1":
        args.aspect_ratio = "16:9"
    cfg = load_config()
    model = args.model or DEFAULTS[args.kind]
    print("kind={} provider={} model={} proxy={}".format(args.kind, args.provider, model, cfg["proxy"]), flush=True)

    # Explicit fallback providers
    if args.provider == "flow":
        if args.kind not in ("image", "video"):
            raise SystemExit("Google Flow only supports image and video (for speech use --provider edge-tts or --provider vidu)")
        nbytes = run_flow_fallback(cfg, args, prompt)
        print("done {} bytes (provider=flow) -> {}".format(nbytes, args.output), flush=True)
        return

    if args.provider == "vidu":
        if args.kind == "video":
            nbytes = run_vidu_video(args, prompt)
            print("done {} bytes (provider=vidu) -> {}".format(nbytes, args.output), flush=True)
            return
        if args.kind == "speech":
            data, mime = run_vidu_speech(args, prompt)
            write_output(args.output, data, mime)
            print("done {} bytes (provider=vidu-tts) -> {}".format(len(data), args.output), flush=True)
            return
        raise SystemExit("--provider vidu supports kind=video and kind=speech")

    if args.provider == "edge-tts":
        if args.kind != "speech":
            raise SystemExit("--provider edge-tts is only valid for kind=speech")
        data, mime = generate_speech_edge_tts(cfg, args, prompt)
        write_output(args.output, data, mime)
        print("done {} bytes (provider=edge-tts) -> {}".format(len(data), args.output), flush=True)
        return

    session = session_for(cfg["proxy"])
    try:
        if args.kind == "image":
            data = generate_image(session, cfg, args, prompt)
            mime = "image/png"
        elif args.kind == "music":
            data, mime = generate_music(session, cfg, args, prompt)
        elif args.kind == "video":
            data = generate_video(session, cfg, args, prompt)
            mime = "video/mp4"
        else:
            data, mime = generate_speech(session, cfg, args, prompt)
        write_output(args.output, data, mime)
        print("done {} bytes (provider=vertex) -> {}".format(len(data), args.output), flush=True)
    except SystemExit as e:
        err_msg = str(e)
        if args.provider != "auto" or not is_quota_or_cap_error(err_msg):
            raise
        print("  Vertex quota/cap hit ({}); engaging automatic fallback...".format(err_msg[:180]), flush=True)
        if args.kind == "video":
            preferred = str(cfg.get("video_fallback") or "flow").strip().lower()
            if preferred == "vidu" and has_vidu_key():
                nbytes = run_vidu_video(args, prompt)
                print("done {} bytes (provider=vidu) -> {}".format(nbytes, args.output), flush=True)
                return
            try:
                nbytes = run_flow_fallback(cfg, args, prompt)
                print("done {} bytes (provider=flow) -> {}".format(nbytes, args.output), flush=True)
                return
            except SystemExit as flow_err:
                if str(cfg.get("allow_vidu_fallback")).lower() in ("1", "true", "yes") and has_vidu_key():
                    print("  Google Flow unavailable ({}); falling back to Vidu API...".format(str(flow_err)[:120]), flush=True)
                    nbytes = run_vidu_video(args, prompt)
                    print("done {} bytes (provider=vidu) -> {}".format(nbytes, args.output), flush=True)
                    return
                raise
        if args.kind == "image":
            nbytes = run_flow_fallback(cfg, args, prompt)
            print("done {} bytes (provider=flow) -> {}".format(nbytes, args.output), flush=True)
            return
        if args.kind == "speech":
            preferred_tts = str(cfg.get("speech_fallback") or "edge-tts").strip().lower()
            if preferred_tts == "vidu" and has_vidu_key():
                data, mime = run_vidu_speech(args, prompt)
                write_output(args.output, data, mime)
                print("done {} bytes (provider=vidu-tts) -> {}".format(len(data), args.output), flush=True)
                return
            data, mime = generate_speech_edge_tts(cfg, args, prompt)
            write_output(args.output, data, mime)
            print("done {} bytes (provider=edge-tts) -> {}".format(len(data), args.output), flush=True)
            return
        raise SystemExit(
            "Vertex music 额度耗尽，Google Flow 暂无独立纯音乐下载接口；请先复用本地免版权 BGM 库或恢复 Vertex 预算上限。原始报错: "
            + err_msg
        )


if __name__ == "__main__":
    main()
