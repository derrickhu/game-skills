---
name: game-level-design
description: >-
  Design, quantify, and verify game levels, sawtooth difficulty curves,
  spawn/board density, slot pressure, color entropy, mechanic rollout pacing,
  and multi-tier bot win-rate calibration across puzzle/jam, lane-shooter,
  match/merge, and tower-defense games. Use when designing new levels or
  chapters, fixing levels that feel too easy/empty/flat or unfairly stuck,
  calibrating difficulty spikes and boss pacing, auditing level progression
  curves with bot simulations, or establishing level design standards.
---

# 顶级游戏关卡设计方法论与多档 Bot 量化校准（Game Level Design）

> 本 Skill 沉淀业界顶级商业手游（Dream Games《Royal Match》、King《Candy Crush》、Peak Games、《Bus Jam / Screw Jam》、《电了个炮》）与工作室实战项目（`code_5` 等）的关卡科学，专门解决「前期空场无怪、前 10 关数值毫无变化、难度曲线扁平或线性卡死、靠拍脑袋配关」四大通病。

## 与 `game-balance-economy` 的明确分工

- **`game-level-design`（本 Skill）**：管**关卡结构与体验节奏**——锯齿难度心跳、首帧威胁密度（反空场）、机制投放与数值梯度节奏、槽位压迫/色熵/路径拓扑、以及 **4 档 Bot 胜率分离门禁**。
- **`game-balance-economy`**：管**全局数值公式与长线经济**——伤害/HP 通式、养成线成长率、抽卡概率、日常金币产出与回收预算。

---

## 一、娱乐化兴趣曲线六拍模型 & 好关卡的五大硬定律（缺一不可）

0. **跨品类通用「兴趣曲线」六拍节拍（Entertainment Interest Curve，v1.2 新增）**
   - 借鉴顶级短剧与任天堂/Dream Games 起承转合结构，所有游戏的前 10 关与每个 5 关幕次必须严格编排 **6 拍起伏**：**① 黄金钩子（3 秒零废话入戏爽局）→ ② 舒缓探索谷（刻意放平压力，让玩家自然探索解锁系统）→ ③ 新能力/新道具亮相（单周期只引 1 个新变量，亲手试出爽点）→ ④ 策略整合抬头（结合障碍检验掌控感）→ ⑤ Boss / 演出高潮（综合运用刚学的所有技能与特殊道具翻盘拿下，收获最强掌控成就感）→ ⑥ 狂欢泄压与下一幕钩子**。
   - **弹药 / 资源 ↔ 目标 1:1 严格守恒律**：非随机变色关中，每色总弹药/基础资源必须**精确 1:1 对应场上该色总血量**（`Σ ammo[c] === Σ HP[c]`），**严禁出现 `0-HP` 幽灵废色或 `2×` 以上冗弹稀释决策**；让玩家通过 3 合 1 进化 / 暴击打出的效率盈余（清空后自动腾槽）真正成为策略奖励！完整跨品类复用表与单测模板见 [**`references/interest-curve-and-mastery-arc.md`**](references/interest-curve-and-mastery-arc.md)。

1. **反空场铁律（First-Frame Visual Threat Density）**
   - 玩家进关第 `0.0s` 必须立刻看到饱满的视觉目标与压迫感：**轨道/跑道类首帧占轨率 ≥ 45%–62%**（同屏立刻出现 `12–18` 只活跃单位，严禁只在出生洞露 `5` 只而 80% 赛道空荡荡）；网格/堆叠类首屏目标与障碍覆盖率 ≥ `65%`。
   - **清怪快进补位（Anti-Dead-Air Surge）**：当玩家爆发清掉前段时，后续波次必须以 `2.5×–3.8×` 加速涌入主视野，绝不允许出现 > `1.2s` 的无怪空窗。
2. **前 10 关阶梯法则（No Flat Early Game）**
   - **严禁把一半核心机制藏到第 16 关以后**（小游戏 60%+ 玩家在首局 15 分钟内只打到 L1–L10）！
   - 前 9–10 关必须完成至少 **4 次肉眼可见的玩法与数值跃迁**：
     - `L1–L2`：纯享心流，建立核心爽点（3 色 → 4 色，立刻展现基础数值）；
     - `L3–L4`：首次引入**厚血/护甲单位（2HP）+ 数值量级跃迁**（如装弹/伤害档位拉开 `×4 / ×8 / ×12`）+ 首只小 Boss；
     - `L5`：第 1 个**机制组合轻卡点**（盲盒/掩体/信息不完全 + 首次策略思考）；
     - `L6–L8`：释放新玩具（如 4 列扩盘 / 双连 / 充能）+ 突破**鸽巢临界点**（颜色数 ≥ 可用槽位数）；
     - `L9`：第 1 个真正让人心跳加速的 **Hard/Boss 旗舰高潮关**（封槽/双 Boss/高血量/明显数值成长）；
     - `L10`：高爽度**解压福利关（Relief Fiesta）**，释放挫败感并大派奖励。
