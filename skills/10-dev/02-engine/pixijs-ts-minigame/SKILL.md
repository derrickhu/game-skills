---
name: pixijs-ts-minigame
description: >-
  Develop, refactor, test, and build PixiJS + TypeScript + Vite minigame
  projects (such as xiaochu2, game2D_huahua, code_1, caizhu-rosa,
  jiancai-rosa, srpg-rosa). Use when writing PixiJS scenes/UI/battle code,
  WeChat/HarmonyOS runtime fixes, tutorial overlays, module decoupling,
  TypeScript types, or Vite/Vitest builds.
---

# PixiJS + TypeScript + Vite 小游戏开发规范

适用于 `xiaochu2`、`game2D_huahua`、`code_1`、`caizhu-rosa`、`jiancai-rosa`、`game2D_duanju`、`hot-pot`、`srpg-rosa` 等基于 TypeScript + Vite + PixiJS（含 `@pixi/unsafe-eval`）的多端小游戏工程。

## 1. 架构分层与职责解耦

- **职责分离**：视图渲染（`src/scenes/`、`src/ui/`）、输入与平台适配（`src/core/PlatformService.ts`）、纯数值与配置（`src/balance/`）、战斗逻辑与存档分开维护，不把所有状态塞进巨型 Scene。
- **体量信号（非机械红线）**：单文件 ~400 行、单函数 ~80 行、实例字段 >15 个时审视是否存在多职责；拆分必须落在语义职责边界上（如 `BattleHud`、`BattleFx`），**严禁**按行数机械切成 `Part1/Part2` 或用 `@ts-nocheck` / `any` 换取拆分。
- **纯数据表豁免**：`src/balance/*` 保持纯数据与纯工厂，无复杂状态逻辑时可在文件头标 `// @size-exempt`。
- **小游戏宿主兼容**：
  - 必须通过 `@pixi/unsafe-eval` 避开微信/TapTap 禁止 `eval`/`new Function` 的限制；patch 在 `new PIXI.Application()` 之前。
  - 平台分支走编译常量 `VITE_PLATFORM` 与 `PlatformService`；检测顺序**先 `tt` 再 `wx`**。
  - polyfill 挂 `globalThis`，不要只挂 `GameGlobal`。

## 2. 渲染与生命周期避坑

- 所有 `Container` / `Sprite` / `Text` 销毁时显式清理监听与纹理引用。
- 避免每帧新建 `PIXI.Text` 或高频改文本样式；倒计时/血量优先节流或位图缓存。
- 禁止 `PIXI.Texture.from(path)`；统一 `gameTexture` + `isTextureReady` 后再挂可见 Sprite。
- TapTap Android 遵守 `taptap-minigame-adapt`（`render()` try/catch、单块文字光栅、不覆写宿主 `Image.onload` setter）。

## 3. 微信 / 鸿蒙真机与新手指引（按需深读）

涉及真机黑屏、点不了、Loading 卡住、鸿蒙开屏、unsafe-eval、CDN 并发时，先读：

- [references/wechat-harmony-runtime.md](references/wechat-harmony-runtime.md) — 启动补丁、鸿蒙 9 条、点击/贴图/Loading
- [references/tutorial-architecture.md](references/tutorial-architecture.md) — Tutorial 三件套 + 账号级完成态
- [references/pitfalls.md](references/pitfalls.md) — 主题化踩坑速查

存档双槽与云同步、统一登录、GameOS 埋点、旁路远程 GM/认领码、微信隐私门/剪贴板、多激励广告位、启动转发与一键基础底座体检（`audit_base_kit.py --strict`）**只能通过统一包 `@gp/publish-sdk` 接入（严禁手写或拷贝）**，按 `minigame-save-liveops` 及 `rules/dev/minigame-base-kit-mandatory.mdc` 执行。安全区与胶囊细则见 `minigame-ui-ux`。

## 4. 新开 Pixi 小游戏检查清单（摘要）

- [ ] `game.js`：空 `Intl`、onError、adapter → bundle、多路补踢 boot
- [ ] unsafe-eval patch 在 Application 之前；构建剥 `systemCheck` 用 `[$\w]+`；微信关 `autoDensity`
- [ ] WebGL1 + stencil；覆盖 `mapPositionToPoint`；显式 `hitArea`
- [ ] 首帧 render 后挂 `showShareMenu` + 分享回调；分享图随包
- [ ] Loading：单图超时；CDN 并发约 4；战斗大图后台补
- [ ] 新手：账号级完成态；清缓存不重走
- [ ] GM 只挂 `devtools`；微信多广告位 `multiton: true`

## 5. 改后必验闭环（对齐 `rules/build-after-change.mdc`）

```bash
npm run build        # 必跑
npm run typecheck    # 涉及类型、接口或模块拆分时必跑
npm test             # 涉及公式、存档、战斗或消除逻辑时必跑
```

微信端异常立刻用 `wechat-devtools-logs` 读本机诊断日志。
