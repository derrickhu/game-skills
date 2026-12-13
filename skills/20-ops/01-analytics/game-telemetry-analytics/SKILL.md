---
name: game-telemetry-analytics
description: >-
  Design standardized minigame telemetry event taxonomies, connect with the
  studio's GameOS (game-analysis) dashboard, and run deterministic cohort retention,
  level-funnel drop-off, and churn root-cause diagnostics without fabricating
  metrics. Use when designing client tracking events, auditing D1/D7 retention,
  diagnosing tutorial or level cliff drops, or writing post-launch data reviews.
---

# 游戏埋点规范与留存/漏斗数据诊断（Telemetry & Analytics）

承接团队 **GameOS**（`game-analysis`）数据看板与全渠道小游戏线上数据闭环，严格遵守 `rules/ops/no-fabricated-metrics.mdc`：**所有数据结论必经脚本算准、必附时间窗/分群/样本量口径，严禁编造数字**。

## 1. 适用边界

- **做什么**：设计跨引擎统一埋点事件字典（激活、加载、新手步进、关卡胜负、经济产销、广告、付费）、用确定性脚本计算漏斗与留存、定位流失断崖点并输出可执行研发/运营动作。
- **不做什么**：不直接改战斗数值公式（结论交由 `game-balance-economy`）、不直接调整广告位策略（结论交由 `minigame-monetization-ops`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认商业化模式、阶段 Gate（D1/D7/完播门槛）与目标渠道
- [ ] Step 2: 若为新游接入 GameOS 或更名换图标，**必须一次走完 [references/game-analysis-onboarding-checklist.md](references/game-analysis-onboarding-checklist.md) 7 步一站式闭环**：客户端通过 `@gp/publish-sdk` / `com.gp.publish-sdk` v0.4+ 接入（自动归因触点、`session_end.duration_ms`、真实 `app_version`、`env` 隔离、启动与错误钩子）+ `analytics-ingest` 白名单 + GameOS（`game-analysis`）登记/广告位/正式 Icon + **微信/抖音流量主收入定时任务（`WECHAT_PUBLISHER_GAME_MAPPINGS_JSON` / `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON`）** + 线上部署与 `/api/health` 验活（严禁只接埋点、把收入定时任务留到后面返工！）
- [ ] Step 3: 获取真实数据：优先调用 GameOS（`game-analysis`）AI 语义接口（`/api/ai/v1/studio-summary`、`/api/ai/v1/data-quality`、`/api/ai/v1/game-facts`、`/api/ai/v1/metric-catalog`、`/api/ai/v1/annotations`）核查口径与异常预警，再结合 `scripts/check_funnel.py` 计算步进转化率、累计转化率与断崖告警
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

- **新游接入 GameOS + 收入定时任务一站式闭环清单（接入必读）**：[references/game-analysis-onboarding-checklist.md](references/game-analysis-onboarding-checklist.md)
- 标准事件字典与公共属性：[references/event-taxonomy.md](references/event-taxonomy.md)
- 次留/7留/关卡漏斗排查决策树：[references/retention-funnel-diagnosis.md](references/retention-funnel-diagnosis.md)
- **口径与接入硬红线**：
  1. **GameOS 接入必须含收入定时任务**：每次接入 GameOS（`game-analysis`）必须同步配齐 `analytics-ingest` 的 `ANALYTICS_GAME_KEYS`、同风格正式 Icon、`ecpm.ts` / `SCENE_LABELS` 以及线上 `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON`（及抖音 `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON`）每小时收入补录定时任务；若暂缺 AppSecret 须显式标红阻断项，绝不事后补洞。
  2. 测试环境（`devtools` / GM 白名单）必须在客户端上报层或看板清洗层隔离，严禁污染正式新增与留存分母。
  3. 分渠道拆分（微信自然量 / 微信买量 / 抖音发行人 / TapTap）后再比留存，禁止把不同流量结构混在一起下结论。
  4. 样本量 `N < 100` 的步骤转化率必须标注 `[低样本]`，不可据此贸然大改难度。
