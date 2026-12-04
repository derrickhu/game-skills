---
name: minigame-multiplatform-build
description: >-
  Build and package multi-platform minigames across WeChat, Douyin, TapTap,
  Kuaishou, and Huawei using isolated platform configs, compile-time flags,
  channel deltas (tt-before-wx, Douyin ads/share), and version-stamped zips. Use
  when running platform-specific builds, adding a new minigame channel, or
  packaging release zips.
---

# 小游戏多平台隔离构建与打包

适用于同时分发微信、抖音、TapTap、快手、华为等渠道的 TS/PixiJS 小游戏工程（参照 `xiaochu2`、`game2D_huahua` 的多端构建文档与 `package.json`）。

## 1. 标准目录隔离结构

```
<工程>/
├── platform/
│   ├── wechat/     # game.json, project.config.json
│   ├── douyin/
│   ├── taptap/
│   ├── kuaishou/
│   └── huawei/
├── build/          # 各端组装目录（开发者工具只打开这里）
└── scripts/
    ├── build-platform.mjs
    └── pack-taptap.mjs
```

## 2. 隔离原则

- **编译常量分流**：`VITE_PLATFORM=wechat|douyin|taptap|...` 编译期裁剪无关分支。
- **检测顺序**：运行时 **先 `tt` 再 `wx`**。
- **存档与广告位隔离**：独立前缀与广告单元，禁止交叉污染。
- **不把构建产物入库**：`build/`、`*.zip`、`.bundle*` 进 `.gitignore`。

渠道差异详见 [references/channel-deltas.md](references/channel-deltas.md)。

## 3. 各端标准出包与自检

1. **微信**：`npm run build` / `build:wechat` → 打开 `build/wechat/` 或约定目录 → `wechat-devtools-logs` 核对 boot。
2. **抖音**：`npm run build:douyin` → 打开 `build/douyin/` → 验登录、存档、激励视频（无 multiton）。
3. **TapTap**：`build:taptap` + `pack:taptap`（版本水印）→ 真机 3 局 → 见 `taptap-minigame-adapt`。
4. **团结多端**：微信导出走 `wechat-minigame-export`；不杀 GUI。

打包前后 CDN 预检见 `minigame-cdn-subpkg`。
