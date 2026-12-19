---
name: game-qa-verification
description: >-
  Enforce verification-before-completion after any game code, asset, or config
  change: run project builds, TypeScript typecheck, Vitest/Unity tests,
  headless compile checks, and minigame simulator/log inspection, never
  claiming success without fresh command output. Use before reporting any game
  implementation task as complete.
---

# 游戏开发交付自检与验证闭环（Verification Before Completion）

对应红线 `rules/build-after-change.mdc` 与 `verification-before-completion` 铁律：**没有本轮刚刚执行并看到 exit code 0 的新鲜命令输出，严禁宣称「已完成 / 已修复 / 构建通过」**。

## 1. 按工程类型的必跑验证矩阵

| 工程类型 | 必跑命令 | 额外校验（按改动类型） |
|---|---|---|
| **PixiJS / TS 小游戏**（`xiaochu2`, `game2D_huahua`, `code_1` 等） | `npm run build` | 改公式/战斗/存档 → `npm test`；改类型/模块拆分 → `npm run typecheck` |
| **原生微信小程序**（`babySaver` 等 `compileType: "miniprogram"`） | `node "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-qa-verification/scripts/verify_wx_miniprogram.mjs" --project <工程>` | 必跑真实微信开发者工具模拟器验证（`boot_diag` 0 `onError` + 全 Tab 切换无 `wx://not-found`），由 `upload_wx.mjs` 自动 Fail-Closed 拦截 |
| **团结 / Unity 工程**（`code_2`, `code_3`, `game2D_cat` 等） | 团结无头编检查 `error CS`；需出包走 `wechat-minigame-export`（影子目录，绝不关 GUI） | 改战斗/数值 → 跑工程内 Tests 或仿真脚本 |
| **Python / Flask 工具**（`asset_manager`, `game_art_pipeline`, `dev-skill`） | 语法/CLI 检查 + 重载常驻服务 + 冒烟测试 | 涉及 UI → 浏览器实测交互与截图 |

## 2. 分引擎开发前防坑 & 交付前自测清单（按当前工程互斥读取）

除编译通过外，每次功能迭代**设计开工前**与**交付汇报前**必须按工程引擎对照执行对应清单：

- **PixiJS / TS 工程**：读 [references/self-check-pixi.md](references/self-check-pixi.md)（60 FPS 热循环零深拷贝/零每帧 `Graphics.clear()`、新场景大图离场回收、常驻主场景与高频弹窗保活防闪兜底、过场最小首屏集、全局 CDN 并发限流 ≤6、复用容器防 `_parentID` 空指针、CDN `--dry-run` 核对）。
- **原生微信小程序工程**：读 [references/self-check-wx-miniprogram.md](references/self-check-wx-miniprogram.md) 并执行 `scripts/verify_wx_miniprogram.mjs`（防 DevTools v2.02 Babel `enhance` 缺 `arrayWithHoles` 崩溃、`App.onLaunch` 禁无保护 `getApp()`、保留 `lazyCodeLoading: "requiredComponents"`、官方 `wcc`/`wcsc` 编译 + VDOM 沙箱 + 真实模拟器 `boot_diag` 0 `onError` 核查）。
- **团结 / Unity 工程**：读 [references/self-check-unity.md](references/self-check-unity.md)（变体图标与穿戴 ID 一致性、0 编译错与零 Missing Script、`Update` 零高频 GC、ASTC 4x4 与换局卸载、Unity MCP Play Mode + 双分辨率实机截图 6 项视觉红线、认证包名四处对齐）。
- **整包发微信体验版前总闸门**：在单次改动自检之外，准备提测微信体验版给负责人体验验证前，必须衔接 `game-release-readiness-gate` 跑通 8 维全量完整性门禁（基础底座 + BGM/SFX 声学 + 美术 + 4 层 UI 审美 + 玩法手感 + 性能 + 活服 + 包体 CDN），全绿（0 P0）后自动触发微信上传并交付《负责人体验版验收单》。

团结引擎编辑器有字、小游戏包缺字时，按 [实包字体验证](references/self-check-unity.md#实包内嵌字体复核) 比对每个字重的字形覆盖和导出内容。

## 3. 交付前五步门禁

```
- [ ] 1. 构建/编译在本轮最新改动之后重跑且 exit code 0（改动前跑的不算数）
- [ ] 2. 已按当前引擎走完 self-check-pixi.md 或 self-check-unity.md 的高风险项核查；核心逻辑已跑单测或实机/MCP 验证
- [ ] 3. 凡改动涉及核心 UI / HUD / 引导 / 商业化入口 / 关键局内视觉，已按 `rules/dev/feature-visual-qa-gate.mdc` 交付双分辨率（`9:16` + `19.5:9` 安全区）Before/After 视觉对比图、字形 0 缺字校验与缺陷闭环台账
- [ ] 4. 涉及发布包或增改远端资源时，已核对 CDN 增量同步（dry-run 新增/更新为 0）
- [ ] 5. 排查用的临时调试文件（脚本、/tmp 抽帧等）已清理，不留垃圾在工程内；验证全绿后按 `rules/core/git-sync-after-change.mdc` 洁净提交并推送远端
```

## 4. 汇报口径

- 明确写出本轮实际跑了哪些命令和关键输出，不得含糊说“应该没问题”。
- 涉及微信/多端出包时，同步汇报产物路径、包体大小、是否走 CDN 以及需上传 CDN 的目录。
- 若存在跳过的验证项（如纯阅读解释或项目无 build 脚本），明确说明跳过原因。
