#!/usr/bin/env python3
"""
Gemini Image Generation Tool
Generate a single image from a text prompt via Google Gemini API.
Uses official google-genai SDK when available, falls back to REST API.

Usage:
    python3 generate_images.py "your prompt" --output path/to/image.png [options]
    python3 generate_images.py --prompt-file prompt.txt --output path/to/image.png [options]
"""
import argparse, base64, io, json, os, sys, time, warnings
import urllib.parse, urllib.request, urllib.error

try:
    import requests
except ImportError:
    requests = None

warnings.filterwarnings("ignore")

# 末位兜底；优先用环境变量 GEMINI_API_KEY 或技能根目录 api_key.local（见 _resolve_api_key）
DEFAULT_API_KEY = "AIzaSyD5tHzOYXkc_DYN5FD-uKWxPsZYgf3M6pE"
DEFAULT_PROXY = "http://127.0.0.1:7897"


def _resolve_api_key():
    env = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if env:
        return env
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(root, "api_key.local")
    try:
        with open(p, encoding="utf-8") as f:
            k = f.read().strip()
            if k:
                return k
    except OSError:
        pass
    return DEFAULT_API_KEY

_HAS_SDK = False
try:
    from google import genai
    from google.genai import types
    _HAS_SDK = True
except ImportError:
    pass

_no_proxy = os.environ.get("GEMINI_IMAGE_NO_PROXY", "").strip().lower() in ("1", "true", "yes")
# urllib.ProxyHandler 仍会遵守 NO_PROXY：若 no_proxy 含 googleapis / * 等，HTTPS 会直连，代理形同虚设 → 区域错误。
# 默认在启用代理时清空 NO_PROXY（本脚本只访问 Google）。若要保留 NO_PROXY：GEMINI_IMAGE_FORCE_PROXY=0
if not _no_proxy:
    _fp = os.environ.get("GEMINI_IMAGE_FORCE_PROXY", "1").strip().lower()
    if _fp not in ("0", "false", "no"):
        os.environ.pop("NO_PROXY", None)
        os.environ.pop("no_proxy", None)

if _no_proxy:
    urllib.request.install_opener(urllib.request.build_opener())
else:
    _proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or DEFAULT_PROXY
    _proxy_map = {"https": _proxy, "http": _proxy}
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler(_proxy_map)))
    if not os.environ.get("HTTPS_PROXY") and not os.environ.get("https_proxy"):
        os.environ["HTTPS_PROXY"] = DEFAULT_PROXY
        os.environ["HTTP_PROXY"] = DEFAULT_PROXY


def _proxy_dict_for_requests():
    if _no_proxy:
        return None
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or DEFAULT_PROXY
    return {"http": px, "https": px}


VERTEX_CONFIG_PATH = os.path.expanduser("~/.config/vertex/config.json")


def _load_vertex_config():
    """本机不能登录 Google 用户时，用 ~/.config/vertex 的服务账号出图。"""
    try:
        with open(VERTEX_CONFIG_PATH, encoding="utf-8") as f:
            cfg = json.load(f)
    except OSError:
        return None
    if cfg.get("mode") != "service_account":
        return None
    cfg["credentials_file"] = os.path.expanduser(cfg.get("credentials_file") or "~/.config/vertex/sa.json")
    cfg["project_id"] = cfg.get("project_id") or "game-uitra-api"
    cfg["location"] = cfg.get("location") or "us-central1"
    # 香蕉云 mixed-port。出图必须走它，由香蕉云当前选中的节点出网（需要日本）。
    cfg["proxy"] = cfg.get("proxy") or "http://127.0.0.1:7898"
    return cfg


def _pin_vertex_proxy(proxy):
    """换 token 和生图都走香蕉云，忽略 NO_PROXY，避免 googleapis 被直连。"""
    os.environ.pop("NO_PROXY", None)
    os.environ.pop("no_proxy", None)
    os.environ["HTTPS_PROXY"] = proxy
    os.environ["HTTP_PROXY"] = proxy
    os.environ["https_proxy"] = proxy
    os.environ["http_proxy"] = proxy
    urllib.request.install_opener(
        urllib.request.build_opener(urllib.request.ProxyHandler({"https": proxy, "http": proxy}))
    )


def _vertex_session(proxy):
    if requests is None:
        raise SystemExit("Vertex 出图需要 Python 包 requests")
    _pin_vertex_proxy(proxy)
    session = requests.Session()
    session.trust_env = False
    session.proxies = {"http": proxy, "https": proxy}
    return session


