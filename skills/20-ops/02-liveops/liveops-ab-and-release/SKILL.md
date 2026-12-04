---
name: liveops-ab-and-release
description: >-
  Design statistically sound online A/B experiments (sample size, MDE, hash
  bucketing, guardrail metrics, two-proportion Z-test) and execute safe phased
  gray releases, monitoring alert thresholds, and 1-minute hotfix/rollback SOPs
  for minigames. Use when running A/B tests on difficulty/UI/ads, planning a
  gray rollout, or handling an online incident rollback.
---

# 线上 A/B 实验与灰度放量 / 回滚运维（A/B & Gray Release）

用统计学和工程灰度纪律取代「拍脑袋全量上线」：任何影响核心留存、难度、UI 或广告策略的改版先跑 A/B 或灰度放量，并配齐 1 分钟熔断回滚预案。

## 1. 适用边界

- **做什么**：A/B 实验假设设计、最小样本量估算、显著性检验（禁止肉眼看涨跌下结论）、5%→20%→100% 灰度放量策略、线上崩溃/白屏告警阈值与热修回滚 SOP。
- **不做什么**：不替代本地单机功能测试（交由 `game-qa-verification`），不替代代码级根因排错（交由 `systematic-debugging`）。

## 2. 核心工作流

```
- [ ] Step 1: 明确单一变量假设、主指标（如 D1 / 完播率 / ARPDAU）与护栏指标（崩溃率 / 加载耗时 / D1 不可下跌）
- [ ] Step 2: 运行 `scripts/ab_significance.py size` 计算单组最小样本量，确认按当前日新增需要跑几天（至少覆盖完整 7 天周周期）
- [ ] Step 3: 确定分流策略：按 `hash(user_id + experiment_id) % 100` 稳定分桶，仅对**新进用户**开实验（严禁新老混洗污染）
- [ ] Step 4: 观察期满后运行 `scripts/ab_significance.py test` 计算 p-value 与 95% 置信区间；未达显著性严禁强行宣称胜出
- [ ] Step 5: 胜出版本按 `references/gray-release-rollback-sop.md` 执行灰度放量与异常回滚检查
```

## 3. 确定性统计脚本

```bash
# 1. 实验前：估算每组最小样本量（例：基线 D1=30%，期望探测 +3pp 绝对提升，alpha=0.05, power=0.8）
python3 "$DEV_SKILL_ROOT/skills/20-ops/02-liveops/liveops-ab-and-release/scripts/ab_significance.py" \
  size --baseline 0.30 --mde 0.03

# 2. 实验后：检验两组转化率差异是否统计显著（零外部依赖双样本 Z 检验）
python3 "$DEV_SKILL_ROOT/skills/20-ops/02-liveops/liveops-ab-and-release/scripts/ab_significance.py" \
  test --a-conv 310 --a-total 1000 --b-conv 355 --b-total 1000
```

## 4. 关键参考与防踩坑

- 微信/抖音/TapTap 灰度放量、告警阈值与回滚 SOP：[references/gray-release-rollback-sop.md](references/gray-release-rollback-sop.md)
- **禁止偷看早停（Peeking）**：实验跑满预设样本量与周期前，除触发护栏红线（崩溃率飙升/支付失败）外，严禁中途因某天数据好看就提前全量。
