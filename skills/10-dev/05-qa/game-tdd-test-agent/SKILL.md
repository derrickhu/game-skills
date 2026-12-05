---
name: game-tdd-test-agent
description: >-
  Industry-top 4-layer TDD-driven autonomous game testing -> root-cause ledger ->
  aesthetic & player-UX optimization -> single Before/After closure report pipeline
  for Unity/Tuanjie projects. Covers L1 geometry/font/9-slice/LRU/safe-area gates,
  L2 semantic focal-art occlusion, real-screenshot pixel WCAG contrast, art-bible
  palette/stage contrast, orphan line/punctuation wrap, tall-screen dead-space &
  debug-UI leak checks, L3 live combat/gacha action & 0.35s motion-vitality delta,
  and L4 6-dimension player-perspective UX critic & constructive polish proposals.
  Use when building a self-closing Test Agent loop, auditing UI/UX aesthetics and
  playability, fixing naked-eye visual or combat UX defects via TDD, or onboarding
  com.studio.test-harness into any Unity game.
---

# Game TDD Test Agent v2.2（业界顶配 4 层玩家体验、纸娃娃一致性与引导闭环管线）

把游戏质量保障从「仅抓按钮重叠/溢出」升级为 **4 层业界顶配体验闭环（L1 工程几何与跨容器文字防撞底线 → L2 审美遮挡、实拍像素 WCAG 对比度、角色纸娃娃帽子/头盔像素贴合与穿模校验 → L3 动态实战、0.35s 动画活力、引导点击穿透闭环与启动单封面洁净度 → L4 玩家视角 6 维体验评审与建设性提质）**。复用零生产包体污染 UPM 底座 `com.studio.test-harness`（v2.2.0，兼容 `.asmdef` 与 `Assembly-CSharp` 双工程形态），Agent 内部自闭环迭代至技术与体验双绿灯，**仅向用户交付一份整合 Before/After 实机对比图与 4× 纸娃娃局部特写拼图的结案报告**。

## 适用边界

- **做什么**：
  - 给任意 Unity / Tuanjie 2022.3+ 游戏一键接入 `com.studio.test-harness`（`defineConstraints: ["STUDIO_TEST_HARNESS"]` + `autoReferenced: true`，正式包/微信包 **0 字节侵入**）；
  - 通过独立影子工程构建无水印 macOS Audit Player，双分辨率实机巡检全部静态界面 + 关键动态实战态（默认 `std_9x16` 720×1280 + `tall_195_wx` 585×1266 含微信胶囊与底栏安全区模拟）；
  - 自动执行 **42 项 L1+L2+L3 确定性硬校验**（含跨容器文字撞前景控件 `CROSS_CONTAINER_TEXT_COLLISION`、卡片上下文字压线 `TEXT_VERTICAL_GAP_CRAMPED`、全阶角色纸娃娃贴合/浮空/前悬/马尾穿模/白边杂点像素校验 + 4× 局部特写拼图 `rig_closeup_*.png`、引导点击穿透落点与空内容面板拦截 `EMPTY_CONTENT_PANEL` / `VerifyFlowContract`、启动单封面洁净度校验 `BOOT_UNITY_SPLASH_ENABLED` / `BOOT_MONITOR_MODAL_ENABLED` / `BOOT_UNITY_LOGO_VISIBLE` / `BOOT_PRELOAD_COVER_MISMATCH`、实拍 WCAG 2.1 对比度、二进制 TTF `cmap` 缺字、0.35s 战斗舞台动画活力双帧差值、全面屏构图空洞、正式态 GM 泄露）；
  - 执行 **L3 动态交互实战剧本**（战斗/Boss 机制/技能就绪/气泡交互/装备对比/十连抽结算），同时输出每屏 `0-100` 综合审美遥测分；
  - 执行 **L4 玩家视角 6 维体验与美学评审**（满分 30 分，门禁 `--ux-review <json> --min-ux-score 24` 且单项不低于 3.0），不仅修 Bug，更站在真人玩家角度主动提出并落地把 70 分变 95 分的建设性优化方案。
- **不做什么**：
  - 不替代 `game-qa-verification` 的最终多目标编译/NUnit 单测/微信导包验收（结案前必须叠加执行）；
  - 不替代纯数值模型平衡验证（归 `game-balance-economy`）或底层的闪退根因排错（归 `systematic-debugging`）。

## 一、一键接入任意 Unity 工程

```bash
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-tdd-test-agent/scripts/install_test_harness.py" \
  --unity-project "<工程路径或工程/unity>" \
  --project-name "<游戏简称>"
```

