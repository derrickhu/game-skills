---
name: game-sfx-gen
description: Generate short game sound effects (clicks, hits, pickups, skill casts) via ElevenLabs, then compress them to minigame-ready mp3. Use for those short SFX only. Background music and voiceover go to vertex-media (Lyria and Gemini TTS), not Suno.
---

# Game SFX Generation

用文字描述批量生成游戏音效，并自动压成小游戏能直接用的 mp3。

## 分工

| 需求 | 工具 |
|------|------|
| 短音效（技能、点击、受击、拾取） | **本技能** ElevenLabs |
| 背景音乐、主题曲、战斗 BGM | **vertex-media**，模型按那张表选，默认 `lyria-002` 且不要人声 |
| 配音、旁白 | **vertex-media** 的 `speech` |

不要拿 ElevenLabs 做 BGM 或旁白。用户明确要求 Suno 时才把提示词交给用户。

## 前置条件

1. **API key**（任选其一）
   - `export ELEVENLABS_API_KEY=xxx`
   - 写入 `{SKILL_DIR}/api_key.local`（该文件不应入库）
   - `--api-key xxx`
   - 申请：https://elevenlabs.io/app/settings/api-keys
2. **ffmpeg**：`brew install ffmpeg`（后处理必需）
3. Python `requests`

没有 key 时先用 `--dry-run` 把清单和提示词过一遍，确认无误再让用户配 key。

## 用法

### 单条

```bash
python3 {SKILL_DIR}/scripts/gen_sfx.py \
    --text "short crisp wooden click, UI button tap, dry and clean, no reverb" \
    --duration 0.4 \
    --output /path/to/ui_click.mp3
```

### 批量（推荐）

```bash
# 先看计划，不消耗额度
python3 {SKILL_DIR}/scripts/gen_sfx.py --manifest /path/to/sfx_manifest.json --dry-run

# 实际生成（已存在的文件默认跳过）
python3 {SKILL_DIR}/scripts/gen_sfx.py --manifest /path/to/sfx_manifest.json

# 只重做其中几条
python3 {SKILL_DIR}/scripts/gen_sfx.py --manifest ... --only ui_click,pet_skill_wood --force
```

清单格式：

```json
{
  "defaults": { "bitrate": "96k", "prompt_influence": 0.4 },
  "sfx": [
    {
      "name": "ui_click",
      "text": "short crisp wooden click, UI button tap, dry, no reverb",
      "duration": 0.4,
      "output": "../../minigame/subpackages/pkg-audio/audio/ui_click.mp3",
      "notes": "全局按钮点击"
    }
  ]
}
```

`output` 为相对路径时以清单所在目录为基准（可用 `--base-dir` 覆盖）。

### 参数

| 参数 | 默认 | 说明 |
|------|------|------|
| `--manifest` | — | 批量清单 JSON |
| `--only` | — | 只生成指定 name，逗号分隔 |
| `--text` / `--output` | — | 单条模式 |
| `--duration` | auto | 目标时长，短音效务必显式给值。可小于 API 下限 0.5s（脚本自动处理，见下） |
| `--prompt-influence` | 0.3 | 0~1，越高越贴提示词但越缺变化 |
| `--loop` | off | 无缝循环，仅环境音需要 |
| `--bitrate` | 96k | 输出码率 |
| `--stereo` | off | 默认转单声道（短音效听不出差别，体积省一半） |
| `--no-trim` | off | 默认裁掉首尾静音 |
| `--no-normalize` | off | 默认峰值归一化到 -1dB |
| `--force` | off | 覆盖已存在文件 |
| `--dry-run` | off | 只打印计划 |

## 后处理为什么必要

ElevenLabs 返回 44.1kHz 立体声 128kbps，且首尾常带几十到几百毫秒静音。直接用有两个后果：包体翻几倍，以及「按下去过一会儿才响」的迟滞感——**这是玩家最容易感知、最容易被误判成「卡顿」的问题**。脚本默认做这些事：

1. **裁首部静音**（-45dB；短音效不裁尾，避免衰减被削光）。
2. **转单声道 + 96kbps**。
3. **压缩抬主体 + 峰值限位到约 -2dB**。只做峰值归一化不够——ElevenLabs 常给出峰均比 20dB+ 的「尖峰高、主体虚」波形，手机喇叭上听起来像没声音。UI 音还会加中高频 EQ。

交付验收：
- 长音效峰均比约 8~14dB；超过 18dB 主体太虚。
- **UI 点击看瞬态**：前 20ms 就要到峰值附近，且 3kHz+ 要有能量。禁止对 UI 音做强 makeup 压缩——会把清脆变成闷木头。UI 提示词写 `crisp UI button click / plastic tick`，不要写 `wooden thud`。

