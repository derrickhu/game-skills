# 多端渠道差异速查

## 平台检测

- 运行时与构建配置：**先判 `tt`（抖音）再判 `wx`（微信）**。抖音注入了 wx 兼容层，先判 wx 会把抖音包当成微信，登录/存档前缀错乱。
- 存档前缀 `wx:` / `dy:` / `anon:` **不互通**。

## 抖音相对微信的常见差异

| 项 | 微信 | 抖音 |
|---|---|---|
| 激励视频 `multiton` | ≥2 广告位必须 `true` | **不要传**（按 `adUnitId` 单例复用，重复绑 `onClose` 会多次回调） |
| 分享 | `showShareMenu` + `onShareAppMessage` / `onShareTimeline` | 走 `tt.showShareMenu` + `tt.onShareAppMessage`；高版本常需审核过的 `templateId` |
| 分享图规格（后台） | 会话分享常用 5:4（如 500×400） | 精确 **612×489**，≤2MB，交付 JPG |
| 开发者工具打开目录 | 常为 `wechat-minigame/minigame/` 或 `build/wechat/` | `douyin-minigame/` 或 `build/douyin/`（自动化上传走 `tt-minigame-ide-cli`） |
| 登录与存档 | wx `code2session` + 默认命名空间 | tt `jscode2session` + `*_tt` 独立存档前缀（防串档） |
| 静态资源与首包 CDN | **全渠道共用同一套共享 CDN 根路径与唯一一套上传脚本** | **与微信共用同一套共享 CDN 根路径与唯一一套上传脚本**（MD5 首包天然共存，严禁拆两套 CDN 脚本） |
| 原生生态入口 | 右翼展示「微信游戏圈」 | **彻底隐藏并 fail-closed 拦截「游戏圈」**；右翼原地置换为「侧边栏」+「桌面」 |
| 隐私协议门 | 客户端调用 `WxPrivacyGate` | `game.json` 开启 `"usePrivacyCheck": true`，宿主原生接管不重复弹 |
| 流式 BGM 音频 | `WX.CreateInnerAudioContext` | `.jslib` 桥接 `tt.createInnerAudioContext()`（零 WASM 内存峰值，支持切后台暂停/广告静音） |

## Unity/团结 → 抖音小游戏专项红线（2026 实证沉淀）

1. **不可复用微信闭源导出包，但必须复用同一套共享 CDN**：微信导出产物的 `game.js` 依赖微信 `UnityPlugin`，不可直接把 `wx` 改名 `tt` 跑在抖音端。正式包由工作室 `release_minigame.mjs --platform dy` 自动经 `ensure_ttsdk.mjs` 缓存字节官方 `com.bytedance.starksdk` 并以嵌入式 `Packages/com.bytedance.ttsdk` 挂载至抖音影子目录（剥离 `com.qq.weixin.minigame` 与 `Assets/WX-WASM-SDK-V2`，复用团结内置 `MiniGame` `-buildTarget WeixinMiniGame`，**无需另装 WebGLSupport**）完成导出；导出后的 MD5 首包与 `StreamingAssets`/大图统一由**工程唯一一套共享 CDN 上传脚本**传至**同一个 CDN 根路径**，严禁按渠道维护多套 CDN 脚本或重复目录。
2. **抖音侧边栏官方提审 3 条硬标准**：
   - 入口展示前必须调 `tt.checkScene({ scene: 'sidebar' })` 确认当前宿主支持侧边栏；
   - 领奖判据必须严格同时满足 `scene === '021036' && launch_from === 'homepage' && location === 'sidebar_card'`；
   - 必须在 `tt.onShow` 实时重算复访态并派发至 Unity 弹窗自动刷新（玩家从侧边栏卡片返回后，弹窗立即可领，无需重启）。
3. **添加到桌面（Android + iOS 全端支持）、原生录屏与安全区**：
   - **添加到桌面严禁硬禁 iOS**：抖音基础库 `>= 2.46.0` 在 Android 与 iOS 均支持 `tt.addShortcut`，**严禁**在 `.jslib` 中写 `&& !isIos` 屏蔽 iPhone 入口；初始化与 `tt.onShow` 均调 `tt.checkShortcut` 实时刷新状态；须内置抖音 `21500`（`must be invoked by user gesture`）错误的 `tt.onTouchEnd` 单次同步手势兜底；推荐配首次添加奖励 + 主屏红点角标；
   - **原生录屏分享（拍抖音）**：接入 `tt.getGameRecorderManager()`（开局自动录屏、大招高光 `recordClip` 打点、战斗内轻量开关、结算页「拍抖音」奖励分享芯片调 `tt.shareAppMessage({ channel: 'video', extra: { videoPath, videoTopics } })`）；强制校验时长 `>= 3s`、**严禁静默/自动弹窗强制分享**（必须玩家点击触发）；
   - 顶部胶囊安全区读取 `tt.getMenuButtonBoundingClientRect().bottom * pixelRatio + 8` 写入统一视口适配层；
   - 全项目 UI 严禁硬编码「微信」文案（如个人中心/排行榜授权提示），统一读 `PlatformService.HostDisplayName`。
