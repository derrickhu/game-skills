# 四轨全渠道归因协议与 GameOS BI 回流规范（Four-Track Attribution Spec）

本规范由 `publish_sdk`（客户端采集）、**GameOS**（归因后端与看板，服务 `game-analysis`）与 `30-pub` 发行 Skills 共同遵守，确保所有渠道（付费买量、平台官方池、视频号/达人内容、CPS 联运、工作室矩阵互推、社交分享、小红书/B站域外种草）**无死角归因、统一算总账、反哺下一轮创意与预算**。

---

## 一、统一 7 大渠道组枚举（`channel_group`）

全工作室所有看板、链接生成器与成本台账强制使用同一套 7 大渠道组：

| `channel_group` | 中文名 | 典型流量来源 |
|---|---|---|
| `paid_ua` | 付费买量 | 腾讯广告（朋友圈/视频号/优量汇）、巨量引擎、TikTok/Meta |
| `official_pool` | 平台官方池与搜一搜 | 微信推广池、微信搜一搜、游戏圈、PC 微信端发现页、TapTap 推荐位 |
| `creator_content` | 视频号/达人/内容种草 | 微信视频号短视频/直播挂载、抖音发行人计划/星图、公众号文章、小红书 KOC、B站 UP 主 |
| `cps_partner` | CPS 联运与生态换量 | 微信 CPS 推荐组件、第三方服务商分销、非竞品 1:1 联盟换量、外部 App 跳转 |
| `studio_matrix` | 工作室跨游矩阵互推 | 工作室自有 15 款小游戏互推浮窗/试玩任务墙（共享 `UnionID`） |
| `social_viral` | 社交分享与裂变 | 单聊/群聊求助卡片、炫耀战绩卡、朋友圈单页分享 |
| `organic_other` | 其他自然流量与复访 | 扫码、最近使用/我的小程序/桌面快捷图标、其他未标明自然量 |

---

## 二、四轨归因优先级与参数约定

### 轨 A：确定性广告点击（优先级 #1，置信度 `1.00`）
- 参数：`gdt_vid`、`qz_gdt`、`weixinadinfo`（`<aid>.<trace_id>`）、`click_id`、`clickid`、`campaign_id`、`adgroup_id`、`creative_id`。
- 判定：`channel_group = 'paid_ua'`，`match_type = 'deterministic'`。

### 轨 B：标准化合作 Query 参数（优先级 #2，置信度 `0.85`）
所有对外投放链接、小程序码、矩阵互推跳转、CPS 参数、分享卡片统一遵循以下 Query 键名（由 `channel-creator-publishing/scripts/build_tracking_links.py` 自动生成）：

```text
utm_source=<渠道源>          # 例: studio_matrix | cps | wx_channels | douyin_kol | official_site | alliance_swap
utm_medium=<投放形式>        # 例: popup | live_cps | short_video | share_card | qr_code | component
utm_campaign=<活动或批次>    # 例: 202612_launch | wxc_self_w1 | kol_batch_a
utm_content=<creative_id>   # 必须对齐 promo_creatives.creative_id，用于反推钩子基因！
from_game=<来源game_key>    # 工作室矩阵互推必填（如 songjiang / petTower / huahua）
cps_id=<合作方ID>           # CPS/联运/换量合作方唯一标识
creator_id=<达人ID>         # 达人/主播唯一标识
inviter_id=<分享者UID>      # 玩家社交裂变必填
share_scene=<分享触发位>    # 如 revive_help / boss_brag / gacha_lucky
```

### 轨 C：微信 `scene` 场景值语义翻译（优先级 #3，置信度 `0.65`）
当启动未携带轨 A/B 参数时，严禁直接把所有流量笼统塞进 `organic` 或裸 `scene_xxxx`：
- 客户端（`publish_sdk`）与服务端（`game-analysis`）共享 `scripts/wechat_scene_map.json` 字典，自动将 `launch_scene` 翻译为标准 `channel_group` + `channel`（如 `1005/1006/1053 → official_pool / wx_search`，`1176/1177/1184/1194 → creator_content / wx_channels_*`，`1187/1193/1228 → official_pool / wx_game_pool`）。

### 轨 D：域外无参数种草的「口令码反向染色」（优先级 #4，置信度 `0.80`）
针对小红书、B站、抖音口播、直播口播等只能让玩家「打开微信搜一搜游戏名」的场景：
1. 提前在 `game-analysis` 登记口令码映射（`POST /api/publishing/gift-codes`）：
   - 命名规范：`<平台前缀>_<批次/达人短码>`，4–32 位大写字母数字（如 `XHS01`、`BILI01`、`WXC_L01`、`DY_K05`）。
2. 玩家在游戏内成功兑换该福利码时，客户端调用 `PublishSdk.Analytics.TrackAttributionCodeRedeem(code)` 上报 `redeem_attribution` 事件。
3. GameOS 归因作业 `resolveUserAttribution` 检测到**注册 7 天内**的 `organic` / `wx_search` 用户触发了已登记的 `redeem_attribution`，自动将其 `user_attribution` 反向染色为该口令码对应的 `provider`、`channel_group`、`channel`、`campaign_id`、`creative_id`，并标为 `attribution_type = 'code_backfill'`, `match_type = 'code_backfill'`！
4. **防串账保护**：已有确定性付费点击（`gdt_vid` / `click_id`）的用户**绝不被口令码覆盖**，防止买量用户输了攻略区礼包码导致付费归因丢失。

---

## 三、GameOS（`game-analysis`）发行回流 API 契约

| 接口 | 方法 | 用途 |
|---|---|---|
| `/api/publishing/digest?game_key=<k>&from=<YYYY-MM-DD>&to=<YYYY-MM-DD>` | `GET` | 聚合 7 大渠道组新增/成本/CPI/D1/人均广告/估算 LTV/ROAS + 创意基因排行榜 + 口令码染色明细，供 `generate_pub_review.py` 与 `ua_roas_audit.py` 直接消费 |
| `/api/publishing/creatives` | `GET` / `POST` | 查询与批量登记 `promo_creatives`（创意基因台账） |
| `/api/publishing/costs` | `GET` / `POST` | 查询与录入全渠道成本台账 `channel_cost_ledger`（视频号加热金、达人费、KOC、CPS 应付分成等） |
| `/api/publishing/gift-codes` | `GET` / `POST` | 查询与批量登记域外口令码归因映射 `gift_code_attribution_map` |

---

## 四、转化 API 回传（oCPX）生产切换门禁

`game-analysis/src/server/postbacks/tencent-ads.ts` 默认处于 `dry_run` 模式；仅在同时满足以下 3 条件后，方可经用户显式确认在环境配置 `TENCENT_ADS_LIVE_POSTBACK_GAMES` 开启某游戏生产回传：
1. 客户端 `gdt_vid` / `click_id` 与 `openid` 覆盖率 `≥ 90%`；
2. GameOS `postback_queue` 抽检 20 条 `dry_run` payload 幂等键、时间戳与转化事件名（`ACTIVATE_APP` / `COMPLETE_TUTORIAL` / `CUSTOM_FIRST_AD_SHOW` / `CUSTOM_D1_RETAINED`）100% 合法；
3. 产品首关通关率 `≥ 75%` 且广告曝光率 `≥ 85%`（避免把漏水产品的低质信号喂坏广告模型）。