### 短于 0.5 秒的音效

API 的 `duration_seconds` 下限是 0.5s，但 UI 点击这类需要 0.15~0.2s，再长手感发黏。脚本对 `duration < 0.5` 的条目：请求时抬到 0.5s，后处理裁静音后硬裁回目标时长，末端补一段极短淡出（否则波形被切在非零点会爆一声 click）。

这类音效**只裁首部静音、不裁尾部**。裁尾会把自然衰减一起削掉，音听起来是「断」的——实测一条目标 0.18s 的 UI 音被双向裁到只剩 0.05s，等于听不见。这么小的文件裁尾也省不下体积，纯是风险。

### 产物校验

模型偶尔会返回几乎无声的音频，裁静音后得到 0 字节文件。脚本在编码前后各校验一次时长（下限 30ms），不合格直接报错而非静默产出废文件——尤其重要的是**别让 `--force` 用废文件覆盖掉上一版好的**。

最终时长短于目标一半时会打印提醒。短一点是正常的（裁掉了尾部静音），短一半通常意味着提示词把声音写死了，比如写 `almost no tail` 会让模型不给衰减。

## 写音效提示词

音效提示词和图像提示词的取舍不同：**要写声音的物理属性，不要写情绪形容词**。「史诗感的技能音」得不到想要的东西，「low woody thump followed by a rising metallic shimmer, 0.8s, dry」才行。

有效的维度：

- **材质**：wooden / metallic / glassy / watery / earthy / papery / silk
- **动作**：thump, snap, click, whoosh, shimmer, crackle, rumble, chime, swell
- **包络**：sharp attack / slow swell / quick decay / sustained tail
- **空间**：dry, no reverb（UI 与打击音必写）/ short room / large hall（大招可用）
- **音高走向**：rising, falling, descending glissando
- **明确否定**：no music, no voice, no reverb, no background noise

按用途的时长基准：

| 用途 | 时长 | 要点 |
|------|------|------|
| UI 点击 | 0.15~0.4s | 必须 dry，attack 要快，否则手感发黏 |
| 消除 / 拾取 | 0.2~0.5s | 会高频重复，宁可偏干、偏轻 |
| 普攻命中 | 0.3~0.6s | 有冲击但不要长尾，否则连击时糊成一团 |
| 技能释放 | 0.6~1.5s | 可带尾音；按属性做变体是性价比最高的差异化 |
| 大招 / Boss 登场 | 1.5~3s | 可加空间感 |
| 胜利 / 失败 | 1.5~3s | 走和声走向，别用纯噪音 |
| 环境循环 | 5~15s | 必须 `--loop` |

同一游戏内要复用「音色家族」：所有 UI 音同材质，所有属性技能音共享一个包络只换材质。这比每条单独调更能听出是一套东西。

## 与游戏项目集成时的注意