3. **5 关一锯齿心跳架构（Sawtooth Tension-Release Cadence）**
   - 严禁单调线性递增（要么一路无聊平推，要么撞死墙流失），标准 5 关微循环：
     - `Pos 1 热身/新玩具 (Warmup)`：教新机制，建立掌控感；
     - `Pos 2 节奏展开 (Flow)`：放大连击与数值密度；
     - `Pos 3 策略压迫 (Hard)`：拉高色熵/槽位压迫/埋色深度，首次检验决策；
     - `Pos 4 章节 Boss 决战 (Super-Hard Peak)`：情绪与道具消费高峰；
     - `Pos 5 狂欢泄压 (Relief Fiesta)`：立刻回调难度、大招连发收官，重置挫败感。
4. **数值可见成长律（Visible Numerical Escalation）**
   - 玩家肉眼看到的每个核心数字（炮台装弹数、怪物血量、波次总数、Boss 血条）必须随章节产生**清晰可辨的阶梯跃迁**（例如第 1 关 `×6` / `28只`，到第 5 关 `×4/×8/×12` / Boss `22HP`，到第 9 关 `×6/×12/×16` / Boss `24+28HP` / 总血量 `85+`），且高档位数字必须配专属边框颜色（薄荷速切 / 玫瑰主力 / 鎏金重炮）一眼区分。
5. **可解性 + 策略分水岭双门禁（4-Tier Bot Calibration）**
   - 禁止凭“我自己打了一遍觉得还行”定难度！必须用确定性仿真脚本跑 **3–4 档策略 Bot** 验证胜率分离度，确保：**乱点会输（有策略价值）、会玩必赢（绝非暗坑死局）**。

---

## 二、量化指标与 4 档 Bot 目标靶区

详细理论（Royal Match / Candy Crush 锯齿曲线、Bus Jam / Screw Jam 槽位压迫与色熵公式、轨道 DPS/威胁比公式）见 [references/sawtooth-and-jam-level-science.md](references/sawtooth-and-jam-level-science.md)。

| 关卡角色 | 目标定位 | Random Bot（盲点） | Greedy Bot（只看眼下） | Smart Bot（提前规划 2 步，无道具） | Smart + 1 道具 | 峰值危险度（Peak Danger） |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **FTUE (`L1–L2`)** | 3 秒入戏、必爽 | `60% – 100%` | `95% – 100%` | `100%` | `100%` | `0.35 – 0.62` |
| **Warmup / Fiesta** | 教机制 / 泄压回血 | `40% – 85%` | `80% – 100%` | `100%` | `100%` | `0.40 – 0.68` |
| **Flow（常规策略）** | 保持心流、需轻思考 | `15% – 45%` | `55% – 80%` | `92% – 100%` | `100%` | `0.55 – 0.78` |
| **Hard（策略紧槽）** | 明显思考压力、道具入口 | `0% – 15%` | `20% – 50%` | `80% – 95%` | `100%` | `0.68 – 0.90` |
| **Super-Hard / Boss** | 章节高潮、心跳翻盘 | `0% – 5%` | `5% – 30%` | `65% – 90%` | `100%` | `0.78 – 0.96` |

> **两大红线判死**：
> - 若 `Hard / Boss` 关上 **Random Bot 胜率 > 20%** 或 **Greedy Bot 胜率 > 65%** → 说明**关卡过水无策略压力**，必须提高首帧密度、波次速度、色熵/埋色深度或槽位封锁！
> - 若任意关卡 **Smart + 1 道具胜率 < 100%** → 说明存在**数学死局或数值失衡**，必须通过逆向构造器保证弹药/资源守恒（留足 `≥ 25%` 冗余）与确定性可解！

---

## 三、标准落地与自动化审计工作流

1. **先画「机制 × 数值 30 关总表」**：明确每关角色（Sawtooth 5 拍）、新机制首次登场关、总血量/总怪数、装弹/伤害档位、颜色数 vs 槽位数（何时越过鸽巢点）。
2. **逆向构造保底不死局 + 1:1 守恒单测**：先生成带节奏波段（Color-Sections）的波次/棋盘，再按**精确 1:1 颜色血量守恒（严禁 0-HP 幽灵色与过量冗弹）**逆向划分弹药与队列，按 `buriedBias` 精准控制埋色熵值，并用 CI 单测永久锁死守恒不变量。
3. **跑 4 档 Bot 批量仿真并导出关卡审计 JSON**：输出每关的 `levelId, role, initialVisibleCount, initialTrackFillRatio, totalHp, ammoTiers, mechanicCount, randomWinRate, greedyWinRate, smartWinRate, smartBoosterWinRate, avgPeakDanger`。
4. **运行确定性关卡体检脚本（必跑）**：

```bash
python3 "$DEV_SKILL_ROOT/skills/10-dev/01-design/game-level-design/scripts/audit_level_curve.py" <level_audit.json> --strict
```

脚本自动校验 6 项硬门禁：① 全关无死局（`smartBoosterWinRate == 1.0`）、② 首帧反空场（`initialTrackFillRatio >= 0.45` 且 `initialVisibleCount >= 10`）、③ 前 9 关可见数值阶梯跃迁（`L9 totalHp >= 2.2 × L1` 且装弹上限上升）、④ 前 9 关至少投放 4 类不同机制、⑤ Sawtooth 锯齿角色与胜率梯度吻合、⑥ Hard/Boss 关 Random/Greedy 与 Smart 形成有效策略分水岭。
