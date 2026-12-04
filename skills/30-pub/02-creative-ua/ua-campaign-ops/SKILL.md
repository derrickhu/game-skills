---
name: ua-campaign-ops
description: >-
  Plan, audit, and optimize paid User Acquisition (UA) campaigns across
  Tencent Ads (WeChat MiniGame), OceanEngine/Qianchuan (Douyin), Kuaishou,
  TikTok, and Meta with strict Draft-Only financial guardrails, 48-hour kill
  windows, ROAS/CPI cohort attribution, and safe budget scaling rules. Use when
  structuring ad campaigns, auditing UA spend spreadsheets, diagnosing CPI/ROAS
  degradation, or proposing budget reallocations.
---

# 买量投放操盘与财务风控（UA Campaign Ops）

融合 `appeeky/ua-skills` 的**强财务安全护栏**与 2026 国内小游戏（腾讯广告 / 巨量引擎）+ 海外（TikTok / Meta）实战买量操盘法。**最高铁律（`rules/pub/ua-budget-and-compliance-guardrail.mdc`）：一切投放配置与调价动作一律 Draft-Only（草稿/建议态），严禁未经用户二次确认直接开启放量或抬预算。**

## 1. 适用边界

- **做什么**：设计测试期/放量期账户与计划结构、选择出价目标（关键行为/IAA ROI/IAP ROI）、用确定性脚本审计投放报表并输出「48h 止损关停 / 稳步加预算 / 素材换代」草稿清单、跨渠道 ROAS 归因复盘。
- **不做什么**：不生成视频分镜脚本（交由 `ua-creative-factory`），不直接调用付费广告 API 激活计划或扣费。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md` 与 `publishing-gtm-economics` 盈亏平衡 CPI / 目标 D1·D7 ROAS
- [ ] Step 2: 参照 `references/channel-ua-playbooks.md` 制定渠道专属测试计划结构（严禁把测试素材和放量老计划混塞同一组）
- [ ] Step 3: 获取真实投放报表 CSV，运行 `scripts/ua_roas_audit.py` 自动算 CTR / CVR / CPI / D1·D7 ROAS 并输出 `[KILL 止损]`、`[SCALE 放量]`、`[WATCH 观察]` 草稿建议
- [ ] Step 4: 执行安全放量纪律：单次上调预算不超过 `+20% ~ +30%` 且间隔 ≥ 24h，防止打崩算法模型；差素材满 48h 达止损线果断关停并反馈 `ua-creative-factory` 补新钩子
```

## 3. 确定性投放风控脚本

```bash
# 审计买量计划 CSV，自动计算 CTR/CVR/CPI/ROAS 并输出 Draft-Only 止损/放量建议表
python3 "$DEV_SKILL_ROOT/skills/30-pub/02-creative-ua/ua-campaign-ops/scripts/ua_roas_audit.py" \
  <ua_campaigns.csv> --max-cpi 5.0 --min-d1-roas 0.30 --min-d7-roas 0.75
```

## 4. 关键参考

- 腾讯广告（微信小游戏）/ 巨量引擎（抖音）/ 海外 TikTok & Meta 买量结构与 48h 止损放量手册：[references/channel-ua-playbooks.md](references/channel-ua-playbooks.md)
