---
name: gameplay-promo-pipeline
description: >-
  Produce compliant real-gameplay operational and storefront media packages for
  WeChat MiniGame, TapTap, Douyin, and Steam from any live game engine
  (Unity/Tuanjie, PixiJS/Web, or raw clips): capture true 30fps live footage
  without stutter or macOS Screen Recording permissions, render size-bounded
  covers, vertical/horizontal promo posters, and 5:4 share cards via headless
  Chrome + ffmpeg optimal-Huffman compression, compose 10-20s smooth promo and
  pure-gameplay videos, and audit dimensions, KB limits, codecs, and copy
  character budgets. Use when generating 运营素材, 推广图, 通用素材封面, 推广视频,
  实机画面视频, 分享图片, or storefront visual packs from real gameplay.
---

# 实机运营素材自动化生产与校验管线（Gameplay Promo Pipeline）

把任意在研/上线游戏的**真实实机画面**转化为可直接上传微信小游戏 MP 后台、TapTap、抖音或 Steam 的合规运营素材包（封面、竖/横推广图、5:4 分享卡、真 30fps 流畅推广视频与纯实机视频、字数精确文案），彻底告别「AI 假实机货不对板」「离散截图拼视频卡顿跳帧」「反复被后台尺寸/KB/时长/字数打回」。

## 1. 适用边界与解耦定位

- **做什么**：四阶段完全解耦的实机物料生产流水线——**① 引擎无关实机采集** → **② JSON 驱动的无头 Chrome 海报/封面/分享卡渲染与控体积压图** → **③ 真 30fps 实机剪辑（竖版/横版舞台/0 秒纯实机）** → **④ 声明式平台硬规格与字数自动校验**。
- **不做什么**：
  - 不替代商店页关键词/转化率策略诊断（交由 `storefront-aso-cro`）；
  - 不替代买量短剧/AI 生视频 3×3 广告矩阵（交由 `ua-creative-factory`，但可为其提供真 30fps 实机 B-roll）；
  - 不替代社交裂变策略设计（交由 `social-viral-retention`）与微信游戏圈日常发帖运营（交由 `player-community-ops`）；
  - 不处理商店提审资质/软著（交由 `minigame-release-compliance`）。

## 2. 四阶段解耦架构

```text
Stage 1: 实机采集适配器（Engine-Specific，彼此独立）
  ├─ Unity/Tuanjie：APFS 影子克隆 + Time.captureFramerate=30 ReadPixels（不关 GUI、零录屏权限、零跳帧）
  ├─ PixiJS / Web ：Playwright / Chrome 确定性步进抓帧或 canvas 录制
  └─ 通用输入     ：任意已有 MP4/MOV 实机录屏或图片序列 + 静态实机截图
        │  产出标准目录：<capture_dir>/shots/*.png + clips/<id>_%04d.jpg（或 *.mp4）
        ▼
Stage 2: 静态物料渲染（scripts/render_promo_assets.py，100% JSON Manifest 驱动）
  - 内置 9 类可插拔模板（clean_cover / vertical_poster / horizontal_poster / share_card /
    video_intro / video_outro / video_caption / video_stage_h / custom_html）
  - 无头 Chrome 渲染 + macOS 最小窗口高度防裁切保护 + Lanczos 缩放 + ffmpeg 最优霍夫曼二分控 KB
        │
        ▼
Stage 3: 真 30fps 实机视频合成（scripts/compose_promo_video.py，100% JSON Manifest 驱动）
  - 同一份 30fps 实机片段同时产出：竖版通用 / 横版品牌舞台（带圆角机框）/ 0秒纯实机画面
  - 自动叠加真游戏 BGM + 时间轴音效 + 限幅器 + H.264 High/AAC/+faststart + 时长窗口硬拦截
        │
        ▼
Stage 4: 声明式平台合规校验（scripts/audit_promo_pack.py + scripts/platform_specs.json）
  - 自动校验像素、格式、KB/MB、时长、FPS 防卡顿底线、编码与精准字数（含标点）
```

## 3. 标准执行工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`（若缺失先对齐卖点/角色/禁用词），确认目标平台 Profile（`wechat_mp` / `taptap` / `douyin` / `steam`）与输出目录（建议 `<工程>/store/<platform>_promo/`）
- [ ] Step 2: 按工程引擎选择 Stage 1 实机采集方式（详见 `references/engine-capture-adapters.md`）：
      - 静态图：抓取 4–6 张高张力实机关键帧（核心战斗/养成高潮/抽卡或 Boss 瞬间）；
      - 视频源：**严禁用 2–7fps 离散截图硬拼战斗视频**！必须采集连续真 30fps 帧序列或 ≥30fps 流畅录屏（每段 3.5–5s，覆盖 3–4 个核心高光循环）
