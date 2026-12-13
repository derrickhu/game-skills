---
name: liveops-data-iteration
description: >-
  Top-tier data-driven LiveOps & version-iteration operating system for minigames
  and live games: pulls real telemetry from GameOS (game-analysis), runs 5-axis health
  scoring and 6 empirical anti-pattern checks (SDK double-load waste, zero-ad
  majority, whale eCPM collapse, bimodal newbie-churn vs stale-endgame, zero
  viral attribution, telemetry blindspots), maps segmented LiveOps prescriptions
  (72h newbie hooks, 7-day goals, ad milestones, offline 2x, 14-day IAA battle
  pass, 20-player weekend brackets, dynamic endgame escalation, WeChat 180-day
  incentives & Play Pass), prioritizes ICE hypothesis cards, and closes the
  cohort Keep/Tune/Revert loop. Use when asked how top game operators use live
  data to drive version iteration, diagnose a live game's retention/LTV/ad
  health, design a comprehensive LiveOps upgrade plan, or establish weekly
  data-driven ops cadences.
---

# LiveOps Data Iteration（顶级游戏运营数据驱动版本迭代闭环）

> 定位：**`20-ops` 运营域总控编排技能**（类比立项域的 `game-greenlight-selection` 与研发域的 `genre-benchmark-pipeline`）。将零散的「看报表、拍脑袋加活动、盲发版本」升级为可量化、可验证、可复用的 **「GameOS 实测体检 → 五维反模式诊断 → 分层运营处方 → ICE 版本迭代卡片 → Keep/Tune/Revert 闭环」** 工业化运营操作系统。

## 红线（必须先遵守）

1. **零编造口径铁律（`no-fabricated-metrics.mdc`）**：所有 `[实测数据]` 必须来自可核验的 GameOS（`game-analysis`）MySQL / `/api/ai/v1/*` 或原始导出文件，强制写明**时间窗、平台/分群、样本量 `N`**（`N < 100` 标 `[低样本]`），与 `[行业基准]` / `[假设/模型推演]` 严格分栏。
2. **先修雷达再做迭代**：存在 `dummy_app_version` / `missing_attribution` / `missing_duration` 等 P1 盲区时，**严禁**跳过数据治理直接大张旗鼓做 A/B 或版本留存宣称——必须把清零 P1 盲区排入第一波 P0。
3. **活服安全与财务护栏（`liveops-config-safety.mdc` & `ua-budget-and-compliance-guardrail.mdc`）**：远程活动 JSON 必过 `validate_liveops_config.py` 并带 `killSwitch` 1 分钟回滚；无版号严禁任何 IAP；涉及买量放大一律 **Draft-Only**。
4. **挑战保鲜底线**：新客降门槛绝不等于削弱中后期深度——成长后的终局玩家必须拥有持续升压的赛季词缀/反制挑战，严防出现「终局胜率 > 85% 无脑平推」。

---

## 五阶段数据驱动迭代闭环（Data-to-Iteration OS）

### Stage 1 · GameOS 数据雷达体检与确定性拉数（先验真，不瞎猜）

按以下固定顺序核查目标游戏真实生产数据（微信/抖音均须剔除 `devtools`）：

1. **扫描数据质量盲区**：查 `bi_anomalies`（确认有无假版本号、缺归因触点、缺 `duration_ms`），并交叉核对客户端设备切分（防手机误标 Pad）与预聚合表 `is_complete_day`（若 `analytics_cohort_retention_daily` 的 D7/D14 未完结，直接基于 `analytics_user_daily` 按 `first_seen_date` 精确复算）。
2. **拉取五维核心事实表**：
   - **财务与流量主质量**：`wechat_publisher_ad_daily`（分周/分天：`req_succ_count`、`exposure_count`、`exposure_rate`、`CTR`、`income_cny`、`eCPM`），并与工作室其他已上线游戏横向对照；
   - **新客 Cohort 留存与 LTV**：`analytics_user_daily`（剔除历史存量并入首日，精确核算干净新客 D1/D2/D3/D7/D14 留存与 D0/D1/D3/D7/D14 累计广告次数及预估 LTV）；
   - **用户分层与广告集中度**：按单日 `ad_show_cnt` 分桶（`0` / `1-2` / `3-5` / `6-10` / `11-20` / `21+`）及生命周期活跃天数分桶（`1d` / `2d` / `3-5d` / `6-10d` / `11+d`），识别帕累托集中度与周末自然弹性；
   - **新手引导与关卡漏斗**：`analytics_events` 近 7–14 天拆 `tutorial_step` 步进转化、`level_start/clear/fail`（区分主动退出 `quit` vs 战败 `defeat`、均耗时、平均阵亡波次）以及玩家 `MAX_LVL` 堆积断点；
   - **点位冷热与社交流量**：按 `ad_scene` 拆展示/人数/完播率，查 `shop_buy` Top 刚需道具（反推核心痛点），核对 `share_cnt` 与 `attribution_touchpoint`。
