---
name: wechat-minigame-export
description: >-
  Export Tuanjie/Unity WeChat minigames via a shadow project without closing the
  open GUI editor, upload CDN packages, and automatically upload versions to
  WeChat MP via DevTools HTTP v2 (zero private-key, works for all games). Use
  when the user says 导出微信, 打微信包, 微信小游戏导出, 上传微信版本, 自动上传体验版, or asks
  to run WxMiniGame.Export for code_2/code_3/other Tuanjie projects. Never kill
  or quit the GUI editor.
---

# 微信小游戏导出（编辑器不用关）

团结 GUI 编辑器开着目标工程时照样导出。不要 `kill`、不要 SIGTERM、不要让编辑器退出。

同一工程不能再开第二个团结进程。正确做法：同步到影子目录 → 影子里 batchmode 导出 → 拷回 `wechat-minigame/`。

## 微信包与源码同步

每次出微信版本包都执行 `rules/core/git-sync-after-change.mdc`。已授权持续推送的项目，先核对主工作区、分支和 origin 地址，在每台打包机上用 `git config --local gameStudio.wxReleaseOrigin <已授权的无凭据地址>` 绑定项目。未绑定时按已获授权逐次同步和回读，不能把跳过当作成功。

1. 打包前由执行者检查状态、敏感文件和任务边界，按明确路径暂存本版源码、资源、配置、测试和文档。禁止一键全收。保留其他提案，不擅自合并或上传未批准的分支。
2. 统一脚本在微信导出成功、Unity 本地四层检查通过后自动提交暂存内容及本次生成的已跟踪版本文件和封面，正常推送当前主干并回读远端。仅导出也执行。已绑定项目直接上传旧包前只校验，不能借旧包提交新改动。纯本地验证仅在明确要求时用 `WX_GIT_LOCAL_ONLY=1` 配合 `--export-only --skip-cdn`。
3. Git 失败时保留原版本，单独核对提交、正常推送、回读，再按需要使用 `--skip-export` 继续。不得盲目重打或重传。汇报微信包版本、远端分支和确认的提交号。回归执行 `node --test scripts/wx_git_sync.test.mjs`。

## 任意工程（推荐）

