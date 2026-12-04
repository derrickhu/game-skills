---
name: channel-creator-publishing
description: >-
  Execute multi-channel game distribution and creator/KOL publishing across
  Douyin Game Creator Program x Xingtu (CPM/CPA/CPS task design, anti-saturation
  topic picking, AI-generated differentiated creator script packs), WeChat
  180-day incentives and Video Channels, TapTap/Kuaishou/Huawei channels, and
  overseas Web/Steam portals (Poki, CrazyGames). Use when launching creator
  campaigns, configuring Douyin 发行人计划 tasks, or planning multi-channel
  publishing strategy.
---

# 渠道矩阵发行与达人内容分发（Channel & Creator Publishing）

2026 年小游戏发行已形成「**微信守基本盘与长线复利 + 抖音星图/发行人内容破圈 + TapTap 口碑冷启动 + 多端/出海增厚长尾**」的立体打法。本技能聚焦低成本撬动达人内容流量与吃满各渠道官方激励政策。

## 1. 适用边界

- **做什么**：抖音「游戏发行人计划 × 巨量星图」任务设计（CPM/CPA/CPS 选型、避开内卷选题、批量为中小达人输出差异化防查重脚本包）、微信视频号/搜索/180 天激励联动、TapTap/快手/华为联运策略、出海 Poki/CrazyGames/Steam 渠道发行手册。
- **不做什么**：不直接执行付钱签单或 API 放款（遵守 `rules/pub/ua-budget-and-compliance-guardrail.mdc` Draft-Only 护栏），不替代工程打包脚本（交由 `minigame-multiplatform-build`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认主力变现模式（IAA/混变）、渠道优先级与可用发行预算
- [ ] Step 2: 制定多端发行阵地分工（参照 `references/douyin-creator-and-channels.md`）：
      - 抖音阵地：设计「游戏发行人计划」任务阶梯（冷启 CPM 冲声量 → 稳定期 CPA/CPS 按激活与收益结算）
      - 微信阵地：吃满 180 天长线激励 + 视频号短视频/直播挂链 + 游戏圈/搜一搜联动
      - TapTap / 华为 / 快手：利用预约/测试期攒评分与免费推荐位
- [ ] Step 3: 破解达人同质化内卷：按 5 类达人人设（搞笑整活 / 硬核攻略 / 剧情演绎 / 解压实况 / 测评种草）批量输出**防查重脚本 Brief 与分镜素材包**（每套附带明确前 3 秒钩子 + 锚点口播指引）
- [ ] Step 4: 按渠道复盘单条视频播放、锚点点击率、直玩转化与单人有效成本，淘汰低效选题并放大蓝海角度
```

## 3. 关键参考

- 抖音游戏发行人计划（CPM/CPA/CPS）实操、AI 达人脚本防查重矩阵与 2026 国内+出海全渠道政策对照：[references/douyin-creator-and-channels.md](references/douyin-creator-and-channels.md)