def _vertex_access_token(session, sa_path):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GoogleRequest
    creds = service_account.Credentials.from_service_account_file(
        sa_path, scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    creds.refresh(GoogleRequest(session=session))
    return creds.token


def _vertex_post(session, url, token, body, timeout=180):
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
            url, response.status_code, response.reason, None,
            io.BytesIO(snippet.encode("utf-8", errors="replace")),
        )
    return response.json()


def _vertex_image_bytes(result):
    for cand in result.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            data = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
            if data:
                return base64.b64decode(data)
    for pred in result.get("predictions") or []:
        data = pred.get("bytesBase64Encoded") or pred.get("bytes_base64_encoded")
        if data:
            return base64.b64decode(data)
    return None


def _print_vertex_miss(result):
    err = result.get("error") if isinstance(result, dict) else None
    if err:
        msg = err.get("message") or ""
        print("  vertex error: {} {} {}".format(err.get("code"), err.get("status") or "", msg[:180]), flush=True)
        return
    bits = []
    for cand in result.get("candidates") or []:
        parts = (cand.get("content") or {}).get("parts") or []
        kinds = []
        for part in parts:
            if part.get("text"):
                kinds.append("text")
            elif part.get("inlineData") or part.get("inline_data"):
                kinds.append("inline")
            else:
                kinds.append(",".join(part.keys()) or "empty")
        bits.append("{}:{}".format(cand.get("finishReason") or "?", "+".join(kinds) or "no-parts"))
    if not bits:
        keys = list(result.keys()) if isinstance(result, dict) else [type(result).__name__]
        print("  no inline image (no candidates) keys={}".format(keys), flush=True)
        return
    print("  no inline image ({})".format("; ".join(bits)), flush=True)


def gen_vertex(prompt, cfg, model="gemini-2.5-flash-image", ratio="1:1", reference_image=None):
    session = _vertex_session(cfg["proxy"])
    loc = cfg["location"]
    proj = cfg["project_id"]
    if "imagen" in model.lower():
        url = (
            "https://{loc}-aiplatform.googleapis.com/v1/projects/{proj}/locations/{loc}"
            "/publishers/google/models/{model}:predict"
        ).format(loc=loc, proj=proj, model=model)
        body = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": ratio},
        }
    else:
        url = (
            "https://{loc}-aiplatform.googleapis.com/v1/projects/{proj}/locations/{loc}"
            "/publishers/google/models/{model}:generateContent"
        ).format(loc=loc, proj=proj, model=model)
        parts = []
        if reference_image:
            parts.append({
                "inlineData": {
                    "mimeType": "image/png",
                    "data": base64.b64encode(reference_image).decode(),
                }
            })
        parts.append({"text": prompt})
        body = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "responseModalities": ["TEXT", "IMAGE"],
                "imageConfig": {"aspectRatio": ratio},
            },
        }
    for attempt in range(3):
        try:
            token = _vertex_access_token(session, cfg["credentials_file"])
            result = _vertex_post(session, url, token, body)
            img = _vertex_image_bytes(result)
            if img:
                return img
            _print_vertex_miss(result)
            if isinstance(result, dict) and result.get("error"):
                return None
            # 有的模型不吃 imageConfig，去掉再试一次
            gen_cfg = body.get("generationConfig") or {}
            if "imageConfig" in gen_cfg:
                gen_cfg.pop("imageConfig", None)
                print("  empty image, retrying without imageConfig...", flush=True)
                result = _vertex_post(session, url, token, body)
                return _vertex_image_bytes(result)
            return None
        except urllib.error.HTTPError as e:
            body_text = ""
            try:
                body_text = e.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                pass
            if e.code == 400 and "imageConfig" in json.dumps(body) and attempt < 2:
                gen_cfg = body.get("generationConfig") or {}
                gen_cfg.pop("imageConfig", None)
                print("  imageConfig rejected, retrying without it...", flush=True)
                continue
            if e.code == 429 and attempt < 2:
                print("  rate limited, waiting 30s...", flush=True)
                time.sleep(30)
                continue
            if e.code in (502, 503) and attempt < 2:
                print("  server busy ({}), waiting 45s...".format(e.code), flush=True)
                time.sleep(45)
                continue
            print("  HTTP error: {} {}".format(e.code, body_text), flush=True)
            return None
        except Exception as e:
            if attempt < 2:
                print("  retrying ({})...".format(type(e).__name__), flush=True)
                time.sleep(5)
            else:
                print("  error: {}".format(type(e).__name__), flush=True)
                return None
    return None


