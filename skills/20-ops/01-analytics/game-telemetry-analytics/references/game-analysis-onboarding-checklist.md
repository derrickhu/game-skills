# 新游戏接入 GameOS（`game-analysis`）数据看板与收入定时任务一站式清单（严禁拆两次！）

> 血泪教训：以往接入 GameOS 埋点时容易只配客户端上报和首页卡片，漏掉 `analytics-ingest` 白名单或 `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON` / `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON` 收入定时任务，导致游戏上线后看板无事件或首页收入榜/ROI 长期为 0，不得不二次返工。
> **硬性规定：凡新游戏首次接入 GameOS 或更名改图标，必须一次走完下方 7 步闭环并完成线上 HTTP 200 验活！**

---

## 7 步一站式接入清单（逐项打勾，缺一不可）

### 1. 客户端埋点与身份时序
- 严格遵循 `setAnalyticsUserId -> session_start` 时序；
- 客户端上报走主域 `https://<env>.service.tcloudbase.com/analytics-ingest/track`（`*.ap-shanghai.app.tcloudbase.com` 仅作 `status==0` 兜底）；
- 所有激励视频广告位上报统一携带明确 `scene`（如 `offline_double`、`auto_privilege`、`forge_speedup` 等），与后端 `ecpm.ts` 和前端 `SCENE_LABELS` 一一对齐。

### 2. 云函数 `analytics-ingest` 白名单放行（漏配则事件全被拒！）
- 检查 CloudBase 云函数 `analytics-ingest` 的环境变量 `ANALYTICS_GAME_KEYS`；
- 确认目标 `<gameKey>` 已加入逗号分隔白名单（通过 CloudBase `manageFunctions(action="updateFunctionConfig")` 或 `tcb fn config update` 实时生效并复查 `getFunctionDetail`）。

### 3. `game-analysis` 看板注册、广告位口径与中文名
- `game-analysis/src/shared/games.ts`（`ALL_GAMES`）：新增或更新条目：
  - `gameKey`、`displayName`（正式中文游戏名，与软著/微信后台 100% 一致）、`wechatAppId`（真实微信 AppID，勿留空）、`workspaceDir`、`hasAnalyticsSdk: true`、`monetization: { ads, iap, ecpmProfile }`；
- `game-analysis/src/server/config/ecpm.ts`：补全 `<gameKey>.reward.<scene>`、`<gameKey>.reward` 与 `<gameKey>._default` 估算 eCPM；
- `game-analysis/src/client/RealtimeAdRevenue.tsx`（`SCENE_LABELS`）：补齐 `<gameKey>` 下每个广告位 `scene` 的中文业务说明，避免实时广告页出现 `-`。

### 4. 游戏同风格正式 Icon 落盘（零占位默认图）
- 在游戏工程内同步产出标准正方形无字高清 PNG 图标：
  - `<project>/store/icons/game_icon_1024.png`（母版）
  - `<project>/store/icons/game_icon_512.png`（`game-analysis` 自动发现首选路径）
  - `<project>/store/icons/game_icon_256.png` & `game_icon_144.png`（微信小游戏头像/商店规格）
- 同步落盘至 `game-analysis/public/game-icons/<gameKey>.png`（256×256 PNG），并在 `game-analysis` 内执行 `npm run icons:check` 确认 `missing=0`。

### 5. 【核心必接·绝不后补】流量主收入定时任务 & 投放花费同步
`game-analysis/src/server/scheduler.ts` 内置每小时自动收入补录定时任务：
- 微信流量主日报：`WECHAT_PUBLISHER_INGEST_CRON = 5 8-22 * * *`（`Asia/Shanghai`），读取 `WECHAT_PUBLISHER_ENABLED=true` 与 **`WECHAT_PUBLISHER_GAME_MAPPINGS_JSON`**；
- 抖音流量主日报：`DOUYIN_PUBLISHER_INGEST_CRON = 20 8-22 * * *`（`Asia/Shanghai`），读取 `DOUYIN_PUBLISHER_ENABLED=true` 与 **`DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON`**；
- 腾讯广告买量花费与洞察：`TENCENT_ADS_INGEST_CRON = 10 9 * * *` / `40 9 * * *`，读取 `TENCENT_ADS_GAME_MAPPINGS_JSON`。

**接入动作（缺凭据必须显式标红阻断，绝不静默跳过！）**：
1. 从 `publish-auth` 环境变量（`PUBLISH_WX_APPID_<KEY>` / `PUBLISH_WX_SECRET_<KEY>`）或用户提供处核验该游戏的真实 `appId` 与 `appSecret`（**严禁将 `appSecret` 写入 git 源码或日志输出**）；
2. 将 `{"gameKey":"<gameKey>","appId":"<wx...>","appSecret":"<secret>"}` 同步写入：
   - 本地 `game-analysis/.env`（gitignored）中的 `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON`；
   - 线上 CloudRun `game-analysis` 环境变量 `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON`（抖音版同步写 `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON`）；
   - **CloudBase MCP `updateConfig` 避坑**：调用 `manageCloudRun(action="updateConfig", envParamsReplaceAll=false)` 更新环境变量时，**只传 `serverConfig: { EnvParams: ... }`，切勿顺带传入 `VpcConf`**（否则 `SubmitServerConfigChangeDiff` 会下发 `VpcConf` 变更项并触发内网 VPC 置空、连库超时回滚）；调用后立即确认返回 `itemsKeys: ["EnvParam"]` 且 `verifiedConfig.hasVpcConf == true`。
3. 若游戏尚未在微信/抖音公众平台注册出 `AppID`/`AppSecret`，必须在交付报告顶部标红「`[待补收入凭据]`」，严禁声称「GameOS 已完全接好」。

### 6. 统一发行登录与平台导出配置对齐
- 核对 `publish-auth` 云函数已具备该游戏的 `PUBLISH_WX_APPID_<KEY>` / `PUBLISH_WX_SECRET_<KEY>`（或 `PUBLISH_WX_GAMES_JSON`）；
- 核对游戏工程内 `CloudConfig.cs` / `MiniGameConfig.asset`（Unity）或平台构建配置（PixiJS）的 `Appid`、`CDN` 与 `DST` 与当前游戏 100% 一致，防止从其它老项目拷贝导致串用旧 AppID。

### 7. 本地构建、线上 CloudRun 部署与 4 项 HTTP 200 验活
1. 在 `game-analysis/` 执行 `npm run build && npm run icons:check`（0 错误、`missing=0`）；
2. 部署线上 CloudRun 服务 `game-analysis`（**部署后必须立刻调用 `queryCloudRun(action="detail")` 复核 `ServerConfig.VpcConf` 仍绑定数据库内网 VPC，防止丢 VPC 导致连库超时**）；
3. 实测以下线上接口全部返回 **HTTP 200**：
   - `GET /api/health` → 确认 `ok: true`、`icons.missing` 为空、且 `publisherSync.wechatGames`（及抖音 `douyinGames`）已包含 `<gameKey>`；
   - `GET /game-icons/<gameKey>.png` → 确认返回 HTTP 200 与新图标字节大小；
   - `GET /<gameKey>-api/health` → 确认游戏自有云存档函数健康；
   - `queryFunctions(getFunctionDetail, "analytics-ingest")` → 确认 `ANALYTICS_GAME_KEYS` 含 `<gameKey>`。
