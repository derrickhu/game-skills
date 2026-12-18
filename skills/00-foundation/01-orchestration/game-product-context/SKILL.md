---
name: game-product-context
description: >-
  Create, audit, and maintain the shared cross-domain game context file
  (<project>/docs/00-game-context.md) that aligns Dev, Ops, and Publishing
  skills on core gameplay hooks, target audience, monetization model, compliance
  status, and North Star KPI gates. Use when onboarding a game project into
  dev-skill v2.0, aligning ad creatives with first-3-minute gameplay, or
  updating project stage and KPI targets.
---

# 研运发共享产品上下文（Game Product Context）

借鉴 `coreyhaines31/marketingskills` 的 **Shared Context** 架构：每款游戏只在 `<工程>/docs/00-game-context.md` 维护一份精炼的单一事实源，供开发、运营、发行全部 Skill 在开工前直接读取，彻底消除「**买量吹一套、商店写一套、游戏前 3 分钟玩另一套**」的割裂与重复问答。

## 1. 适用边界

- **做什么**：初始化、校准或审校 `<工程>/docs/00-game-context.md`，同步项目阶段、核心卖点、人群画像、商业化模式（IAA/IAP/混变）、合规资质与北极星门槛指标。
- **不做什么**：不替代详细系统策划案（交由 `game-design-doc`），不替代数值公式表（交由 `game-balance-economy`）。

## 2. 标准维护流程

```
- [ ] Step 1: 识别目标工程，检查 `<工程>/docs/00-game-context.md` 是否已存在
- [ ] Step 2: 若不存在，复制 `$DEV_SKILL_ROOT/templates/game-context.md` 作为骨架
- [ ] Step 3: 从工程既有 docs/、package.json / ProjectSettings 与用户简述中抽取事实填入，缺失项标注 [待确认] 绝不编造
- [ ] Step 4: 执行「三端一致性检查」：买量钩子 ↔ 商店五图卖点 ↔ 实机前 3 分钟玩法循环是否一致
- [ ] Step 5: 写入校准日期；在项目进入新阶段（原型→软测→买量→长线）时强制复审更新
```

## 3. 必须包含的 5 个锚点段（供下游 Skill 按节引用）

1. **Identity**：项目名、**真实生命周期阶段（`lifecycle_stage`: `prototype / pre_launch / in_review / soft_launch / live_scaling`）与 GameOS 实时过审/外网版本状态（严禁猜状态或把未上线当已上线运营）**、引擎栈、目标平台、**发布绿灯状态（`docs/release-greenlight.json` 决定后续每次迭代是否默认自动走微信体验版+CDN 发版流）**、软著/前置备案/版号状态。
2. **Core Hooks**：15 字一句话卖点、30 秒核心循环、买量副玩法/剧情钩子、3 个情绪标签。
3. **Target Audience & Comps**：核心人群、2–3 款竞品锚点（学什么/避什么）、禁用词与 IP 合规红线。
4. **Monetization & North Star**：IAA/IAP/混变模式、Top 3 变现点位、当前阶段定量 Gate（CTR/CPI/D1/D7/eCPM/ROAS）。
5. **Active Priorities**：当前研、运、发三侧各自的唯一最高优先级瓶颈。

## 4. 下游消费约定

- 运营域（`20-ops`）写活动、定埋点、调广告点位前先读 **Identity + Monetization & North Star**。
- 发行域（`30-pub`）写买量脚本、可玩广告、商店 ASO、达人任务前先读 **Core Hooks + Target Audience & Comps**。
- 全文严格控制在 **120 行以内**，确保任何下游 Skill 一键加载无上下文负担。
