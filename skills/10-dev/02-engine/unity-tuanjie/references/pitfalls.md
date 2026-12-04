# 团结 / Unity 小游戏踩坑速查（按主题）

新坑追加到对应主题顶部；只收跨项目通用高复用根因。微信接入前置见 [`wechat-project-checklist.md`](wechat-project-checklist.md)，Unity MCP 验收与包名见 [`unity-mcp-verification.md`](unity-mcp-verification.md)。

## 编译、导出与工程配置

| 现象 | 错 | 对 |
|---|---|---|
| Hub 打开报 `Buildtarget platform name '' is not valid` | 批处理无头编检漏写 `-buildTarget` | 批处理必带 `-buildTarget WeixinMiniGame`（或本机预览 `OSXUniversal`） |
| 导出报 `another Tuanjie instance is running` | kill 用户正在开的 GUI 编辑器 | 绝不 kill GUI；走 `wechat-minigame-export` 影子目录导出 |
| 微信端 `WXConvertCore` 或 SDK 未编进包 | `activeSubplatform` 为 0 或未调 `WX.InitSDK` | `activeSubplatform: 1` + 运行时调 `WX.InitSDK` |
| 改完微信包名提交仍显示旧包名 | 只改 `Android`/`iPhone` 覆盖项 | 同步改 `companyName`、`productName`、`expectedBundleIdentifier` 及全平台覆盖项 |
| Prefab/场景组件丢失报空引用 | 直接删改 `.cs` 忘记 `.meta` 或手改 GUID | `.cs` 与 `.meta` 成对操作；交付前扫 `m_Script: {fileID: 0}` 为 0 |

## 性能、GC 与显存（WebGL / WASM）

| 现象 | 错 | 对 |
|---|---|---|
| 战斗/大地图周期性掉帧（GC 尖刺） | `Update` 中 `new` 集合/闭包、LINQ、字符串拼接、`GetComponent`/`Find` | 缓存组件引用、预分配缓冲集合、高频特效/飘字统一对象池 |
| 真机玩几局后 WASM/显存闪退 | 换局未卸载 `ArtCdn` AssetBundle 或滥用 `Resources.Load` | 大图/逐帧放 `ArtCdn` 按局装卸；换局显式 `Unload(true)` 并清理引用 |
| 首包或显存爆炸、画质发糊 | 为压首包改 ASTC 6x6/8x8 或砍分辨率 | 微信端坚持 ASTC 4x4 原尺寸质量 100，大图拆走 CDN/分包 |
| WebGL 构建极慢且包体暴涨 | 自写 Shader 乱加 `Fallback` 或 `multi_compile_fwdbase` | 精简关键字，禁无用变体爆炸 |

## UI、TMP 字体与双分辨率

| 现象 | 错 | 对 |
|---|---|---|
| 微信真机中文变粉块或缺失 | 打包未保留 TMP Shader；中文字库烘焙未清字体缓存 | `AlwaysIncludedShaders` 注册 `TextMeshPro/Distance Field`；烘焙前调 `FontEngine.UnloadAllFontFaces()` |
| 全面屏被右上角胶囊挡住或 16:9 上下挤压 | 只在单一分辨率调 UI | `Width-First`（`matchWidthOrHeight=0`）+ MCP 必验 `1170×2532` 与 `720×1280` 双分辨率 |
| 微信默认字体显示方块或奇怪间距 | 依赖系统空格字形或生僻符号 | 中文 HUD 走项目字体子集，符号用独立图标/图形绘制 |
| 进度条低进度变成菱形/尖角 | 对过小的圆角 Sprite 用 `Sliced` 缩放宽度 | 使用 `Filled` 模式或保证最小圆角安全宽度并实机检 0%/30%/100% |

## 视觉、音频与线上活服

| 现象 | 错 | 对 |
|---|---|---|
| 画面发闷脏灰、主角和背景糊成一团 | 全屏盖半透暖黄滤镜或背景与前景同饱和度 | 地面降饱和偏冷托起前景暖色主体（见 `game-art-pipeline` 冷暖分层） |
| 切后台/来电后 BGM 静音或音效发虚 | 未监听微信 `onShow`/音频中断；把 UI 音效压成低码率流式 | UI 短 SFX 保持 `44100Hz DecompressOnLoad`、响度 `-0.5~-3.5dB`，监听切回恢复 |
| 云存档网关请求 404 或清本地后进度丢 | `CreateCloudBaseGWAPI` 漏设 `PathTransmission: 1`；空云档覆盖本地 | 开启 `PathTransmission: 1` + 本地主备双槽轮转 + 空云档保本地标脏上行 |
