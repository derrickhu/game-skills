---
name: social-viral-retention
description: >-
  Design compliant social viral loops and revisit retention hooks for WeChat
  and Douyin minigames: high-CTR share cards, friend assist/co-op gifts, group
  leaderboards, Douyin sidebar revisit rewards, WeChat desktop shortcuts, and
  subscription message re-engagement. Use when lifting K-factor, organic share
  traffic, or D1/D7 revisit rates.
---

# 小游戏社交裂变与复访召回闭环（Social Viral & Retention）

在买量 CPI 持续走高的 2026 年，用**合规社交裂变（拉低综合获客成本）** + **平台级复访入口（拉高自然次留）**构筑免费流量护城河。

## 1. 适用边界

- **做什么**：微信/抖音高点击分享卡片文案与构图、好友助推/互赠/群排行裂变机制、抖音侧边栏复访激励、微信「添加到我的小程序/桌面」与订阅消息召回闭环。
- **不做什么**：不触碰平台「强制分享解锁核心流程 / 利诱刷群」违规红线；具体客户端 `showShareMenu` 接线见 `minigame-save-liveops`。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，提炼最具「炫耀感 / 求助感 / 挑战感」的 2–3 个情绪触发点
- [ ] Step 2: 参照 `references/viral-and-revisit-patterns.md` 设计分场景分享卡矩阵（5:4 微信卡片 / 抖音分享图），可联动 `game-art-pipeline` 批量出图
- [ ] Step 3: 设计零摩擦落地页：被分享好友点进卡片 3 秒内直接体验对应的挑战/领取好友礼，避免跳去陌生主界面折损
- [ ] Step 4: 接入平台刚需复访入口：抖音**侧边栏复访领奖**（官方强推留存入口）+ 微信**最近使用/桌面图标/游戏圈/订阅消息**
- [ ] Step 5: 埋点 `share_action` 追踪分享率、回流点击率与新增 K 因子，按周淘汰低点击卡片
```

## 3. 关键参考

- 高 CTR 分享卡公式、合规红线与抖音侧边栏/微信复访清单：[references/viral-and-revisit-patterns.md](references/viral-and-revisit-patterns.md)
