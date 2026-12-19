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
- GameOS 埋点 `wx.request` 不要和 CDN 首批发图叠在同一窗口。

## 3. 空云档与冲突

- 云端无文档 / payload 为空：**保留本地并 `scheduleSync`**（对齐花花 `_keepLocalWhenRemoteEmpty`）。不要按「云端权威」清空本地——真机与开发者工具各有一份 storage，一端还没推上去时清另一端会永久分叉。
- 账号已 `tutorialCompleted` 时更要留本地、标脏待上行。
- push 带 `updatedAt` + `baseRemoteUpdatedAt`；服务端拒旧缓存回写（409 STALE_UPDATE）→ 下行覆盖。空档 STALE 也不要用空档覆盖本地。
- 账号级布尔（新手完成、付费解锁）**只增不减**，不要只埋在 JSON 大档里。
- **onHide**：`SaveManager.flush()` + `CloudSyncManager.flushNow('hide')`（必须受「云档恢复重启冻结锁」保护，见 §3.1）。

### 3.1 【重大事故复盘】老玩家「一朝回档至 1 级」四层防回档铁律（`jiancai-rosa` 实证，全游戏必检）

> **线上实证事故（2026-12，安卓微信 10 名老玩家复现）**：满级/22 级连续活跃老玩家被安卓微信系统清理本地存储后重进游戏，一瞬间回档至 1 级初始档（`level=1, houseLevel=0`，却因账号级 `tutorialCompleted=true` 被打上 `tutorialStep=99` 而不触发新手引导），且 1 级空档永久覆盖了云端 22 级存档。

**根因链路（5 步闭环，缺一环都不会爆，但旧架构四处同时漏防）**：
1. 安卓微信清理本地 storage → 冷启 `awaitStartupSync()` 超时进入 `cacheOnly`；`SaveManager.load()` 读不到本地档，在内存中生成 1 级空档并直接 `flush()` 写盘标脏（`updatedAt = now`）。
2. 加载完进入主场景，注册 `Platform.onHide(() => { SaveManager.flush(); CloudSyncManager.flushNow('hide'); })`。
3. 0.8s 后迟到的 `pullSave()` 终于拉回云端 22 级存档 → `importCloudSnapshot()` 写本地 22 级档并将 `cloud_meta.remoteUpdatedAt` 设为云端旧时间 `T_old` → 回调 `handleCloudSaveReload()` 调 `wx.restartMiniProgram()` **直接 `return`，未先刷新内存中仍为 1 级的 `SaveManager.data`！**
4. 安卓微信执行 `wx.restartMiniProgram()` 时会触发 `wx.onHide()`：`SaveManager.flush()` 把**内存残留的 1 级空档**反写覆盖掉刚落盘的 22 级本地档，同时将 `updatedAt` 刷成最新时间且**保留了刚写入的 `remoteUpdatedAt = T_old`**；紧接着 `CloudSyncManager.flushNow('hide')` 等待启动 Promise 结束（权威态已切回 `confirmedRemote`），立刻携合法 `updatedAt > T_old` 与 `baseRemoteUpdatedAt === T_old` 把 1 级空档推上云端！
5. 服务端 `POST /save/push` 仅校验时间戳未校验进度单调性，且单文档原地 `update` 零历史备份，直接永久抹除 22 级云档。

**四层强制防回档铁律（客户端 + 服务端缺一不可，由 `audit_base_kit.py` §2b 自动静态检视）**：
1. **【Layer 1 · 重启冻结锁与先重载再重启】**：
   - 云档导入需要调用 `restartMiniProgram()`（或整场景重载）时，**必须按严格顺序执行**：① 置全局 `cloudReloading = true` → ② 调 `CloudSyncManager.freezeForReload()` 阻断上行并清防抖队列 → ③ 调 `SaveManager.reloadFromDiskWithoutDirty()` 立刻将内存活档替换为刚落盘的云档（绝不留旧空档在内存）→ ④ 同步刷盘主档与 `cloud_meta` → ⑤ 调 `PersistService.freezeWritesForReload()` 锁死后续写盘 → ⑥ 再调 `restartMiniProgram()`。
   - `onHide`、`onMemoryWarning`、`pagehide`、`beforeunload` 首行必须校验 `if (cloudReloading) return;`；仅当宿主不支持重启返回 `false` 时才解冻并走内存热刷。
