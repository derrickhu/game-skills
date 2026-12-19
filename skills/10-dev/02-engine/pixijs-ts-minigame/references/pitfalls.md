# Pixi 小游戏踩坑速查（按主题）

新坑追加到对应主题顶部。完整案例可从各工程 `docs/` 与本机 `pixi-wechat-minigame` 回流。

## 启动 / 鸿蒙

| 现象 | 错 | 对 |
|---|---|---|
| 华为停在微信白底 | 假定 rAF 会回调；有 Intl；开 WebGL2；探测 OffscreenCanvas | 空 Intl + WebGL1+stencil + 多路 boot + 先 render 再业务 |
| iOS 建 Application 抛 readonly | 补丁写原生 gl / `contextAttributes` | WeakSet 重入；复制布尔；只给 android/ohos；包装 try/catch |
| 低端 Android 打开变慢 | 启动期多开 WebGL 探测 | 补丁打在主屏正式上下文，不要额外 createCanvas+getContext |

## 点击

| 现象 | 错 | 对 |
|---|---|---|
| 按住滑出后松手仍跳页 | 在三个松手回调共用的逻辑里用 `event.type` 判断点中。Pixi 7 的 `pointerupoutside` 分派可能复用 `pointerup` 事件对象 | 仅对松手确认型按钮，在 `pointerup` 监听里显式提交同一 pointerId，`pointerupoutside` 和 `pointercancel` 只复位。压缩子节点，外层热区保持不动。真指针按住、移到空白再松手，断言页面不变、回调 0 次，原位重按回调 1 次。按下即生效的操作单独测 |
| 有触摸日志但全点不到 | 只靠 adapter fakeParent | 覆盖 `mapPositionToPoint`，rect=0 用逻辑屏 |
| 看得见点不动 | 父节点 `eventMode='none'` 想穿透 | 用 `passive` |
| 翻页连跳 / 托管弹回 | 裸 `pointertap` | 280ms 锁；关键钮用 `pointerdown` |
| 点空白没反应 | 全屏 static dim 盖住面板 | 该步不画暗区 + 0.001 捕获层 |

## 存档 / 广告 / 转发（摘要，细则见 `minigame-save-liveops`）

| 现象 | 错 | 对 |
|---|---|---|
| 安卓微信老玩家清缓存后「一朝回档至 1 级」且无新手引导 | `cacheOnly` 下把 1 级空档写盘留内存；迟到拉云调 `restartMiniProgram()` 直接 `return` 未冻结写盘与 `onHide`（安卓重启触发 `onHide` 把旧内存 1 级档盖回云端）；服务端只比时间戳不检进度且无历史快照 | 四层防回档：① 重启前必置 `cloudReloading` 冻结锁、先重载内存档并冻结写盘与上行，阻断 `onHide` 反写；② `cacheOnly` 空档禁写盘标脏、禁误补 `tutorialStep=99`；③ 客户端+服务端双端校验单调进度防回退（服务端拒写并复用 `409 STALE_UPDATE` 带回旧档）；④ 服务端维护 `*_playerData_history` 滚动/里程碑快照 |
| 清缓存又重走新手 | 完成态只写本地 step | 账号级 `tutorialCompleted` |
| 真机/模拟器进度分叉 | 空云档按权威清空本地 | 空档保留本地并标脏上行 |
| 多个激励位播同一个 | 未传 `multiton: true` | 微信 ≥2 位必须 multiton；抖音不要传 |
| 胶囊「不可转发」 | 上线后再加分享 | 首帧后立刻 showShareMenu + onShareAppMessage |
| 真机还能看到 GM | 用 `__DEV__` / `NODE_ENV` | 只认 `devtools`；入口/列表/残留局四层挡 |

## 加载 / 资源 / 显存

