---
name: publishing-gtm-economics
description: >-
  Model game publishing unit economics (CPI marketability tests, power-law LTV
  curves, platform revenue share, D1/D7/D30/D90 ROAS, and payback period) and
  enforce Soft-Launch to Global-Launch Go/Pivot/Kill gates. Use when evaluating
  a game's publishing viability, planning a CPI test, simulating LTV vs CPI
  payback, or making soft-launch scale decisions.
---

# 发行立项商业测算与 Soft-Launch 门禁（GTM & Unit Economics）

在 2026 年高 CPI 存量博弈期，用**单位经济模型（Unit Economics）**替代凭感觉砸钱：立项先算 LTV 与回本周期，放量前过「吸量 → 留存 → 回收」三道硬门禁。严守 `rules/ops/no-fabricated-metrics.mdc`（显式区分 `[实测数据]` 与 `[模型推演]`）。

## 1. 适用边界

- **做什么**：吸量 CPI 测试设计、留存曲线拟合与 LTV/ROAS/回本周期仿真、平台分成与激励返还折算、Soft-Launch 三阶段 Go / Pivot / Kill 评审。
- **不做什么**：不替代游戏内战斗数值公式（交由 `game-balance-economy`），不直接操作投放账户（交由 `ua-campaign-ops`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，锁定发行渠道、商业化模式（纯 IAA / 混变）与当前项目阶段
- [ ] Step 2: 收集真实测试指标或明确标注 `[假设/推演]` 输入参数（D1/D7/D30 留存、ARPDAU、CPI、平台净分成率、广告金返还率）
- [ ] Step 3: 运行 `scripts/roas_simulator.py` 计算 D1/D7/D30/D90/D180 累计活跃天数（LT）、净 LTV、ROAS 与回本天数，并做悲观/基准/乐观敏感性分析
- [ ] Step 4: 对照 `references/soft-launch-gates.md` 给出明确的 **Go（放量）/ Pivot（定向调优并指明责任 Skill）/ Kill（止损立项复盘）** 决策建议
```

## 3. 确定性商业测算脚本

```bash
# 输入留存锚点、ARPDAU、CPI 与净分成率，输出 LT / LTV / ROAS / 回本天数与盈亏平衡 CPI
python3 "$DEV_SKILL_ROOT/skills/30-pub/01-strategy/publishing-gtm-economics/scripts/roas_simulator.py" \
  --d1 0.32 --d7 0.11 --d30 0.04 --arpdau 0.65 --cpi 4.5 --net-share 0.85
```

## 4. 关键参考

- Soft-Launch 三段门禁线（微信 IAA / 抖音混变 / 出海）与测算口径：[references/soft-launch-gates.md](references/soft-launch-gates.md)
