# 小游戏标准埋点事件字典（Event Taxonomy v2.0 — 与 `publish_sdk v0.4+` / `game-analysis` 1:1 对齐）

> 本字典为工作室唯一埋点协议真相源。所有 Unity/团结（`com.gp.publish-sdk`）与 PixiJS/TS（`@gp/publish-sdk`）游戏一律经统一包上报，事件直通 `analytics-ingest v2` 与 `game-analysis` 6 张永久 DWD 日事实表（不受 7 天原始明细清理影响）。

## 1. 公共基础属性（`publish_sdk v0.4+` 自动注入）

| 字段名 | 类型 | 说明 |
|---|---|---|
| `user_id` | string | 账号唯一 ID（严守 `SetUserId -> TrackSessionStart` 时序；后端同时支持 `anonymous_id → user_id` 事后归并） |
| `anonymous_id` | string | 本地持久化匿名设备 ID（SDK 自动生成并缓存） |
| `platform` | string | `wechat` / `douyin` / `taptap` / `kuaishou` / `huawei` / `h5` |
| `env` | string | `release` / `trial` / `develop` / `devtools` / `local`（聚合层自动剔除 `devtools/develop/editor` 与活跃 GM 账号） |
| `app_version` | string | 真实语义版本号（经 `AppVersionInfo` / `resolveAppVersion` 获取，**严禁硬编码 `0.1.0`/`1.0.0`**） |
| `device.network` | string | 真实网络类型（`wifi`/`4g`/`5g`/`none`，SDK 自动异步刷新，不得长期为 `unknown`） |
| `device.benchmark_level` / `device_tier` | number / string | 平台性能档位 `high` / `mid` / `low` / `unknown`（用于排查低端机启动与崩溃） |
| `params.ab_groups` / `params.config_version` | string | 可选 A/B 实验分桶与热更配置版本号（经 `setAbGroups` / `setConfigVersion` 注入） |

## 2. 核心标准事件清单（与 `game-analysis` 聚合器 & 6 张 DWD 事实表 1:1 对齐）

| 域 | 事件名（冻结） | 核心属性 | 落盘事实表 / 诊断目标 |
|---|---|---|---|
| **归因与场景** | `attribution_touchpoint` | `provider`, `channel`, `campaign_id`, `adgroup_id`, `creative_id`, `click_id`, `gdt_vid`, `launch_scene`, `referrer_app_id`, `inviter_id`, `share_scene`, `match_source`, `is_first_touch` | `attribution_touchpoints` / `user_attribution`（买量/自然/分享/互推归因；`publish_sdk v0.4` 自动捕获） |
| **启动加载** | `boot_milestone` | `stage`（`boot_start`/`pkg_loaded`/`cdn_ready`/`first_frame`/`login_ok`/`home_ready`）, `elapsed_ms` | `fact_boot_funnel_daily`（首屏到达率与 P50/P90 耗时） |
| **会话与登录** | `login` | `from_anonymous` | 账号实名率、匿名→实名归并锚点 |
| **会话与登录** | `session_start` | `entry`, `with_user_id`, `cloud_sync_status`, `launch_scene` | `analytics_user_daily` / `analytics_user_first_seen`（DAU、新增、留存分母） |
| **会话与登录** | `session_end` | `reason`, `duration_ms`（**SDK 自动计算，必填 >0**） | `analytics_user_daily` / `fact_tech_health_daily`（人均在线时长） |
| **新手引导** | `tutorial_step` | `step_id`（严禁自造 `guide_step`；SDK 默认同会话按 `step_id` 去重防刷屏） | `fact_tutorial_funnel_daily`（前 3 分钟每步转化漏斗） |
| **核心玩法** | `level_start` / `level_clear` / `level_fail` | `level_id`, `duration_ms`, `reason` | `fact_level_progress_daily`（全游通用关卡开局/通关/失败率与耗时） |
| **广告变现** | `ad_entry_show` / `ad_request` / `ad_show` / `ad_close` / `ad_error` | `scene`, `ad_type`（`rewarded`/`interstitial`/`template`/`banner`）, `completed`, `err_code`, `err_msg` | `fact_ad_placement_daily` + 分广告位真实 eCPM 校准 LTV（杜绝模板与激励混算） |
| **经济系统** | `currency_change` | `currency`, `delta`（正=产出/负=消耗）, `direction`(`source`/`sink`), `balance_after`, `reason` | `fact_economy_daily`（货币通胀、产销平衡与广告拉动比） |
| **内购变现** | `purchase_complete` | `order_id`, `product_id`, `amount_cny`, `currency` | `analytics_user_daily.iap_revenue_cny` / `analytics_cohort_ltv_daily`（混变/IAP 预埋） |
| **社交裂变** | `share_app_message` | `scene`（回流侧由 `attribution_touchpoint.inviter_id` 承接） | 分享渗透与 K 因子回流闭环 |
| **技术稳定性** | `app_error` | `err_msg`, `err_code`, `source`, `stack`（SDK 异常钩子自动捕获，限 10 条/会话） | `fact_tech_health_daily`（分版本×机型崩溃影响用户率） |

## 3. 治理与 AI Agent 消费防踩坑清单

1. **双向时钟纠偏**：`analytics-ingest v2` 与 `game-analysis` 对超前 >5 分钟或落后 >14 天的客户端时间自动纠偏为 `ingest_ts`，防止 2009/2017 脏时钟污染队列。
2. **防刷屏与去重**：`tutorial_step` 在 SDK 侧同会话按 `step_id` 去重，且云函数侧同批相同 `step_id` 限留 1 条（根治重复触发刷爆事件库）。
3. **7 天外查询纪律**：`analytics_events` 仅保留近 7 天滚动明细；跨周/跨月分析与版本对比一律通过 `game-analysis` 的 `/api/ai/v1/*` 语义接口读取永久聚合表（`analytics_user_daily`、`analytics_cohort_*`、`fact_*_daily`）。
4. **AI Agent 统一入口**：各岗位 Agent 优先调用 `game-analysis` 语义接口（`/api/ai/v1/studio-summary`、`/api/ai/v1/data-quality`、`/api/ai/v1/game-facts`、`/api/ai/v1/metric-catalog`、`/api/ai/v1/annotations`），先读 `metric-catalog` 与 `data_quality_warnings` 再下结论。
