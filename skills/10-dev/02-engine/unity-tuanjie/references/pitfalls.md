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
| 微信真机首次加载首包弹窗报 `资源下载失败: readCompressedFile:fail convert native buffer parameter fail. native buffer exceed size limit`（即使首包已走 CDN 且 `.br` 仅 ~80MB） | ① 误以为走 CDN 后首包体积无上限，未监控 `wx-game-kit/config.json` 中解压后的 `launch.data.fileSize`（微信 `readCompressedFile` 单次 Native Buffer 返回硬上限为 **100 MB / 104,857,600 B**）；② 将 `SpriteAtlas` 源 PNG 留在 `Resources/` 内且设为 `Uncompressed RGBA32`，导致 Unity 同时把 ASTC 图集与原始未压缩散图**双份打进 `data.bin`**（白白多出 60–80MB）；③ 图集前缀过滤误命中 3D 模型 `_albedo` 跳过压缩 | ① 所有 `SpriteAtlas` 源 PNG 迁出 `Resources/` 至独立非 Resources 目录（如 `AtlasSources/`），仅把 `.spriteatlas` 放进 `Resources/Atlases/`，运行时通过 `Resources.LoadAll<SpriteAtlas>("Atlases")` + `atlas.GetSprite(key)` 缓存加载（完整保留 9-Slice `border`/`pivot`/`PPU`，**零画质损失立减 40%+ `data.bin` 体积**）；② 导出脚本加 fail-closed 强门禁：解析 `wx-game-kit/config.json` 拦截 `launch.data.fileSize >= 96 MB`；③ 3D 模型 `_albedo` 排除图集前缀并显式压 `ASTC_4x4 Q100` |
| 角色/灵宠升级、强化按钮连点发粘掉帧、刚播粒子瞬间消失 | 每次点击都调用整页 `ClearChildren + BuildScene()` 且连调 `LevelUp.Save()` + `ReportQuest.Save()` 触发 4 次同步 `wx.setStorageSync` | 缓存节点引用执行 `<0.3ms` 原位刷新（仅跨技能里程碑才局部重建）；升级接入 `OnPointerDown` + 长按连升 + `0.35s` 防抖存盘（离场/`onHide` 强制冲刷），粒子挂独立不销毁的 `FxOverlay` 层 |
| 战斗/大地图周期性掉帧（GC 尖刺） | `Update` 中 `new` 集合/闭包、LINQ、字符串拼接、`GetComponent`/`Find` | 缓存组件引用、预分配缓冲集合、高频特效/飘字统一对象池 |
| 真机玩几局后 WASM/显存闪退 | 换局未卸载 `ArtCdn` AssetBundle 或滥用 `Resources.Load` | 大图/逐帧放 `ArtCdn` 按局装卸；换局显式 `Unload(true)` 并清理引用 |
| 首包或显存爆炸、画质发糊 | 为压首包改 ASTC 6x6/8x8 或砍分辨率 | 微信端坚持 ASTC 4x4 原尺寸质量 100，大图拆走 CDN/分包 |
| WebGL 构建极慢且包体暴涨 | 自写 Shader 乱加 `Fallback` 或 `multi_compile_fwdbase` | 精简关键字，禁无用变体爆炸 |

## UI、TMP 字体与双分辨率