3. **跑确定性健康分卡脚本（零人工心算）**：

```bash
python3 "$DEV_SKILL_ROOT/skills/20-ops/02-liveops/liveops-data-iteration/scripts/ops_health_scorecard.py" \
  --input <metrics_snapshot.json> \
  --out-md <工程>/docs/ops-scorecard.md
```

---

### Stage 2 · 五维诊断与 6 大实证反模式拦截

`ops_health_scorecard.py` 会基于真机实测规则自动检出以下 **6 类最高频反模式**，每一类都必须下钻到**具体代码文件或配置项**定位根因：

| 反模式代码 | 实测触发阈值 | 典型根因定位方向 | 联动处方 |
|---|---|---|---|
| `TELEMETRY_P1_BLIND` | 存在 `dummy_app_version` / `missing_attribution` / `missing_duration` | 客户端硬编码版本号、分享未带 `query`、切后台未统计时长 | 接入 `com.gp.publish-sdk` 或 P0 补齐埋点三件套 |
| `AD_DOUBLE_LOAD_WASTE` | 流量主 `exposure_rate < 65%` | 微信 `multiton` 新建实例同帧盲调 `Show()` 导致 1 曝 2 请求（如 `songjiang` 实测 `46.3%`） | 改为等待 `OnLoad` 或先 `Load()` 后 `Show()`，拉回 `≥ 85%` |
| `ZERO_AD_MAJORITY` | 单日 `0` 广告人日占比 `> 50%` | 缺少低门槛高频激励入口，大量高价首曝（第 1–3 次）白白流失 | 上线「每日看广告 3/6/10 次里程碑宝箱 + 离线收益 2.5× + 局内刚需救急」 |
| `WHALE_ECPM_COLLAPSE` | `21+次/天` 人日消耗全盘曝光 `> 25%` 且低谷 eCPM `< ¥8` | 极少数重度铁粉单日狂刷 20–45 次广告触发微信边际 eCPM 地板衰减 | 广度上撬动 0 广告玩家看首曝；深度上接入微信 **畅玩卡（畅玩权益）** 均摊池化变现 |
| `BIMODAL_ENDGAME_STALE` | L1 单局通过率 `< 85%` 且终局无尽胜率 `> 85%` | 前 4 关劝退过早 + 终局缺乏动态反制与高难梯度 | L1–L4 平滑爽感护航 + 七日目标；终局上线「赛季词缀 / 动态反制 / 高难试炼开关」 |
| `SHARE_ZERO_BLIND` | `share_cnt == 0` 且日新增连续下滑 | 仅有被动右上角转发、无 `query` 归因与互助动机 | 打造「痛点求助分享 + 战绩炫耀卡 + 桌面/我的小程序复访礼 + 订阅消息 + 官方社交红包」 |

---

### Stage 3 · 分层运营处方映射（对齐 2025–2026 前沿实践）

详见 [`references/iaa-td-liveops-benchmarks.md`](references/iaa-td-liveops-benchmarks.md) 与 [`references/top-liveops-iteration-playbook.md`](references/top-liveops-iteration-playbook.md)，按玩家生命周期切为四层精准施策：

1. **新客占有层（D0–D3，抢次留与 3 留）**：
   - 前 90 秒零挫败直达核心大招高潮 + L1–L2 体验核心付费/痛点道具；
   - **七日目标主轴**（D1 强力角色/道具 → D2 离线双倍与成长加速 → D3 限定外观/名兵 → D7 绝版大奖）；
   - 将每日核心循环玩法（如每日一战/爬塔）解锁节点前移至 D0 可见（L2–L3），L4 结束植入「明日登录预告卡」。
