# 团结 / Unity 小游戏开发前防坑 & 交付前自测清单

适用：所有团结 / Unity 2022.3 LTS 微信/抖音小游戏工程。
分工：**开工设计前**速览防坑项；**改动交付前**逐项核对，并附 Unity MCP 实机截图与新鲜构建/编检证据。

---

## 一、编译、脚本与工程完整性自检

- [ ] **0 编译错误**：通过 `unityMCP` 的 `refresh_unity` + `read_console`（或团结无头编检 `-batchmode -nographics -quit -buildTarget WeixinMiniGame`）确认 0 `error CS` / `Compilation failed`。
- [ ] **绝不误杀 GUI**：编辑器开着时用 `unityMCP` 或 `wechat-minigame-export` 影子目录导出，严禁 `kill` 用户 GUI 进程。
- [ ] **Prefab / Scene 零 Missing Script**：检索改动涉及的 `.prefab` / `.unity`，确保 `m_Script: {fileID: 0}` 为 `0`，且 `.cs` 与 `.meta` 成对变更无重复 GUID。

## 二、性能、GC 与显存自检（WebGL / WASM）

- [ ] **`Update` / `FixedUpdate` 零高频 GC**：严禁在帧循环内 `new` 数组/列表/字典/闭包、跑 LINQ、`string` 拼接、`GetComponent` 或 `GameObject.Find`。
- [ ] **对象池与资源生命周期**：高频弹幕/受击特效/飘字走对象池；`ArtCdn` AssetBundle 换局及时卸载无用包，避免 WASM 堆与纹理内存持续上涨。
- [ ] **画质与贴图红线**：遵循 `art-quality-over-package-size`，微信端坚持 ASTC 4x4 原尺寸质量 100；自写 Shader 无多余 `Fallback` 与变体爆炸。

## 三、UI / TMP / 画面分层与 Unity MCP 实机验收（必做）

- [ ] **同一件物品有多种外观时**，从实际库存解析点击后会穿戴的变体 ID，逐项比对选择卡、预览色、制作结果、奖励与飞入图标。老资源可能在同一个色号下使用了不同颜色。检查变体贴图、名字与穿戴色的对应关系。分别验证部分解锁、全部解锁、快速连续切换、长列表底部换色、返回重进和缺图回退，确认旧请求无法覆盖新选择。测试用隔离档，保留两个屏比同一物品的前后截图。
  - 一次实测中，选中粉色双尾时衣橱仍取默认金色头像。改为按具体物品绑定并共享缓存后，240 种款式的图片、状态色与缓存一致，双屏比试穿和两种图纸结算通过。独立图集增加约 4 MB 构建占用。若包体或内存紧张，可保留分包，逐项验证晚到回调和占位图。自动检查无法代替小尺寸目检。

- [ ] **MCP 实机进 Play Mode**：多实例先调 `set_active_instance` 锁定当前工程；进入 Play Mode 跑通改动涉及的核心交互，确认 `read_console` 无红色 `Error` / `NullReferenceException` / Shader 缺失。
- [ ] **双分辨率截图 6 项红线**：至少截取 `1170×2532`（全面屏）与 `720×1280`（16:9）关键状态实机图，逐张目检：
  1. 无缺字方块（`□`）、无溢出、无偏移不居中、无标题重叠；
  2. 顶部避让微信胶囊、底部避让 Home Indicator、浮层无互相遮挡；
  3. 9-Slice 边框无锯齿，进度条在 0%/30%/100% 形态正常；
  4. 场景冷暖分层清晰、无调试色块/异常发光圈、正式态无残留 GM；
  5. TMP 中文字体若重新烘焙，确认已执行 `FontEngine.UnloadAllFontFaces()` 且 `AlwaysIncludedShaders` 含 `Distance Field`；
  6. **业界标准启动 Loading 屏必检**：确认游戏启动具备含**游戏名、主视觉、CADPA 适龄标、动态进度条、标准 48 字《健康游戏忠告》与著作权人/版本号**的 Loading 界面（零错字、零虚假版号、不阻塞首屏进入）；
  7. **核心 Feature Before/After 对比与子集字形验真（`feature-visual-qa-gate.mdc`）**：凡涉及核心 UI / HUD / 引导 / 商业化交互改动，必须改前锁 BEFORE 基线、改后双分辨率复拍并调用 `compose_qa_diff.py` 拼出带版本色标的 Before/After 对比图、逐图肉眼复核并闭环细节瑕疵；启用子集 TTF 的工程须校验二进制 `cmap` 新增字符 `missing = []`；
  8. 交付回复中**直接向用户展示实机对比图与验收报告**。

## 四、微信小游戏平台与发布核对