2. **【Layer 2 · `cacheOnly` 空档零写盘、零误补新手完成态】**：
   - 启动同步超时进入 `cacheOnly` 且本地无有效存档时，`SaveManager.load()` 仅在内存提供临时初始态，**严禁调用 `flush()` 写盘或推进 `cloud_meta.updatedAt`**，也严禁给空白 1 级档补写 `tutorialStep = 99`（避免废掉下次启动 `!localTutorialDone` 的拉云兜底）。
   - `Platform.setStorageSync / setStorageAsync` 必须返回成功布尔并打 `console.warn`，严禁静默 `catch {}` 吞掉安卓 10MB 配额满等写盘失败；批量刷盘时主存档必须先写，若主存档写盘失败**严禁单独推进 `cloud_meta`**（防 `remoteUpdatedAt` 与主档错配）。
3. **【Layer 3 · 客户端 + 服务端双端「单调进度防回退熔断」】**：
   - 抽取纯函数进度判定器（客户端与服务端逻辑一致），校验正常玩法下**只增不减**的硬指标：主角/厨艺/关卡等级、主城/房屋阶数、养成/家具总级及单项等级、已解锁图鉴/菜谱/坐骑数量、新手礼包领取标记等。
   - **客户端**：启动合并时若本地相对云端发生进度回退，**无视 `updatedAt` 强制拉云覆盖**；上行前若相对已知高进度云基准发生非 GM 回退，直接拦截上行并拉云自愈；`importCloudSnapshot` 成功后清空启动前积压的 `_syncPending`。
   - **服务端 `POST /save/push`**：除 `updatedAt` 与 `baseRemoteUpdatedAt` 外，对任意非显式 GM 清档（`!force && !resetTutorial`）的写请求执行 `detectProgressRegression(existing.payload, mergedPayload)`。一旦命中进度回退，**拒绝覆写并统一返回 `HTTP 409` + `code: 'STALE_UPDATE'` + `data: { reason: 'PROGRESS_REGRESSION', remote }`**——复用 `STALE_UPDATE` 码可保证**已发版的线上旧客户端也能零升级立即自愈拉回云档**！
4. **【Layer 4 · 服务端覆写前历史快照表（`*_playerData_history`）】**：
   - 严禁只做单文档原地 `update` 零留痕。服务端建 `ADMINONLY` 快照集合 `${SCOPED_GAME_KEY}_playerData_history`，在**每次等级/房屋里程碑提升、GM 清档/强制覆写前、以及活跃有进度账号每 6 小时**自动异步落一份旧档快照（失败 `try/catch` 只 `warn` 绝不阻塞玩家保存），确保任何极端事故都能秒级原样回滚，绝不再依赖埋点手工拼档。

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
- **【真机零演示片与全场景防漏配铁律（`code_2` 实证复盘）】**：
  - **踩坑实证**：迭代中新增了局内角楼救场（`wall_rescue`）与协作加次（`coop_extra_try`）两个广告入口，但漏补 `AdUnits.RewardedOf` 映射，加之 `DefaultRewarded` 为空且 `#if WX` 分支外存在穿透到 `ShowFallback` 演示片的路径，导致线上真机直接播放 2 秒「（演示）激励视频」白发奖励、零收入。
  - **四重硬护栏**：
    1. **编译级隔离演示片**：`#if WX ... #else ShowFallback() #endif`，微信编译分支内仅允许 `if (IsDevEnv)` 开发者工具走演示片；真机空 `adUnitId` 或 `CreateRewardedVideoAd` 异常一律走 `FailWx` 报错提示并 `return`，**物理杜绝真机穿透演示片**。
    2. **非空默认兜底**：一旦接入正式流量主，必须将 `DefaultRewarded` 设为正式主激励位（严禁留空 `""`），确保兜底不白给。
    3. **单测全工程自动扫描**：在 EditMode/Vitest 写入正则扫描测试（如 `AdsIntegrityTests`），扫描全工程所有 `Ads.Show(...)` / 封装调用点，强制每个场景字面量 100% 登记在 `AllRewardedScenes`、`RewardedOf`（解析为真实 `adunit-*`）与 `GroupKeyOf`（非 `reward_default`）。
    4. **局内直点广告冻结保护**：挂在战斗 HUD 上、无全屏模态弹窗遮罩的广告入口（如城墙救场技），战斗主循环必须接入 `Ads.IsBusy` 即时冻结时间与输入，避免 1–3 秒广告加载期间城墙被拆毁导致看完视频无法兑奖。

## 5. 启动即开转发

首帧 `renderer.render` 之后立刻：

1. `wx.showShareMenu({ withShareTicket: true, menus: ['shareAppMessage', 'shareTimeline'] })`
2. `wx.onShareAppMessage(() => ({ title, imageUrl, query }))`
3. `wx.onShareTimeline` 同样挂上（鸿蒙开屏阶段调会崩，所以必须在首帧之后，但不能拖到功能做完）

转发图必须**随包**（如 `images/share/`），点胶囊时 CDN 来不及。微信常用 5:4。不调的话胶囊菜单灰掉写「当前页面不可转发」。

