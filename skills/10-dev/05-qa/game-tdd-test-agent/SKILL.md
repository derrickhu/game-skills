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

# Game TDD Test Agent v2.5（业界顶配 4 层玩家体验、空间路径接地/全阵护盾零割裂/去贴纸全身材质审美否决权与骨骼质检闭环管线）

把游戏质量保障从「仅抓按钮重叠/溢出」升级为 **4 层业界顶配体验闭环（L1 工程几何、人体工学触控下限与跨容器文字防撞底线 → L2 审美遮挡、实拍像素 WCAG 对比度、文字与框体留白协调、去 AI 说教文案、空间锚定/全阵护盾零割裂、纸娃娃与多部件骨骼零缺口校验 → L3 动态实战、攻击峰帧实拍、0.35s 动画活力、引导穿透闭环与启动单封面洁净度 → L4 玩家视角 6/8 维硬核审美评审与「三大一票否决红线」）**。复用零生产包体污染 UPM 底座 `com.studio.test-harness`（v2.4.0+，兼容 `.asmdef` 与 `Assembly-CSharp` 双工程形态），Agent 内部自闭环迭代至技术与体验双绿灯，**仅向用户交付一份整合 Before/After 实机对比图与局部特写拼图的结案报告**。

### 判定范围

已有工程测试、可访问性和发布门禁照常执行。下列项目专用检查仅对具备相应机制、画面意图和基准的工程适用。刻意的遮挡、平面剪影或不同的护盾表现先核对设计契约。记录可观察的损失、复现条件和版本，无对应机制就写不适用。脚本分数只代表已检查的字段。风格是否成立、创意取舍和跨页一致性另按 `game-art-direction` 同尺寸看图，未看图写未验证。不能拿喜好充当故障，也不能用平均分覆盖真实阻断。

> **v2.5 审美防盲强制升级（严禁技术分 100.0 掩盖肉眼硬伤！）**：
> 几何校验全绿仅代表「没有 UI 穿模和报错」，绝不等于「画面高级、空间准确」。每轮巡检对以下三大肉眼体验红线拥有 **L2/L4 一票否决权（任一命中即判 FAIL，对应维度评分强制 ≤ 2.0，必须本轮根治）**：
> 1. **地图路径接地门禁（`MAP_PATH_OFF_ROAD`）**：凡更换或更新章节/大地图背景图，必须在更换当轮叠图采样新底图道路中心线，并在 `std_9x16` 与 `tall_195_wx` 双分辨率实拍截图肉眼确认 **100% 关卡节点精准踩在手绘阶梯/道路正中**（严禁浮于水面、灌木、悬崖或云海）；
> 2. **群体护盾/结界零割裂门禁（`BARRIER_SLICES_ALLY`）**：凡存在全队/范围护盾，必须实拍确认**所有被保护单位（含后排角色耳尖、羽翼、武器与足底）100% 完整落于护盾光壁之内**，任何亮色盾边切穿后排角色即属 P0 否决；
> 3. **去廉价贴纸全身材质状态门禁（`CHEAP_STICKER_STATUS_VFX`）**：凡灼烧、破防、中毒、眩晕、狂暴或战意增益出现在国风/厚涂/二次元角色上，**严禁仅在未变色角色表面硬贴扁平卡通贴纸（如 3 团 emoji 火苗 🔥、黑边冷汗、青筋 💢 或笨重双箭头）**——必须实拍核验 **全身 Shader 材质融变（通体灼烧/盔甲裂纹/轮廓战意光）+ 手绘光学体积层 + 物理骨骼联动**（详见 [`game-vfx-pipeline`](../../03-art-audio/game-vfx-pipeline/SKILL.md) §1.3 全身状态融合标准）。

## 适用边界

