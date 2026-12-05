# 云存档竞态、激励广告、转发与 GM

参考：`jiancai-rosa` PersistService / CloudSyncManager、`game2D_huahua` PlatformService、`srpg-rosa` AdManager。

## 1. 身份与集合

- `userId`：`wx:{openid}` / `dy:{openid}` / `anon:{uuid}`。**平台存档不互通**。
- 平台检测：**先 `tt` 再 `wx`**（抖音注入了 wx 兼容层）。
- Token、anonId、音量：**只本地**，不进云同步 allowlist。
- 上线前建齐集合：`${GAME_KEY}_playerData`、`${GAME_KEY}_wxSessions`（抖音另加 tt 集合），`userId` 唯一索引。
- **`wxSessions` 缺表**：login 里 session 写入失败只 warn，照样发 JWT；不要把整个 `/login` 判失败导致 `userId=none`、清缓存重走新手。缺表时云函数可 `createCollection` 再重试。

## 2. 启动顺序

```
prewarm() → awaitStartupSync(建议 ≥6s)
  → SaveManager.load()
  → 订阅云覆盖事件
  → 预加载 → 进场景
```

- 登录可与 splash 并行，但 **`awaitStartupSync` 必须在读档进场景之前**。
- 启动超时 / 拉云失败 → `cacheOnly`：**禁止上行**。不要把 `defaultSave()` 空档推上去盖云端。
- 若第一场景可能开新手：`cacheOnly` 时先 hold，权威档晚到再 hydrate。
- 经分 `wx.request` 不要和 CDN 首批发图叠在同一窗口。

## 3. 空云档与冲突

- 云端无文档 / payload 为空：**保留本地并 `scheduleSync`**（对齐花花 `_keepLocalWhenRemoteEmpty`）。不要按「云端权威」清空本地——真机与开发者工具各有一份 storage，一端还没推上去时清另一端会永久分叉。
- 账号已 `tutorialCompleted` 时更要留本地、标脏待上行。
- push 带 `updatedAt` + `baseRemoteUpdatedAt`；服务端拒旧缓存回写（409 STALE_UPDATE）→ 下行覆盖。空档 STALE 也不要用空档覆盖本地。
- 账号级布尔（新手完成、付费解锁）**只增不减**，不要只埋在 JSON 大档里。
- **onHide**：`SaveManager.flush()` + `CloudSyncManager.flushNow('hide')`。

## 4. 激励视频

- 统一收口 `PlatformService` / Ad 服务：`isAdShowing` 互斥锁；播放期间静音 BGM / 暂停战斗；关闭后恢复。
- **严格校验 `isEnded === true`** 才发奖；无填充时友好提示，不卡死、不扣道具。
- **微信多广告位铁律**：默认全局单例。两个以上 `adUnitId` 必须：

```js
wx.createRewardedVideoAd({ adUnitId, multiton: true })
```

再按 `adUnitId` 缓存实例。漏了永远播第一次创建的那个位，后台消耗也对不上。
- **抖音不要传 `multiton`**（部分基础库 create 会失败）。
- 同一时刻仍只允许一条在播。
- 真机发布前测试广告位全部换成正式位；GM 跳过广告仅 `devtools` 生效。

## 5. 启动即开转发

首帧 `renderer.render` 之后立刻：

1. `wx.showShareMenu({ withShareTicket: true, menus: ['shareAppMessage', 'shareTimeline'] })`
2. `wx.onShareAppMessage(() => ({ title, imageUrl, query }))`
3. `wx.onShareTimeline` 同样挂上（鸿蒙开屏阶段调会崩，所以必须在首帧之后，但不能拖到功能做完）

转发图必须**随包**（如 `images/share/`），点胶囊时 CDN 来不及。微信常用 5:4。不调的话胶囊菜单灰掉写「当前页面不可转发」。

## 6. GM 四层真机封锁

只认微信开发者工具：`environment === 'devtools'`（或工程封装的 `isGmTools`）。**禁止**用 `__DEV__` / `NODE_ENV` / `GameGlobal.__dev`——真机预览、体验版打包后这些经常仍是 dev。

四层齐挡：