| 现象 | 错 | 对 |
|---|---|---|
| 发版后真机某分包图标全游消失（本地浏览器与同分包其他图均正常） | 某弹层/子组件 `constructor` 在 `wx.loadSubpackage` 完成前抢先调 `TextureCache.load('subpackages/...')`，触发 `onerror` 后被 `TextureCache.failed` 整局永久拉黑 | 1) 任何加载 `subpackages/<dir>/...` 的 `preload` 必须先 `await loadGameSubpackage`；2) `TextureCache.load()` 自动按路径前缀 `ensureSubpackageForAssetPath` + 并发 `inflight` 去重，且用短冷却（如 3s）替代整局永久 `failed` 黑名单 |
| 回主场景或开常驻页先闪占位方块/兜底框 | 主场景底图被离场即卸、高频固定弹窗底壳未进 `keepPaths` 被 LRU 淘汰 | 常规切场景用 `keepPaths` 保活当前主场景与高频常驻页底壳并闲时分帧预热；`onMemoryWarning` 仍允许强回收 |
| 进新玩法场景卡转场很久（甚至超时） | 过场阻塞列表塞入全仓库/商店/小游戏非首屏图；`downloadFile` 无全局并发限制打穿微信 10 连接上限 | 过场只阻塞首屏立即可见图、次级资产后台落盘预热；底层 `downloadFile` 加全局并发信号量（≤6） |
| 逛完新玩法后全局持续卡顿/频繁 GC | 新增场景大图漏加进 `isTransientLargeSceneAsset` 离场不卸 | 所有独立大场景前缀统一纳入离场卸载，并在 `onExit` 清理雪碧图切片缓存 |
| Loading 卡 42% 无日志 | createImage 永不回调；CDN 打满并发 | 单图超时；全局并发 ≤6；GameOS 埋点放在首批发图后 |
| 开发者工具 BGM 无声 | InnerAudio 喂 `http://usr` | `wxfile://` 或 https |
| 列表滑动真机崩 | 每行 Graphics mask | 烘焙 RenderTexture |
| 抖音走了微信登录 | 先检测 `wx` | 先 `tt` 再 `wx` |
| DAU 双计 | `session_start` 在 setUserId 前 | 先绑 userId 再打 session_start |

## 性能、渲染与生命周期

| 现象 | 错 | 对 |
|---|---|---|
| 微信真机挂了自定义 `PIXI.Filter` 的 Sprite/Container 整层消失（0 像素，Mac 模拟器正常且 `new PIXI.Filter()` 不抛异常） | 片元着色器用 `precision mediump float` 声明 `inputSize`/`outputFrame`（与 PixiJS 默认顶点着色器隐式 `highp` 冲突，OpenGL ES 2.0 `gl.linkProgram` 静默失败），或给已设 `Graphics.mask` 的关键底层容器直接挂自定义 Filter | 自定义 `PIXI.Filter` 必须显式提供匹配 `precision highp float` 的 vertex+fragment 并声明 `uniform highp vec4 inputSize; uniform highp vec4 outputFrame;`；关键不透明底层与已挂载遮罩的容器绝不直接挂自定义 Filter，仅将滤镜挂在无遮罩叠加流光层以保底永不白屏/透底 |
| 微信 iOS 真机进游戏零报错但永久黑屏（日志无任何渲染/纹理上传） | 在小游戏真机上设置 `PIXI.Ticker.maxFPS`（微信 iOS 的 `rAF` 时间戳与 `performance.now()` 时钟源不一致，导致 `Ticker._lastFrame` 算出负 `delta` 永久跳过 `update`/渲染） | 小游戏端严禁设 `ticker.maxFPS`（保持默认 `0`）；需要 30/60fps 动态控帧降耗时，改调宿主原生 `wx.setPreferredFramesPerSecond(30 / 60)`（浏览器端仍可用 `maxFPS`） |
| 微信真机玩几分钟后手机明显发烫 | 被动收益每帧 60Hz 广播 `moneyChanged` + 每帧改 `PIXI.Text.text`（真机 `pixiPatch` 每次文字上传都要做同步 `ctx.getImageData + gl.texImage2D`）；全屏二级页打开时底层主舞台未隐藏；未解锁剪影挂大量实时 `ColorMatrixFilter` | 被动收益广播节流至 ~4Hz、跳字文本 ≤10Hz 且加字符串相等脏检查；全屏不透明页淡入完成后自动隐藏/暂停底层主场景；静态剪影/灰度离线烘焙至带上限的 `RenderTexture` 缓存；高频短音效加 45~75ms 节流与微信并发实例上限 |
| 场景待机或白天仍掉帧卡顿 | `ticker` 60 FPS 调存档迁移/深拷贝、每帧扫描光源/`new Set()`/拼指纹 | 进入或变更时缓存状态；迁移函数加 `WeakSet` O(1) 快路径；稳态早退零分配 |
| 小游戏或过场退幕掉帧 | 每帧 `Graphics.clear()` 重绘虚线；过场每帧重绘 200+ 圆 Stencil Mask；星点各自独立 `Graphics` | 白底只画一次运行时改 `tint/alpha`；过场改 `0.28s` 轻淡出；星点/粒子共享单张微纹理合批为 1 DrawCall |
| 二次进场景抛 `Cannot set properties of null (setting '_parentID')` | 复用子容器（托盘/工具栏）未先 `removeChild` 就销毁父容器子节点 | `onExit` 先将所有跨次复用子组件从父容器摘除，再执行 `destroyDisplayChildren` |
| 黑夜/氛围光晕出现明显同心圆色带 | 多层 `Graphics.drawCircle` 叠透明圆或依赖不稳定的 WebGL1 FBO `MULTIPLY` | 用 `PIXI.Texture.fromBuffer` 生成 `128×128` 逐像素高斯窗纹理（`PMA` + `LINEAR`）叠加 `SCREEN` + `ADD` |