- **做什么**：
  - 给任意 Unity / Tuanjie 2022.3+ 游戏一键接入 `com.studio.test-harness`（`defineConstraints: ["STUDIO_TEST_HARNESS"]` + `autoReferenced: true`，正式包/微信包 **0 字节侵入**）；
  - 通过独立影子工程构建无水印 macOS Audit Player，双分辨率实机巡检全部静态界面 + 关键动态实战态（默认 `std_9x16` 720×1280 + `tall_195_wx` 585×1266 含微信胶囊与底栏安全区模拟）；
  - 自动执行 **49 项 L1+L2+L3 确定性硬校验**（含 `v2.5` 新增：全屏及 `ScrollRect` 列表内纯文字奖励墙拦截 **`TEXT_ONLY_REWARD_COPY`**；`v2.4` 新增：单行横条意外折行与框内四边留白/垂直占框失衡 **`TEXT_FRAME_MISMATCH`**、多段含 `\n` 文本逐段单字孤行 **`ORPHAN_LINE_WRAP`**、面向玩家 UI 研发黑话/保姆说教/超长单行说明书 **`VERBOSE_AI_COPY`**；以及 `v2.3` 按钮透明热区图标过小 `BUTTON_VISUAL_TOO_SMALL`、战斗血条过窄 `THIN_STATUS_BAR`、`56px` 人体工学触控、多部件骨骼 `RIG_PART_STRAY_ISLAND` / `RIG_HEAD_CLIPPED_SEAM` 与既有 40 项全量校验）；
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

## 二、4 层测试 Agent 体系（46 项硬校验 + 人体工学/血条厚度 + 骨骼分件质检 + 引导穿透契约 + L4 体验门禁）

| 层级 | 核心规则 / 能力 | 拦截的典型痛点 |
|---|---|---|
| **L1 基础工程底线（19 项）** | `CONSOLE_ERROR` / `MISSING_SPRITE` / `MISSING_GLYPH`（二进制 TTF `cmap`） / `TEXT_TRUNCATED` / `TEXT_OVERFLOW` / `TEXT_CLIPPED_EMPTY` / `OUT_OF_PHONE_BOUNDS` / `SCROLL_OVERFLOW_X` / `CAPSULE_OCCLUSION` / `BOTTOM_SAFE_INTRUSION` / `TALL_SCREEN_TOP_VOID` / `BUTTON_OVERLAP` / `TEXT_OVERLAP` / `CROSS_CONTAINER_TEXT_COLLISION` / `BUTTON_BLOCKED` / `BUTTON_NO_RAYCAST` / `IMAGE_DISTORTED`（旋转骨骼按局部尺寸防误报） / `TOUCH_TARGET_SMALL`（1080p 下限 `56px`） / `EMPTY_CONTENT_PANEL` | 白块（LRU 自驱逐）、微信子集缺字豆腐块、跨容器战力横幅/魂晶数字/词缀撞压其他控件、按钮互叠/遮挡死、过小按钮（如 44px 翻页/皇冠/刷新钮）、9-Slice 拉糊、胶囊与底栏安全区侵入、打开空白壳体面板 |
| **L2 审美遮挡、文字-框体协调、去 AI 文案、人体工学与骨骼一致性（23 项）** | `FOCAL_ART_OCCLUDED` / `DECOR_ART_COLLISION` / `SIBLING_ELEMENT_COLLISION` / `TEXT_VERTICAL_GAP_CRAMPED` / `TEXT_LOW_CONTRAST`（实拍 WCAG 2.1 + 描边验算） / **`TEXT_FRAME_MISMATCH`**（单行横条意外折行 + 四边净空/多行垂直占框 `>90%` 挤压）/ **`ORPHAN_LINE_WRAP`**（含 `\n` 多段逐段单字孤行）/ **`VERBOSE_AI_COPY`**（研发黑话 `纯IAA`/`零充值全免费`/`防非酋`/`配置v`、保姆说教与单行 `>44字` 说明书）/ **`TEXT_ONLY_REWARD_COPY`**（全屏及 `ScrollRect` 内禁止纯文字拼写 `奖励：xxx×N`，必须改用图标+数值胶囊）/ `DEAD_SPACE_IMBALANCE` / `DEAD_VOID_BAND` / `STAGE_FLAT_CONTRAST` / `PALETTE_STYLE_DRIFT` / `TEXT_TOO_SMALL` / `TEXT_CRAMPED_PADDING` / `PLACEHOLDER_PRIMITIVE_LEAK` / `TYPOGRAPHY_FRAGMENTATION` / `BUTTON_VISUAL_TOO_SMALL` / `THIN_STATUS_BAR` / `RIG_PART_DETACHED` / `RIG_PART_OVERHANG_GAP` / `RIG_HAIR_CLIPPING_HELMET` / `RIG_SPRITE_WHITE_ARTIFACT` / `RIG_PART_STRAY_ISLAND` / `RIG_HEAD_CLIPPED_SEAM` | 顶栏资源带折成 2 行撑爆、符文小卡 3 行挤压且尾行掉出单个 `秒` 字、面板出现 `全免充零氪`/`配置 v20` 研发黑话或 `奖励：经验×1000·灵宠币×1500` 纯文字密字墙、血条压怪、高瘦退出钮缩成 26px、骨骼杂点与帽子浮空 |
| **L3 动态实战、引导穿透闭环与启动洁净（7 项+剧本）** | `STAGE_FROZEN_ANIMATION`（0.35s 双帧像素差值） / `RED_DOT_SPAM` / `BUTTON_NO_FEEDBACK` / `DEBUG_UI_LEAK` / **`VerifyFlowContract`（真实点击引导入口断言目标子页签、可操作按钮与界面内连续引导）** / **`BOOT_UNITY_SPLASH_ENABLED` / `BOOT_MONITOR_MODAL_ENABLED` / `BOOT_UNITY_LOGO_VISIBLE` / `BOOT_PRELOAD_COVER_MISMATCH`** | 怪物僵直、**出现指引但点进去落错子页签/无操作按钮/引导消失**、启动前闪现杂乱战斗封面或弹出 Unity 闪屏/Logo/监控弹窗、正式态 GM 泄露 |
| **L3+ 真实游玩好玩度与流畅度探针（跨引擎）** | 详见 [`references/fun-fluency-playtest.md`](references/fun-fluency-playtest.md)：真实坐标点击手打多阶段关卡（轻松/压力/Boss）+ 局外全链路点击，强制校验 **Avg/P95 FPS、>50ms 卡顿占比、冷启与点击延迟、首消时长、每分消除密度、合体高潮、波次空窗与难度张力梯度** | 静态全绿但实际玩起来节奏拖沓发呆、卡顿掉帧、道具或养成链路不通 |
| **L4 玩家视角 6/8 维评审** | 详见 [`references/ux-critic-rubric.md`](references/ux-critic-rubric.md) 与 `fun-fluency-playtest.md`，通过 `--gate aesthetic --ux-review <json> --min-ux-score 25`（或 8 维 `≥ 34/40`）纳入硬门禁 | 矛盾文案、缺敌人攻击意图、空榜裸露无引导、整体画风与情绪价值短板、不好玩或不流畅 |

