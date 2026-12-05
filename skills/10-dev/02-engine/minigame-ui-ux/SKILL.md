---
name: minigame-ui-ux
description: >-
  Design, polish, and implement mobile minigame HUD, menus, and layouts across
  Unity uGUI and PixiJS: portrait safe areas, WeChat/Douyin capsule button
  avoidance, Width-First scaling, touch targets, visual hierarchy, 9-slice
  progress bars, Unity TMP Chinese SDF font baking, UI case analysis method, and
  event-driven HUD updates. Use when building or fixing game UI panels, HUD
  scaling, text alignment/overlap, ugly frames, TMP missing glyphs/pink shaders,
  or learning from reference game UIs.
---

# 小游戏 UI/UX 与安全区规范（uGUI & PixiJS 通用）

面向竖屏（为主）与横屏小游戏，先确认目标工程 UI 框架（团结/Unity 默认 **uGUI Canvas**；TS/Web 工程默认 **PixiJS Container/Layout**），不在未确认时混用 UI Toolkit 或 DOM 叠加。

## 1. 移动端与小游戏安全区

硬规则摘要：

- **顶栏双避让**：刘海/状态栏 + **右上角胶囊**（`getMenuButtonBoundingClientRect()`）。
- **胶囊全 0 不缓存**；`top = max(胶囊下沿, statusBar)`；居中标题贴 `top`；右边用 `menuRect.x`。
- **底部**：Home Indicator 垫高；主操作不贴底。
- **触控热区** ≥ 44×44pt；相邻防误触。

真机细则见 [references/safe-area-capsule.md](references/safe-area-capsule.md)。

## 2. 信息层级与事件驱动

- **一屏信息上限**：局内 HUD 只保留决策必需项，次级说明收进弹窗。
- **事件驱动刷新**：数值变化通过事件/脏标记更新，**严禁每帧重建 Text 或全量刷新布局**。
- **统一视觉组件**：星级、属性图标、通用弹窗底板、按钮按下缩放 `0.94` + 置灰态全工程复用。

## 3. 双引擎避坑与商业质感精修

- **Unity uGUI**：非交互装饰关 `Raycast Target`；动静分离 Canvas；商业漫画 UI 精修、防进度条畸形、字号底线与 **TMP 中文字体子集烘焙 / `UnloadAllFontFaces` / `AlwaysIncludedShaders` 防粉块** 见 [references/comic-ui-polish-and-tmp.md](references/comic-ui-polish-and-tmp.md)。
- **PixiJS**：TapTap 文字光栅遵守 `taptap-minigame-adapt`；弹窗打开时拦截底层指针穿透；可点对象显式 `hitArea`。点击/层级更多见 `pixijs-ts-minigame` 的 `wechat-harmony-runtime` 参考页。

## 4. 业界标准启动 Loading 界面（立项研发期必做）

- 所有进入外壳/Sprint 1 阶段的小游戏必须内置合规启动 Loading 屏（全屏主视觉 KV + 游戏名 Logo + CADPA 适龄提示徽章 + 动态进度条 + 国家新闻出版署标准 48 字《健康游戏忠告》 + 著作权人/版本号声明，绝不伪造版号），并预留 `00_loading_screen` 自动化定帧验收口；严禁拖到提审或出软著阶段才补。完整布局与生命周期规范见 [references/loading-screen-standard.md](references/loading-screen-standard.md)。

## 5. 参考 UI 拆解

从截图/竞品提炼可复用布局与配色时，按 [references/ui-case-method.md](references/ui-case-method.md) 执行（大面积 vs 点缀色、可模仿 vs 不能抄）。