- [ ] **包名认证四处对齐**（如涉及改包名）：`ProjectSettings.asset` 中 `companyName`、`productName`、`expectedBundleIdentifier` 及 `applicationIdentifier` 各平台覆盖项全部同步。
- [ ] **通用基础能力底座统一包唯一接入体检通过（含 §2b 云存档防回档检视）**：确认 `Packages/manifest.json` 已依赖统一包 `com.gp.publish-sdk` 且业务目录零拷贝/零手写重复协议；云存档具备双端单调进度防回退（服务端 `/save/push` 拒绝非 GM 进度倒退并返回 `409 STALE_UPDATE` + 覆写前落 `*_playerData_history` 历史快照）与重启/`OnHide` 冻结锁；执行 `python3 "$DEV_SKILL_ROOT/skills/10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py" <工程路径> --strict` 确认全绿（0 P0 缺项/违规）。
- [ ] **微信前置项与合法域名**：`activeSubplatform: 1`、`com.unity.ugui` 完整、运行时调用 `WX.InitSDK`、`symbols` 在 `packOptions.ignore`；`BaseUrl` 首选 `*.service.tcloudbase.com`（`*.ap-shanghai.app.tcloudbase.com` 仅作 `status==0` 兜底），微信 API 走条件编译直调无反射泛型；启动揭封面即调 `WX.RequirePrivacyAuthorize` 且全模块共享 `PrivacyAgreed`，设置页打开即自动预铺 `WXUserInfoButton`（含防穿透监听），`GetGameClubData` 显式传 `subKey = ""`；体验版**关开发调试**真机验证隐私弹窗 / 头像授权 / 游戏圈领奖 / OpenID / 远程 GM。
- [ ] **CDN 与音频**：新增/更新 `ArtCdn` / 远端资源已核对上传脚本（`--dry-run`）；新音频符合响度基线且切后台恢复正常。
- [ ] **上传前 4 层真机等价导出自测门禁 + 抖音必接底座十件套（绝不把坏包或带调试白框的包传上体验版）**：
  1. **Layer 1 · `.jslib` Emscripten 链接完整性 & 禁 `!isIos`**：凡在 `Assets/Plugins/**/*.jslib` 定义 `$Helper` 辅助对象，**必须**调用 `autoAddDeps(lib, '$Helper')`（或逐函数写 `__deps`），严禁裸写 `mergeInto(LibraryManager.library, { $State, fn })`；宿主探测先判直接全局 `typeof tt !== 'undefined'` 再判 `GameGlobal.tt`；**严禁**硬编码 `&& !isIos` 屏蔽抖音添加到桌面；
  2. **Layer 2 · 插件分包硬契约 & 零启动调试白框**：抖音 `UnityPlugin 4.46.0` CDN 模式下 `game.json` 必须保留 `wasmcode + data-package` 双声明、0 字节 `data-package/game.js`（无 `.bin/.br`）与带尾斜杠 `DATA_CDN`；`unity-namespace.js` 必须清空 `player-connection-ip=`；`game.js` 必须包含 `UnityPlugin` 耗时白框拦截器；
  3. **Layer 3 · 真 WASM 编译与全量 ABI 对齐**：用 Node `zlib.brotliDecompressSync` 解压 `wasmcode/*.wasm.br` 并 `new WebAssembly.Module()` 编译，校验 `WebAssembly.Module.imports()` 100% 存在于编译后的 `webgl.framework.js`；
  4. **Layer 4 · 真 `game.js` + `webgl.framework.js` 沙盒实跑 & 抖音必接底座核验**：调用 `node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/verify_minigame_export.mjs" --project <导出目录>`（及工程级 `verify-douyin-export.mjs` 实跑全部桥接函数、白框拦截、iOS/安卓桌面 + `21500` 手势兜底、侧边栏 3 字段强合规、原生录屏 `>=3s` 与 `channel:'video'` 视频分享），**4 层全绿才允许上传**。

## 五、交付前快速检查命令

```bash
# 1. Missing Script 扫描
rg -n "m_Script: \{fileID: 0\}" Assets/

# 2. Update 高频 GC 与误用默认 CloudBase 域名快扫（聚焦本次改动目录）
rg -n "GameObject\.Find|FindObjectOfType|\.ToList\(|\.Where\(|\.Select\(" Assets/Scripts/
rg -n "ap-shanghai\.app\.tcloudbase\.com" Assets/Scripts/   # 仅允许出现在 AltUrl/Fallback 兜底，严禁作 BaseUrl 主域名

# 3. 无头编译检查（GUI 未占用或影子目录）
/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
  -batchmode -nographics -quit \
  -buildTarget WeixinMiniGame \
  -projectPath <工程路径> \
  -logFile /tmp/tuanjie_check.log && rg "error CS|Compilation failed" /tmp/tuanjie_check.log
```

### 实包内嵌字体复核

uGUI 截图正常也可能依赖系统字体回退。把本次标题、正文、按钮、失败及领完等状态的实际文案与每种目标字重的 TTF 字符表核对。使用预期字体文件再验证最终导出，避免源文件新、包内旧。下例限 macOS 本机生成的团结 2022.3 UnityFS v8 首包，字体须以完整 TTF 内嵌在首个 bundle 内。使用装有 fontTools 的 Python 3。

```sh
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-qa-verification/scripts/verify_embedded_ttf.py" \
  --data "$EXPORT/webgl/Build/webgl.data" --font "$TITLE_TTF" --font "$BODY_TTF" \
  --text "添加到桌面 领取材料 已领取"
```

- 通过时每个字重应同时输出 `embedded=True` 和 `missing=[]`。分语言、分字重覆盖的工程按实际分配的文案分别检查。发布压缩包还要核对解压后的数据与被测 data 一致。
- 对照样本中编辑器能显示完整按钮，但旧包两个字重均缺两个汉字。以新字体核验旧包时缺字清单已空，仍能通过 `embedded=False` 发现未更新的导出。两端重打后再检查。
- 检查解压时占用额外内存，仅用于本地受信任的导出。字体被转换、分包加载、TMP 烘焙、其他压缩格式或字形映射完整但仍不显示时，改查实际字体资产、加载时序、布局裁剪与真机渲染。命中二进制不能证明运行时选用了该字体。