## 6. GM 四层真机封锁与标配能力标准（必带「一键清档」）

只认微信开发者工具 `environment === 'devtools'` 或 GameOS 后台远程白名单（`GmAllowed = IsDevEnv || RemoteGmEnabled`，fail-closed）。**禁止**用 `__DEV__` / `NODE_ENV` / `GameGlobal.__dev`——真机预览、体验版打包后这些经常仍是 dev。

### 6.1 四层真机封锁（缺一不可）

1. 按钮不渲染（主城/暂停/设置内不出现任何 `GM/测试/后门` 入口）
2. 入口函数与每条 GM 指令首行直接 `if (!isGmAllowed()) return`
3. 章节/关卡/商店列表不混入试炼或 GM 测试项
4. 真机启动清掉模拟器留下的沙盒残留局

#### GM 回归样例（团结引擎、微信、单账号唯一存档行）

- 真机账号用同一次微信登录取得的身份查询白名单。普通账号连点版本只做诊断。模拟切换普通、仅选关、仅发放、完整授权、撤销与接口失败，校验按钮、面板和已持有的回调。授权被收回时退出预览，避免预览结算写成普通进度。对白名单另验广告仍走真实流程。
- 在隔离账号上模拟 A 读旧档，B 清档，A 再提交。若写入只按文档 ID 定位，读时检查代际仍可能放过 A。把前次版本和代际放进条件更新，未命中时重读并断言旧代际收到 409。重复发送同一个清档请求号时应返回原结果，不能再次清掉 B 后续进度。代价是多保存请求号，冲突时多一次读。支持事务的后端可用等价事务实现。
- 测试新号时仅删主键会触发备份恢复。一次活动连跑读到剩余 0 次而期望 1 次，千关后新号任务显示 3 项而期望 1 项。两槽独立保存和还原后复测通过。测坏档回退时则有意保留备份。只在隔离数据上验证清档。
- 证据范围为两种画幅的 Play Mode 模拟账号及本地模拟数据库，线上只验未登录请求被拒绝。真实多设备验证另记。审计若显示扫描 0 文件，先确认运行源码位置，避免把未扫描误判为未接入。

### 6.2 全工作室 GM 面板标配能力标准（新老游戏统一执行）

