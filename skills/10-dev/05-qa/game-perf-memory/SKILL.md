---
name: game-perf-memory
description: >-
  Diagnose and optimize minigame runtime performance and memory: startup time,
  FPS drops, DrawCall batching, sprite atlases, ASTC texture memory, WASM heap,
  and GC spikes. Use when a minigame lags, stutters, runs out of memory on
  mobile, or loads too slowly.
---

# 小游戏性能与内存调优

原则：**先测量、定瓶颈（启动 / CPU / GPU / 显存 / GC），再动最大头**；遵守 `rules/art-quality-over-package-size.mdc`，**不以降低贴图分辨率或删动画帧作为首要减负手段**。

## 1. 常见瓶颈与排查抓手

| 现象 | 优先排查方向 |
|---|---|
| **首屏 / 切场景过场加载慢** | 阻塞清单塞进了非首屏资产（仓库/商店/局内小游戏大图），或 `wx.downloadFile` 无全局并发上限撞穿微信 10 连接限制引发重试风暴 → 过场只等首屏可见图，次级资产后台静默落盘，下载层加全局并发信号量（≤6）；转场去掉重型每帧 Stencil Mask 改轻淡出 |
| **切回主场景 / 开常驻页先闪兜底图** | 主房间或高频固定弹窗底壳未进常规切场景 `keepPaths` 保活，被 LRU 反复卸载重解码 → 常规切换保活当前主场景与核心常驻页底壳并闲时分帧预热，仅在系统 `onMemoryWarning` 时强回收 |
| **运行中规律性掉帧（GC 尖刺）** | `Update`/`ticker` 中高频 `new` 对象、LINQ、闭包、每帧调用状态迁移/深拷贝、每帧 `Graphics.clear()` 重建顶点、每帧新建 `PIXI.Text` → 全部改缓存/对象池、白底单次绘制改 `tint/alpha`、稳态早退与物理子步惰性分配 |
| **同屏单位/特效多时 GPU 瓶颈** | DrawCall 过高、未合批、透明大面积叠层、几十个独立 `Graphics` 星点/光晕 → 合并图集或共享微型程序纹理合批为 1 DrawCall；柔光用 `128×128` 逐像素高斯 `Texture.fromBuffer`（`PMA+LINEAR`）替代多层矢量圆 |
| **手机真机闪退 / 内存爆** | 纹理未压 ASTC、换局未卸载旧 AssetBundle / 新增场景大图漏进 Pixi `isTransientLargeSceneAsset` 或未清切片子纹理缓存 → Unity 微信统一 ASTC 4x4 + 换局卸载 `ArtPack`；PixiJS 新场景一律注册离场卸载并在 `onExit` 释放衍生引用 |
| **TapTap / 弱机黑屏或显存超限** | DPR 过高或 framebuffer 超长边 → 限制 DPR ≤ 2、framebuffer 最长边 ≤ 2560、关掉抗锯齿与模板缓冲 |
| **登录首页/开窗点按钮体感延迟发粘（WeChat WASM）** | ① 短 SFX `.mp3.meta` `preloadAudioData: 0` 导致首击主线程同步解码；② 程序化 SDF 九宫格（如 `160×160` 全像素 `Mathf.Sqrt`）每次新配色阻塞主线程；③ 点击首页节点/切章/读体力时同步连调 `wx.setStorageSync`；④ 登录后异步 `GmChanged` 触发 `BuildScene()` 整页销毁重建吃掉首击；⑤ 3× 高分屏 `EventSystem.pixelDragThreshold` 沿用默认 `10px` 误把微晃当拖拽 → 全部短 SFX 开 `preloadAudioData: 1` 并分帧预热；9-Slice SDF 缩至紧凑 `24–68px` + 四象限对称镜像 + `Color32[]`（提速 ~25×）并启动期预热常用底板与动态字体图集；切章/选关/音量滑条改防抖 `SaveDeferred(0.35–0.4s)`（`onHide`/退出强冲刷）；`GmChanged` 仅静默挂热区禁重建整页；按屏宽 3.2% 自适应 `pixelDragThreshold`（`18–48px`） |
| **Unity 微信小游戏切页/点按钮 1–2 秒卡顿（单线程 WASM 六连阻塞）** | ① 预热函数循环调用同步 `Resources.Load` 单帧上传多张 `1080×1920` 底图冻结主线程；② 图鉴/编队百卡列表在 `onClick` 单帧实例化 `~1,500 GO` + `GridLayoutGroup`/`ContentSizeFitter` 双次 `ForceRebuildLayoutImmediate` + 百个 Stencil `Mask`；③ 点击「开始战斗」单帧连调 `2–4× Save()` 引发多次反射序列化与 `6–12× WX.StorageSetStringSync`；④ 首次开战在点击帧同步 `Resources.Load` 数十张特效表并首次触发 WebGL GLSL 编译；⑤ 100% CDN 路径反复穿透 `Resources.Load` 失败 + 无上限并发 `UnityWebRequestTexture` 扎堆解码上传；⑥ 同帧 `Destroy(old)` 叠新页构建且低 LRU 反复淘汰热图 → **六步根治**：① `PrewarmSprites` 严禁同步 `Resources.Load`，改 `Resources.LoadAsync` 每帧 1 张；② 长网格改 O(1) 手动定位 `ScrollRect`（零 `LayoutGroup`/零 `ForceRebuild`）+ 首帧仅建首屏可见 `12–15` 张（`<10ms`）+ 协程每帧 `6–10` 张渐进挂载，洁净透明头像去 `Mask`；③ 开战/编队多处写盘用 `RunWithDeferredSave(0.35–0.45s)` 合并延迟落盘（EditMode 单测仍同步）；④ 首页空闲期分帧预热自定义 WebGL Shader（1×1 透明预编译）与特效表；⑤ CDN 路径前缀短路 + `KnownNotInResources` 缓存 + 并发限流 `≤6`（高优 LIFO）+ `MaxTextureDecodesPerFrame = 2`；⑥ 切页先 `old.SetActive(false)` 下一帧再 `Destroy(old)` + 适度放宽热图 LRU（如 `140`）并预热当前队伍与详情邻页立绘 |

## 2. 调优验证闭环

1. 记录改动前基线（首屏耗时、同屏最大单位数下的 FPS、DrawCall 或内存占用）。
2. 每次只做一类可衡量优化（对象池 / 卸载时机 / 图集合批 / 首屏拆分）。
3. 跑完 `game-qa-verification` 确认构建和玩法无回归，并对比优化前后数据。
