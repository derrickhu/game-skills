---
name: minigame-save-liveops
description: >-
  Implement resilient minigame persistence, versioned save migration,
  CloudBase cloud sync, rewarded ad guards (WeChat multiton), share-menu boot,
  GM access via devtools or remote allowlists, and leaderboard integration across WeChat, Douyin, and
  TapTap. Use when designing save schemas, fixing lost progress, tutorial
  completion flags, rewarded video ads, or CloudBase backends.
---

# 小游戏通用基础底座：登录、存档、GameOS 埋点、远程 GM、隐私门与广告（Save & LiveOps Base Kit）

**全工作室新游与重构默认必接底座（对齐常驻红线 `rules/dev/minigame-base-kit-mandatory.mdc`），且只能通过唯一统一包接入（Unity 接 UPM 包 `com.gp.publish-sdk`；PixiJS/TS 接 `@gp/publish-sdk`），严禁在游戏仓库手写或拷贝底座代码**，一次性收口高频漏接与线上事故：**统一登录与 `[Identity]` 日志、双槽本地与云存档、GameOS 埋点与看板、旁路远程 GM/5 连点认领码、微信官方隐私门与防穿透原生按钮、激励视频重入/错位、分享未开与合规设置/启动页**。

## 0. 统一包唯一接入与一键体检门禁（交付必跑）

- **Unity / 团结**：`Packages/manifest.json` 声明 `"com.gp.publish-sdk": "file:.../publish_sdk/packages/sdk-unity"` + 业务 `.asmdef` 引用 `"Gp.PublishSdk"`（同包内 `Gp.PublishSdk.WeChat` 在安装微信小游戏 SDK 时自动编译并注册 `WxRuntimeDriver`；`v0.5.0+` 内置开箱即用启动屏组件 `PublishLoadingView` 与 5 连点账号诊断弹窗 `PublishDiagnosticDialog`，严禁逐项目复制 300+ 行 Loading UI 代码）。
- **PixiJS / TS**：`package.json` 声明 `"@gp/publish-sdk": "file:../publish_sdk/packages/sdk-ts"`。
- **严禁拷贝/重造轮子**：禁止将 `PublishAuthClient.cs`、`WxPrivacyGate.cs`、`GameManageClient.cs`、`PublishAnalyticsClient.cs`、`LocalDualSlotStore.cs`、`CloudBaseHttpClient.cs` 拷贝进业务目录，也禁止在业务层硬编码 `tcloudbase.com` 域名、`/analytics-ingest/track`、`/game-analysis/api/client/v1/*` 或直调微信隐私/剪贴板/封面 API；启动封面配置 `loading-cover.json` 必须完整声明 `kvPath`/`logoPath`/`outputs`/`versionSource` 并经 `compose_loading_cover.py` 生成项目资源。信息与验收见 `minigame-ui-ux`，支持 `theme: "custom"` 自定题字、字体和进度表现（`audit_base_kit.py --strict` 强拦截 10 行空壳占位配置）。

```bash
python3 "$DEV_SKILL_ROOT/skills/10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py" <工程路径> --strict
```

任意 Unity/团结 或 PixiJS/TS 工程跑完即得 11 项确定性 PASS/FAIL 报告（含 `0a` 统一包安装与 `0b` 零手写/拷贝拦截），缺项或违规必须清零后方可交付。

## 1. 本地存档铁律

- **单键结构化 + 版本号**：顶层带 `schemaVersion` 与 `updatedAt`；按渠道隔离键前缀（`wx_` / `dy_` / `tap_`），禁止交叉污染。
- **只存事实状态**：关卡进度、等级、背包、时间戳；战力等由公式重算。
- **向后兼容迁移**：`migrateV1ToV2 → …`，新字段给默认值，旧玩家零清空。
- **容错与节流**：`JSON.parse` try/catch + 坏档备份；高频变动防抖；通关/抽卡/领奖/`onHide` 立刻落盘。

## 2. 云存档、广告、转发、GM（深读）

细节与竞态处理见 [references/cloud-save-and-ads.md](references/cloud-save-and-ads.md)：