- **短音效必须留在包内**，不要走 CDN。它们要求按下即响，且一旦 CDN 清单漏登记就会整局静音。只有 BGM 值得走 CDN。
- 生成后核对实际字节数、前导静音（目标 `0.0ms`）与峰值响度（目标 `-0.5 ~ -3.5 dB`，警惕模型偶尔吐出 `-40dB` 级别的近哑音废条，需用脚本自动审计并重制）。
- 微信原生播放器可用 MP3。团结或 Unity 导入的短音效须连同引擎解码结果一起验收。源文件首部无静音仍可能在导入后多出空白。详见[引擎内起音与动作对齐](references/aaa-hybrid-short-sfx-pipeline.md#5-引擎内起音与动作对齐)。
- 运行期必须监听 `WX.OnAudioInterruptionBegin` / `OnAudioInterruptionEnd` 与 `OnHide` / `OnShow`，并在首次触摸解锁 WebAudio，防止来电或切后台后永久断音。
- **三层音轨响度与 Unity 分级压缩参考**（`mori-rosa` 58 轨 & `code_4` 20 轨实测基准）：
  - **BGM（Lyria）**：按精确 BPM 小节做 `1.5~2.4s` 交叉淡化无缝循环 + 两遍 EBU R128 归一化至 **`-16.4 LUFS`（True Peak `-1.5 dBTP`）**；Unity 导入用 `Stereo + CompressedInMemory + Vorbis q=0.38 + 32000Hz`；捷报/Boss/弹窗自动触发 BGM 闪避（Ducking）。
  - **环境底噪（ElevenLabs `--loop`）**：归一化至 **`-20.5 LUFS`**；Unity 导入用 `Mono + CompressedInMemory + 22050Hz`；弹窗打开压低底噪。
  - **短 SFX（ElevenLabs）**：Unity 导入用 `Mono + DecompressOnLoad`；其中 `sfx_ui_*` / 对白打字音保留 **`44100Hz`** 以守住清脆高频瞬态，其余世界/战斗音可压至 `22050Hz`；连拾/连击配合 `PlayCombo` 递增变调提爽感。

## 顶级短音效混合精修（进阶必读）

当 UI 点击、升级/强化、十连抽卡等核心短音效需要达到大厂（米哈游/Supercell）级清脆音准与零迟滞手感，而单次 AI 生成容易出现起音发粘（`attack80 > 20ms`）、频谱发闷（`<1kHz`）或音阶跑音时，采用**「ElevenLabs 有机材质瞬态层 + 统一调式物理建模和声层（玉磬模态共振 / Karplus-Strong 拨弦 / 星尘微闪）+ `alimiter=level=disabled` 防削波母带」**三层混合工艺，完整量化指标与 `ffmpeg` 避坑详见 [`references/aaa-hybrid-short-sfx-pipeline.md`](references/aaa-hybrid-short-sfx-pipeline.md)。

## 一键音频母带精调与声学自检（`scripts/master_audio.py`）

无论音频是 ElevenLabs 新生成、Lyria-002 导出，还是存量旧资产，上线前必须跑一遍确定性母带脚本 `scripts/master_audio.py`，把 BGM、环境底噪、UI 点击音与战斗/爆装 SFX 自动对齐到三层商业广播响度标准，并用 16kHz PCM 实测门禁拦截废条：

```bash
# 1. 只检不改：输出 16kHz PCM 前导静音(ms)、Peak/RMS/Crest(dB) 与声学告警表
python3 {SKILL_DIR}/scripts/master_audio.py --dir /path/to/Sfx --audit-only

# 2. 整目录原地母带精调（自动备份原文件，单条过门禁后才原子替换）
python3 {SKILL_DIR}/scripts/master_audio.py --dir /path/to/Sfx --in-place --backup-dir /tmp/sfx_bak

# 3. 单首新生成 Lyria BGM 做 2.0s 等功率无缝循环交叉淡化 + EBU R128 (-16.4 LUFS) 压限
python3 {SKILL_DIR}/scripts/master_audio.py --input raw_boss.wav --output bgm_boss.mp3 --role bgm --loop-crossfade 2.0
```

核心声学红线（脚本自动执行并复核）：
1. **严禁使用 `ffmpeg -write_xing 0`**：剥掉 LAME Xing/Info 头会让解码器无法跳过 1105 样本（~25ms）编码延迟，直接让 `click.mp3` 产生 24ms 迟滞感；保持默认 gapless 头可实现实测 `0.0ms` 起音。
2. **BGM vs SFX 三层响度隔离**：BGM 两遍 EBU R128 至 `-16.4 LUFS`（RMS 约 `-16 ~ -19 dBFS`，Peak `<= -1.5 dBFS`）；SFX 峰值硬限位 `-1.8 dBFS` 且 RMS 上限 `-10.5 dBFS`，杜绝传说掉落音相对 BGM 突跳 `+20 dB` 炸耳。
3. **自适应峰均比收紧**：对 `>= 0.25s` 且 `Crest > 17 dB` 的战斗/技能 SFX 自动做快起音动态压限（UI 点击音除外，严禁压平瞬态），让手机外放听出厚重打击主体而非尖刺。
4. **微信中断恢复与双轨混音**：客户端音频管理器必须挂 `WX.OnAudioInterruptionBegin/End`、`WX.OnHide/OnShow` 及 `OnApplicationPause/Focus`（避让激励视频播放期 `IsAdShowing`），并在设置页提供独立持久化的 BGM / SFX 双开关。

## BGM

游戏背景音乐走 `vertex-media` 的 `music`。不要人声时用 `lyria-002`，并加 `--negative vocals`。用户明确要求 Suno 时，才把提示词交给用户去网页跑。Suno 提示词要包含四块：

1. **Style（风格标签）**：乐器 + 流派 + 地域，逗号分隔。Suno 对标签比对散文更敏感。
2. **BPM 与调性**：明确写，否则每次生成速度差异很大，无法和已有曲目配套。
3. **结构**：用 `[Intro] [Loop A] [Loop B] [Outro]` 之类的段落标记。游戏 BGM 要能循环，必须让首尾能接上。
4. **Instrumental**：游戏 BGM 几乎都要写 `instrumental, no vocals`，否则会出人声。

同一游戏的多首曲子要共享 2~3 件标志性乐器，只改配器密度与 BPM。这样主题曲和战斗曲听起来才是同一个世界。
