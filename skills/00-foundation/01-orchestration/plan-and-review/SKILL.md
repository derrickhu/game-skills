---
name: plan-and-review
description: >-
  Structure complex game features or refactors before coding using a
  lightweight brainstorm, bite-sized implementation plan with exact file paths
  and verification steps, and two-stage review (spec compliance then code
  quality). Use when tackling multi-file systems, refactors, or ambiguous
  requirements.
---

# 任务规划与两阶段代码审查（Plan & Review）

借鉴 `obra/superpowers` 的核心工程纪律并针对游戏迭代精简：**小改动直接做；跨多文件、新系统或重构先拍板计划再动手，完工后做两阶段自审**。

## 1. 何时启用

- 新增完整玩法模块、重构核心类（如战斗编排、经济循环、多端适配）、策划大型活服活动/买量放量方案、或需求尚有歧义时启用。
- 单文件微调、修拼写、换贴图参数等小改跳过规划直接执行。

## 2. 轻量规划四步（动手前）

1. **澄清目标与边界**：明确做什么、不做什么（Cut List），有关键分歧直接确认，不靠猜写几百行。
2. **拆成可独立验证的小步骤**：每步写清：
   - 改动文件路径与核心接口/数据结构
   - 明确行为预期（输入 → 状态变化 → 视觉/数值表现）
   - 验收命令（如 `npm test`、`npm run build`、无头编检）
3. **区分逻辑与表现**：纯数值、公式、存档、消除/合成规则优先写单测（可走红绿 TDD）；表现层动画/UI 调优以实机/截图与构建通过为准，不机械硬写无意义单测。
4. **自检计划一致性**：检查各步骤接口命名、类型签名与现有工程代码一致后再开工。

## 3. 完工两阶段自审（交差前）

按顺序过两关，第 1 关不通过不看第 2 关：

- **Stage 1 — 需求符合度（Spec Compliance）**：
  - 逐条对照用户原需求：有没有漏做、做偏、或顺手改坏了无关功能？
  - 边界条件是否覆盖（空存档、首局、连点、断网、切换场景）？
- **Stage 2 — 工程与代码质量（Code Quality）**：
  - 职责是否清晰（无机械拆分、`@ts-nocheck`/`any` 逃逸、热路径高频 `new` 或未释放监听）？
  - 是否有残留调试代码、硬编码临时路径或未清理临时文件？
  - 是否已拿到**本轮最新**的构建与测试输出（联动 `game-qa-verification`）？
