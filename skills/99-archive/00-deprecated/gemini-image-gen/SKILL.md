---
name: gemini-image-gen
description: Legacy Gemini API-key image script. Do not use it for project image generation. Images, music, video, and speech use vertex-media instead.
---

# Gemini Image Generation

Generate images from text prompts via Google Gemini/Imagen API.

## When to Use (vs Cursor Built-in)

**不要用本技能做出图。** 生图、生音乐、生成视频、生成配音走 `~/.cursor/skills/vertex-media`。本文件只留给显式 `--api-key` 的旧路径。

| 场景 | 工具 |
|------|------|
| 用户未指定生图方式（默认） | **Cursor 内置 `GenerateImage`** |
| 单张/多张 UI、图标、插画、带参考图 | **内置 `GenerateImage`**（默认） |
| 用户明确说「用 Gemini / NB2 / Imagen」 | **本技能 Gemini 脚本** |
| 用户指定 Gemini 但 API/区域失败 | 回退内置 `GenerateImage`，勿反复重试 Gemini |

**禁止**：在用户未指定 Gemini 时，因「有参考图」「要对齐 mockup」「要批量出图」等理由擅自优先调用本脚本。

## Reference Image Rule

当用户提供参考图、UI 原型、截图、风格板，或说「参考这张图」时：

- **用户未指定 Gemini**：使用 Cursor 内置 `GenerateImage`，通过 `reference_image_paths` 传入参考图（默认路径）。
- **用户明确指定 Gemini**：使用本脚本 `--image /path/to/reference.png`。
- 无论哪种工具，prompt 中写清构图、风格、与参考图的异同；UI/卡牌类资源 prompt 须含 `NO TEXT, no labels, no captions, no writing anywhere in the image`。
- 多张参考图时，选最强的一张，或先做 contact sheet 再作为单一参考传入。

**用户指定 Gemini 时的模型选择**：
- 默认 `gemini-3.1-flash-image-preview`（NB2）
- 用户要高质量 → `gemini-3-pro-image-preview`
- 用户说 NB2 / 新版 → `gemini-3.1-flash-image-preview`
- 用户说 Imagen → `imagen-4`

**本机默认走 Vertex，不走 API Key。** `~/.config/vertex/config.json` 存在且 `mode` 为 `service_account` 时，脚本用服务账号调用 Vertex，不要改回 AI Studio，也不要直连。

- 项目 `game-uitra-api`，区域 `us-central1`，密钥 `~/.config/vertex/sa.json`
- 已验证模型：`gemini-2.5-flash-image`
- 只有显式传入 `--api-key` 才回退到下面的 API Key 顺序

**API Key 解析顺序**（仅在没有 Vertex 配置，或显式 `--api-key` 时）：
1. 环境变量 `GEMINI_API_KEY`
2. 技能根目录 `api_key.local`（与 `scripts/` 同级）
3. `scripts/generate_images.py` 内 `DEFAULT_API_KEY` 兜底

**代理（Vertex 必须走香蕉云）**：`config.json` 的 `proxy` 为 `http://127.0.0.1:7898`，这是香蕉云的 mixed-port，系统代理也是它。换 token 和生图请求都走这条代理，由香蕉云当前选中的节点出网。出图前香蕉云要选着日本节点。禁止 `GEMINI_IMAGE_NO_PROXY=1`，禁止把 `googleapis.com` 放进 `NO_PROXY`。没有 Vertex 配置时，API Key 路径仍默认 `http://127.0.0.1:7897`。

## Usage

```bash
# Simple — prompt + output
python3 {SKILL_DIR}/scripts/generate_images.py "your prompt text" \
    --output /path/to/output.png

# Long prompt — read from file
python3 {SKILL_DIR}/scripts/generate_images.py \
    --prompt-file /path/to/prompt.txt \
    --output /path/to/output.png

# With model selection
python3 {SKILL_DIR}/scripts/generate_images.py "your prompt" \
    --output /path/to/output.png \
    --model gemini-3-pro-image-preview

# With a reference image (UI prototype, style reference, character reference)
GEMINI_IMAGE_REST_ONLY=1 python3 {SKILL_DIR}/scripts/generate_images.py \
    --prompt-file /path/to/prompt.txt \
    --image /path/to/reference.png \
    --output /path/to/output.png \
    --model gemini-3.1-flash-image-preview \
    --aspect-ratio 16:9
```