1. 按钮不渲染
2. 入口函数直接 return
3. 章节/列表不接试炼等 GM 项
4. 真机启动清掉模拟器留下的沙盒残留局

## 7. 经分

`session_start` 必须在 `setAnalyticsUserId` 之后，否则 DAU 双计。

## 8. 团结/Unity 端云存档与 CloudBase 网关踩坑

参考：`mori-rosa`（`ForestSaveData` / `ForestSaveManager` / `MoriCloudSync` / `mori-api`）。

- **本地主备双槽轮转**：写入 `save_v1` 前先将上一份校验通过的 JSON 轮转到 `save_v1_bak`，读档遇损自动回退备份槽；高频变化用零分配状态哈希做 0.5s 脏检 + 1s 本地防抖 + 5s 云端聚合防抖，里程碑与 `OnHide` 立即 `FlushNow`。
- **紧凑编码防超限**：Unity 用 `JsonUtility`（IL2CPP/WebAssembly 零反射风险）；大网格（如 32×32 地块状态）压缩为 128B Base64 位图，建筑/英雄/配方统一按字符串 ID 存储，免疫数组重排。
- **离线挂机结算上限**：恢复存档时按真实 UTC 时间差推进离线收益（建议设上限如 12 小时 / `43200s`），并将负向倒计时（如尸潮袭击）设为离线暂停防偷家。
- **CloudBase 接口实操踩坑**：
  - 建集合（`tcb:CreateTable`）须显式指定 `PermissionInfo: { AclTag: "ADMINONLY" }` + 绑定 `db.InstanceId`；
  - 建云函数（`scf:CreateFunction`）在 CloudBase 命名空间带 `Stamp: "MINI_QCBASE"`；
  - 绑定 HTTP 网关（`tcb:CreateCloudBaseGWAPI`）必须设 `AuthSwitch: 2` 且 **`PathTransmission: 1`**（否则 `/xxx-api/health` 等子路径无法透传至云函数路由）；
  - 微信 AppSecret 与 JWT Secret 严禁进入客户端或仓库，仅驻留云函数服务端环境变量。

## 9. 统一发行登录主路径、OpenID/UnionID 获取与旁路 GM 管控（全游戏必接管线）

参考：`publish_sdk`（`publish-auth` 云函数 + `@gp/publish-sdk` TS / `com.gp.publish-sdk` Unity）、`game-analysis`（`ManagePage` / `game-manage.ts`）、`code_2`（`Backend.cs` / `GameManage.cs` / `MetaUi.cs`）。

### 9.1 主/旁路物理隔离红线

- **可靠主路径（登录换取 OpenID / UnionID）**：
  - **新游戏 / 无独立云存档后端**：统一接入独立发行仓 `publish_sdk` 的无状态高可靠云函数 `publish-auth`（`POST /publish-auth/v1/auth/login`，零 DB 依赖、零第三方依赖、独立 SCF 扩缩容）。
  - **已有独立 `*-api` 且托管微信 `session_key` 的游戏**（如 `code_2` 的 `biehuang-api` 需用 `session_key` 解密游戏圈）：继续由原 `*-api/login` 唯一调 `jscode2session` 并透传 `unionId`，**严禁客户端再额外调一次 `wx.login()` 冲失效旧 `session_key`**。
  - **严禁把任何游戏的登录主路径挂到旁路系统 `game-analysis` 上**：经分高频发版、重启或 MySQL 抖动绝不能影响玩家登录。
  - 安全底线：`AppSecret` 仅驻留云函数环境变量；`session_key` 绝不下发客户端、绝不落库（除非游戏圈解密必需于专用 `*_wxSessions`）、绝不打日志。
- **纯旁路路径（`game-analysis` 通用游戏管理）**：
  - 客户端在主路径拿到 `open_id` / `union_id` 后，**异步非阻塞**调 `POST /game-analysis/api/client/v1/game-config`（超时或失败一律 fail-closed 隐藏远程 GM，绝不阻塞进游戏）。
  - 服务端同时支持 **UnionID 跨游戏全局 GM（`*`）** 与 **按游戏的单游戏 OpenID GM**（并支持 8 位防混淆玩家短码 `XXXX-XXXX` 自动反查；后台录入无需手填 `wx:` 前缀）。
  - 微信 `UnionID` 静默下发条件：① 同主体小游戏绑定同一微信开放平台；② 绑定同主体公众号，内部测试微信号关注一次该公众号即可（零授权弹窗）；抖音同开放平台主体非匿名登录直接返回 `unionid`。

