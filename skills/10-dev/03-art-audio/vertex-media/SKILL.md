---
name: vertex-media
description: >-
  Generate images, music, video, and speech on Vertex AI for every project.
  Use when a project needs 生图, 出图, 插画, 图标, 立绘, 音乐, BGM, 配乐, 视频,
  动画镜头, 配音, 旁白, TTS, or voiceover. Prefer this over Cursor GenerateImage,
  Suno, and ad-hoc Gemini API keys. Choose the model from the decision table.
  Short game sound effects (clicks, hits, pickups) stay on game-sfx-gen.
---

# Vertex 媒体生成

所有项目要生图、生音乐、生成视频、生成配音时，优先用本技能。按任务选模型，不要一律用同一个。

短游戏音效（点击、打击、拾取、技能瞬发）不是这四类。那类仍用 `game-sfx-gen` 的 ElevenLabs。

## 调用

配置：`~/.config/vertex/config.json`（项目 `game-uitra-api`，区域 `us-central1`，密钥 `~/.config/vertex/sa.json`）。

代理必须用配置里的 `proxy`（本机 Clash 混合端口 `http://127.0.0.1:7897`）。换 token 和生成请求都走它，禁止直连，禁止 `NO_PROXY` 包含 `googleapis.com`。不要改去新加坡轻量的 `2080` / `2081`。

```bash
python3 ~/.cursor/skills/vertex-media/scripts/generate.py image \
  --prompt-file prompt.txt --output out.png --model MODEL --aspect-ratio 1:1

python3 ~/.cursor/skills/vertex-media/scripts/generate.py music \
  --prompt "..." --output out.wav --model lyria-002 --negative "vocals"

python3 ~/.cursor/skills/vertex-media/scripts/generate.py video \
  --prompt "..." --output out.mp4 --model veo-3.1-generate-001 \
  --aspect-ratio 16:9 --duration 8

python3 ~/.cursor/skills/vertex-media/scripts/generate.py speech \
  --prompt "用平静的旁白说：……" --output out.wav --language zh-CN --voice Kore
```

参考图用 `--image`。图生图、Lyria 3、Veo 图生视频都认这个参数。

失败时先看是不是代理或 429。换模型再试一次。仍失败，生图可以回退 Cursor 内置 `GenerateImage`。音乐、视频、配音不要改去 Suno 或别的密钥，除非用户明确要求。

## 用之前对一下目录

生成前先跑这次要用的那一类。它走同一条 Clash 代理，列出当前目录，并给技能表里没有的模型打上 `NEW`。

```bash
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py image
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py music
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py video
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py speech
```

`NEW` 且是正式版、用途和表里某一行相同，可以用它，并在回复里说明换了哪个。预览或实验的新模型，只有任务明确要更高质量时才试。微信小游戏的图标、道具、单张立绘、技能特效，不要因为看到新模型就换掉 `gemini-2.5-flash-image`。表里的 ID 如果这次目录没有了，不要再传。

## 选模型

先判断任务，再填 `--model`。

### 生图

微信小游戏日常出图用 `gemini-2.5-flash-image`。它出 1024×1024，够图标（约 256）、角色（约 200×340 到 400）、特效图集和主界面（最大约 1024 到 1080）。它的短处是同一角色连出多张会变样，图里的字也容易糊。

| 什么时候用 | 模型 |
|---|---|
| 图标、道具、单张立绘、技能特效 | `gemini-2.5-flash-image` |
| 同一角色要出很多张，脸和衣服不能漂 | `gemini-3-pro-image` |
| 宣传图，或画面里必须有可读的字 | `gemini-nano-banana-2.1` |
| 一次出一大批小图标 | `gemini-3.1-flash-lite-image` |
| 按参考图改一张，或把几张图融在一起，还要快 | `gemini-3.1-flash-image` |
| 虚拟试穿 | `virtual-try-on-001` |

界面、图标、卡牌的 prompt 写上 `NO TEXT, no labels, no captions, no writing anywhere in the image`。有参考图时写清只借鉴构图或风格，不要抄参考图里的字。

不要用 `imagen-4.0-generate-001` 这类旧 ID，这个区域不存在。

比例：`1:1` 图标，`3:4` 竖版格子，`9:16` 竖版背景，`16:9` 横版。

### 生音乐

| 任务 | 模型 | 输出 |
|---|---|---|
| 游戏配乐、循环背景、不要人声 | `lyria-002`（默认） | wav 器乐。`--negative vocals` |
| 30 秒、要歌词或一张参考图 | `lyria-3-clip-preview` | mp3 |
| 完整歌曲、人声、对画面写曲子 | `lyria-3-pro-preview` | mp3，最长约 3 分钟 |

Lyria 3 走全球 Interactions 接口，仍然必须经过配置里的 Clash 代理。提示词用英文更稳。要人声时把歌词写进 prompt。

### 生成视频

| 任务 | 模型 |
|---|---|
| 成片质量，8 秒，可带声音 | `veo-3.1-generate-001`（默认） |
| 先试构图、要快 | `veo-3.1-fast-generate-001` |
| 低成本试看 | `veo-3.1-lite-generate-001` |
| 改已有视频、延长、放大到 4K | `gemini-omni-1.2-flash` |

Veo 是异步的，脚本会轮询，最长约 10 分钟。时长只接受 `4`、`6`、`8`。比例只接受 `16:9` 或 `9:16`。提示词用英文。一次只出一条。

用户点名 Vidu、单个连续镜头需 9–16 秒、参考主体要绑定 Vidu 音色或需要对口型时，见 [vidu-video-gen](../vidu-video-gen/SKILL.md)。普通视频、配音仍走本技能，不因失败自动转到其他付费账户。

### 生成声音（配音、旁白）

| 任务 | 模型 |
|---|---|
| 旁白、对白、要语气 | `gemini-3.1-flash-tts-preview`（默认，本机已出声） |
| 要正式版 | `gemini-2.5-flash-tts` |
| 默认模型 404 时 | 脚本改用 `gemini-2.5-flash-tts` |

`gemini-3.8-flash-tts` 在目录里，但这个项目的 generateContent 返回不存在，不要选它。

中文旁白：`--language zh-CN`。语气写进 prompt，例如「用低声、缓慢的旁白说：……」。默认音色 `Kore`。脚本把 PCM 包成 24kHz wav。

这不是短音效接口。0.4 秒的点击、打击、拾取不要叫这个命令。
