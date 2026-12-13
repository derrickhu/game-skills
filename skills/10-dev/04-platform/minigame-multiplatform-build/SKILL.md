---
name: minigame-multiplatform-build
description: >-
  Build and package multi-platform minigames across WeChat, Douyin, TapTap,
  Kuaishou, and Huawei using isolated platform configs, compile-time flags,
  channel deltas (tt-before-wx, Douyin ads/share), and version-stamped zips. Use
  when running platform-specific builds, adding a new minigame channel, or
  packaging release zips.
---

# 小游戏多平台隔离构建与打包（PixiJS/TS + Unity/团结）

适用于同时分发微信、抖音、TapTap、快手、华为等渠道的小游戏工程（涵盖 TS/PixiJS 与 Unity/团结 2022.3 LTS 双引擎）。

## 1. 标准目录隔离结构

```
<工程>/
├── platform/           # TS/PixiJS 多端静态配置
│   ├── wechat/         # game.json, project.config.json
│   ├── douyin/
│   ├── taptap/
│   ├── kuaishou/
│   └── huawei/
├── unity/
│   ├── wechat-minigame/        # 微信导出产物（进 .gitignore）
│   └── douyin-minigame/        # 抖音导出产物（进 .gitignore）
└── scripts/
    ├── build-platform.mjs
    ├── upload-unity-cdn.mjs    # 【铁律】全渠道唯一一套共享 CDN 上传脚本（扫描微信+抖音 MD5 首包 + 共享大图/StreamingAssets）
    └── release-unity-wx.mjs    # 或直调工作室统一 release_minigame.mjs --platform wx|dy|all
```

## 2. 隔离原则

- **编译常量分流**：TS 走 `VITE_PLATFORM=wechat|douyin|taptap|...`；Unity 走 `DOUYIN_MINIGAME` 与 `UNITY_WEIXINMINIGAME / WECHAT_WASM_SDK` 严格互斥编译，且 CI/本地验证必须单独编出一份**零 `Wx.dll` 引用**的 `DOUYIN_MINIGAME` 程序集防交叉污染。
- **检测顺序**：运行时 **先 `tt` 再 `wx`**。
- **双 SDK 影子目录隔离（Unity/团结铁律）**：禁止在同一 Unity 根目录同时保留 `com.qq.weixin.minigame` 与字节 `TTSDK`。微信导出走微信影子目录；抖音导出由工作室统一 `release_minigame.mjs --platform dy` 在独立影子目录自动剥离 `Packages/com.qq.weixin.minigame` 与 `Assets/WX-WASM-SDK-V2`，自动经 `ensure_ttsdk.mjs` 嵌入式挂载官方字节包至 `Packages/com.bytedance.ttsdk`（规避团结 2022.3 对 `com.bytedance.starksdk` 包名的屏蔽），复用团结内置 `MiniGame`（`-buildTarget WeixinMiniGame` + `DOUYIN_MINIGAME` 宏，**无需额外装 WebGLSupport**），全程不关已打开的 GUI 编辑器。
- **存档与广告位严格按渠道隔离，但 CDN 全局强制唯一一套（铁律）**：
  - 存档命名空间（如 `petTower` vs `petTower_tt`）、AppID 与广告位按渠道严格隔离，禁止交叉污染；
  - **CDN 托管的是与游戏绑定的图片/立绘/音频/AssetBundle 与带内容 MD5 哈希的首包，一款游戏全渠道只允许一套统一 CDN 上传脚本 + 一套共享 CDN 根路径**，严禁按渠道拆分 `upload-unity-wx-cdn.mjs` / `upload-unity-dy-cdn.mjs` 或拆多份重复目录（如 `unity_wx/` vs `unity_dy/`）；存量项目如发现已拆分，**必须当场合并收口为同一套统一 CDN 脚本与同一 CDN 根路径**。
- **不把构建产物入库**：`build/`、`wechat-minigame/`、`douyin-minigame/`、`ThirdParty/DouyinSDK/`、`*.zip`、`.bundle*` 进 `.gitignore`。

渠道差异（含 Unity 抖音侧边栏强合规、添加桌面、原生音频、去微信游戏圈及 `tt-minigame-ide-cli` 管线）详见 [references/channel-deltas.md](references/channel-deltas.md)。

## 3. 各端标准出包与自检

1. **微信 / 抖音统一出包（默认只发微信，抖音严格按需手动发起）**：
   - **日常迭代与灰度验收默认仅执行 `--platform wx`**（微信体验版一条龙：同源版本号 → 影子导出不关 GUI → 唯一共享 CDN 增量上传 HTTP 200 → 微信 HTTP v2 上传），**严禁默认顺带导出/上传抖音**；本地秒级 `DOUYIN_MINIGAME` 编译与 `.jslib` 静态校验照常保留在 `npm run build` 中防回归；
   - **仅当微信测通确认 OK 且用户明确主动要求发抖音时**，再执行 `release_minigame.mjs --platform dy`（或明确要求双端时 `--platform all`），走完 4 层真机等价门禁 → 抖音影子隔离导出 → 同一套共享 CDN 增量上传 HTTP 200 → `tmg` 无头直传并上报测试码至 GameOS 版本中心与幸运呱管理小程序；TS/PixiJS 同理按需走 `npm run build:wechat` / `build:douyin` + 同一套共享 CDN + `upload_minigame.mjs`。
3. **TapTap**：`build:taptap` + `pack:taptap`（版本水印）→ 真机 3 局 → 见 `taptap-minigame-adapt`。
4. **团结多端**：绝不杀 GUI；所有渠道专属入口（如抖音右翼「侧边栏 + 桌面」置换「游戏圈」）须纳入双分辨率 GPU 审美审计。

打包前后 CDN 预检见 `minigame-cdn-subpkg`。