### 9.2 客户端必接三件套（合规过审且 5 秒可查）

1. **登录本地日志必打（含命中本地缓存）**：每次启动登录就绪（无论网络登录、重登还是读本地 7 天缓存）必须固定输出一行本地日志：
   ```text
   [Identity] source=login|cache platform=wx openId=<openId> userId=wx:<openId> unionId=<unionId|(none)>
   ```
   确保 Unity Console、微信开发者工具与真机 vConsole 搜 `[Identity]` 一秒可见。
2. **合规设置页 ID 复制 + 版本号 5 连点 6 位认领码**：
   - 设置页展示中性「玩家 ID」并配 `setClipboardData` 一键复制（文案严禁出现 `GM / 测试 / 后门` 字样）。
   - 底部版本号连续点击 5 次触发旁路 `POST /game-analysis/api/client/v1/identity/claim-code`，弹中性「账号诊断信息」窗展示 5 分钟一次性 6 位客服诊断编号、8 位短码、OpenID、UnionID 状态与「刷新状态」按钮；**必须由管理员在经分后台确认才授出 GM 权限（fail-closed）**。
   - 若微信真机命中旧缓存且 `UnionId` 为空，5 连点主动触发诊断时自动走主路径重登一次以绕过 7 天缓存立刻刷出最新 `UnionID`（普通玩家无额外登录开销）。
3. **权限隔离**：真机 GM 入口看 `Gm.Allowed = IsDevEnv || RemoteEnabled`；广告兜底、游戏圈模拟等开发期 mock 仍**仅认 `IsDevEnv`**。

### 9.3 微信真机 `request 合法域名` 铁律、CloudBase 双域名主备回退与 IL2CPP 微信直调

> 跨项目高频事故复盘（`code_3`、`code_2` 均复现过）：**真机体验版打开「开发调试」就能拿到 OpenID / 变成 GM，关闭「开发调试」后就无 ID 或失去 GM**。

1. **根因速判（一秒定性）**：
   - 微信小游戏在真机打开「开发调试（vConsole）」时会**绕过公众平台 `request 合法域名` 白名单校验**；关闭「开发调试」后强制拦截未登记域名，客户端底层直接返回 `status == 0`（`request:fail url not in domain list`）。
   - 若玩家曾开调试登录过，本地缓存了 7 天 token 能显 OpenID，但每次冷启动/切前台旁路 `GameManage` 请求 `game-config` 仍会被域名白名单拦成 `status == 0`，按 fail-closed 立即失去 GM。
2. **CloudBase 域名选型铁律**：
   - **主域名（`BaseUrl`）必须统一使用工作室全线已入白名单的 `https://<env>.service.tcloudbase.com`**（覆盖 `*-api`、`publish-auth`、`game-analysis`、`analytics-ingest` 全链路同域）。
   - **严禁将 `https://<env>-<uin>.ap-shanghai.app.tcloudbase.com` 作为首选或唯一域名**（它是 CloudBase 默认 HTTP 访问域名，公众平台通常未加白名单）。
   - **主备自动回退 + 会话记忆**：所有云请求（含登录主路径与旁路 `GameManage`）共用底层请求器；优先发 `BaseUrl`，**仅在 `status == 0`（域名被拦 / DNS / TLS 断链）时**自动回退一次 `AltUrl`（`*.ap-shanghai.app.tcloudbase.com`），一旦回退拿到 `status > 0` 即记住当前会话可用域名避免后续重复超时；已收到明确 HTTP 状态码（400/401/404/500）绝不盲目切域。
   - **主/旁路同源**：登录主路径与旁路 `GameManage` 必须复用同一主备请求器，杜绝「主路径用 `service`，旁路单写 `app`」导致关调试后 GM 失效的分裂态。
