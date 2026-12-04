---
name: game-telemetry-analytics
description: >-
  Design standardized minigame telemetry event taxonomies, connect with the
  studio's game-analysis dashboard, and run deterministic cohort retention,
  level-funnel drop-off, and churn root-cause diagnostics without fabricating
  metrics. Use when designing client tracking events, auditing D1/D7 retention,
  diagnosing tutorial or level cliff drops, or writing post-launch data reviews.
---

# 游戏埋点规范与留存/漏斗数据诊断（Telemetry & Analytics）

承接团队 `game-analysis` 数据看板与全渠道小游戏线上数据闭环，严格遵守 `rules/ops/no-fabricated-metrics.mdc`：**所有数据结论必经脚本算准、必附时间窗/分群/样本量口径，严禁编造数字**。

## 1. 适用边界

- **做什么**：设计跨引擎统一埋点事件字典（激活、加载、新手步进、关卡胜负、经济产销、广告、付费）、用确定性脚本计算漏斗与留存、定位流失断崖点并输出可执行研发/运营动作。
- **不做什么**：不直接改战斗数值公式（结论交由 `game-balance-economy`）、不直接调整广告位策略（结论交由 `minigame-monetization-ops`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认商业化模式、阶段 Gate（D1/D7/完播门槛）与目标渠道
- [ ] Step 2: 若为新游或补埋点，按 `references/event-taxonomy.md` 输出事件字典并核对 `setAnalyticsUserId -> session_start` 时序与 `devtools` 过滤
- [ ] Step 3: 获取原始导出数据（CSV/JSON 或 `game-analysis` 查询结果）；运行 `scripts/check_funnel.py` 自动计算步进转化率、累计转化率与断崖告警
- [ ] Step 4: 按 `references/retention-funnel-diagnosis.md` 区分「加载流失 / 新手卡点 / 数值断崖 / 广告劝退 / 机型崩溃」五大根因
- [ ] Step 5: 输出「实测数据 + 归因假设 + 优先级排期」报告，把研发缺陷单回流至 `10-dev/`（`game-perf-memory` / `game-balance-economy` / `systematic-debugging`）
```

## 3. 确定性脚本

```bash
# 计算漏斗转化并自动标出断崖步骤与低样本告警（零外部依赖）
python3 "$DEV_SKILL_ROOT/skills/20-ops/01-analytics/game-telemetry-analytics/scripts/check_funnel.py" \
  <funnel.csv> --drop-threshold 0.25 --min-sample 100
```

## 4. 关键参考与硬红线

- 标准事件字典与公共属性：[references/event-taxonomy.md](references/event-taxonomy.md)
- 次留/7留/关卡漏斗排查决策树：[references/retention-funnel-diagnosis.md](references/retention-funnel-diagnosis.md)
- **口径硬红线**：
  1. 测试环境（`devtools` / GM 白名单）必须在客户端上报层或看板清洗层隔离，严禁污染正式新增与留存分母。
  2. 分渠道拆分（微信自然量 / 微信买量 / 抖音发行人 / TapTap）后再比留存，禁止把不同流量结构混在一起下结论。
  3. 样本量 `N < 100` 的步骤转化率必须标注 `[低样本]`，不可据此贸然大改难度。
