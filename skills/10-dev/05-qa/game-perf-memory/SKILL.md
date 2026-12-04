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

## 2. 调优验证闭环

1. 记录改动前基线（首屏耗时、同屏最大单位数下的 FPS、DrawCall 或内存占用）。
2. 每次只做一类可衡量优化（对象池 / 卸载时机 / 图集合批 / 首屏拆分）。
3. 跑完 `game-qa-verification` 确认构建和玩法无回归，并对比优化前后数据。