4. **零启动调试白框 & 零内网 IP 泄漏（体验版必防）**：
   - 导出脚本强制设置 `EditorUserBuildSettings.development = false`、`allowDebugging = false` 与 `StarkBuilderSettings.profiling = false`；
   - 导出后补丁必须清空 `unity-namespace.js` 中的 `bootConfig: 'player-connection-ip=...'`，并在 `game.js` 头部注入 `tt.showModal` 精准守卫（仅静默拦截字节 `UnityPlugin` 在测试通道弹出的 `wasm编译耗时 / callMain耗时 / 总加载耗时` 白框并转为 `console.info`，兼容 iOS JSC `Object.defineProperty` 兜底，100% 透传真实报错与业务弹窗）。
5. **双端无回归编译与视觉验收**：
   - 本地 C# 校验脚本必须增加独立 `DOUYIN_MINIGAME,UNITY_WEBGL` 编译目标（零 `Wx.dll` 引用）；
   - 双分辨率 GPU 审美审计覆盖抖音模拟态（`home_douyin`、`modal_sidebar_douyin`、`modal_desktop_douyin`），确保侧边栏/桌面弹窗同样遵循「图大于文 + 货币图标芯片 + 0 纯文字奖励墙」。
6. **字节 `UnityPlugin 4.46.0` CDN 首包回退硬契约（真机血坑，严禁删除 `data-package`）**：
   - TTSDK `DataLoadType.CDN` 模式下仅把 `.webgl.data.unityweb.bin.br` 移出 `tt-minigame/data-package/` 至 `webgl/`，但**必须保留** `game.json` 的 `{"name":"data-package","root":"data-package/"}`、0 字节 `tt-minigame/data-package/game.js`（目录内无 `.bin/.br`）与 `game.js` 中的 `loadDataPackageFromSubpackage: true`。
   - 真机运行 `UnityPlugin` 时会先调 `tt.loadSubpackage({ name: 'data-package' })`，检出无本地数据包后自动回退 `DATA_CDN` 下载（见 `TTMiniGamePackageValidator.InspectDataPackage`）；若删除 `data-package` 分包声明，真机启动直接弹窗报错 `[UnityPlugin] download error: download data-package data error, loadSubpackage:fail module not found`。
   - `DATA_CDN` 须保留末尾斜杠 `/`（如 `https://.../unity_wx/`），同时兼容 `DATA_CDN + dataFileSubPrefix + datafilename` 与 `${DATA_CDN}/${filename}` 两种拼接实现。
7. **`.jslib` Emscripten 3.x 链接防裁剪 + 上传前 4 层真机等价自测门禁（零人工踩技术雷）**：
   - Emscripten 3.1.8 会自动 tree-shake 未声明依赖的 `$Helper`：凡在 `.jslib` 中定义 `$State` 等辅助对象，**必须**使用 `autoAddDeps(LibObj, '$State'); mergeInto(LibraryManager.library, LibObj);`（对齐团结 `WebRequest.js`/`Audio.js` 写法），严禁裸写 `mergeInto(LibraryManager.library, { $State, fn })` 导致真机 `undefined is not an object`；宿主对象探测须先判直接全局 `typeof tt !== 'undefined'` 再判 `GameGlobal.tt`。
   - 字节官方 `tmg` CLI 仅支持 `open/preview/upload`，不提供无头模拟器控制台接口；因此所有 Unity 小游戏在 `tmg upload` / 微信上传前，**强制**经工作室 `verify_minigame_export.mjs`（及工程级全桥接沙盒测试）跑完 **4 层真机等价自测门禁**：① `.jslib` 依赖静态扫描 + 禁 `!isIos` → ② 包体与 `UnityPlugin` 契约 + 零 `player-connection-ip` + 白框拦截器校验 → ③ 真实 Brotli 解压 + `WebAssembly.Module` 编译 + 100% WASM Imports ABI 校验 → ④ 真实 `game.js` + `webgl.framework.js` 沙盒实跑（校验 `$Helper` 未被裁剪、白框拦截生效、抖音必接底座齐备、全部桥接函数 0 异常、侧边栏 3 字段强合规、21500 桌面手势兜底、录屏发抖音、激励视频禁 `multiton` 与 live CDN HTTP 200）。任一层失败即阻断上传。

广告与云存档细节见 `minigame-save-liveops` 的 `cloud-save-and-ads` 参考页。

## 华为 / 鸿蒙（Pixi）

- 开屏与 WebGL 补丁见 `pixijs-ts-minigame/references/wechat-harmony-runtime.md`。
- 构建产物目录按工程 `platform/huawei` 或 `build/huawei` 约定隔离，勿与微信包混用。

## TapTap

- 裸 JSC 适配与 WeTest 见 `taptap-minigame-adapt`。
- 出包用版本水印 zip；真机扫码跑通再上传。