3. **Unity / 团结微信接口直调红线**：
   - `WX.Login`、`WX.OnShow`、`WX.OnHide`、`WX.GetSystemInfoSync`、`WX.GetDeviceInfo` 等统一在条件编译宏（如 `#if (UNITY_MINIGAME || WEIXINMINIGAME || UNITY_WEIXINMINIGAME || TUANJIE_WEIXINMINIGAME || MINIGAME_SUBPLATFORM_WEIXIN) && !UNITY_EDITOR`）下直接调用 `WeChatWASM.WX`，**禁止**使用 `Type.GetType` + `MakeGenericMethod` 反射调用，避免 IL2CPP AOT 裁剪或泛型实例化异常。
   - **微信游戏圈四步授权闭环与 WeChatWASM 桥接三大自动补丁**：
     1. **MP 后台硬前置**：仅开启「隐私授权弹窗」不够，必须在微信公众平台「设置 → 服务内容声明 → 用户隐私保护指引 → 去完善」显式添加并过审**「收集你的游戏圈信息」**，否则微信直接以 `errno 112`（`api scope is not declared in the privacy agreement`）拒掉 `wx.getGameClubData`。
     2. **WeChatWASM 导出桥接三大缺陷自动修补**（已内置于 `wechat-minigame-export/scripts/upload_wx.mjs` 并在所有 Unity 游戏上传前自动执行）：① `unity-sdk/resType.js` 定义 `AuthSetting: {}` 缺 `anyKeyWord`，会把 `WX.GetSetting` / `WX.OpenSetting` 的 `authSetting` 全删空，须在 `utils.js` 对 `AuthSetting` 直接透传；② `sdk.js` 对 `getGameClubData` 剥离空/`null` `subKey`（C# 仍传 `subKey = ""` 作双保险），确保微信收到规范 `[{ type: 1 }, ...]`；③ `sdk.js` `fail(res)` 在 `formatResponse` 清理前将 `res.errno`/`res.errCode` 拼入 `res.errMsg`，防止 `112` 等隐私错误码被静默吞掉。
     3. **客户端四步同步与错误分流**：`RequirePrivacyAuthorize` → `WX.GetSetting` 检查 `scope.gameClubData`（未问过则主动调 `WX.Authorize({ scope = "scope.gameClubData" })`，曾拒绝则弹框 `WX.OpenSetting`）→ `WX.GetGameClubData` → 后端 AES-128-CBC 解密（400/`DECRYPT_FAIL` 自动重登重试一次）；严格区分 `errno 112`（后台指引未声明）、`privacy permission is not authorized`（未点同意隐私弹窗，重置 `PrivacyAgreed`，严禁误匹配 `"authorize"` 错跳 `OpenSetting`）与 `auth deny`（`scope.gameClubData` 拒权），切回首拍用交互态同步，排队调用必须透传真实错误且暴露诊断摘要。
4. **真机验收门禁**：体验版提测/交付前，**必须在真机关闭「开发调试」的状态下**完整实测：冷启动拿 OpenID、云存档拉取、远程 GM 入口显隐与 5 连点 6 位认领码全部正常。

## 10. 微信官方隐私弹窗与原生按钮（`WXUserInfoButton` / `WXGameClubButton`）标准接入规范

> 跨项目高频踩坑复盘（`code_3`、`black-rosa`、`game2D_cat`、`code_2`）：**进游戏未弹微信官方隐私弹窗**，或**点开头像/设置页后点「授权」没反应/反复提示「再点一次」**，或**加了游戏圈回来因隐私拦截领不到奖励**。

### 10.1 启动即弹官方隐私 + 全工程共享单一 `PrivacyAgreed` 状态

1. **启动时机**：揭掉微信启动封面（`WX.HideLoadingPage()`）后 1 帧，**立即调用 `WX.RequirePrivacyAuthorize`**（若首局自动进战斗，调用前先记下 `Time.timeScale` 并暂停为 `0f`，回调完成后恢复，防止玩家阅读隐私弹窗期间受击）。
   - 未同意过的玩家会看到微信官方《用户隐私保护指引》弹窗；已同意过的玩家微信会立刻静默回调 `success`，零打扰。
   - **MP 后台前置**：上线/体验版前必须确认微信公众平台「设置 → 基本设置 → 服务内容声明 → 用户隐私保护指引」已声明并审核通过「用户信息（昵称、头像）」、「微信游戏圈数据」、「剪切板」相关条款；否则即便调用接口真机也会拒绝。
