# 小游戏标准埋点事件字典（Event Taxonomy）

## 1. 公共基础属性（每条事件必带）

| 字段名 | 类型 | 说明 |
|---|---|---|
| `user_id` | string | 账号唯一 ID（`setAnalyticsUserId` 完成后再发 `session_start`） |
| `channel` | string | `wechat` / `douyin` / `taptap` / `kuaishou` / `huawei` / `web` |
| `app_version` | string | 语义化版本号（如 `1.2.4`），用于灰度与版本对比 |
| `scene_source` | string | 启动场景值 / 买量计划 ID / 达人锚点 ID（归因透传） |
| `is_new_user` | boolean | 是否首日新增用户 |
| `device_tier` | string | `high` / `mid` / `low`（按平台基准性能档位，用于排查低端机流失） |
| `env` | string | `prod` / `beta` / `devtools`（正式报表默认 `env == 'prod'`） |

## 2. 12 个必埋核心事件

| 阶段 | 事件名 | 核心自定义属性 | 对应诊断目标 |
|---|---|---|---|
| 启动加载 | `boot_start` | `launch_options` | 启动总量基数 |
| 启动加载 | `boot_ready` | `duration_ms`, `cdn_hit` | 首屏到达率与加载超时断崖 |
| 会话 | `session_start` | `session_id`, `days_since_install` | DAU、次留/7留/30留、复访频次 |
| 会话 | `session_end` | `duration_sec`, `max_level` | 单次时长、日均时长 |
| 新手引导 | `tutorial_step` | `step_id`, `step_name`, `elapsed_sec` | 前 3 分钟微漏斗每步流失 |
| 核心玩法 | `level_start` | `level_id`, `attempt_num`, `power` | 关卡进入量与重复挑战率 |
| 核心玩法 | `level_end` | `level_id`, `result(win/lose/quit)`, `duration_sec`, `fail_reason` | 关卡通过率、卡关断崖与失败归因 |
| 经济系统 | `currency_change` | `currency`, `delta`, `balance`, `source_sink` | 金币/钻石产销比与通胀/卡资源诊断 |
| 广告变现 | `ad_trigger` | `ad_type(rv/int/banner)`, `placement` | 广告入口曝光/点击意愿 |
| 广告变现 | `ad_result` | `ad_type`, `placement`, `status(show/complete/close/no_fill/err)`, `err_code` | 填充率、展示率、完播率、人均次数 |
| 内购变现 | `iap_purchase` | `sku_id`, `price_cny`, `currency_type`, `is_first_pay` | 付费率、ARPPU、首充转化（仅持版号产品） |
| 社交裂变 | `share_action` | `scene`, `card_id`, `result(sent/clicked)` | 分享率、裂变 K 因子 |

## 3. 埋点防踩坑清单

- **防重复上报**：`tutorial_step` 每个 `step_id` 同一账号只报一次；`boot_ready` 单次冷启仅报一次。
- **离线队列兜底**：断网或退出瞬间（`onHide`）的关键事件入本地缓冲队列，下次启动补发，避免丢失流失最后一刻的现场证据。
- **命名冻结**：上线后禁止随意修改既有事件名与枚举值；扩展口径只能新增字段。