1. **【强制必选】一键清档（本地双槽 + 远程云端物理全清，严禁只清本地）**：
   - **定位**：验证新手引导、首次入场迎新体验、前 10 关难度曲线与冷启状态的基础高频动作，**任何提供 GM 面板的游戏必须内置完整本地+远端双清闭环，由 `audit_base_kit.py` 同时校验本地重置与远端清理链路**。
   - **安全流程（6 步闭环）**：
     1. 二次防误触确认弹窗（写清「将彻底删除本地双槽与远程云端存档，所有进度/装备/引导均重置回第 1 关且不可恢复」）；
     2. 权限二次校验（`GmAllowed` 且具备 `wipe` 或 `*` 权限）；
     3. 置 `_wiping` 竞态熔断锁并取消所有待发防抖上行，防止清档瞬间旧内存态被异步推回云端；
     4. 调用统一双槽存储清除接口（`DualSlotStorage.removeBoth` / `LocalDualSlotStore.Clear`）删除主槽 + `_bak` 备份槽 + `SyncMeta` + 内存脏缓存，立即写入全新 `createDefaultSave()`（同步清空 `SeenGuidesMask` / `tutorialCompleted` 等全部新手与功能迎新标记）；
     5. **【防多端幽灵复活铁律】服务端采用单调递增 `wipeEpoch` 墓碑代际号（严禁裸 `.remove()` 留空洞！）**：
        - **踩坑实证（`code_4` 真机 + Mac 微信开发者工具双端同时在线）**：若 `/save/wipe` 只是物理删除文档，后台另一台仍在运行的模拟器/旧设备会在 3 秒后自动 `POST /save/push`，服务端见 `existing == null` 误当新号重新 `insert` 旧档，随后刚清档的真机拿到第 1 件装备推档触发 `409 STALE_UPDATE → MergeCloudSave`，瞬间把旧装备和旧金币全复活进真机内存！
        - **标准解法**：`POST /save/wipe` 原子递增文档 `wipeEpoch = prev + 1` 并直接以客户端新档/清档墓碑 `set()` 覆写文档；`POST /save/push` 携带客户端 `SyncMeta.wipeEpoch`，凡 `clientWipeEpoch < serverWipeEpoch` 一律直接拒收 **`409 WIPED_BY_OTHER_CLIENT`**（彻底封死任何旧版本/后台模拟器回写），收到该码或 `pull` 发现更高 `wipeEpoch` 的旧端自动走无合并权威覆盖（`ReplaceWithCloudAuthoritative`）就地自清回第 1 关；断网清档则在 `SyncMeta` 持久化 `forceOverwrite = true` 防重启复活；
     6. 同步清零战斗层全部瞬态缓存（待结算弹道/技能冷却/护盾/怒气/待弹装备）并刷新舞台外观，切回主城第 1 关新手态并反馈清档代际 Toast。
   - **【防建筑/世界之树升阶倒计时被云端合并重置铁律（§6.3）】**：
     - **踩坑实证（`code_4` 世界之树 Lv.2→3 升阶 90s 倒计时中途突然重置）**：发起倒计时后若等 3 秒自动存盘才写盘，一旦窗口内收到云端 `409 STALE_UPDATE` 触发 `ApplyCloud → MergeCloudSave`，一方面 `ApplyCloud` 读的是 3 秒前旧磁盘档（尚无 `ForgeUpgradeFinishUtcSec`），另一方面 `MergeCloudSave` 若只按 `Stage/Realm/Power/Kills` 择优且未单调合并升级等级与活跃倒计时，云端旧快照（`FinishUtcSec = 0`）胜出后 `ReloadFromSave` 会直接把刚发起的倒计时打回 0！
     - **标准三件套**：① 发起/加速关键倒计时后立即原子落盘（`SaveNow()`，0ms 消除自动存盘延迟窗）；② `SaveManager` 注册 `LiveSnapshotProvider`，云合并永远以最新内存活档作本地基线；③ `MergeCloudSave` 对升级等级取 `max`、同阶时只要任一端 `FinishUtcSec > 0` 必保留活跃倒计时（双端均 > 0 取更早完工时间防加速丢失）；同时 UI 倒计时弹窗须原地刷新文本而非每 0.75s 整窗销毁重建按钮。
   - **【运行期 `409 STALE_UPDATE` 云档合并严禁破坏活战/Boss/待点弹窗铁律（§6.4）】**：
     - **踩坑实证（`code_4` 真机点第 2 关首领挑战后首领出场即消失、装备对比弹窗还没点就消失、小怪走动中凭空淡出）**：玩家在手机玩、同时电脑开着开发者工具或短间隔双写触发 `409 STALE_UPDATE → Import → Imported` 时，若 `OnCloudSaveImported` 仍无条件调用全量 `ReloadFromSave()` + `Battle.RestoreFromSave()`（内含 `Enemies.Clear()` / `ActiveModalLoot = null` / `Phase = Running`）与 `ResetVisualsAfterReload()`，就会在玩家眼前活生生把刚召唤的首领、行走中的小怪和尚未点击的装备弹窗全部抹除——即便本地进度本来就领先云端！
     - **标准做法**：① 仅在**启动 Loading 封面未揭开前**或收到显式跨端 GM 清档（`WipedRemotely` / 更高 `wipeEpoch`）时才执行全量 `ReloadFromSave` + 清场；② **进入实时战斗后**，后台 `409 STALE_UPDATE` 一律走无破坏 **`SoftMergeFromCloud` + `SoftSyncMetaFromSave`**（仅原地合入更优的货币/养成等级/装备并 `RecalcStats(false)`，**严禁清空在场 Boss/小怪、严禁重置 `Phase`、严禁抹掉待点击的装备/奖励弹窗**）；③ `ApplyCloud` 对比合并前后 JSON，若本地原本就完全胜出（`!changedFromLocal`），只更新 `baseRemote` 并标脏等下一拍顺滑推回，不触发 UI/战斗扰动。
2. **【强推荐】难度与关卡验收直达器**：支持按关号步进/一键跳转至任意关（含核心 Boss/机制节点快捷直达）并直接进战斗、全关卡解锁、当前关一键秒胜。
3. **【强推荐】资源与系统联调**：发放测试货币/道具、工坊/养成一键升满、手动触发云存档同步校验与远程 GM 权限刷新。

## 7. GameOS 埋点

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
  - **严禁把任何游戏的登录主路径挂到旁路系统 GameOS（`game-analysis`）上**：GameOS 高频发版、重启或 MySQL 抖动绝不能影响玩家登录。
  - 安全底线：`AppSecret` 仅驻留云函数环境变量；`session_key` 绝不下发客户端、绝不落库（除非游戏圈解密必需于专用 `*_wxSessions`）、绝不打日志。
- **纯旁路路径（GameOS `game-analysis` 通用游戏管理）**：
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
   - 底部版本号连续点击 5 次触发旁路 `POST /game-analysis/api/client/v1/identity/claim-code`，弹中性「账号诊断信息」窗展示 5 分钟一次性 6 位客服诊断编号、8 位短码、OpenID、UnionID 状态与「刷新状态」按钮；**必须由管理员在 GameOS 管理中心确认才授出 GM 权限（fail-closed）**。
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