2. **中坚活跃层（D4–D14，抢 7 留与人均广告频次）**：
   - **每日看广告里程碑（3/6/10 次宝箱）** + **离线挂机 2.5× 收益**（次日回访第一动作）；
   - **14 天纯 IAA 战令**（免费基础轨 + 看广告解锁进阶轨，合规零内购）；
   - **周末 20 人同段位微分组小榜**（精准承接周五–周日天然 +70%~+110% 活跃波峰，人人有冲榜希望）。
3. **终局铁粉层（D15+，保挑战深度与稳健变现）**：
   - 每周主题规则轮换 + 终局动态反制词缀 + 高难可选试炼开关（拉高强者上限、不压低新手底线）；
   - 接入微信 **小游戏畅玩卡** + 吃满 **180 天 35% 长线激励**（守住累计活跃时长 > 3 分钟门槛）。
4. **生态裂变与免费复访层（降获客成本，拉 K 因子）**：
   - 紧扣第一痛点的「互助求助分享」（带 `query` 归因）+ 同阵速通炫耀卡；
   - 微信「添加我的小程序 / 桌面快捷图标复访礼」+ 一次性订阅消息（体力满/开榜提醒）+ 官方「社交红包 / 邀请有礼」+ 游戏圈任务全链路埋点。

---

### Stage 4 · ICE 优先级排期与《假设→迭代卡片》

任何运营优化进入研发/配置排期前，**必须**拆成标准 **ICE 迭代卡片**（禁止“一股脑全做”），按 `ICE = (Impact × Confidence) / Effort` 排进 **P0（第 1 周止血装雷达）→ P1（第 2–3 周新客占有与 IAA 渗透）→ P2（第 4–6 周长线活服与裂变）→ P3（达标后 Draft-Only 买量压测）**：

```markdown
### [迭代卡片 ID] 标题
- **数据证据（现值）**：<精确口径 + 时间窗 + 样本量 N>
- **根因定位**：<具体代码文件 / 数值表 / 配置缺失>
- **核心假设**：如果把 <改动 X> 上线，因为 <心理/机制原因>，预期在 <观察窗口 7d> 内使 <北极星指标> 从 <现值> 提升至 <目标值>。
- **护栏指标（底线）**：<如退出率不上升、崩溃率 0、老客 D14 不跌、广告完播 ≥ 90%>
- **ICE 评分**：Impact(1-10) × Confidence(1-10) / Effort(人天) = <得分>
- **灰度与 1 分钟回滚开关**：<LiveConfig featureFlag / remote config snapshot>
```

---

### Stage 5 · 固定运营节奏与 Keep / Tune / Revert 闭环

- **每周一 10:00（自动体检）**：拉数运行 `ops_health_scorecard.py`，产出上周 5 维健康分卡与异常告警。
- **每周一 14:00（ICE 立项会）**：只允许 Top 3 有真实数据证据的断崖进入本周迭代；跨 Skill 调度（`game-telemetry-analytics` / `liveops-event-and-config` / `minigame-monetization-ops` / `social-viral-retention` / `liveops-ab-and-release`）。
- **每周四发版前（安全闸门）**：远程活动配置必过 `validate_liveops_config.py`；客户端递增**真实 `app_version`**（绿灯项目自动走 `release_wx.mjs` 同步四端版本号与体验版）。
- **上线后 D+3 / D+7（版本前后 Cohort 或哈希 A/B 裁决）**：调用 `liveops-ab-and-release` 的 `ab_significance.py` 做显著性检验，明确给出 **`Keep`（保留全量）/ `Tune`（调参复测）/ `Revert`（秒级回滚）**；凡验证有效的跨项目突破，通过 `skillctl.py capture` 回流 `$DEV_SKILL_ROOT`。

## 协作关系

- 上游数据与埋点治理：`game-telemetry-analytics`、`game-product-context`
- 中游执行落子：`liveops-event-and-config`（活动日历与配置校验）、`minigame-monetization-ops`（IAA 点位与 eCPM 调优）、`social-viral-retention`（裂变与平台复访）、`player-community-ops`（社区与口碑）
- 下游实验与放大：`liveops-ab-and-release`（显著性检验与灰度回滚）、`publishing-gtm-economics` / `ua-campaign-ops`（D7 LTV 达标后的买量测算，Draft-Only）