接入后在自动生成的 `<Project>AuditDriver.cs` 中实现 `IAestheticAuditDriver`（声明 `DesignWidth/DesignHeight` 与 `ArtStyleProfile` 画风基线；同时 100% 向下兼容 v1.0 `IGameAuditDriver`），注册两类场景：
1. **静态全覆盖**：主界面（FTUE 首屏/中后期）、编队/装备、养成/武学/剑灵、商店/活动、玩法入口、全部高频弹窗与设置页；
2. **L3 动态实战剧本（必填）**：标注 `IsGameplayStage = true`、`CheckMotionVitality = true`（测 0.35s 真实动画活力与舞台反差）与 `IsFtueStart = true`（测首屏红点节制），至少覆盖普通战斗、高挑/机制 Boss 战、双卡装备对比或抽卡揭晓屏。

## 二、4 层测试 Agent 体系（42 项硬校验 + 纸娃娃 4× 特写 + 引导穿透契约 + L4 体验门禁）

| 层级 | 核心规则 / 能力 | 拦截的典型痛点 |
|---|---|---|
| **L1 基础工程底线（19 项）** | `CONSOLE_ERROR` / `MISSING_SPRITE` / `MISSING_GLYPH`（二进制 TTF `cmap`） / `TEXT_TRUNCATED` / `TEXT_OVERFLOW` / `TEXT_CLIPPED_EMPTY` / `OUT_OF_PHONE_BOUNDS` / `SCROLL_OVERFLOW_X` / `CAPSULE_OCCLUSION` / `BOTTOM_SAFE_INTRUSION` / `TALL_SCREEN_TOP_VOID` / `BUTTON_OVERLAP` / `TEXT_OVERLAP` / `CROSS_CONTAINER_TEXT_COLLISION` / `BUTTON_BLOCKED` / `BUTTON_NO_RAYCAST` / `IMAGE_DISTORTED` / `TOUCH_TARGET_SMALL` / `EMPTY_CONTENT_PANEL` | 白块（LRU 自驱逐）、微信子集缺字豆腐块、跨容器战力横幅/魂晶数字/词缀撞压其他控件、按钮互叠/遮挡死、9-Slice 拉糊、胶囊与底栏安全区侵入、打开空白壳体面板 |
| **L2 审美遮挡、像素对比与纸娃娃一致性（16 项）** | `FOCAL_ART_OCCLUDED` / `DECOR_ART_COLLISION` / `SIBLING_ELEMENT_COLLISION` / `TEXT_VERTICAL_GAP_CRAMPED` / `TEXT_LOW_CONTRAST`（实拍 WCAG 2.1 + 描边验算） / `ORPHAN_LINE_WRAP` / `DEAD_SPACE_IMBALANCE` / `DEAD_VOID_BAND` / `STAGE_FLAT_CONTRAST` / `PALETTE_STYLE_DRIFT` / `TEXT_TOO_SMALL` / `TEXT_CRAMPED_PADDING` / `PLACEHOLDER_PRIMITIVE_LEAK` / `TYPOGRAPHY_FRAGMENTATION` / **`RIG_PART_DETACHED` / `RIG_PART_OVERHANG_GAP` / `RIG_HAIR_CLIPPING_HELMET` / `RIG_SPRITE_WHITE_ARTIFACT`**（+ 自动生成 `rig_closeup_*.png` 4× 特写拼图） | 血条压怪、装备槽 `+N` 与图标微碰撞、满词缀上下文字压线、低对比泛白字、**帽子浮空未戴头上 / 斗笠帽绳悬空 / 全包战盔马尾穿模 / 贴图残丝白块杂点** |
| **L3 动态实战、引导穿透闭环与启动洁净（7 项+剧本）** | `STAGE_FROZEN_ANIMATION`（0.35s 双帧像素差值） / `RED_DOT_SPAM` / `BUTTON_NO_FEEDBACK` / `DEBUG_UI_LEAK` / **`VerifyFlowContract`（真实点击引导入口断言目标子页签、可操作按钮与界面内连续引导）** / **`BOOT_UNITY_SPLASH_ENABLED` / `BOOT_MONITOR_MODAL_ENABLED` / `BOOT_UNITY_LOGO_VISIBLE` / `BOOT_PRELOAD_COVER_MISMATCH`** | 怪物僵直、**出现指引但点进去落错子页签/无操作按钮/引导消失**、启动前闪现杂乱战斗封面或弹出 Unity 闪屏/Logo/监控弹窗、正式态 GM 泄露 |
| **L4 玩家视角 6 维评审** | 详见 [`references/ux-critic-rubric.md`](references/ux-critic-rubric.md)，通过 `--gate aesthetic --ux-review <json> --min-ux-score 25` 纳入硬门禁 | 矛盾文案、缺敌人攻击意图、空榜裸露无引导、整体画风与情绪价值短板 |

