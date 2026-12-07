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
DEFAULTS = {
    "image": "gemini-2.5-flash-image",
    "music": "lyria-002",
    "video": "veo-3.1-generate-001",
    "speech": "gemini-3.1-flash-tts-preview",
}
SPEECH_FALLBACK = "gemini-2.5-flash-tts"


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
    args = ap.parse_args()
    prompt = read_prompt(args)
    if not prompt:
        raise SystemExit("provide --prompt or --prompt-file")
    if args.kind == "video" and args.aspect_ratio == "1:1":
        args.aspect_ratio = "16:9"
    cfg = load_config()
    session = session_for(cfg["proxy"])
    model = args.model or DEFAULTS[args.kind]
    print("kind={} model={} proxy={}".format(args.kind, model, cfg["proxy"]), flush=True)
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
    print("done {} bytes -> {}".format(len(data), args.output), flush=True)


if __name__ == "__main__":
    main()