## 三、自闭环 TDD 执行协议（5 步闭环，只交 1 份报告）

```
- [ ] Step 1 (RED Baseline): 跑初轮巡检 `--gate none`，保存全量基线至 `/tmp/<slug>_audit_before`
- [ ] Step 2 (Ledger + Player UX Audit): 读 `issue_ledger.json` 并用 `read_file` 审视全部总览拼图与核心页面，建立「技术根因 + 玩家建设性优化单（P0/P1/P2）」
- [ ] Step 3 (Root-Cause & UX Upgrade): 按根因一次性清剿技术/审美缺陷 + 落地玩家视角高价值体验升级
- [ ] Step 4 (Loop / Circuit Breaker): 执行 `node <runner> --gate aesthetic --baseline /tmp/<slug>_audit_before --ux-review <ux.json> --min-ux-score 25`；非 0 则按新账本继续修复（最多 3 轮熔断）
- [ ] Step 5 (Visual Spot-Check & Single Report): 门禁全绿后用 `read_file` 复核关键 `before_after/diff_*.png`（轻量 Feature 增量改动亦可用跨引擎工具 `scripts/compose_qa_diff.py` 合成标准并排对比图并套用 `templates/feature-qa-handoff.md` 交付测试与制作人），跑工程全量编译单测与微信导包，最终仅向用户交付一份含 6 维体验评分对比 + 建设性清单 + Before/After 实机对比图的结案报告
```