| 现象 | 错 | 对 |
|---|---|---|
| 微信真机进秘境/新场景或剧情弹框切场景时，屏幕中央或底图闪现刺眼白框/白屏再出图 | `CreateSpriteImage` 在 CDN 异步下载完成前留 `img.sprite = null`（或 `alpha=0.04` 淡白块），外部紧接着赋值 `img.color = Color.white` / 暗态色或跑动效瞬间把它变成 100% 不透明纯白方块；背景无主题托底且未做前瞻预热 | ① 所有异步 CDN `Image` 在贴图到达前恒赋值 **`1×1` 全透明 `TransparentSprite`**（乘任意 `.color` 恒不可见，数学上 0% 白块）或主题九宫格圆角占位，下载完毕保留调用方原色值并以 `0.18s` Cubic Ease-Out 柔和淡入；② `CreateCoverBackground` 内嵌 0ms 主题色深底+柔光渐变托底；③ 并发受限（≤3 路）`PrewarmSprites` 前瞻预热：在功能解锁剧情/引导弹框出现、首页驻留、编队页停留时静默预热下一场景 CDN 大图 |
| 微信真机中文变粉块或缺失 | 打包未保留 TMP Shader；中文字库烘焙未清字体缓存 | `AlwaysIncludedShaders` 注册 `TextMeshPro/Distance Field`；烘焙前调 `FontEngine.UnloadAllFontFaces()` |
| 全面屏被右上角胶囊挡住或 16:9 上下挤压 | 只在单一分辨率调 UI | `Width-First`（`matchWidthOrHeight=0`）+ MCP 必验 `1170×2532` 与 `720×1280` 双分辨率 |
| 微信默认字体显示方块或奇怪间距 | 依赖系统空格字形或生僻符号 | 中文 HUD 走项目字体子集，符号用独立图标/图形绘制 |
| TMP 中文字库子集漏字变成空白（如 `兜`/`丢`/`⚠`/`🔥`） | 新文案上线后不查 `read_console` 的缺字警告 | 每次 MCP Play Mode 验收必查 `read_console`，确认 0 条 `not found in the [...] font asset` 警告，缺字即换用已烘焙常用字或重烘子集 |
| 进度条低进度变成菱形/尖角 | 对过小的圆角 Sprite 用 `Sliced` 缩放宽度 | 使用 `Filled` 模式或保证最小圆角安全宽度并实机检 0%/30%/100% |

## 视觉、音频与线上活服

