# 微信小游戏移动端免扫码提审与单手机发外网全链路（腾讯官方 `@weadmin/minigame-helper`）

本文档沉淀工作室在 16 款微信小游戏矩阵上的真实排雷与全链路实证，用于彻底解决「外出不在电脑旁时，如何用单台手机完成微信小游戏提审与发布」的问题。

---

## 一、微信官方两条硬限制（实证红线，严禁再走弯路）

1. **微信开放平台第三方平台不支持「小游戏」代开发提审**：
   - 微信官方文档（`authorization_troubleshooting.html`）明文规定：`未转正的试用小程序/小游戏账号/测试号账号，不支持授权给第三方平台`、`权限集只可以授权给公众号或者普通小程序和小商店，其他类型的账号暂时不支持`。
   - 开放平台后台「权限集 → 小游戏」仅有 `173 消息推送调试工具`，无法授予代码提审/发布权限（ID 18 仅属普通小程序）；管理员扫第三方授权码永远提示「无账号」。
   - 直接用小游戏 `AppID + AppSecret` 调 `/wxa/get_latest_auditstatus`、`submit_audit` 或 `queryquota` 同样被官方拦截（返回 `86000 should be called only from third party` / `61014`）。
2. **`mp.weixin.qq.com` 二维码禁止相册/长按识别**：
   - 微信客户端原生强制拦截长按识别与相册选图扫公众平台码，直接报错：`扫码失败：请直接使用微信的扫一扫摄像头进行扫码`。因此「把电脑二维码截图发手机相册识别」在单手机场景下彻底不可行。

---

## 二、100% 合规全流程架构（手机端免扫码直提审核 + 单手机上线）

| 阶段 | 触发方式 | 底层官方通路 | 是否需扫码 |
| --- | --- | --- | --- |
| 1. 出包 + CDN + 传体验版 | 自动（`release_minigame.mjs`） | 微信开发者工具官方 HTTP v2（端口自动探测） | 否（一次登录长期有效） |
| 2. 手机端查看版本/刷新进度 | 手机打开管理小程序点击「刷新进度」 | 常开 Mac Runner → 腾讯官方 `@weadmin/minigame-helper` (`get_dev_version_list` / `get_app_info`) | **否（~4s 免扫码）** |
| 3. 手机端提交微信审核 | 手机打开管理小程序点击「提交审核」 | 常开 Mac Runner → 腾讯官方 `@weadmin/minigame-helper` (`submit_version_by_agent`) | **否（~2s 零扫码直提！）** |
| 4. 审核通过后发外网 | 同一台手机微信内置操作 | 腾讯官方「小程序助手 / 开发者助手」切换本游戏直接点发布 | **否（官方单手机白名单）** |

---

## 三、核心机制与工程铁律（`@weadmin/minigame-helper@0.1.53+`）

### 1. 一次扫码、Keychain 持久化、全矩阵游戏自动互通
- 在常开 Mac 全局安装腾讯官方 CLI：`npm install -g @weadmin/minigame-helper@latest`。
- 在 Mac 浏览器打开任意一款游戏的 `onboarding` 面板并用管理员微信号扫 **1 次码**后，官方会把全局登录态加密持久化至 **macOS 钥匙串（Keychain service: `weixin-minigame-helper`）**。
- **持久化特性**：
  - 停止子进程、重启发版 Runner、甚至重启 Mac 后登录态**自动保留**；
  - 同一微信号下拥有管理员/开发者权限的**全部工作室小游戏无需逐款重扫**——只要每个游戏对应独立的 `project.config.json`（含准确 `appid`），调用 `onboarding api` 会直接复用该 Keychain 会话并切换到目标 `appid`；
  - 仅在微信侧票据自然到期（通常数天~数周）或主动退出时，才需在 Mac 运行一次 `login` 补扫 1 次即可恢复全部游戏。

### 2. 独立隔离 Workspace + AppID 硬校验（零污染、零串号）
- **严禁直接拿游戏代码仓的导出目录当 `minigame-helper` workspace**，原因有二：
  1. 会往游戏仓库写入 `.weixin-minigame-helper/` 运行目录；
  2. 部分游戏构建目录缺少 `project.config.json` 时，`minigame-helper` 会静默回落到上一款游戏的 `appid` 造成串号风险。
- **标准做法**：
  - 统一在 `~/.config/luckygua-release-runner/wx-workspaces/<gameKey>/` 为每款游戏生成最小合法隔离目录（`game.json` + `game.js` + 精确写死 `appid` 与 `compileType: "game"` 的 `project.config.json`）；
  - 每次执行前按需拉起该目录服务（`minigame-helper onboarding open --workspace <dir> --platform skill`），先调 `get_app_info` 严格断言 `boundAppId === targetAppId`，执行完毕后立即 `minigame-helper stop --workspace <dir>` 回收临时进程（仅保留 1 个锚点做每 20 分钟会话保活）。

### 3. `submit_version_by_agent` 必过前置字段（实证踩坑）
直接调用 `submit_version_by_agent` 前，官方本地状态机会校验三项前置：
1. 先调 `get_privacy_agreement` 确认微信后台已存在合法隐私指引草稿，再用 `onboarding save` 写入本地标记：
   ```json
   { "patch": { "privacyStatus": "configured", "ageRatingStatus": "done", "versionReviewNoticeViewed": true } }
   ```
2. `submit_version_by_agent` 必填参数：
   - `version_key`：来自 `get_dev_version_list` 中匹配目标版本号的那一条；
   - `version_update_desc`：版本更新说明（≤ 120 字）；
   - `game_engine`：必填（如 `"Unity"` / `"PixiJS"`）；
   - `network_type`：必填（`1`）。

### 4. `initialize_progress.versionSubmitState` 语义区分（防误报过审）
- 对于**已上线过的老游戏**（`get_app_info.account.first_release_at > 0`），`initialize_progress` 返回的 `versionSubmitState === 3` 代表「首次发布任务里程碑已完成」，**不代表刚刚新提审的版本已通过审核**。
- 同步状态时必须判断 `first_release_at`：老游戏收到 `3` 时禁止把看板状态覆写为「审核已通过」，仅在 `1`（审核中）或 `2`（被驳回）时更新明确审核态，过审结果以微信官方「小程序助手」通知为准。

### 5. 常驻守护与常用运维命令（以 `game-analysis` 发版执行器为例）
```bash
# 1. 安装/重启 macOS LaunchAgent（开机自启 + 崩掉 5 秒内自动拉起 + 每 20 分钟全局保活）
node scripts/release-runner/install-launchagent.mjs

# 2. 快速检查全局 Keychain 登录态（~1.5s）
node scripts/release-runner/bind-wx-games.mjs status

# 3. 逐款实测工作室全部微信小游戏免扫码连通性与最新开发版本号
node scripts/release-runner/bind-wx-games.mjs verify

# 4. 仅当数周后全局登录态过期时，在 Mac 补扫 1 次码恢复全部游戏
node scripts/release-runner/bind-wx-games.mjs login
```
