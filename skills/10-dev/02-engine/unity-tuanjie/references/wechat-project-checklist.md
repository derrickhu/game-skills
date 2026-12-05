# 团结工程接入微信小游戏前置清单

新工程或新机器首次导出前核对。参考踩坑来自 3D/2D 微信导出实战。

## 工程设置

1. **`ProjectSettings.activeSubplatform: 1`**（微信子平台 Active）。为 0 时 SDK / `WXConvertCore` 可能不编译。
2. 安装 **`com.unity.ugui`**（缺则触摸/EventSystems 相关脚本报错）。
3. 运行时代码调用 **`WX.InitSDK`**，防止团结裁掉微信 Runtime。
4. 批处理命令必须带 **`-buildTarget WeixinMiniGame`**（本机 macOS 预览可用 `OSXUniversal`）。漏写空 buildTarget 会污染 Hub 缓存，下次从 Hub 打开工程报 `Buildtarget platform name '' is not valid`。
5. 开发者工具打开 **`wechat-minigame/minigame/`**，不是仓库根。
6. **symbols 进 `packOptions.ignore`**，主包上传目标常压到 `< 4MB`（视项目而定）。
7. 真机 HUD 文案用中文：微信默认字体经常没有空格字形。

## 批处理共存

- **绝对禁止 kill 用户正在打开的团结 GUI**。
- 同工程第二实例会报 `another Tuanjie instance is running with this project open` → 导出走 `wechat-minigame-export` 影子目录流程。
- 纯编检：GUI 未占用时可直接 `-batchmode -nographics -quit`；GUI 占用时用影子目录或 Unity MCP 刷新。

## 线上域名与真机非调试态验收

1. **CloudBase 域名统一**：客户端 `BaseUrl`（`*-api` / `publish-auth` / `game-analysis` / `Analytics`）首选工作室已入微信公众平台白名单的 `https://<env>.service.tcloudbase.com`，`*.ap-shanghai.app.tcloudbase.com` 仅作为 `status == 0` 兜底 `AltUrl`，且登录与旁路 `GameManage` 共用同一主备请求器。
2. **微信公众平台核对（含 CDN 进 `request` 双白名单红线）**：
   - 「开发管理 → 开发设置 → 服务器域名 → **`request 合法域名`**」不仅须含 `https://<env>.service.tcloudbase.com`，**还必须同时包含资源 CDN 域名**（如 `https://726f-<env>-<uin>.tcb.qcloud.la`）！因为 Unity WeChatWASM 首包（`*.webgl.data.unityweb.bin.txt`）与 `UnityWebRequest` 资源下载均经 `weapp-adapter.js` 走 `wx.request`，若 CDN 仅配在 `downloadFile` 而漏配 `request`，真机非调试态冷启动会立即在 Loading 阶段报 `url not in domain list` 失败。
   - 「`downloadFile 合法域名`」同样须包含该 CDN 域名。
3. **体验版必验非调试态**：真机**关闭「开发调试」**后冷启动验证 OpenID、云存档与远程 GM 权限（开启开发调试会绕过域名白名单校验，严禁只凭开调试态判定通过）。
4. **隐私弹窗、游戏圈授权与原生按钮闭环**：揭掉微信启动封面后必须调用统一 `WX.RequirePrivacyAuthorize` 并全模块共享 `PrivacyAgreed`；微信公众平台「用户隐私保护指引」（不只是开「隐私授权弹窗」）须显式勾选声明并过审用户信息（昵称/头像）、**收集你的游戏圈信息**、剪切板；设置/排行榜页打开停稳即自动预铺 `WXUserInfoButton`（物理像素 + `OverlayWatcher` 防穿透），`WXGameClubButton` 传 CSS 逻辑像素；游戏圈同步走 `RequirePrivacyAuthorize → GetSetting + Authorize("scope.gameClubData") / OpenSetting → GetGameClubData` 四步闭环，且经 `upload_wx.mjs` / 导出脚本自动修补 WeChatWASM `unity-sdk/utils.js`（保 `AuthSetting`）与 `sdk.js`（清 `getGameClubData` 空 `subKey` + 保留 `fail errno`）。

## 资源与着色器（摘要）

- 微信贴图 ASTC 4x4 原尺寸质量优先（见 `art-quality-over-package-size`）。
- 自写着色器避免 `Fallback` 与无必要的 `multi_compile_fwdbase`（变体爆炸）。
- Q 版角色慎用实时 Lambert 阴影（圆身脏斑）；小人体量验收用游戏机位而非脸部特写。
