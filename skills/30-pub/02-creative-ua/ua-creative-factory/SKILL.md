---
name: ua-creative-factory
description: >-
  Run an industrialized AI-powered UA ad creative production pipeline for
  minigames: dissect winning competitor hooks (with game-research-ref), write
  3-second hook / mini-drama / sub-gameplay contrast scripts and storyboards,
  batch-produce video and image variations via vertex-media and
  colab-gpu-studio (MiniMax-H3), and systematically replace creatives against
  5-day ad fatigue. Use when creating UA ad scripts, video storyboards, ad
  creative matrices, or refreshing fatigued creatives.
---

# AI 买量创意素材工厂（UA Creative Factory）

2026 年买量胜负 70% 在素材，且单条爆款素材平均生命周期已缩短至 **3–5 天**。本技能将团队已有的 AI 生产基石（`vertex-media`、`colab-gpu-studio` 的 MiniMax-H3 音画视频、`game-art-pipeline`）转化为高频率、低成本的买量创意工业化流水线。

## 1. 适用边界

- **做什么**：爆款竞品素材拆解（联动 `game-research-ref`）、3 秒前钩子/短剧冲突/副玩法反差/失败诱导脚本编写、镜头级分镜与 AI 生图/生视频 Prompt 矩阵、素材 5 天疲劳监测与模块化重组迭代。
- **不做什么**：不直接操作广告后台建计划/调出价（交由 `ua-campaign-ops`），不打包交互式 HTML 可玩广告（交由 `playable-ad-pipeline`）。

## 2. 核心工作流（模块化 3×3 测试矩阵）

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，锁定核心爽点、受众痛点、禁用词与前 3 分钟实机对齐底线（严禁严重货不对板与未授权 IP）
- [ ] Step 2: 结合 `game-research-ref` 拆解品类近 14 天跑量 Top 素材的「前 3 秒视觉钩子 + 情绪反转点 + CTA」
- [ ] Step 3: 参照 `references/hook-formulas-2026.md` 设计 **3 种角度 × 3 个前 3 秒钩子变体**（共 9 条结构化分镜脚本，每条 15–25 秒，竖屏 9:16 优先）
- [ ] Step 4: 按资产类型批量工业化生产并自动打 `creative_id` 基因标签：
      - 角色/关键帧底图 + TTS 情绪口播/BGM → `vertex-media`；音画剧情前 3 秒钩子 → `colab-gpu-studio`（MiniMax-H3）
      - 真 30fps 实机中段素材 → `gameplay-promo-pipeline`
      - 运行 `scripts/batch_remix_ua_videos.py` 自动裂变 3×3 竖屏 9:16 买量视频并产出 `creative_registry.json/csv`（直接导入 `game-analysis /api/publishing/creatives`）
      - 达人/KOC 合作运行 `scripts/gen_creator_brief_pack.py` 一键产出 5 人设防查重脚本包与唯一口令码表 `gift_code_attribution_map.json`