2. **单一真相与看门狗**：启动弹窗、头像昵称授权、游戏圈数据同步、剪贴板必须共用同一套 `EnsurePrivacy(interactive, done)` 与 `PrivacyAgreed` 会话状态，**严禁**各模块各写一套私有隐私判断导致状态割裂：
   - `interactive = true`（启动/用户点击触发）：直接调 `WX.RequirePrivacyAuthorize`（不先异步调 `GetPrivacySetting` 断掉点击手势链），合并并发等待回调并配 25s 看门狗防基础库丢回调死锁；被拒绝后允许下次点击再次拉起。
   - `interactive = false`（切前台静默同步）：先调 `WX.GetPrivacySetting`，`!needAuthorization` 时直接置 `PrivacyAgreed = true` 并放行，需授权时静默返回不打断玩家。

### 10.2 原生 `WXUserInfoButton`「打开即自动预铺」与坐标系/防穿透铁律

1. **打开页面即自动预铺，单次点击直出授权框**：
   - 微信要求获取昵称头像必须由玩家**直接点击微信原生 `WXUserInfoButton`**（Unity 按钮 `onClick` 无法直接弹窗）。
   - **正确做法（对齐 `code_3` / `black-rosa` / `code_2`）**：打开设置页/排行榜且 `!HasNick` 时，立刻调用 `Attach(modal, authBtn, onGot)`：只要 `PrivacyAgreed` 为 `true`（或静默 `GetPrivacySetting` 通过），等弹窗动画停稳（`still >= 0.12s`）立即在「授权」按钮正上方铺好透明 `WXUserInfoButton`，玩家**只点一次「授权」**即弹微信原生授权框。
   - **反模式禁止**：严禁打开页面不铺按钮、把 `Cover()` 塞进「授权」按钮的 `onClick` 且首行 `Hide()` 销毁重建——既迫使玩家点两次，又会在连点时把刚建好的原生按钮反复销毁导致永远点不出授权框。
   - **未同意隐私时的点击兜底**：若玩家启动时拒绝了隐私弹窗导致进入设置页时尚未预铺原生按钮，此时点击 Unity「授权」按钮走 `RequestFromTap` 借本次点击立刻拉起 `WX.RequirePrivacyAuthorize`，同意后自动补铺原生按钮并提示再点一次确认。
2. **坐标系与像素比铁律（切勿混用！）**：
   - 获取 Unity 按钮屏幕矩形必须使用 `RectTransformUtility.WorldToScreenPoint(cam, corners[i])`（兼容 Overlay 与 Camera 模式），再把左下原点转为左上原点：`y = Screen.height - rect.yMax`。
   - **两类原生按钮单位完全不同**：
     - **`WX.CreateUserInfoButton`（`unity-sdk/userinfo.js`）**：JS 桥接内部会除以 `window.devicePixelRatio`，C# **必须传物理像素**；
     - **`WX.CreateGameClubButton`（`unity-sdk/game-club.js`）**：JS 桥接内部**不会**除以 `devicePixelRatio`，C# **必须自己除以 `dpr` 传 CSS 逻辑像素**。
     - 传反会导致热区偏移 2x–3x，真机看起来像“点按钮完全没反应”。
3. **原生层防穿透与生命周期守护**：
   - 微信原生按钮绘制在 WebGL Canvas 最顶层，必须在宿主弹窗挂 `OverlayWatcher`（每帧检查 `modal.name.EndsWith("_closing")` 与 `topMost`）：顶部盖出二级弹窗（如版本号 5 连点诊断窗、确认框）时立刻 `Hide()`，回到顶层再 `Show()`，关窗或 `OnDestroy` 时立刻 `Destroy()`。
4. **拒权自动恢复闭环**：
   - `OnTap` 返回 `auth deny` / `auth denied` 时，弹 `WX.ShowModal` 引导进入 `WX.OpenSetting` 打开「用户信息」；用户开启返回后立刻调用 `WX.GetUserInfo` 尝试直接取回昵称与头像（拿到即直接生效，免再点一次），同时拒绝「微信用户」空占位昵称。
