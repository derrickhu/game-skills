# Unity/团结长线运营小游戏「系统解耦、跨系统联动与可扩展架构标准」

面向多系统（8–15+ 成长线）、180 天+ 长线迭代的团结/Unity 小游戏工程，确立 **六大解耦与可扩展基座规范**，彻底根治“2500 行 God Class”“50 处手写红点/重算样板”“改解锁条件要翻 6 个文件”“加第 11 个系统要拆核心代码”四大技术债。

---

## 1. 纯 C# 仿真层与渲染/平台层物理隔离

- 战斗与局外核心逻辑全部放入独立 `*.Sim.asmdef`（设置 `"noEngineReferences": true`），严禁引用 `UnityEngine.*`；所有数值、任务、解锁、红点、合档与迁移规则均通过 EditMode NUnit 毫秒级跑测。
- 视图层（`Game/`、`Game/UI/`）仅通过聚合根 `GameSession` 下发业务指令并消费只读快照或强类型事件，严禁在 UI 代码内私自复制战力公式、解锁条件或硬编码锁标字符串。

## 2. 集中式响应式提交管道（`CommitMutation`）+ 强类型事件总线（`SessionEventBus`）

- **痛点**：若每个业务方法都手写 `RecalcStats() + CheckPowerChange() + SyncUnlocks() + RefreshQuests() + SaveDirty = true + RedDots = Evaluate()`，只要漏写 1 行即引发跨系统联动静默失效（如升炉忘解锁、强化忘推任务、不亮红点）。
- **标准解**：
  - 定义 `[Flags] enum MutationFlags`（`Save / RedDots / Quests / Unlocks / Stats / HealOnStats / Loadout / AutoSettings`）与语义预设 `MutationPresets`（`MetaProgress / CombatGrowth / CombatLoadout / Breakthrough`）；
  - 聚合根提供支持**安全重入合并**（`_commitDepth`）的唯一入口 `CommitMutation(MutationFlags)`，按确定性顺序级联执行 `AutoSettings → Loadout → Stats/PowerChanged → Unlocks → Quests → Save → RedDots → PublishSessionMutated`；
  - 配套纯 C# `SessionEventBus`（`MetaEventEmitted / PowerChanged / FeatureUnlocked / QuestClaimed / StageCleared / DailyResetOccurred`），让 GameOS 埋点（`GameApp`）、音效与未来新系统以**即时订阅**替代脆弱的帧末轮询。

## 3. 声明式单一真源注册表（`FeatureRegistry` & `QuestGoalRegistry`）

- **`FeatureRegistry`**：每个功能（`FeatureId`）只注册 1 条 `FeatureDescriptor`，集中声明 `Key / Name / ShortLockTag / UnlockHint / IconKey / Bullets / TargetDrawerId / UnlockCondition / OnUnlocked / RedDotEvaluator`：
  - `SyncStageMilestoneUnlocks`、`GetFeatureDetailInfo`、`RedDotCalculator`、HUD 锁标（`FeatureRegistry.GetShortLockTag`）与远程热熔断（`LiveOpsEvaluator.IsFeatureDisabledRemotely`）全部读取同一真源，**零文案漂移**。
- **`QuestGoalRegistry`**：每个 `QuestGoalType` 只注册 1 条 `QuestGoalHandler`，集中绑定累计进度读取器（含老档兜底）与一键直达路由（`ReqFeatureId / DrawerId / SubTab`）。

## 4. 可插拔零 GC 属性贡献管线（`IStatContributor` + `StatBuildContext`）

- 将庞大的过程式属性计算拆解为 `IStatContributor` 插件链 + 栈上 `struct StatBuildContext`（零堆 GC），每个成长系统（装备词缀套装 / 槽位强化 / 心法 / 伙伴剑灵 / 符文 / 赐福 / 灵晶 / 仙盟 / 图鉴 / 境界）独立成一个 `IStatContributor`。
- 暴露 `StatAggregator.RegisterCustomContributor(IStatContributor)` 与 `EvaluatePowerBreakdown(...)`：
  - 新增第 11 套养成系统只需实现 1 个 `IStatContributor` 并注册 1 行代码，即自动接入**实机属性、诚实战力、0 误差 Preview 预演、以及实时战力构成消融表**。

## 5. 版本化存档迁移（`SaveMigrator`）+ `JsonUtility` 友好扩展包 + 模块化跨天重置

- 所有本地/云端读档统一流经幂等 `SaveMigrator.MigrateToCurrent(save)`（`v1 → v2 → v3 → v4`），补齐字段、清洗历史脏数据并回填新累计基线。
- 在 `SaveData` 预置 `JsonUtility` 友好的 `List<SaveIntEntry> ExtensionInts`（带 `MonotonicMax` 标记自动参与 `MergeConflict` 单调取大）与 `List<SaveStringEntry> ExtensionStrings`，让限时活动/赛季/轻量新系统无需频繁破坏主存档结构即可持久化与双端合档。
- `DailyResetService` 按域拆分子重置函数并提供 `RegisterCustomResetHandler(id, handler)`，支持未来系统 1 行接入 UTC+8 零点刷新。

## 6. 热点大类领域 Partial 拆分与架构不变量防火墙

- 超过 1,000 行的聚合根（`GameSession`）与总控 HUD（`BattleHudView`）必须按领域拆分为 4–7 个 `partial` 文件（每文件控在 300–900 行，保留主文件名与 Unity MonoBehaviour `.meta` GUID 不变），大幅降低多任务并发开发合并冲突。
- 必配自动化架构不变量测试（如 `ArchitectureFrameworkTests`）：
  1. 遍历 `Enum.GetValues(typeof(FeatureId))` 断言 100% 在 `FeatureRegistry` 注册且锁标 `≤ 5` 字；
  2. 遍历 `Enum.GetValues(typeof(QuestGoalType))` 断言 100% 在 `QuestGoalRegistry` 注册；
  3. 动态注册 Mock 第 11 套 `IStatContributor` 实证零改动接入战力、Preview、EventBus 与 `EvaluatePowerBreakdown`；
  4. 校验 `CommitMutation` 原子级联解锁/首赠/战力/任务/红点；
  5. 校验 `SaveMigrator` 幂等迁移、`ExtensionBag` 冲突合档、自定义 `DailyResetService` 与 LiveOps 远程功能熔断。
