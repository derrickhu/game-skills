# Pixi 微信 / 鸿蒙真机运行时铁律

适用于 PixiJS 7.x + Vite IIFE 小游戏（微信 / 抖音 / 华为鸿蒙）。参考实现：`game2D_huahua`、`srpg-rosa`、`jiancai-rosa`。

## 1. 启动与宿主补丁

1. **入口顺序**：`game.js` → `pixi-adapter` → `game-bundle.js`。`pixiUnsafeEvalPatch` 必须在 `new PIXI.Application()` 之前 import。
2. **polyfill 挂 `globalThis`**：`document` / `window` / `setTimeout` 只挂 `GameGlobal` 真机会炸。
3. **构建剥 `systemCheck`**：正则用 `[$\w]+`（兼容 minify 成 `$k`）；剥完 bundle 里还留着 `does not allow unsafe-eval` 就让构建失败。微信 canvas **不要开 `autoDensity`**（会写 `view.style`）。
4. **微信上传禁 `??`**：个别工程（如花花）bundle 含空值合并会上传失败；构建后检测并避免。
5. **开发者工具打开路径**：有 `build/wechat/` 的工程打开构建产物目录，不要打开源码 `minigame/`（易 404 / 旧 bundle）。

## 2. 鸿蒙 / 华为开屏（缺一条就停在微信白底）

1. **adapter 前注入空 `Intl`**：鸿蒙无 ICU；Pixi `TextMetrics` 跑 `Intl == null`，`typeof` 包不住。
2. **WebGL1 + `stencil: true`**：假 WebGL2 / Canvas2D 会「建上下文成功但不画」。
3. **`contextAttributes` 0/1 → 布尔**：华为返回只读对象，必须**复制后再改**，禁止原地写 `attr.stencil`。
4. **补丁只许尽力而为**：只给 android/ohos/华为；重入标记放 `WeakSet` 不要写原生 gl；每处装载与 `getContext` 包装整体 try/catch——iOS 原生上下文只读，抛出去就卡在建 renderer。
5. **UA**：`platform=ohos` 时伪装成 Android，避免引擎当桌面开 WebGL2。
6. **禁止探测 `OffscreenCanvas`**：API 在、一调原生崩，`try/catch` 接不住；只用 `wx.createCanvas()`。启动期不要再多开 WebGL 做探测。
7. **DPR 封顶 2**；关 `antialias` / `preserveDrawingBuffer`；**严禁在小游戏端设置 `PIXI.Ticker.maxFPS`**（微信 iOS 上 `rAF` 时间戳与 `performance.now()` 不同源，会导致 `Ticker` 算出负 `delta` 永久跳过渲染导致零报错黑屏），动态控帧必须改走宿主原生 `wx.setPreferredFramesPerSecond(30 / 60)`。
8. **多路 boot**：双 `rAF` 在华为经常不回调。并行 `setTimeout(0)`、`setTimeout(300)`、`wx.nextTick`、`onShow`，`game.js` 再 400ms 补踢。
9. **先画后业务**：`createPixiHost` 后立刻 `renderer.render(空舞台)`，再跑 Loading / 云同步；分享 API（尤其 `onShareTimeline`）放首帧之后。
10. **诊断**：5–8 秒无 `__gameRendered` 用 `wx.showModal` 倒启动日志（鸿蒙控制台常空）。

## 3. 点击、层级与输入

| 层 | zIndex | 用途 |
|---|---:|---|
| 场景 | 低 | `eventMode='static'` + 全屏 `hitArea` |
| OverlayManager | 10000 | 弹窗 |
| TutorialOverlay | 20000 | 指引；`bringToFront` 后 `ensureTop()` |

- **真机 hit-test**：Pixi 7 `mapPositionToPoint` 依赖 `canvas.parentElement`，真机为 null → 除以零 → NaN，有触摸日志但全点不到。在 `createPixiHost` **覆盖映射**，rect 为 0 时用逻辑屏尺寸。
- **父节点穿透**：想让滚动穿透时父节点用 `passive`，**禁止** `eventMode='none'`（会跳过整棵子树，子按钮也点不到）。
- **透明捕获层**：`alpha=0.001`，不要 `0`（真机点不到）。
- **微信连点**：一次触摸常合成两次 pointer。翻页/开关加 ~280ms 锁；`window` 上 `pointerup` 常丢，关键钮用 `pointerdown` + 防抖，不要只绑 `pointertap`。
- **滑动误触**：列表项开头查 `wasDragging()`；真机滚动优先 `wx.onTouchMove`。

## 4. 贴图、Loading、CDN

- **禁止 `PIXI.Texture.from(path)`**。统一 `gameTexture` + `isTextureReady` 后才 `new Sprite`；不要把内部 1×1 占位挂到可见 UI。
- **面板按需加载**：打开当下页再算 paths，壳先出，图到了再 `addChild`。
- **长列表**：禁止每行 `Graphics` mask（真机 batch 崩）；烘焙 RenderTexture 或少 mask。
- **单图必须有超时**：`wx.createImage` 会既不 onload 也不 onerror，`Promise.all` 会把 Loading 钉死。建议单图 8s 超时退白图。
- **CDN 并发封顶约 4 路**：打满约 10 路会超时且不回调；GameOS 埋点 `wx.request` 不要和首批发图抢配额。
- **进大厅门槛**：只等 UI + 大厅底；战斗单位 / VFX / 战斗底图后台补。
- **音频**：`resolveAudioSrc`；开发者工具 InnerAudio 禁止喂 `http://usr/...`，用 `wxfile://` 或 https。

## 5. 字体与安全区（摘要）

- 人名不要走展示字体子集（缺字会一半斜体一半系统字）；CI 扫源码字符串对 cmap；禁 emoji / `▸✦✓` 当图标，用 Graphics 几何画。
- 安全区细则见 `minigame-ui-ux`；胶囊全 0 **不要缓存**。