def _rest_json_post(full_url: str, body_obj: dict, timeout: int = 120):
    """
    POST JSON to generativelanguage.googleapis.com.
    full_url must already include ?key=... (官方 curl 示例用法；部分 HTTP 代理会丢 x-goog-api-key 头导致 400 HTML)。
    """
    payload = json.dumps(body_obj).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "gemini-image-gen/1.1 (compatible; +https://ai.google.dev/)",
    }
    use_rq = os.environ.get("GEMINI_IMAGE_USE_REQUESTS", "1").strip().lower() not in ("0", "false", "no")
    if use_rq and requests is not None:
        r = requests.post(
            full_url,
            data=payload,
            headers=headers,
            proxies=_proxy_dict_for_requests(),
            timeout=timeout,
        )
        if r.status_code >= 400:
            snippet = (r.text or "")[:800]
            fp = io.BytesIO(snippet.encode("utf-8", errors="replace"))
            raise urllib.error.HTTPError(full_url, r.status_code, r.reason, None, fp)
        return json.loads(r.text)

    req = urllib.request.Request(full_url, payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def _get_sdk_client(api_key):
    if not _HAS_SDK:
        return None
    if not hasattr(_get_sdk_client, "_instance"):
        _get_sdk_client._instance = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=300000),
        )
    return _get_sdk_client._instance


def gen_gemini(prompt, key, model="gemini-2.5-flash-image", ratio="1:1", reference_image=None):
    parts = []
    if reference_image:
        parts.append(types.Part.from_bytes(data=reference_image, mime_type="image/png"))
    parts.append(types.Part.from_text(text=prompt))
    contents = types.Content(role="user", parts=parts) if reference_image else prompt

    client = _get_sdk_client(key)
    # SDK may ignore system HTTPS_PROXY; REST path uses urllib ProxyHandler. Set GEMINI_IMAGE_REST_ONLY=1 to skip SDK.
    if client and os.environ.get("GEMINI_IMAGE_REST_ONLY", "").strip() in ("1", "true", "yes"):
        client = None
    if client:
        try:
            config = types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
                image_config=types.ImageConfig(aspect_ratio=ratio),
                temperature=1.0,
            )
            response = client.models.generate_content(
                model=model, contents=contents, config=config,
            )
            if response.parts:
                for part in response.parts:
                    if hasattr(part, 'thought') and part.thought:
                        continue
                    if part.inline_data and part.inline_data.data:
                        return part.inline_data.data
            print("  SDK returned empty response, falling back to REST...", flush=True)
        except Exception as e:
            print(f"  SDK error ({type(e).__name__}), falling back to REST...", flush=True)

    url_base = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent".format(model)
    full_url = "{}?{}".format(url_base, urllib.parse.urlencode({"key": key}))
    rest_parts = []
    if reference_image:
        rest_parts.append({"inlineData": {"mimeType": "image/png", "data": base64.b64encode(reference_image).decode()}})
    rest_parts.append({"text": prompt})
    body = {
        "contents": [{"parts": rest_parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE", "TEXT"],
            "imageConfig": {"aspectRatio": ratio}
        }
    }
    for attempt in range(3):
        try:
            result = _rest_json_post(full_url, body, timeout=120)
            for c in result.get("candidates", []):
                for p in c.get("content", {}).get("parts", []):
                    d = p.get("inlineData") or p.get("inline_data")
                    if d and d.get("data"):
                        return base64.b64decode(d["data"])
            return None
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                print("  rate limited, waiting 30s...", flush=True)
                time.sleep(30)
                continue
            if e.code in (502, 503) and attempt < 2:
                print("  server busy ({}), waiting 45s...".format(e.code), flush=True)
                time.sleep(45)
                continue
            body_text = ""
            try:
                body_text = e.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                pass
            print("  HTTP error: {} {}".format(e.code, body_text), flush=True)
            return None
        except Exception as e:
            if attempt < 2:
                print("  retrying ({})...".format(e), flush=True)
                time.sleep(10)
            else:
                print("  error: {}".format(e), flush=True)
                return None
    return None


def gen_imagen(prompt, key, model="imagen-4.0-generate-001", ratio="1:1"):
    client = _get_sdk_client(key)
    if client:
        response = client.models.generate_images(
            model=model, prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1, aspect_ratio=ratio,
            ),
        )
        if response.generated_images:
            return response.generated_images[0].image.image_bytes
        return None

    url_base = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateImages".format(model)
    full_url = "{}?{}".format(url_base, urllib.parse.urlencode({"key": key}))
    body = {"prompt": prompt, "config": {"numberOfImages": 1, "aspectRatio": ratio}}
    for attempt in range(3):
        try:
            result = _rest_json_post(full_url, body, timeout=120)
            imgs = result.get("generatedImages", [])
            if imgs:
                d = imgs[0].get("image", {}).get("imageBytes")
                if d:
                    return base64.b64decode(d)
            return None
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                print("  rate limited, waiting 30s...", flush=True)
                time.sleep(30)
                continue
            if e.code in (502, 503) and attempt < 2:
                print("  server busy ({}), waiting 45s...".format(e.code), flush=True)
                time.sleep(45)
                continue
            body_text = ""
            try:
                body_text = e.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                pass
            print("  HTTP error: {} {}".format(e.code, body_text), flush=True)
            return None
        except Exception as e:
            if attempt < 2:
                print("  retrying ({})...".format(e), flush=True)
                time.sleep(10)
            else:
                print("  error: {}".format(e), flush=True)
                return None
    return None


