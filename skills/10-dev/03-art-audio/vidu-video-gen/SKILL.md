---
name: vidu-video-gen
description: >-
  Generate Vidu video, speech, sound effects and lip-sync. Use when explicitly
  asked for Vidu / 生数, a continuous 9–16 second shot, named subjects with
  voice IDs, or 对口型. Supports text, image, reference and start/end frames,
  dry runs, batch jobs and download recovery. General media defaults to vertex-media.
---

# Vidu 视频与音频

## 先选管线

- 普通视频（4 / 6 / 8 秒）、旁白、配乐和静图优先 `vertex-media`，按其说明先查 `list_media.py`，换令牌与请求均走配置代理。点击、拾取等短音效用 `game-sfx-gen`。
- 用户点名 Vidu、单个连续镜头要 9–16 秒、要给参考主体绑定 Vidu 音色或处理口型时用本技能。多镜头长片不等于长单镜；不要因 Vertex 报错自动切到另一个付费账户。
- 实机录屏与平台合规交付交给 `gameplay-promo-pipeline`，不得把生成镜头冒充真实玩法。只用有权使用的形象、声音和素材。

## 准备与费用

1. 确认用途、时长、画幅、声轨、输出目录。提示词写到 `<工程>/docs/prompt/`；对外成片放 `../game_assets/<project>/推广/`，游戏原片放 `../game_assets/<project>/assets/raw/`。提交前确认目标目录可写。
2. 下文在工程目录执行，`S="$DEV_SKILL_ROOT/skills/10-dev/03-art-audio/vidu-video-gen/scripts"`，也可直接指向当前技能的 `scripts/`。Vidu 脚本只需 Python 3.9+ 标准库。使用 `VIDU_API_KEY` 或 `~/.config/dk-skills/vidu-video-gen/api_key.local`（权限 600），不要在命令历史、项目或聊天中写密钥。
3. 示例均为离线试跑，确认参数、授权与预算后才能去掉 `--dry-run`。默认 `viduq3-turbo`、5 秒、720p，文生与参考生默认 16:9。估算仅供参考，长镜、1080p 或批量先说明总成本；未知价格先查[官方定价](https://platform.vidu.cn/docs/pricing)。`python3 "$S/generate_video.py" --credits` 会联网查询，不生成。

## 视频：按输入选模式

```bash
# 文生：无图，--prompt 或 --prompt-file
python3 "$S/generate_video.py" --prompt-file docs/prompt/scene.txt \
  --duration 12 --aspect-ratio 9:16 --output "$OUT/scene.mp4" --dry-run

# 图生：一张首帧，画幅随原图；只留环境音
python3 "$S/generate_video.py" --image start.png --prompt "Petals fall. Sound: soft breeze." \
  --audio-type sound_effect_only --output "$OUT/petals.mp4" --dry-run

# 参考生：可重复 --image（1–7 张），或用命名主体绑定参考图和音色，二选一
python3 "$S/generate_video.py" --mode reference \
  --subject 'name=host,images=scene_crop.png|portrait.png,voice_id=danya_xuejie' \
  --prompt '@host turns and says "花开了。"' --audio-type all \
  --output "$OUT/host.mp4" --dry-run

# 首尾帧：必须显式指定模式，先首后尾；仅传两张图默认是参考生
python3 "$S/generate_video.py" --mode start-end --image start.png --image end.png \
  --output "$OUT/transition.mp4" --dry-run
```

- 先将 `OUT` 设为仓库外输出目录。Q3 turbo 参考生 3–16 秒，其他模式 1–16 秒。Q3/Q4 脚本默认显式开启 `audio`，静音用 `--no-audio`。`--audio-type` 仅适用于图生和参考生。指定人物音色用 `--subject`，不能只传首帧。
- 动作和运镜用具体动词，中文对白用引号，单镜尽量不超过两句短台词，片尾给动作留时间。先确定场景光线，再从构图母版裁出各主体做参考，避免棚拍人物像贴图。写清道具交接后由谁持有。标题和 CTA 后期用真实字体合成。

## 声音与对口型

```bash
python3 "$S/vidu_audio.py" tts --voice danya_xuejie --emotion calm \
  --text '花开了。<#0.6#>快来看！' --out "$OUT/line.mp3" --dry-run
python3 "$S/vidu_audio.py" sfx --prompt "rain on a night street" \
  --duration 8 --out "$OUT/rain.wav" --dry-run
python3 "$S/vidu_audio.py" lipsync --video-url https://example.org/clip.mp4 \
  --audio-url https://example.org/line.mp3 --out "$OUT/synced.mp4" --dry-run
```

- TTS 指定[音色 ID](https://doc.vtrix.ai/docs/zh-cn/api/vidu/voice-list/)，可调整情绪、语速、音高、音量。`audio1.0` 文生音效或短配乐为 2–10 秒 WAV。
- 对口型提供服务可访问的授权视频和音轨 URL，或用 `--text` 和 `--voice` 替代音轨。先补前置静音对齐台词并补齐到视频长度。优先单人正脸特写，多人同框无法指定目标脸。

## 批量、恢复与验收

- `--manifest shots.json --dry-run` 试跑整批，`--only a,b` 筛选。清单中相对路径以 JSON 所在目录为准。示例：

```json
{
  "defaults": {"resolution": "720p", "duration": 5},
  "videos": [
    {"name": "a", "prompt_file": "scene.txt", "output": "out/a.mp4"},
    {"name": "b", "mode": "start-end", "images": ["a.png", "b.png"], "output": "out/b.mp4"}
  ]
}
```

- 视频 `--no-wait` 只提交，记下 `task_id`。中断后 `python3 "$S/generate_video.py" --task-id "$ID" --output "$OUT/scene.mp4"` 恢复，明确取消才用 `--cancel --task-id "$ID"`。提交超时先核对后台，不要重复扣费。生成链接短期有效，尽快下载。
- 已存在的文件默认跳过，明确覆盖才用 `--force`。检查文件非空，用 `ffprobe` 核对分辨率、时长与音轨，试听台词和口型。交付文件路径及同名 `.vidu.json` 中的任务号与实际积分；未返回积分时标为未知。不同产物使用不同文件主名。
- [模型、端点、历史积分与错误码](references/api.md)。旧命令 `vertex_video.py`、`vertex_tts.py` 保留首尾帧、参考图和配音参数，鉴权复用相邻 `vertex-media`（`requests`、`google-auth`），导出 MP3 另需 ffmpeg。
