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

## 4. 业界顶尖启动 Loading 界面与团队可复用套件（立项研发期必做）

- 所有进入外壳/Sprint 1/线上重构阶段的小游戏必须按 [references/loading-screen-standard.md](references/loading-screen-standard.md)（v2.0 标杆标准）落地启动 Loading 屏，**严禁手写代码绘制粗糙适龄方块或生硬半透黑底盒**。
- **直接复用本技能套件 `assets/loading/`**（官方 T/CADPA 1—2021 绿 `8+` / 蓝 `12+` / 黄 `16+` 徽章、雕塑进度条槽、光泽填充与流光星芒、无缝大气暗场底板、忠告菱纹饰线），通过项目 `loading-cover.json` + `scripts/compose_loading_cover.py` 一键合成 `1080×1920` 统一底图、同步微信 `game.js` 精确槽位坐标，并输出 `9:16 / 19.5:9 / 21:9` 三屏安全区验收图。
- **合规资质「有多少加多少，无则自动隐藏，严禁伪造」**：必含 48 字《健康游戏忠告》、著作权人与动态版本号 `vX.Y.Z`；按真实持证情况完整呈现软著登记号、软著版本、证书号、小程序/ICP 备案号、版号信息与 IP 正版授权声明；并预留 `SetProgressForInspect` 自动化定帧验收口。
- 如需新增主题套件（如科幻/暗黑），统一在 `scripts/render_loading_kit.py` 扩展矢量模板并重新生成入库，供全工作室项目复用。

## 5. 参考 UI 拆解

从截图/竞品提炼可复用布局与配色时，按 [references/ui-case-method.md](references/ui-case-method.md) 执行（大面积 vs 点缀色、可模仿 vs 不能抄）。
