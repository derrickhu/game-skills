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

涉及整屏风格、参考选择、配色与视觉评审，先用 `game-art-direction` 确认项目样板和本次改动边界。本技能负责把选择落实到组件与交互。以下引用的案例含旧项目硬性措辞，其造型、数值和布局只适用于对应情境。

## 1. 移动端与小游戏安全区

硬规则摘要：

- **顶栏双避让**：刘海/状态栏 + **右上角胶囊**（`getMenuButtonBoundingClientRect()`）。
- **胶囊全 0 不缓存**；`top = max(胶囊下沿, statusBar)`；居中标题贴 `top`；右边用 `menuRect.x`。
- **底部**：Home Indicator 垫高；主操作不贴底。
- **真实热区**按目标平台、设备可用区和项目要求核对。注明设计坐标到逻辑尺寸的缩放，实测边缘、相邻目标和手指遮挡。图案与可触范围分别检查，细长贴图等比缩放后可能难以辨识。
- **动态布局**用最长文本、极值、最大动作倍率和窄屏复核。战斗血条看数字留白、残血状态与阵营区分。飘字按峰值宽度夹紧到安全边，必要时避让主体。

真机细则见 [references/safe-area-capsule.md](references/safe-area-capsule.md)。

## 2. 信息与操作

- 根据这一刻的任务排优先级。有明确优先级时突出主操作，等价选项便于公平比较。让奖励的到账状态、可选成本和退出路径可读，广告图标与说明在真实背景上核对。
- 对齐中文、图标和数字的可见中心，核验长文案、换行、低清与缺字。测量实际字形高度和邻近对比。层级、留白和必要的说明优先于机械删字、增加边框或固定字号。
- 图标、按下、选中、禁用、等待和取消沿用项目语言。检查热区与反馈对应、弹窗拦截和关闭后焦点。首页、局内和结算允许不同密度。
- **事件驱动刷新**：数值变化通过事件/脏标记更新，**严禁每帧重建 Text 或全量刷新布局**（倒计时弹窗须原地更新文本，禁 0.75s 整窗销毁重建导致丢点击）。

## 3. 双引擎实现与复核

- 可见控件按[工作室 UI 贴图规范](references/zero-procedural-ui-art-standard.md)执行。程序图形只用于规范允许的范围。
- 选择切片或手绘素材取决于样板与伸缩要求。先用一个常态和一个极端尺寸验证边角、字效、透明边缘与按下反馈。装饰不应遮住内容。
- **Unity uGUI**：非交互装饰关 `Raycast Target`；动静分离 Canvas；商业漫画 UI 精修、**同心 `Sliced Mask + 4×4 SolidWhite Filled` 进度条防变形铁律**、**「去厚重」纯平面哑光手绘 2D UI 与清透异形顶饰 / 2× Retina (`PPU=200`) 半调品质卡体系（§5）**、字号底线与 **TMP `2048×2048` 高清 SDF 烘焙（禁粗体 TTF 叠 `FontStyles.Bold` 双重加粗） / `UnloadAllFontFaces` / `AlwaysIncludedShaders` 防粉块** 见 [references/comic-ui-polish-and-tmp.md](references/comic-ui-polish-and-tmp.md)。
- **PixiJS**：TapTap 文字光栅遵守 `taptap-minigame-adapt`；弹窗打开时拦截底层指针穿透；可点对象显式 `hitArea`。点击/层级更多见 `pixijs-ts-minigame` 的 `wechat-harmony-runtime` 参考页。

## 4. 启动 Loading 页

- 从外壳阶段到旧游改造，按 [启动页规范](references/loading-screen-standard.md) 统一信息、准确性和验收。核对名称、官方适龄标识、真实进度、完整健康游戏忠告、著作权人与当次版本，按平台和实际授权补充资质。
- 每个游戏单独设计主视觉、游戏名题字、字体字效、进度表现与入场交接。先选该游戏内的人物、道具或玩法作依据，做带真实文字的整屏样稿，再拆资源。套件保留为选项，不强制统一皮肤。
- 首帧、中段、完成和切场都要看实拍，核对胶囊与手势区、可读性、进度单调性和资源失败时的表现。微信启动页另查原生首包下载时的实拍，单靠引擎接管后的画面无法验证。用真实游戏画面复核主角比例、手臂遮挡和道具接触。

## 5. 按任务查案例

- 参考拆解走 [ui-case-method](references/ui-case-method.md)。重点比较相同职责的画面，按原展示比例复查。
- 大厅与战斗分区、多榜、展示台、引导、个人中心、按钮、字效及切片见[原项目手法索引](references/historical-layout-examples.md)。只有项目确有对应需求时才读相关段落。直接开局的小游戏不必增加大厅，已有统一可用的组件不必为套用案例重做。
