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

## 2. 核心工作流（最新版本 × 实时热梗业界侦察 × 模块化自演化矩阵）

```
- [ ] Gate 0A (最新版本实机强门禁): 运行 `scripts/check_creative_freshness.py --project <工程> --footage <纯实机.mp4>` 核对游戏最新版本号与近期视觉/玩法提交；凡游戏有更新严禁复用老版本录屏，必先按最新构建经 `gameplay-promo-pipeline` 重新采录真 30fps 无水印实机并 `--write-capture-meta`
- [ ] Gate 0B (实时热梗 × 业界最新素材先看再拍): 严禁靠固定经验吃老本！每次动笔前先用 `search_web` + `game-research-ref` 实时搜索当周短视频热梗/高共鸣情绪句式 + 同赛道近 14 天跑量 Top 爆款视频（拆前 3 秒结构/运镜/音效），落盘 7 天内有效的《本轮热梗与业界对标侦察单》
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md` 与 `references/craft-evolution-ledger.json`，锁定最新版本核心卖点与禁用词，确保零触碰 `retired_techniques` 已淘汰老工艺，且本批至少实测 1 项 `frontier_experiments` 前沿技法抬升上限
- [ ] Step 2: 参照 `references/hook-formulas-2026.md` 与侦察单设计 **3 种角度 × 3 个前 3 秒钩子变体**（竖屏 9:16，15–25 秒）
- [ ] Step 3: 工业化生产并打 `creative_id` + 工艺试验标签：
      - 5s 自然光真人电影感钩子 → `vidu-video-gen`（Vidu Q3-Turbo 1080p，2fps 肉眼验脸验手，强制 `fx="clean"`）或 `vertex-media` / `colab-gpu-studio`
      - 最新版本真 30fps 实机中段素材 → `gameplay-promo-pipeline`
      - 合成与 8 维 100/100 门禁 → `scripts/forge_cinema_video.py` + `scripts/audit_cinema_video.py --require-brand` + `scripts/check_creative_freshness.py --cinema-spec <spec.json>`
      - 轻测裂变与达人包 → `scripts/batch_remix_ua_videos.py`、`scripts/gen_creator_brief_pack.py`
- [ ] Step 4 (48h 自迭代演化闭环): 上线 48h/7d 经 `publishing-attribution-loop` 拉取 GameOS 真实播放/互动/搜一搜与转化数据，按 `references/craft-self-evolution-protocol.md` 执行 Keep/Promote/Retire：胜出前沿技法晋升 `active_standards`，连续低效老套路永久移入 `retired_techniques`，写回 `craft-evolution-ledger.json` 与 `$DEV_SKILL_ROOT`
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

# 0. 制片前最新版本实机鲜度 + 热梗业界侦察 + 淘汰老工艺门禁（未过返回非 0）
python3 "$UA_SCRIPTS/check_creative_freshness.py" --project <游戏工程路径> --footage <pure_30fps.mp4> --trend-brief <侦察单.md> --require-trend
# （每次按最新构建重录 30fps 纯实机后立刻写入版本指纹）
python3 "$UA_SCRIPTS/check_creative_freshness.py" --write-capture-meta --project <游戏工程路径> --footage <pure_30fps.mp4>

# 1. Cinema Forge v3.2 电影级 1080p 竖屏短视频母带工坊（自动产出成片 + 封面 + 1fps 故事板 + .cinema_meta.json）
/usr/bin/python3 "$UA_SCRIPTS/forge_cinema_video.py" <cinema_spec.json>

# 2. 8 维自动化品质与品牌口播门禁（含口播游戏名/入口校验与零截断校验，未达标返回非 0）
/usr/bin/python3 "$UA_SCRIPTS/audit_cinema_video.py" <out_1080p.mp4> --require-brand --json-out <audit.json>

# 3. 3×3 模块化裂变与 creative_registry.json/csv 基因台账（轻测变体）
python3 "$UA_SCRIPTS/batch_remix_ua_videos.py" <ua_factory_manifest.json> --out-dir <out_dir>

# 4. 一键生成 5 类防查重达人人设脚本包 + 域外口令码归因表
python3 "$UA_SCRIPTS/gen_creator_brief_pack.py" <creator_plan.json> --out-dir <out_dir>/creator_pack
```

## 4. 关键参考与合规红线

- **视频内容自迭代演化协议（最新版实机 × 实时热梗与业界对标 × 工艺升级与淘汰闭环）**：[references/craft-self-evolution-protocol.md](references/craft-self-evolution-protocol.md)
- **工作室工艺世代演化账本（现役标准 / G4 前沿试验田 / 永久淘汰黑名单）**：[references/craft-evolution-ledger.json](references/craft-evolution-ledger.json)
- 2026 小游戏 7 大高 CTR 钩子公式与 18 秒节奏分镜模板：[references/hook-formulas-2026.md](references/hook-formulas-2026.md)
- **合规硬红线**（`rules/pub/ua-budget-and-compliance-guardrail.mdc` & `rules/pub/video-craft-freshness-and-evolution.mdc`）：严禁虚假现金提现承诺、擦边画面、盗用他游实机/IP 素材、沿用游戏旧版本录屏；若使用副玩法钩子吸量，必须同步反馈 `10-dev/01-design` 在前 3 分钟内提供真实对应关卡。
