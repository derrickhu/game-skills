---
name: minigame-save-liveops
description: >-
  Implement resilient minigame persistence, versioned save migration,
  CloudBase cloud sync, rewarded ad guards (WeChat multiton), share-menu boot,
  GM-only-on-devtools, and leaderboard integration across WeChat, Douyin, and
  TapTap. Use when designing save schemas, fixing lost progress, tutorial
  completion flags, rewarded video ads, or CloudBase backends.
---

# 小游戏存档安全、广告与活服接入（Save & LiveOps）

覆盖线上最高频事故：**本地/云存档丢失、激励视频重入/错位、多端隔离、分享未开、真机漏 GM**。

## 1. 本地存档铁律

- **单键结构化 + 版本号**：顶层带 `schemaVersion` 与 `updatedAt`；按渠道隔离键前缀（`wx_` / `dy_` / `tap_`），禁止交叉污染。
- **只存事实状态**：关卡进度、等级、背包、时间戳；战力等由公式重算。
- **向后兼容迁移**：`migrateV1ToV2 → …`，新字段给默认值，旧玩家零清空。
- **容错与节流**：`JSON.parse` try/catch + 坏档备份；高频变动防抖；通关/抽卡/领奖/`onHide` 立刻落盘。

## 2. 云存档、广告、转发、GM（深读）

细节与竞态处理见 [references/cloud-save-and-ads.md](references/cloud-save-and-ads.md)：

- 启动序：`prewarm → awaitStartupSync(≥6s) → load`；`cacheOnly` 禁上行
- 空云档保留本地标脏，不按权威清空致双端分叉
- `wxSessions` 缺表只 warn，不拖死 login
- 微信 ≥2 个激励位必须 `multiton: true`；抖音不要传
- 首帧后立刻开转发；分享图随包
- GM 只认 `devtools` 或经分远程授权（`IsDevEnv || RemoteEnabled`），按钮/入口/列表/残留局四层挡；广告兜底与游戏圈模拟仍仅看 `IsDevEnv`
- **统一登录主/旁路隔离与 OpenID/UnionID 必接管线**：登录主路径走独立 `publish_sdk`（`publish-auth` 无状态云函数）或游戏自有 `*-api`（透传 `unionId`，不重复 `wx.login`），严禁挂到旁路 `game-analysis`；登录就绪必打 `[Identity]` 本地日志（含缓存命中）；设置页提供合规 ID 复制 + 版本号 5 连点 6 位认领码
- `session_start` 在 `setAnalyticsUserId` 之后

## 3. CloudBase 与防刷

- 敏感发奖、排行榜写入、防刷校验放服务端，不信任客户端直接传最终分数或货币增量。
- 云端冲突按 `updatedAt` / 更高主线进度合并；空档绝不主动覆写非空云档。
- 账号级布尔（如 `tutorialCompleted`）只增不减；新手完成态细则见 `pixijs-ts-minigame` 的 `tutorial-architecture` 参考页。

## 4. 激励视频摘要

- `isAdShowing` 互斥；`isEnded === true` 才发奖；无填充友好提示。
- 测试广告位上线前全部换成正式位。
