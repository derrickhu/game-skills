---
name: game-balance-economy
description: >-
  Design, tune, and verify game math, combat formulas, wave/level difficulty
  curves, and meta-game resource economies using deterministic scripts or unit
  tests. Use when balancing damage, HP, gacha odds, progression pacing,
  resource sinks/sources, daily economy budgets, or running combat/economy
  simulations.
---

# 数值平衡与经济循环调优

面向塔防、肉鸽、消除、二合、养成等小游戏品类，强调「**纯数据与逻辑分离 + 仿真脚本定量验证**」，避免凭感觉盲调参数。

## 1. 设计与组织原则

- **纯数据表独立存放**：TS/PixiJS 工程放 `src/balance/`（纯数据与纯工厂）；Unity/团结集中放配置表/只读数据类，避免魔法数字散落渲染层。
- **双循环分开建模**：
  - **局内曲线**：波次血量/数量、单局经济、技能/合成战力倍率、Boss 与容错窗口。
  - **局外循环**：体力/金币/抽卡券/养成材料的日产出（Source）与日消耗（Sink），明确首日、3 日、7 日节奏。
- **拒绝断崖卡死**：中轻度卡关应靠「再养 1–2 次或换阵容即可过」。

## 2. 调优工作流

完整检查项与记录格式见 [references/tuning-checklist.md](references/tuning-checklist.md)；放置刷宝 ARPG（炼炉爆率、双曲线减伤、三桶属性硬上限、词缀洗炼与自动化数值回归断言）专项范式见 [references/idle-arpg-loot-balance.md](references/idle-arpg-loot-balance.md)。

```
- [ ] 1. 明确目标指标（通关率、单局时长、零氪 3 日曲线、日产出预算）
- [ ] 2. 只改纯数值配置/公式，不同时混改无关渲染
- [ ] 3. 跑自动化验证（npm test / 团结 Tests / 仿真脚本）
- [ ] 4. 输出改动前后对比表，确认无溢出或死锁、日产出偏离约 ≤±20%
- [ ] 5. 新渠道必设日/周上限；全产出路径接到统一结算
- [ ] 6. 按 build-after-change 构建验证
```

调参记录：`[balance] 文件:字段 | 当前 → 目标 | 原因：`

## 3. 重点防坑

- **倍率叠加爆炸与伪战力漂移**：区分加区与乘区，封顶暴击/减伤/攻速，并接入**软超溢转化**（如暴击 `>78%` 转暴伤、吸血 `>28%` 转气血）避免后期属性白费；综合战力必须采用**真实乘区 `eDPS + eHP` 诚实公式**（跨生命周期 `CP/TrueCombatIdx` 离散度 `≤1.45×`）并跑全周期系统消融审计（装备核心轴 `≥42%`、零僵尸系统），详见 [references/idle-arpg-loot-balance.md](references/idle-arpg-loot-balance.md) §1.8。
- **经济通缩与通胀**：新活动/福利必须核算是否破坏主养成消耗周期；多货币游戏严守 **1 对 1 货币职责隔离**（如装备分解只产炼炉升阶材料、严禁双发金币冲垮强化梯度），单次一键强化设置受控步数上限（如 `≤ 5` 级）并直出消耗预览，详见 [references/idle-arpg-loot-balance.md](references/idle-arpg-loot-balance.md) §1.6。
- **主线任务跳级跳关与系统孤岛**：多系统养成游戏的主线与无尽任务链必须保证核心成长轴（炼炉/树级、首领关卡、境界）严格 `+1` 零跳步，每个系统解锁后紧跟实操引导任务与单一真源「一键直达精准子页签」路由，全量采用累计防软锁口径并用前 `200` 条自动化不变量单测护航，详见 [references/idle-arpg-loot-balance.md](references/idle-arpg-loot-balance.md) §1.9。
- **随机体验保底**：抽卡/三选一加伪随机或保底。
- **验证脚本不留垃圾**：临时分析脚本跑完即删；长期断言沉淀为正式测试。