### Parameters

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `prompt` (positional) | Yes* | — | Text prompt |
| `--prompt-file` | No | — | Read prompt from file (for long prompts) |
| `--output`, `-o` | Yes | — | Output file path |
| `--api-key` | No | built-in | Override API key |
| `--model` | No | `gemini-2.5-flash-image` | Model ID |
| `--aspect-ratio` | No | `1:1` | `1:1`, `3:4`, `4:3`, `9:16`, `16:9` |
| `--image`, `-i` | No | — | Reference image for style/layout guidance |

*Either positional `prompt` or `--prompt-file` is required.

### Model Selection

| Model ID | Codename | Notes |
|---------|----------|-------|
| `gemini-2.5-flash-image` | Nano Banana | Fast, basic quality |
| `gemini-3.1-flash-image-preview` | Nano Banana 2 | **Recommended**, fast + high quality |
| `gemini-3-pro-image-preview` | Nano Banana Pro | Highest quality, 4K, may timeout |
| `imagen-4` | Imagen 4 | Imagen standalone |

When the user mentions:
- "NB2" / "新版" → `gemini-3.1-flash-image-preview`
- "pro" / "高质量" → `gemini-3-pro-image-preview`
- "imagen" → `imagen-4`
- No preference → Vertex 用已验证的 `gemini-2.5-flash-image`。只有用户点名 NB2 / 3.1 时才试 `gemini-3.1-flash-image-preview`（这个项目的 us-central1 可能没有）

## Batch Generation

Invoke the script multiple times with `sleep 5` between calls to avoid rate limits.

## Notes

1. **Proxy**: Vertex 路径强制使用 `~/.config/vertex/config.json` 里的 `proxy`（香蕉云 `http://127.0.0.1:7898`），`trust_env=False`，并清空 `NO_PROXY`。没有 Vertex 配置时，API Key 路径默认 `http://127.0.0.1:7897`。官方 SDK 可能不走代理；Vertex 不走 SDK。API Key 路径遇到 `User location is not supported` 时用 `GEMINI_IMAGE_REST_ONLY=1`。Vertex 路径不要设 `GEMINI_IMAGE_NO_PROXY`。
2. **NO_PROXY 坑**：即使设置了 `HTTPS_PROXY`，Python `urllib` 的 `ProxyHandler` 仍会检查 `NO_PROXY` / `no_proxy`。若其中包含 `googleapis.com`、`*` 等，`generativelanguage.googleapis.com` 会**直连**，代理不生效，容易出现区域/400/HTML 错误页。脚本默认在启用代理时**清空**本进程内的 `NO_PROXY`（`GEMINI_IMAGE_FORCE_PROXY` 默认为 `1`）。需要保留 `NO_PROXY` 时设 `GEMINI_IMAGE_FORCE_PROXY=0`。运行时会打印一行 `proxy: ... bypass(...)=True/False` 便于确认是否走代理。
3. **REST 鉴权与代理**：官方 curl 示例使用 URL 查询参数 `?key=API_KEY`。部分 HTTP 代理会**丢弃或改写** `x-goog-api-key` 请求头，导致 Google 返回 **400 + HTML 错误页**（不是 JSON）。脚本 REST 路径已改为**仅用 `?key=`**（不再依赖该头）。若仍断连，已安装 `requests` 时默认用其 POST（对 Clash 等更稳）；可 `GEMINI_IMAGE_USE_REQUESTS=0` 强制退回 urllib。
4. **Rate limiting**: Auto-retries on 429 with 30s backoff.
5. **Long prompts**: Use `--prompt-file` to avoid shell argument length limits.
6. **Retries**: Up to 3 times on transient errors.
7. **Reference images**: 用户指定 Gemini 时用 `--image`；未指定时用内置 `GenerateImage` 的 `reference_image_paths`。
