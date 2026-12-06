---
name: game-design-doc
description: >-
  Author and maintain structured game design documents, pitch proposals,
  feature specs, and refactoring plans inside the target project's docs/ folder
  using the studio's numbered naming convention, backed by genre pitfall
  references (tower-defense roguelike, match/merge puzzle). Use when explicitly
  asked to write or update game design docs, pitch docs, or system specs.
---

# 游戏立项与策划文档规范

本技能只在用户明确需要输出文档或更新工程策划案时触发；日常问答与代码修改不主动生成多余 Markdown 文档。

## 1. 路径与命名铁律（对齐 `rules/game-docs-location.mdc`）

- 所有立项、调研、策划、数值、美术规范文档**一律写入所属工程的 `<工程>/docs/`**。
- 命名采用两位序号 + 中文标题：`00-立项调研.md`、`01-立项方案.md`、`02-对标差距调研.md`、`03-技术架构.md`、`04-多平台构建.md`，后续系统方案顺延编号。
- **禁止**在根目录 `dk_proj/docs/` 新建某款具体游戏的文档（根目录只放跨工程踩坑记录和公共提示词）。
- 工程切换方向重新立项时，先清理旧方向文档再写新版，不留互相打架的陈旧方案。

## 2. 立项方案最小必备结构（一页能拍板）

1. **一句话定位 & 对标基准**：品类、核心体验、明确对标产品与差异化钩子。
2. **核心局内循环（30 秒能看懂）**：单局目标、操作方式、成长节奏、胜负条件（配合 `game-prototype-floors` 先验白盒）。
3. **局外留存与变现骨架**：核心养成线（控在 2–4 条以内）、资源产出与消耗闭环、广告/内购埋点。
4. **美术风格与资产体量估算**：主视角、角色/场景/UI 资产清单、首包 vs CDN 切分。
5. **MVP 切片与里程碑**：第 1 周可玩白盒验收标准，明确砍掉的非核心功能（Cut List）。

## 3. 跨品类节奏心法与避坑参考（按需读取）

设计任意品类的前 10 关开局节奏、系统解锁流转与高潮演武时，必须先对齐工作室通用节奏心法与对应品类避坑：

- **跨品类通用「娱乐化兴趣曲线」六拍方法论**（黄金钩子 → 舒缓探索谷 → 新能力/道具亮相 → 策略抬头 → Boss 演出高潮 → 狂欢泄压，适用于所有短剧级高留存娱乐游戏）：直接协同调用 `game-level-design` 技能的《兴趣曲线与渐进掌控循环》标准文档
- 塔防 + 肉鸽 / 合成（对标 `code_2`、`code_3`、蔚蓝星球、赵云与阿斗）：见 [references/genre-tower-defense-roguelike.md](references/genre-tower-defense-roguelike.md)
- 消除 / 二合 / 轻解谜（对标 `xiaochu2`、`huahua`、`code_5`、Bus Fever Party）：见 [references/genre-match-merge-puzzle.md](references/genre-match-merge-puzzle.md)

## 4. 系统策划 / 重构方案写法

- 先列出**现状痛点与玩家反馈证据**，再给**改动后的规则、公式与状态流转**。
- 明确映射到代码模块与配置表（如 `Assets/Scripts/...` 或 `src/balance/...`），结尾给出可验证的验收清单。