- [ ] Step 5: 上线后经 `publishing-attribution-loop` 按 48h/5 天追踪创意基因排行榜（CTR、3 秒完播、D1 留存与估算 LTV）：保留赢家主体，高频只替换「前 3 秒钩子 + BGM + 首帧封面」低成本续命
```

## 3. 确定性批量出片、电影级 Cinema Forge v3.2 与达人脚本工具

> **品质与品牌召回红线（Cinema Forge v3.2 强制标准）**：
> 1. **「真人影视级业界老梗钩子 + 零抖动 100% 真机核心实机」黄金公式（严禁廉价 AI 卡通与静态截图伪装）**：
>    - **前 4.5–5.5 秒（抓停层）**：优先使用 `Google Flow (Veo 3.1)` 生成 **9:16 竖屏写实真人/影视级老梗钩子**（如工位摸鱼被老板抓包反差真香、地铁单手刷屏乘客伸头看傻、情侣沙发抢手机红金闪脸、古营帐大将拍桌爆雷电、宣纸挥毫炸出冰火破次元、咖啡馆兄弟嘴硬打赌真香；严禁廉价 2D 扁平 AI 卡通，严禁让视频模型生成易乱码的中文大字，字幕压在画面下三分之一 `top_px=1360` 绝不遮挡演员表情，且出片后必看 1fps 接触表拦截多余背景路人/变形）。
>    - **中后段 12–14 秒（真机爽感层）**：通过白闪/硬切无缝狠切入 **100% 真实 1080×1920 @ 30fps 实机核心玩法与满屏大招**；**严禁**静态截图 + `zoompan` 晃动冒充实机，**严禁**对真实游戏画面叠加逐帧整数 `trunc(.../2)*2` 缩放或 `sin(t*48)` 人造屏幕抖动（一律强制 `fx="clean"` 像素锁稳）。
> 2. **5 轨电影混音 + 分拍锁帧口播**：
>    - 必须保留游戏真实录屏的局内音效轨（`segments[].audio_volume: 0.44–0.50`，`forge_cinema_video.py` 自动按剪辑转场精确对齐并在口播期间轻度闪避 `-3.5 dB`），配合侧链闪避 BGM（`-10 dB`）与 `-14 LUFS` 广电响度母带，杜绝“只有干巴巴配音、听不见打击音效”的割裂感。
>    - 严禁一整条 10 秒平板长句口播导致声画错位与尾端 4 秒死寂：必须拆成 **3–4 段短平快分拍口播**（去首尾静音，按镜头切换点精确落音），尾句结束于片尾前 `0.4–0.8s`。
> 3. **「有梗更要有名有入口」口播铁律**：前中段专注核心玩法爽点与情绪起伏，**结尾 3–4 秒必须由声优清晰口播游戏正式名 + 全平台可用的搜索/登录路径**（如「微信搜一搜《营救宋江》，免下载点开直接玩」），并与尾帧原生浮条、主 CTA 按钮保持三端一致；**严禁**全片不念游戏名、或只说视频号专属的「点左下角」；**严禁**出现 `白嫖`/`白拿` 等合规风险词，且严禁为未接兑换码的游戏捏造假口令。
> 4. **8 维 Fail-Closed 质检 + 肉眼故事板抽检**：所有成片必须过 `/usr/bin/python3 audit_cinema_video.py --require-brand` **100/100 质检**，且发版前必须肉眼审阅 1fps 接触表确认零空画面、零字幕遮挡核心舞台、零 GM/调试按钮泄漏。

```bash
UA_SCRIPTS="$DEV_SKILL_ROOT/skills/30-pub/02-creative-ua/ua-creative-factory/scripts"

# 1. Cinema Forge v3.1 电影级 1080p 竖屏短视频母带工坊（自动产出成片 + 封面 + 1fps 故事板 + .cinema_meta.json）
/usr/bin/python3 "$UA_SCRIPTS/forge_cinema_video.py" <cinema_spec.json>

# 2. 8 维自动化品质与品牌口播门禁（含口播游戏名/入口校验与零截断校验，未达标返回非 0）
/usr/bin/python3 "$UA_SCRIPTS/audit_cinema_video.py" <out_1080p.mp4> --require-brand --json-out <audit.json>

# 3. 3×3 模块化裂变与 creative_registry.json/csv 基因台账（轻测变体）
python3 "$UA_SCRIPTS/batch_remix_ua_videos.py" <ua_factory_manifest.json> --out-dir <out_dir>

# 4. 一键生成 5 类防查重达人人设脚本包 + 域外口令码归因表
python3 "$UA_SCRIPTS/gen_creator_brief_pack.py" <creator_plan.json> --out-dir <out_dir>/creator_pack
```

## 4. 关键参考与合规红线

- 2026 小游戏 6 大高 CTR 钩子公式与 18 秒节奏分镜模板：[references/hook-formulas-2026.md](references/hook-formulas-2026.md)
- **合规硬红线**（`rules/pub/ua-budget-and-compliance-guardrail.mdc`）：严禁虚假现金提现承诺、擦边画面、盗用他游实机/IP 素材；若使用副玩法钩子吸量，必须同步反馈 `10-dev/01-design` 在前 3 分钟内提供真实对应关卡。