- 启动序：`prewarm → awaitStartupSync(≥6s) → load`；`cacheOnly` 禁上行且空档禁写盘标脏、禁给空档误补 `tutorialStep=99`
- **防老玩家回档至 1 级四层铁律（必检，见 §3.1）**：① 云档触发 `restartMiniProgram()` 前必先置 `cloudReloading` 冻结锁、重载内存档并冻结写盘与上行，阻断安卓微信重启触发 `onHide` 把内存旧空档反写覆写云端；② 主存档写盘失败绝不单独推进 `cloud_meta`；③ 客户端+服务端双端校验单调进度防回退（服务端拒写并复用 `409 STALE_UPDATE + reason:'PROGRESS_REGRESSION'` 让线上旧端也能自愈）；④ 服务端维护 `*_playerData_history` 里程碑/清档前/6h 滚动历史快照（由 `audit_base_kit.py` §2b 自动静态检视）
- 空云档保留本地标脏，不按权威清空致双端分叉
- `wxSessions` 缺表只 warn，不拖死 login
- 微信 ≥2 个激励位必须 `multiton: true`；抖音不要传
- 首帧后立刻开转发；分享图随包
- GM 只认 `devtools` 或 GameOS 远程授权（`IsDevEnv || RemoteEnabled`），按钮/入口/列表/残留局四层挡；广告兜底与游戏圈模拟仍仅看 `IsDevEnv`
- **GM 标配必带「本地双槽 + 远程云端全量一键清档」**：所有 GM 面板必须提供带二次确认的「一键清档」功能——校验权限后置 `_wiping` 竞态熔断锁、彻底清空本地主备双槽 + `SyncMeta` + 新手/首次迎新引导位、重建全新初始档、立即调用远端物理删档 `POST /save/wipe`（附 `forceOverwrite`/`forceWipe` 向后兼容兜底与离线重启防复活持久化标记）并重载回第 1 关新手态；严禁只清本地导致重进被旧云档复活，由 `audit_base_kit.py` 强制校验远端清档链路
- **统一登录主/旁路隔离与 OpenID/UnionID 必接管线**：登录主路径走独立 `publish_sdk`（`publish-auth` 无状态云函数）或游戏自有 `*-api`（透传 `unionId`，不重复 `wx.login`），严禁挂到旁路 GameOS（`game-analysis`）；登录就绪必打 `[Identity]` 本地日志（含缓存命中）；设置页提供合规 ID 复制 + 版本号 5 连点 6 位认领码
- **GameOS 埋点与收入定时任务一次接齐**：凡新游戏接入 `publish_sdk` 与 GameOS（`game-analysis`），必须同步按 `game-telemetry-analytics` 的 7 步一站式清单配齐 `analytics-ingest` 白名单、正式图标、广告位口径与 `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON` / `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON` 每小时收入定时任务并部署验活，避免上线后再补接收入
- `session_start` 在 `setAnalyticsUserId` 之后

## 3. CloudBase 与防刷

- 敏感发奖、排行榜写入、防刷校验放服务端，不信任客户端直接传最终分数或货币增量。
- 云端冲突按 `updatedAt` + **单调高进度优先**合并；空档或异常进度回退绝不覆写高进度云档（非显式 GM 清档一律 `409 STALE_UPDATE / PROGRESS_REGRESSION` 熔断，并在覆写前落 `*_playerData_history` 快照）。
- 账号级布尔（如 `tutorialCompleted`）只增不减；新手完成态细则见 `pixijs-ts-minigame` 的 `tutorial-architecture` 参考页。

## 4. 激励视频摘要

- `isAdShowing` 互斥；`isEnded === true` 才发奖；无填充友好提示；局内直点式广告钮（无弹窗遮罩）须在 `Ads.IsBusy` 期间即时冻结战斗防加载期城墙被拆毁。
- **真机零演示片铁律（Fail-Closed）**：微信真机（`!IsDevEnv`）严禁因新增场景漏配 `adUnitId` 或 `CreateRewardedVideoAd` 抛异常而穿透到内置 2 秒演示片；`DefaultRewarded` 严禁留空，且必须用单测自动扫描全工程所有 `Ads.Show` 调用点强制 100% 映射真实 `adunit-*` 与 GameOS 广告业务组。
- 测试广告位上线前全部换成正式位。
