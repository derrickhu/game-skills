---
name: skill-evolver
description: >-
  Audit, benchmark, and evolve the dev-skill v2.0 library through a
  deterministic keep-or-revert loop: capture Dev/Ops/Publishing postmortem
  lessons into backlog, detect config/path drift, run trigger routing evals and
  domain-KPI A/B eval plans, track industry benchmark radar, and manage
  maturity promotions (seed -> validated -> battle-tested) or retirements. Use
  when reviewing skill health, benchmarking against industry leaders, turning
  real project wins into skills, or pruning outdated skills.
---

# Skill Evolver（全域自迭代演化与业界领先引擎）

Skill 体系随项目实战、引擎升级、平台政策与业界前沿持续演化。本技能执行 **内轮实战沉淀（采集 → 体检 → A/B 盲测 → 成熟度晋升）** 与 **外轮业界雷达（对标 → 差分 → 吸收/淘汰）** 双轮 Keep-or-Revert 闭环。

## 1. 两类 Skill 与三阶成熟度治理

### 1.1 按类型（`kind`）
| 类型 | 演化重点 | 退休信号 |
|---|---|---|
| `capability_uplift`（能力增强型） | 随模型升级跑 With-Skill vs Baseline A/B 盲测 | 裸模型已稳定 100% 通过全部 assertions 时瘦身或归档 |
| `studio_workflow`（团队流程固化型） | 盯紧**配置/路径/平台政策漂移**（代理、导出、激励与提审规则） | 工具或渠道被替代时迁入 `99-archive/00-deprecated/` 并填 `replaced_by` |

### 1.2 按成熟度（`maturity`）—— 守住实战基石含金量
- **`seed`**：吸收业界标杆新建的初版 Skill（清晰标记，避免把未经验证的通用范式混同于团队实战金矿）。
- **`validated`**：至少在 **1 个真实项目**完成实机/线上闭环验证，并把踩坑与定量参数回写至 `references/`。
- **`battle-tested`**：跨 **≥2 个项目**复用沉淀、具备确定性脚本或定量检查清单、通过 A/B 盲测的黄金基石。

## 2. 内轮：踩坑与突破即时回流

```bash
cd "$DEV_SKILL_ROOT"
python3 scripts/skillctl.py capture \
  --layer 20-ops/03-monetization --skill minigame-monetization-ops --priority P1 \
  --title "记录具体现象/政策变化/突破参数" --reason "触发场景与复盘结论"
```

会话失效复盘三定位：① `description`/关键词漏词 → 补 `evals.json` 正反例；② 规则太模糊 → 改为确定性检查清单或 `scripts/` 脚本；③ 指令矛盾或政策过期 → 清理旧残留并更新 `last_audited`。

## 3. 外轮：业界前沿雷达（`evolution/industry-radar.json`）

按月/里程碑执行 `python3 scripts/skillctl.py radar`，针对超期追踪源（`agentskills.io`、`skills.sh`、`obra/superpowers`、`Unity-Technologies/skills`、`coreyhaines31/marketingskills`、`appeeky/ua-skills`、`Innate-Labs/gameops`、微信/抖音/TapTap 官方新政）执行：
1. 拉取/检索最新范式或平台政策变动；
2. 对比现有 Skill 的差分点（缺什么、哪里过时）；
3. 仅吸收**高信噪比护栏、工作流与定量阈值**，跑 `eval-plan` 盲测确认净收益后合入并更新 `benchmark_sources` 与 `last_checked`。

## 4. Keep-or-Revert 演化闭环

```
- [ ] 1. 体检基线：python3 scripts/skillctl.py doctor（lint + 漂移 + 路由回归 + 雷达状态）
- [ ] 2. 分诊排期：从告警、radar 超期源或 evolution/backlog.json 挑出 1 项改进
- [ ] 3. 最小改动：一次只改一个 Skill 或一类漂移，更新 version / maturity / last_audited
- [ ] 4. 确定性门禁：复跑 doctor 与 sync-readme；0 错误且路由 100% 才准保留，否则回滚
- [ ] 5. A/B 盲测（重要改动或晋升时）：python3 scripts/skillctl.py eval-plan <skill-id>
- [ ] 6. 记账与默认软链挂载：更新 evolution/changelog.md 与 backlog.json，直接执行 `skillctl.py doctor --sync`（或 `sync --apply`）自动补齐 Antigravity 与 Cursor 软链及 Rules（默认不挂 Claude Code）
```