使用 WXGameKit 导出的微信包时，按 [实际入口与首包校验](references/parameterized-export.md#wxgamekit) 检查 framework.js、WASM 导入表及首包 HTTP 状态。

上传微信开发版本和向 GameOS 版本中心上报是两个外部操作。授权仅含微信上传时，向当次发版命令传入环境变量 `WX_SKIP_RELEASE_REPORT=1`，核对微信回执和跳过上报日志。CDN 同步仍按其授权单独判断。该选项不会关闭微信包体和分包检查。

需要[回读微信版本记录](references/parameterized-export.md#微信版本中心回执)的已授权工程可在根目录配置 `wechat-release.json`。成功上传后独立核对管理端最新记录。若微信已成功而管理端未确认，先查该版本，勿重复上传。

若微信开发者工具原项目窗口在上传期间已关闭，预热或任务查询超时，先核对原任务及该版本的上传记录，避免重复提交。确需隔离重试时可为单次微信小游戏上传设置 `WX_CLEAN_UPLOAD=1`。保留原工程检查，将导出目录复制到独立临时目录，经 `diff -qr` 核对后再调用开发者工具，禁用本次自动重启并在结束时清理该副本。需要临时空间和系统 diff 命令。预览、打开工程和默认上传均不启用此选项。

参数化步骤、变量表、`-buildTarget` 要求见：

- [references/parameterized-export.md](references/parameterized-export.md)
- 新工程前置：`unity-tuanjie` 的 `wechat-project-checklist` 参考页

## 参考实现（code_2）

以下为 `code_2` 对照命令；其它工程替换路径与 `-executeMethod`。

1. 确认 GUI 仍开着原工程，不要动它。
2. 同步影子（不覆盖影子 `Library`）：

```bash
rsync -a --delete \
  --exclude='Library' --exclude='Temp' --exclude='Build' \
  --exclude='wechat-minigame' --exclude='Logs' --exclude='.git' \
  <PROJECT_ROOT>/ /tmp/c2_shots/
rm -f /tmp/c2_shots/Library/*-lock /tmp/c2_shots/Temp/UnityLockfile
```

3. 影子导出（首次编 WASM 可能十几分钟）：

```bash
/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
  -batchmode -nographics -quit \
  -buildTarget WeixinMiniGame \
  -projectPath /tmp/c2_shots \
  -executeMethod Liangshan.EditorTools.WxMiniGame.Export \
  -logFile /tmp/c2_wx.log
```

4. 成功后拷回 `<PROJECT_ROOT>/wechat-minigame/`。

5. 导出后必须上传 CDN（有脚本时）：

```bash
node tools/upload_cdn.mjs --dry-run
node tools/upload_cdn.mjs
```

同传两类：首包 `{md5}.webgl.data.unityweb.bin.txt`（缺则 404 起不来）与 `StreamingAssets`（缺则角色/场景缺失）。详见 `minigame-cdn-subpkg`。

6. **全自动上传微信版本（免私钥、全游戏通用、免手动点开发者工具）**：

通用零依赖脚本位于本技能 `scripts/upload_wx.mjs`（各工程也可放 `tools/upload_wx.mjs` + `tools/release_wx.mjs`）：
- **原理**：自动读取本机微信开发者工具服务端口文件 `~/Library/Application Support/微信开发者工具/<hash>/Default/.ide`（需用户在开发者工具一次性开启「设置 → 安全设置 → 服务端口」），直接调用官方 HTTP v2 接口 `GET http://127.0.0.1:<port>/v2/upload?project=<minigameDir>&version=<ver>&desc=<desc>`，**完全绕过 macOS Electron 版官方 `cli` 缺 `Contents/MacOS/node` 的打包缺陷**，且全机所有游戏共用、无需逐个游戏去公众平台下私钥或配 IP 白名单。
- **关键实证避坑（Electron v2.02.x）**：
  1. HTTP v2 的项目目录参数名是 **`project`**（不是 v1 的 `projectpath`，传错会报 `code 31 缺失参数 'project / appid'`）。
  2. Electron v2.02 存在官方缺陷：首次直接调 `/v2/upload` 时跳过了 `initElectronBackend`，导致报错 `winId is not found in _winIdAndProjectPathMap in electron mode`；脚本检测到该错误后自动先调一次 `/v2/preview?project=<dir>&qr-format=base64` 完成窗口映射预热，再重调 `/v2/upload` 即可 100% 上传成功。
  3. **GUI 常驻窗口 `fileUtils` / `WeappLocalData` 陈旧导致 `/wasmcode/` 静默漏打（`0.00 MB`，真机卡「初始化中」/报 `load wasm failed!`）**：当微信开发者工具已打开目标小游戏目录，外部 `rsync --delete` 替换 `wasmcode/<md5>.wasm.br` 后，即使调 `/v2/resetfileutils`，DevTools 仍可能只打进 `13B` 空 `game.js` 而把 `5~6 MB` `.wasm.br` 静默丢弃。`upload_wx.mjs` 现已内置 **上传前目录探针刷新 + Fail-Closed 分包体积对账 + 双重自愈重传**：① 上传前显式关闭 `ignoreUploadUnusedFiles/ignoreDevUnusedFiles` 并刷新 `wasmcode/` 权限/时间戳及目录探针；② 一旦检测到本地 `>= 256 KB` 的分包在 DevTools 实传中 `< 50%`，先尝试克隆至干净隔离暂存目录重传，若遇 DevTools 多窗口上限（`已经打开多个项目窗口了`）或仍缺失则自动 `/v2/close` 或复位重建索引后直接重传；二次对账仍缺失则直接熔断报错，彻底杜绝 0 MB 坏包上线。
  4. **Electron v2.02.2603302 `/v2/close` 静默不关窗导致多窗口积压撞上限（`已经打开多个项目窗口了，请先关闭一些后重试 (code 10)`）**：实测该版本 `/v2/close` 虽返回 HTTP 200 `{}` 但不会销毁 Electron 项目窗口，连续跨项目/临时目录上传约 15 次后必定撞多窗口上限（且目录已删除的 `.wt-*` 幽灵窗口更会令 `/v2/close` 报 `code 19`）。`upload_wx.mjs` 现已内置 **「用完即清」多窗口自愈与自动回收机制**：① 上传前自动清理陈旧 `/tmp/wx_clean_upload_*`；② `/v2/preview` 预热命中多窗口上限时，在确认 `~/.config/wechat-devtools-upload/locks/` 无其他工程并发发版锁前提下，自动调用官方 `GET /v2/quit` → 等待进程优雅退出 → `open -g -a /Applications/wechatwebdevtools.app` 后台静默重启（不抢焦点、保留登录态与服务端口）→ 恢复端口后自动续传；③ 每次上传完成后尝试 `/v2/close`，若使用临时目录上传或单 DevTools 进程累计窗口 `>= 4` / Renderer 进程 `>= 24`（且无 `--keep-open` 与其他并发锁），自动触发上述优雅复位保持工具轻量；也可随时手动执行 `node upload_wx.mjs --cleanup` 一键回收。
  5. **`/v2/upload` 在已开旧项目标签页下因 `rsync --delete` 替换目录卡死（3 分钟无响应）**：当 DevTools 长时间开着目标项目窗口且刚经历影子导出全量 `rsync --delete` 覆写 `minigame/` 时，即使 `/v2/islogin` 秒回 `{"login":true}`，`/v2/upload` 也可能因旧窗口文件监听 IPC 阻塞而无限挂起；此时先调用 `GET /v2/close?project=<encodedMinigameDir>` 释放旧项目句柄并间隔 1 秒再重新执行 `upload_wx.mjs`，通常 `~10–15s` 即可顺利完成上传。
  6. **内置自研字体项目须双处锁死 `PreloadWXFont = false`**：`WX-WASM-SDK-V2` 默认开启 `PreloadWXFont` 会在 macOS 微信开发者工具模拟器与部分基础库触发 `MiniProgramError: "不支持获取系统字体"` `unhandledRejection`；凡已自带子集 TTF/SDF 商业字体的项目，须在 `MiniGameConfig.asset` 与一键导出脚本中同步关闭 `PreloadWXFont`（导出后核验 `wx-game-kit/config.json` 中 `"preloadWXFont": false`），且运行时系统字体回退调用仅限 Android 真机执行。
- **内置防坑保险丝**：
  - **禁止把持久化影子目录放在 `/tmp/` + 导出后 `Resources/Art` 100% 完整性熔断自愈门禁（v1.6.4 新增，《刷宝大侠》v1.0.36–38 真实踩坑实证）**：macOS 定时清理 `/tmp` 中超 3 天未访问文件会静默删毁 `/tmp/*_wx_shadow/Library/Artifacts` 哈希缓存，导致团结引擎日志报 `Artifact Garbage Collection - Unregistered N artifacts that had missing hashed content file(s)` 却仍返回 exit 0、静默打出一半角色/武器/UI 缺失的残缺微信包。`release_minigame.mjs` 现已永久将影子根目录迁至 `~/Library/Caches/studio-minigame-shadows/<slug>_{wx,dy}_shadow`（同 APFS 卷秒级 CoW 克隆且不受 `/tmp` 清理影响），并在每次团结导出后自动扫描日志的 `missing hashed content file` 与 `Build Report` 逐文件比对 `Assets/Resources/Art/**/*.{png,jpg,jpeg}`——一旦缺任何 1 张图，自动清空影子 `Library` 纯净重导自愈，重导后仍缺失则 Fail-Closed 阻断 CDN 与微信上传。
  - **主分支独占发版 + 跨进程串行排队锁**：`release_wx.mjs` 默认拒绝在并行任务 worktree 或非主分支（`task/*`）直接发版（紧急分支联调需显式加 `--allow-branch-release`），并通过 `~/.config/wechat-devtools-upload/locks/<repo>.lock` 自动串行排队（死 PID / 超时锁自动回收），在获锁后再自增版本号，彻底消除并发发版撞版本号或踩踏影子工程。
  - **四端版本号单一真相源**：发版流水线（`release_wx.mjs`）导出前自动递增/同步 `ProjectSettings/ProjectSettings.asset` 的 `bundleVersion`，使构建进 WASM 的 `Application.version`、微信启动封面水印、游戏内 Loading/设置页（统一由 `Gp.PublishSdk.AppVersionInfo` 渲染）及微信后台上传版本号 100% 一致。
  - **影子工程本地 UPM 路径自动改写**：若工程 `Packages/manifest.json` 含相对 `file:..` 依赖（如 `com.gp.publish-sdk`），同步到 `/tmp/*` 影子目录后自动改写为绝对路径，避免影子 batchmode 找不到本地包。
  - 上传前强制解析 `game.js` 首包 URL 并校验 CDN 返回 HTTP 200，拦截忘传 CDN 的 404 坏包。

```bash
# 自检服务端口、登录态、包体与首包 CDN
node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/upload_wx.mjs" --project <导出目录> --check

# 用完即清：一键清理陈旧 /tmp/wx_clean_upload_* 并优雅复位微信开发者工具积压窗口
node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/upload_wx.mjs" --cleanup

# 【推荐·跨项目通用一条龙】四端版本号递增同步 → 影子导出微信（不关 GUI）→ 增量上传 CDN → 自动上传微信开发/体验版
node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/release_wx.mjs" \
  --project <工程根目录> \
  --desc "版本迭代说明" --preview

# 仅在品质已点亮绿灯（docs/release-greenlight.json）时触发自动发版（供 Dev 默认发布流调用）
node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/release_wx.mjs" \
  --project <工程根目录> \
  --require-greenlight \
  --desc "feat: 迭代说明"

# 推荐：先过 8 维全量完整性总门禁，全绿（0 P0）签发品质绿灯并一键自动出包传 CDN + 微信体验版
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-release-readiness-gate/scripts/audit_release_readiness.py" \
  --project <工程根目录> --ship --stamp-greenlight --desc "体验版提测"
```

## 7. 统一微信 + 抖音双端发版（默认只发微信体验版 · 抖音严格按需手动发起 · 共享 CDN）

工作室统一发版引擎支持 **微信（`wx`）+ 抖音（`dy`）一体化导出、共享 CDN 上传与无头自动上传**（`release_wx.mjs` 100% 向下兼容，内部直接复用 `release_minigame.mjs`）。

- **发版触发纪律（铁律）**：
  - **常规迭代默认只打包上传微信体验版（`--platform wx`）**，严禁默认顺手导出或上传抖音（禁止默认跑 `--platform all` / `--platform dy`）；
  - **抖音出包与上传严格按需触发**：待用户在微信体验版测通确认 OK、并**明确主动发起抖音发版指令**时，才执行 `--platform dy`（或按要求执行 `--platform all`）。

- **脚本清单（全游戏零硬编码复用，支持 Unity/团结 与 PixiJS/TS）**：
  1. `scripts/ensure_ttsdk.mjs`：自动从字节官方 API（`https://bgutools.bytedance.com/v2/ttsdk_version_list`）下载并缓存最新 stable 版 `com.bytedance.starksdk`（TTSDK）至 `~/.config/minigame-export/sdks/`，无需去官网找包或装 Tuanjie WebGL 模块（直接复用团结 1.10+ 已安装的 `MiniGame` / `WeixinMiniGameSupport` 编译引擎）。
  2. `scripts/upload_minigame.mjs`：**统一上传入口**——按导出目录 `project.config.json` 的 `appid` 前缀自动识别：
     - `wx*` 使用微信开发者工具官方 HTTP v2（`upload_wx.mjs`），按授权选择是否向 GameOS 版本中心上报。
     - `tt*` → 字节官方小游戏 CLI `tt-minigame-ide-cli`（`tmg`，无需打开抖音开发者工具 GUI，自动剔除本地代理环境变量规避 axios+代理 503 TLS 握手失败，支持 `--channel 1..24` 多测试通道），**上传后自动将版本号、测试二维码 PNG（Base64）、测试短链与通道号上报至 GameOS（`game-analysis`）版本中心 & GameOS 移动管理端（`babySaver` 幸运呱管理小程序，免手动存图/转发）**。
  3. `scripts/release_minigame.mjs`：**统一多端一条龙**（`--platform wx|dy|all`）：
     - 同源版本号递增同步 → 影子目录隔离导出（抖音影子自动剥离 `WX-WASM-SDK-V2`、`Wx` asmdef 引用并嵌入式挂载 `Packages/com.bytedance.ttsdk`，绝不污染微信工程也不关 GUI）→ **同一套共享 CDN 增量上传与 HTTP 200 校验**（首包按 MD5 文件名共存，大资源只传一份）→ `upload_minigame.mjs` 自动上传测试版并同步测试码到 GameOS 版本中心 & 幸运呱管理小程序。
  4. **严格人工可控闭环**：流水线只自动上传至 `trial_uploaded`（体验版/抖音测试版），绝不自动提审或发外网；后续「验收通过 → 提交抖音审核 → 撤回审核 → 全量/灰度发外网 → 一键回滚」均在 GameOS Web 或幸运呱管理小程序由负责人手动触发（引擎 1 AppSecret 直连 + 引擎 2 抖音第三方服务商 OpenAPI 双引擎就绪）。
- **抖音首次一次性登录（全机所有抖音 AppID 共用）**：
  ```bash
  env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy tmg login -m
  ```
- **统一发版命令**：
  ```bash
  # 抖音单端（支持 --channel 1..24 多测试通道并行）
  node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/release_minigame.mjs" \
    --project <工程根目录> --platform dy --desc "迭代说明"

  # 微信 + 抖音双端同步一条龙（共享版本号 + 共享一次 CDN 上传）
  node "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/release_minigame.mjs" \
    --project <工程根目录> --platform all --desc "双端同步发版"
  ```

## 8. 移动端免扫码直提微信审核与单手机发外网（腾讯官方 `@weadmin/minigame-helper`）

- **官方硬红线**：微信开放平台第三方平台不支持「小游戏」授权代码提审（权限集仅含 `173`）；`mp.weixin.qq.com` 二维码强制禁用相册选图/长按识别。严禁尝试绕过扫码安全校验。
- **合规全链路**：常开 Mac 安装腾讯官方 `@weadmin/minigame-helper@0.1.53+` 并扫码登录 **1 次**（加密持久化于 macOS Keychain `weixin-minigame-helper`，重启进程与电脑自动续用，同一微信号下全部工作室小游戏自动互通）。
- **零污染隔离与防串号**：为每款游戏在 `~/.config/luckygua-release-runner/wx-workspaces/<gameKey>` 维护精确锁定 `appid` 的独立 `project.config.json`（禁止直接复用缺配置的构建目录），手机端在管理小程序触发提审时按需拉起 → 校验 `get_app_info` AppID 严格一致 → 调 `submit_version_by_agent` **~2–4 秒零扫码直提微信审核** → 用完即停；配合 `install-launchagent.mjs` 开机自启与 20 分钟锚点保活。
- **发版与提审必发最新版铁律**：
  - 所有微信/抖音提审与发外网操作必须严格锁定最新目标版本号；多开发者草稿并存时必须按最新 SemVer / 上传时间排序，**严禁按页面或列表顺序盲选第 1 行**，严禁匹配包含多版本的外层容器（如微信 `.code_mod`）导致错提旧草稿，且找不到目标版本或按钮置灰时必须 Fail-Closed 拦截报错；
  - 每次提审/撤回/发布后必须重载官方后台强校验审核区/线上区版本号与目标最新版本号完全一致；微信 MP「撤回审核」位于审核区「详情」右侧 `.arrowBtn` 下拉菜单内。
- **过审后单手机上线**：审核通过后，在同一台手机直接打开微信官方 **「小程序助手 / 开发者助手」** 切换本游戏点发布即可免扫码发外网。
- 完整架构、前置参数与 `versionSubmitState` 避坑细则见：[references/wechat-mobile-zero-qr-release.md](references/wechat-mobile-zero-qr-release.md)。

## 不要做的事

- 不要对 GUI 编辑器发 `kill`。
- 不要因为编辑器开着就回复「导出未跑」。
- 不要自己修改 `WeappLocalData` 绕过开发者工具「服务端口」安全开关。
- 不要在本地多游戏工作室场景要求逐个游戏去公众平台维护 `private.<appid>.key`；统一走开发者工具官方 HTTP v2 服务端口即可。
- 包体超限只汇报，不当导出失败，也不降贴图。
- 开发者工具报错用 `wechat-devtools-logs`。