## 三、自闭环 TDD 执行协议（5 步闭环，只交 1 份报告）

```
- [ ] Step 1 (RED Baseline): 跑初轮巡检 `--gate none`，保存全量基线至 `/tmp/<slug>_audit_before`
- [ ] Step 2 (Ledger + Player UX Audit): 读 `issue_ledger.json` 并用 `read_file` 审视全部总览拼图与核心页面，建立「技术根因 + 玩家建设性优化单（P0/P1/P2）」
- [ ] Step 3 (Root-Cause & UX Upgrade): 按根因一次性清剿技术/审美缺陷 + 落地玩家视角高价值体验升级
- [ ] Step 4 (Loop / Circuit Breaker): 执行 `node <runner> --gate aesthetic --baseline /tmp/<slug>_audit_before --ux-review <ux.json> --min-ux-score 25`；非 0 则按新账本继续修复（最多 3 轮熔断）
- [ ] Step 5 (Visual Spot-Check & Single Report): 门禁全绿后用 `read_file` 复核关键 `before_after/diff_*.png`，跑工程全量编译单测与微信导包，最终仅向用户交付一份含 6 维体验评分对比 + 建设性清单 + Before/After 实机对比图的结案报告
```

## 四、独立评估器铁律

1. **严禁为变绿放宽校验器**：只在业务 UI/资源中修复；仅当明确发现评估器规则边界偏差（如空心外框 `InnerRim`、灰态波次圆点 `Dot_0..4` 误算红点、直挂 `PhoneRoot` 的全屏弹窗作用域）时才允许精准校准，并在报告中透明披露。
2. **禁止开发水印、绝不杀 GUI、强制后台运行**：独立影子工程 + `BuildOptions.None` + `Application.runInBackground = true` + 单档 `120s` 超时熔断。
3. **新增 `.cs` 时防影子缓存过期**：若同步期间工程新增/删除 `.cs` 且无 `.meta`，先清理影子目录 `Library/Bee` 与 `Library/ScriptAssemblies`；根级 Unity 工程与 `unity/` 子目录工程均自动识别。

## 五、双项目实战基准与验证标准（`battle-tested`：累计 142 屏实证）

- **`xiaochu2`（Unity 重构版 · 50 屏：25 场景 × 双分辨率含 5 项动态实战态）**：
  - 基线（v1.0 曾误报全绿）被 L2/L3 精准拦出 **19 P0 + 51 P1**（血条名匾压怪、`battle_combat_action` 破防角标溢出、长屏 437–531px 构图空洞、昵称孤儿换行、19 处实拍 WCAG 低对比文本）；
  - 闭环修复后清零至 **50/50 屏 0 P0 / 0 P1 / 0 P2 / 0 Console Err**，6 维玩家体验评分由 **18.0 → 28.3 / 30（+10.3）**，29/29 工程验收全绿。
- **`code_4`（《刷宝大侠》 · v2.2 全量 92 屏：46 场景 × 双分辨率，100% 覆盖启动页、T1–T5 全阶头盔纸娃娃、满词缀/套装压力对比、武学引导点击穿透闭环与全子页签/二级弹窗）**：
  - v2.1 旧 22 场景曾放过真机痛点；升级 v2.2 后首轮 RED 基线一次精准拦出 **72 项根因（143 P0 + 135 P1 + 5 P2，均分 77.7）**：含 Unity 闪屏/监控弹窗/Unity Logo 与杂乱战斗封面 `background.jpg`、T2/T4/T5 头盔贴图残丝杂点与全包战盔马尾穿模、T3 斗笠偏高悬空、`tall_195_wx` 战力飙升横幅压盖关卡波次点、双卡满词缀压盖自动分解行、12 装备槽 `+N` 压图标与 `Slot_Charm` 缩放越界、魂晶数字压球、未覆盖的武学符文页签文本溢出与灵阵共鸣低对比、以及武学引导点进落入心法页签且界面内引导消失；
  - 全量根因闭环修复后清零至 **92/92 屏 0 P0 / 0 P1 / 0 Console Err（综合审美均分 100.0，最低分 98.0）**，45/45 EditMode 单测与 11/11 统一底座严审全绿。