### 轻量增量 Feature 跨引擎对比拼版（零门槛落位 `feature-visual-qa-gate.mdc`）

对于未全量接入 `com.studio.test-harness` 或局部迭代核心 UI / 引导 / 商业化弹窗的 Unity/PixiJS 工程，统一调用跨项目无硬编码拼版器生成标准化 Before/After 对比图并套用交接报告模板：

```bash
/usr/bin/python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-tdd-test-agent/scripts/compose_qa_diff.py" \
  --spec /tmp/feature_qa_plates.json
```
- 报告模板：[`templates/feature-qa-handoff.md`](templates/feature-qa-handoff.md)（含验收总览、双分辨率 Before/After 对比、自检拦截闭环台账与测试团队真机回归清单）。

## 四、独立评估器铁律

1. **严禁为变绿放宽校验器**：只在业务 UI/资源中修复；仅当明确发现评估器规则边界偏差（如空心外框 `InnerRim`、灰态波次圆点 `Dot_0..4` 误算红点、直挂 `PhoneRoot` 的全屏弹窗作用域）时才允许精准校准，并在报告中透明披露。
2. **禁止开发水印、绝不杀 GUI、强制后台运行**：独立影子工程 + `BuildOptions.None` + `Application.runInBackground = true` + 单档 `120s` 超时熔断。
3. **新增 `.cs` 时防影子缓存过期**：若同步期间工程新增/删除 `.cs` 且无 `.meta`，先清理影子目录 `Library/Bee` 与 `Library/ScriptAssemblies`；根级 Unity 工程与 `unity/` 子目录工程均自动识别。

## 五、双项目实战基准与验证标准（`battle-tested`：累计 142 屏实证）

- **`xiaochu2`（Unity 重构版 · v2.3 升级后 52 屏：26 场景 × 双分辨率含 Boss 狼牙棒挥砸峰帧实拍 `battle_boss_attack`）**：
  - 基线（v1.0 曾误报全绿）被 L2/L3 精准拦出 **19 P0 + 51 P1**；v2.3 升级人体工学（`56px` 触控下限 / `BUTTON_VISUAL_TOO_SMALL` / `THIN_STATUS_BAR`）与多部件骨骼质检（`RIG_PART_STRAY_ISLAND` / `RIG_HEAD_CLIPPED_SEAM`）后，又额外精准拦出 12 类全站小尺寸按钮（编队队长冠徽 `44px`、筛选标签 `54px`、气泡释放钮 `52px`、详情下阵钮 `52px`、一键领取 `54px`、排行刷新 `46px`）与 `pet_metal/tail.png` 悬浮圆点；
  - 全量根因闭环修复后清零至 **52/52 屏 0 P0 / 0 P1 / 0 P2 / 0 Console Err（均分与最低分均 100.0）**，9/9 编译、30/30 NUnit 与 11/11 统一底座严审全绿。
- **`code_4`（《刷宝大侠》 · v2.2 全量 92 屏：46 场景 × 双分辨率，100% 覆盖启动页、T1–T5 全阶头盔纸娃娃、满词缀/套装压力对比、武学引导点击穿透闭环与全子页签/二级弹窗）**：
  - v2.1 旧 22 场景曾放过真机痛点；升级 v2.2 后首轮 RED 基线一次精准拦出 **72 项根因（143 P0 + 135 P1 + 5 P2，均分 77.7）**：含 Unity 闪屏/监控弹窗/Unity Logo 与杂乱战斗封面 `background.jpg`、T2/T4/T5 头盔贴图残丝杂点与全包战盔马尾穿模、T3 斗笠偏高悬空、`tall_195_wx` 战力飙升横幅压盖关卡波次点、双卡满词缀压盖自动分解行、12 装备槽 `+N` 压图标与 `Slot_Charm` 缩放越界、魂晶数字压球、未覆盖的武学符文页签文本溢出与灵阵共鸣低对比、以及武学引导点进落入心法页签且界面内引导消失；
  - 全量根因闭环修复后清零至 **92/92 屏 0 P0 / 0 P1 / 0 Console Err（综合审美均分 100.0，最低分 98.0）**，45/45 EditMode 单测与 11/11 统一底座严审全绿。
