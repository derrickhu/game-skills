---
name: minigame-monetization-ops
description: >-
  Optimize minigame IAA (rewarded video, interstitial, banner eCPM, placement
  funnels, WeChat 180-day incentives and ad-free VIP pass) and Hybrid-Casual
  IAP monetization (starter packs, battlepass, pricing tiers, repeat purchase)
  without hurting retention. Use when designing ad placements, diagnosing eCPM
  or ARPDAU drops, leveraging WeChat/Douyin official monetization incentives,
  or tuning hybrid IAP/IAA balance.
---

# 小游戏商业化与变现调优（IAA / 混变 Monetization Ops）

覆盖 2025–2026 微信/抖音/TapTap 小游戏从**纯 IAA（广告变现）**到**混变（Hybrid-Casual: IAA + 持版号 IAP）**的全链路收入调优：既拉升人均展示与 eCPM，又守住次留/7留底线。

## 1. 适用边界

- **做什么**：广告点位规划（复活/战斗倍速限时+封顶分层/双倍/槽位/离线翻倍/商店刷新）、请求→填充→展示→完播全漏斗与 eCPM 诊断、微信 180 天长线激励与畅玩玩家权益、持版号混变礼包定价与复购调优。
- **不做什么**：不替代客户端广告 SDK 防重入/`multiton` 编码（交由 `minigame-save-liveops`），不替代战斗数值仿真（联动 `game-balance-economy`）；**无版号严禁设计或开启任何内购支付（见 `rules/pub/ua-budget-and-compliance-guardrail.mdc`）**。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认「是否持版号（纯 IAA vs 混变）」及当前 eCPM / 人均展示 / ARPDAU 目标
- [ ] Step 2: 若有广告报表 CSV，运行 `scripts/monetization_diag.py` 分广告位计算填充率、展示率、完播率、eCPM 与人均展示，自动标红异常点位
- [ ] Step 3: 对照 `references/iaa-ecpm-and-placements.md` 执行三向调优：
      ① 场景渗透率低 → 优化触发时机与价值锚定（痛点时刻弹出、战斗倍速走「首关试玩→落差升档→15min 限时+2次封顶全天」破零模型，而非冷冰冰挂角标）；
      ② 填充/展示低 → 查预加载、`multiton` 配置与无填充兜底；
      ③ 完播低/次留掉 → 砍除心流前过早插屏，接入微信「畅玩玩家权益」平衡体验与收入
- [ ] Step 4: 核对 2026 官方激励政策清单（微信 180 天激励、广告金返还、抖音直玩变现），确保吃满平台红利
- [ ] Step 5: 任何点位或定价大改必须走 `liveops-ab-and-release` 做 A/B 验证（主指标 ARPDAU + 护栏指标 D1/D7）
```

## 3. 确定性诊断脚本

```bash
# 分广告位自动诊断填充率、展示率、完播率、eCPM 与人均展示（零外部依赖）
python3 "$DEV_SKILL_ROOT/skills/20-ops/03-monetization/minigame-monetization-ops/scripts/monetization_diag.py" \
  <ad_placements.csv>
```

## 4. 关键参考

- 广告点位矩阵、eCPM 归因树、2026 微信/抖音变现激励政策与混变定价：[references/iaa-ecpm-and-placements.md](references/iaa-ecpm-and-placements.md)
