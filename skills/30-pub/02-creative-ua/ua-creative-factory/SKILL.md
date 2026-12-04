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
- [ ] Step 4: 按资产类型分发至团队既有 AI 管线批量生产：
      - 角色/关键帧底图 + TTS 旁白/BGM → `vertex-media`
      - 音画同出剧情/演出镜头 → `colab-gpu-studio`（MiniMax-H3）
      - 实机爽感录屏拼接（Unity MCP / 开发者工具高帧率录屏）+ 醒目花字/进度条
- [ ] Step 5: 上线后按 48h/5 天追踪 CTR、3 秒完播率与激活转化：保留赢家主体，高频只替换「前 3 秒钩子 + BGM + 首帧封面」低成本续命
```

## 3. 关键参考与合规红线

- 2026 小游戏 6 大高 CTR 钩子公式与 18 秒节奏分镜模板：[references/hook-formulas-2026.md](references/hook-formulas-2026.md)
- **合规硬红线**（`rules/pub/ua-budget-and-compliance-guardrail.mdc`）：严禁虚假现金提现承诺、擦边画面、盗用他游实机/IP 素材；若使用副玩法钩子吸量，必须同步反馈 `10-dev/01-design` 在前 3 分钟内提供真实对应关卡。