- [ ] Step 3: 在项目临时目录编写项目专属 `promo_manifest.json`（参考 `references/manifest-schema.md`），执行 `scripts/render_promo_assets.py` 批量输出无字封面、竖/横版推广图、5:4 分享卡与视频片头/尾帧/透明字幕层
- [ ] Step 4: 编写 `video_manifest.json`，执行 `scripts/compose_promo_video.py` 输出流畅 30fps 竖版、横版及纯实机视频（微信严格控在 `10–20s` 内）
- [ ] Step 5: 生成配套文案与 `audit_manifest.json`（精确核对含标点字数：微信游戏推广文案 `≤8字`、每条视频独立推广文案 `≤20字`），运行 `scripts/audit_promo_pack.py` 拿到 0 错误通过报告
- [ ] Step 6: 视觉抽检每张成品图与视频抽帧故事板（确认无遮挡核心按钮、无裁切错位、无黑屏首帧），再向用户交付清单
```

## 4. 通用命令行接口

```bash
SKILL_SCRIPTS="$DEV_SKILL_ROOT/skills/30-pub/03-channel-aso/gameplay-promo-pipeline/scripts"

# 1. 查看内置支持的渠道规格 Profile
python3 "$SKILL_SCRIPTS/audit_promo_pack.py" --list-profiles

# 2. 按项目 JSON 清单批量渲染封面 / 竖横推广图 / 5:4 分享卡 / 视频字幕与舞台图
python3 "$SKILL_SCRIPTS/render_promo_assets.py" <promo_manifest.json> --out-dir <out_dir>

# 3. 按项目 JSON 清单合成真 30fps 流畅推广视频（竖版 / 横版舞台 / 纯实机）
python3 "$SKILL_SCRIPTS/compose_promo_video.py" <video_manifest.json> --out-dir <out_dir>/video

# 4. 按声明式平台规则全量审计像素、KB、时长、FPS、编码与文案字数
python3 "$SKILL_SCRIPTS/audit_promo_pack.py" --profile wechat_mp --manifest <audit_manifest.json>
```

## 5. 实证避坑铁律（每次必守）

1. **严禁拿离散截图充当战斗实机视频**：2–7fps 抽帧拼出的视频在局内战斗中会严重跳帧卡顿；必须用引擎锁帧录制（`Time.captureFramerate = 30`）或 ≥30fps 真录屏。
2. **绝不杀掉用户开着的团结/Unity GUI 编辑器**：使用 APFS CoW 影子克隆（`cp -cR`）独立注入录屏入口并构建，既不污染原工程 Git 工作区，也不中断编辑器。
3. **macOS 绕过 TCC 录屏权限坑**：终端调用 `screencapture -v` 常因无系统录屏权限报 `rc=1`；Unity/Web 内置逐帧导出无需任何系统录屏权限且帧率恒定 `30.000fps`。
4. **无头 Chrome 两大陷阱**：
   - 沙箱/受限环境必须传 `--user-data-dir=<可写临时目录>`；
   - macOS Chrome 对短窗口（如 `650×250`）有最小窗口高度限制会导致底部拼贴残影——`render_promo_assets.py` 已内置 `max(w+40,900) × max(h+40,600)` + 精确 `crop` 防护。
5. **ffmpeg `zoompan` 禁用 `-loop 1`**：给 `zoompan` 喂单帧 `-i img` 即可，若误加 `-loop 1` 会把 2 秒片头膨胀到上百秒。
6. **严禁硬编码项目/个人路径进公共脚本**：所有配色、字体、图片、文案、音效、尺寸均写在项目自己的 JSON Manifest 中，公共脚本保持 100% 通用。

## 6. 关键参考文档

- 多平台实测硬规格总表（微信 MP 后台实传踩坑红线、TapTap、抖音、Steam）：[references/platform-specs.md](references/platform-specs.md)
- 分引擎实机 30fps 采集适配器（Unity/Tuanjie 影子锁帧、PixiJS/Web、通用录屏）：[references/engine-capture-adapters.md](references/engine-capture-adapters.md)
- JSON Manifest 字段规范与极简配置模板：[references/manifest-schema.md](references/manifest-schema.md)
