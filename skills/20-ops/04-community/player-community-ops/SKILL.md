---
name: player-community-ops
description: >-
  Operate player communities and reputation loops across TapTap reviews/DevLogs,
  WeChat Game Circle, and Douyin comments: cluster negative feedback into
  actionable engineering/balance tickets, draft genuine non-AI-slop release
  notes and review responses, and build community check-in retention. Use when
  managing TapTap ratings, running WeChat Game Circle, drafting patch notes or
  DevLogs, or triaging player complaints.
---

# 玩家社区、口碑维护与差评闭环运营（Community Ops）

TapTap 评分与微信游戏圈直接决定自然流量转化与长线留存。本技能把玩家评论转化为**可量化的研发/数值改版工单**，并用真诚、去「AI 官腔」的沟通把 1–2 星差评拉回高分口碑。

## 1. 适用边界

- **做什么**：TapTap 评价分诊与回复、微信游戏圈冷启动与打卡话题、版本更新公告与开发者日志（DevLog）撰稿、玩家反馈聚类归因转研发/运营 Backlog。
- **不做什么**：不替用户编造虚假好评或水军刷分；不直接改商店五图/搜索词（交由 `storefront-aso-cro`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，对齐游戏人设语气（如幽默接地气 / 热血硬核 / 治愈温暖），严禁千篇一律客服官腔
- [ ] Step 2: 收集近期玩家评价/工单，按 5 大根因聚类统计占比：
      ① 闪退/黑屏/卡顿（转 `systematic-debugging` / `game-perf-memory`）
      ② 存档丢失/广告未发奖（转 `minigame-save-liveops`）
      ③ 数值卡关/太肝/广告太密（转 `game-balance-economy` / `minigame-monetization-ops`）
      ④ 货不对板/玩法误解（转 `game-product-context` / `ua-creative-factory`）
      ⑤ 玩法建议与夸赞（沉淀至版本路线图与社区精华）
- [ ] Step 3: 参照 `references/taptap-and-game-circle.md` 输出分场景高情商回复模板与修复后二次回访话术
- [ ] Step 4: 每次版本更新同步产出「玩家看得懂的更新公告 + DevLog」，显式点名「采纳了玩家反馈的 X 条优化」强化参与感
```

## 3. 关键参考

- TapTap 评分挽回、微信游戏圈打卡与去 AI 味 DevLog 模板：[references/taptap-and-game-circle.md](references/taptap-and-game-circle.md)
