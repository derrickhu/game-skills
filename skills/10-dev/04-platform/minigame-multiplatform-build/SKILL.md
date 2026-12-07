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
│   ├── ThirdParty/DouyinSDK/   # 字节官方 TTSDK/BGDT 隔离存放（进 .gitignore，仅抖音影子构建时挂载）
│   ├── wechat-minigame/        # 微信导出产物（进 .gitignore）
│   └── douyin-minigame/        # 抖音导出产物（进 .gitignore）
└── scripts/
    ├── build-platform.mjs
    ├── release-unity-wx.mjs
    └── release-unity-dy.mjs    # 抖音影子工程隔离导出 + 专属 CDN + CLI 上传
```

## 2. 隔离原则

- **编译常量分流**：TS 走 `VITE_PLATFORM=wechat|douyin|taptap|...`；Unity 走 `DOUYIN_MINIGAME` 与 `UNITY_WEIXINMINIGAME / WECHAT_WASM_SDK` 严格互斥编译，且 CI/本地验证必须单独编出一份**零 `Wx.dll` 引用**的 `DOUYIN_MINIGAME` 程序集防交叉污染。
- **检测顺序**：运行时 **先 `tt` 再 `wx`**。
- **双 SDK 影子目录隔离（Unity/团结铁律）**：禁止在同一 Unity 根目录同时保留 `com.qq.weixin.minigame` 与字节 `TTSDK/BGDT`。微信导出走微信影子目录；抖音导出在独立影子目录自动剔除 `Packages/com.qq.weixin.minigame` 与 `Assets/WX-WASM-SDK-V2`，挂载 `ThirdParty/DouyinSDK`，切 `-buildTarget WebGL` 并注入 `DOUYIN_MINIGAME`，全程不关已打开的 GUI 编辑器。
- **存档、CDN 与广告位物理隔离**：独立前缀（如 `petTower_tt`）、独立 CDN 前缀（如 `unity_dy/` vs `unity_wx/`）、独立广告位，禁止交叉污染。
- **不把构建产物入库**：`build/`、`wechat-minigame/`、`douyin-minigame/`、`ThirdParty/DouyinSDK/`、`*.zip`、`.bundle*` 进 `.gitignore`。

渠道差异（含 Unity 抖音侧边栏强合规、添加桌面、原生音频、去微信游戏圈及 `tt-minigame-ide-cli` 管线）详见 [references/channel-deltas.md](references/channel-deltas.md)。

## 3. 各端标准出包与自检

1. **微信**：`npm run build:wechat` 或 `release-unity-wx.mjs` → `wechat-devtools-logs` 核对 boot；Unity 走 `wechat-minigame-export` 影子导出。
2. **抖音**：TS 走 `npm run build:douyin`；Unity 走 `release-unity-dy.mjs --check-env` 预检（`WebGLSupport` + 字节 `TTSDK/BGDT`）→ 影子导出 → 增量传专属 `unity_dy/` CDN 并回测 HTTP 200 → `tt-minigame-ide-cli` 预览/上传。
3. **TapTap**：`build:taptap` + `pack:taptap`（版本水印）→ 真机 3 局 → 见 `taptap-minigame-adapt`。
4. **团结多端**：绝不杀 GUI；所有渠道专属入口（如抖音右翼「侧边栏 + 桌面」置换「游戏圈」）须纳入双分辨率 GPU 审美审计。

打包前后 CDN 预检见 `minigame-cdn-subpkg`。