| 现象 | 错 | 对 |
|---|---|---|
| 微信真机开「开发调试」正常/变GM，关「开发调试」后无OpenID或失去GM | `CloudConfig` / `GameManage` / `PublishAuth` 首选或单写 `*.ap-shanghai.app.tcloudbase.com`（未进公众平台 request 白名单）；或反射 `MakeGenericMethod` 调 `WX.Login` | `BaseUrl` 首选工作室白名单 `*.service.tcloudbase.com` + 仅 `status==0` 自动回退 `AltUrl` 并会话记忆；登录与旁路 `GameManage` 共用同一请求器；微信接口条件编译直调 `WeChatWASM.WX`；体验版**关开发调试**实机验收 |
| 微信真机加了游戏圈回来领不到奖励，或 `WX.GetSetting`/`OpenSetting` 拿不到权限开关 | ① 公众平台只开了「隐私授权弹窗」却未在《用户隐私保护指引》显式勾选声明「收集你的游戏圈信息」（触发 `errno 112`）；② WeChatWASM 导出桥接自带三大缺陷：`resType.js` 的 `AuthSetting: {}` 缺 `anyKeyWord` 致 `WX.GetSetting`/`OpenSetting` 把 `authSetting` 全删空、`GeneralCallbackResult` 吞掉 `errno 112`、`formatJsonStr` 保留数组元素 `subKey: null`；③ 未先调 `WX.GetSetting` + `WX.Authorize("scope.gameClubData")`、排队同步丢错误或切回首拍用非交互态 | ① MP 后台《用户隐私保护指引》显式添加并过审「收集你的游戏圈信息」；② 导出脚本 / `upload_wx.mjs` 自动修补 `unity-sdk/utils.js`（`AuthSetting` 直透传）与 `sdk.js`（`getGameClubData` 剥离空 `subKey`、`fail(res)` 将 `errno` 拼入 `errMsg`）；③ 按「`RequirePrivacyAuthorize` → `GetSetting` + `Authorize('scope.gameClubData')` / `OpenSetting` → `GetGameClubData` → 后端解密」四步闭环，把 `errno 112` 与 `privacy permission`、`auth deny` 严格分流并展示诊断 |
| 微信进游戏不弹隐私弹窗，或点设置页「授权」点不出头像授权框 | 启动未调 `WX.RequirePrivacyAuthorize`；打开设置页未提前铺 `WXUserInfoButton`，把 `Cover()` 挂在点击里还先 `Hide()` 致连点死循环；或混用物理像素与 CSS 逻辑像素 | 揭封面后立即调统一 `EnsurePrivacy(true)`（战斗中先暂停 `timeScale`）全工程共享 `PrivacyAgreed`；打开设置页停稳后自动预铺透明 `WXUserInfoButton`（传物理像素，区别于游戏圈按钮传 CSS 像素）并挂 `OverlayWatcher` 跟随顶层显隐与关窗销毁；拒权后 `OpenSetting -> GetUserInfo` 自动回填 |
| 画面发闷脏灰、主角和背景糊成一团 | 全屏盖半透暖黄滤镜或背景与前景同饱和度 | 地面降饱和偏冷托起前景暖色主体（见 `game-art-pipeline` 冷暖分层） |
| 离屏 3D 载具在 2D 路面有明显悬浮感或转向后阴影错位 | 车底叠固定角度淡色 2D 椭圆影；多子件 FBX 用 raw `mesh.bounds` 归一化 | 在离屏 3D 舞台内用 `Sprites/Default`（`renderQueue 2990~2995` + `ZTest LEqual`）直渲 360° 车体斜投影 + 四轮超暗 Contact AO（alpha 0.88），并用 `InverseTransformPoint(TransformPoint(...))` 求多子件总包围盒 |
| 切后台/来电后 BGM 静音或音效发虚 | 未监听微信 `onShow`/音频中断；把 UI 音效压成低码率流式 | UI 短 SFX 保持 `44100Hz DecompressOnLoad`、响度 `-0.5~-3.5dB`，监听切回恢复 |
| 云存档网关请求 404 或清本地后进度丢 | `CreateCloudBaseGWAPI` 漏设 `PathTransmission: 1`；空云档覆盖本地 | 开启 `PathTransmission: 1` + 本地主备双槽轮转 + 空云档保本地标脏上行 |
| 新导入 2048 精灵图集在实机发虚（`mip=12`）或微信打包被压成 `512 ASTC_6x6` | 同一次 `AssetDatabase.Refresh` 中新 PNG 先于刚改的 `AssetPostprocessor` 导入，且导出器 `EnsureWeixinTextureCompression` 未同步白名单 | 编译完成后对新图集目录执行 `AssetDatabase.ImportAsset(..., ForceUpdate)` 校验 `mipmapCount == 1`，且导出前白名单与 `AssetPostprocessor` 必须双处同步维护 `2048 / ASTC_4x4 / mip=false` |
| 棋盘灵珠 / 高频局内图标真机肉眼发糊发灰 | 底层美术沿用 `128×128` 8-bit 索引色（`mode=P`）老 PNG，在 3× Retina 手机上被拉伸 1.6× 并出现 256 色带 | 棋盘珠与高频局内核心图标一律产出 `512×512` 真彩 `RGBA32`（`1024px` 生成 + 2× 亚像素圆形抗锯齿提取 + `LANCZOS` 超采），`mip=false`、`ASTC_4x4` 质量 100 |
| 微信端登录后点首页按钮明显发粘 / 吞点击 | 49 轨短 SFX `preloadAudioData: 0` 首击同步解码 + `160×160` CPU SDF 同步生成 + 点击节点同步连写双槽 `wx.setStorageSync` + `GmChanged` 异步返回重建整页首页 + 3× 屏 `pixelDragThreshold=10` 误判拖拽 | `ArtImporter` 对短 SFX 开启 `AudioImporterSampleSettings.preloadAudioData = true` 并启动分帧预热；9-Slice SDF 缩至紧凑 `24–68px` + 四象限对称 `Color32[]`；选关/切章/音量改 `SaveDeferred`；`GmChanged` 仅增量挂热区；按屏宽 3.2% 自适应 `pixelDragThreshold` |