def main():
    ap = argparse.ArgumentParser(description="Generate an image from a text prompt via Gemini API")
    ap.add_argument("prompt", nargs="?", default="", help="Text prompt for image generation")
    ap.add_argument("--prompt-file", help="Read prompt from a text file (for long prompts)")
    ap.add_argument("--output", "-o", required=True, help="Output file path (e.g. output.png)")
    ap.add_argument("--api-key", default=None,
                     help="显式指定 Gemini API key 时改走 AI Studio。默认：有 ~/.config/vertex/config.json 则走 Vertex")
    ap.add_argument("--model", default="gemini-2.5-flash-image",
                     help="Model ID (default: gemini-2.5-flash-image)")
    ap.add_argument("--aspect-ratio", default="1:1",
                     help="Aspect ratio (default: 1:1). Options: 1:1, 3:4, 4:3, 9:16, 16:9")
    ap.add_argument("--image", "-i", help="Reference image path (for style/layout guidance)")
    args = ap.parse_args()

    prompt = args.prompt
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as f:
            prompt = f.read().strip()
    if not prompt:
        print("Error: provide a prompt as argument or via --prompt-file", flush=True)
        sys.exit(1)

    ref_img = None
    if args.image:
        with open(args.image, "rb") as f:
            ref_img = f.read()
        print("  reference image: {}".format(args.image), flush=True)

    vertex_cfg = None if args.api_key else _load_vertex_config()
    if vertex_cfg:
        gen_fn = gen_vertex
        gen_key = vertex_cfg
        _pin_vertex_proxy(vertex_cfg["proxy"])
    else:
        gen_fn = gen_imagen if "imagen" in args.model.lower() else gen_gemini
        gen_key = args.api_key or _resolve_api_key()

    print("Generating: {}".format(args.output), flush=True)
    print("  model: {}".format(args.model), flush=True)
    print("  ratio: {}".format(args.aspect_ratio), flush=True)
    if vertex_cfg:
        print(
            "  backend: vertex project={} location={} proxy={} (香蕉云，禁止直连)".format(
                vertex_cfg["project_id"], vertex_cfg["location"], vertex_cfg["proxy"]
            ),
            flush=True,
        )
    print("  prompt: {}...".format(prompt[:120]), flush=True)
    # 诊断：若 bypass=True 则 urllib 不会走代理（除非已 GEMINI_IMAGE_FORCE_PROXY 清空 NO_PROXY）
    try:
        _host = "generativelanguage.googleapis.com"
        _bypass = urllib.request.proxy_bypass_environment(_host)
        _gp = urllib.request.getproxies()
        print(
            "  proxy: HTTPS_PROXY={!r} bypass({})={} getproxies_https={!r} REST_ONLY={!r} requests={}".format(
                os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or "",
                _host,
                _bypass,
                _gp.get("https", ""),
                os.environ.get("GEMINI_IMAGE_REST_ONLY", ""),
                bool(requests),
            ),
            flush=True,
        )
    except Exception as _e:
        print("  proxy: (diagnostic skip: {})".format(_e), flush=True)

    if gen_fn is gen_imagen:
        img = gen_fn(prompt, gen_key, model=args.model, ratio=args.aspect_ratio)
    else:
        img = gen_fn(prompt, gen_key, model=args.model, ratio=args.aspect_ratio, reference_image=ref_img)
    if img:
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "wb") as f:
            f.write(img)
        print("  done ({} bytes) -> {}".format(len(img), args.output), flush=True)
    else:
        print("  FAILED", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
