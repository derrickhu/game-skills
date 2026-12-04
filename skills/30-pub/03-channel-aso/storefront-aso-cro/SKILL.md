---
name: storefront-aso-cro
description: >-
  Optimize game store listings and organic-to-paid conversion rates (ASO / CRO)
  across WeChat MiniGame search/detail cards, TapTap store pages (pre-reg to
  launch conversion, 5 screenshots, trailer), Steam capsules/tags, and App
  Store / Google Play metadata. Ensures ad hooks, store first screen, and
  first-3-minute gameplay stay tightly aligned. Use when designing store icons,
  5-screenshot storyboards, titles/keywords, or diagnosing store conversion drops.
---

# 商店页转化率优化与 ASO（Storefront ASO & CRO）

商店页是所有自然搜索与买量流量的**终极着陆页**。2026 年的 ASO 不只是堆关键词，而是确保「**买量承诺 = 商店首屏（Icon + 前 2 图 + 视频） = 前 3 分钟实机玩法**」，最大化曝光→点击→开玩转化率。

## 1. 适用边界

- **做什么**：微信小游戏搜索名/简介/Icon/视频卡片优化、TapTap 商店页（Icon、5 张卖点图、宣传 PV、预约期→测试期→正式期转化包装）、Steam / AppStore / Google Play 商店元数据、胶囊图与多语言本地化。
- **不做什么**：不处理提审过审状态与软著资质（交由 `minigame-release-compliance`），不负责日常评论区维护（交由 `player-community-ops`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，锁定 15 字核心卖点、视觉情绪标签与跑量最优买量钩子
- [ ] Step 2: 参照 `references/storefront-cro-checklist.md` 设计三件套：
      ① **高辨识度 Icon**：缩至 48×48px 仍一眼看懂主体与品类（单主角大特写/强对比高饱和/禁堆文字）；
      ② **5 张递进式卖点图（首 2 张决定 80% 转化）**：图 1 核心玩法即视感、图 2 爽点/升级反馈、图 3 差异化特色、图 4 丰富内容/养成、图 5 福利/零门槛承诺；
      ③ **15–30s 实机高光宣传视频**：前 3 秒无黑屏 Logo，直接放最高燃实机循环
- [ ] Step 3: 按平台规则配置标题、副标题与高意向长尾搜索词（覆盖品类词 + 玩法词 + 爽感词，严禁蹭竞品侵权词）
- [ ] Step 4: 若需基于真实实机批量制作封面/竖横推广图/5:4 分享卡/流畅 30fps 推广视频并做平台硬规格校验，直接交由 `gameplay-promo-pipeline`；需要额外 AI 补图时联动 `game-art-pipeline` / `vertex-media`，并留存 A/B 替换前后的商店转化率基线
```

## 3. 关键参考

- 微信小游戏 / TapTap / Steam / AppStore & GP 商店转化规格与检查清单：[references/storefront-cro-checklist.md](references/storefront-cro-checklist.md)
