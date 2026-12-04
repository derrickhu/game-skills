---
name: skill-author
description: >-
  Create, edit, lint, and multi-target sync Agent Skills within the four-domain
  dev-skill v2.0 repository (00-foundation, 10-dev, 20-ops, 30-pub). Use when
  authoring a new dev/ops/publishing skill, refactoring existing skills,
  migrating project-local skills into dev-skill, or syncing skills and rules
  into Cursor, Antigravity, or Claude Code.
---

# Skill Author（规范化创建、分层与多端同步 Skill）

所有自研 Agent Skill 统一在 `$DEV_SKILL_ROOT`（即本仓库）按**四域三级目录**管理，再通过 `skillctl.py sync` 同步到 Cursor、Antigravity 与 Claude Code。禁止在宿主配置目录零散手写而不回流仓库。

## 1. 四域三级选址规则（`skills/<domain>/<layer>/<skill-id>/`）

| 域目录 | 二级职能层 | 归属内容 |
|---|---|---|
| `00-foundation/` | `01-orchestration` · `02-governance` | 总路由、共享产品上下文、规划自审、造技与演化治理 |
| `10-dev/` | `01-design` · `02-engine` · `03-art-audio` · `04-platform` · `05-qa` | 立项数值、双引擎与手感、AI 美术音频算力、多端平台底座、纯工程 QA/性能 |
| `20-ops/` | `01-analytics` · `02-liveops` · `03-monetization` · `04-community` | 埋点与留存漏斗、活服活动热更、A/B 灰度、IAA/混变调优、社区与裂变 |
| `30-pub/` | `01-strategy` · `02-creative-ua` · `03-channel-aso` · `04-compliance` | 商业测算、AI 买量素材、可玩广告、投放风控、ASO/达人矩阵、提审软著合规 |
| `99-archive/` | `00-deprecated` | 废弃归档（`lifecycle: deprecated`，`cursor_sync: false`） |

## 2. 新增 Skill 标准工作流

```
- [ ] 1. 判断是否应先下沉到既有 Skill 的 references/（防膨胀优先）；确属独立域边界再建新 Skill
- [ ] 2. 用脚手架建骨架（生成 SKILL.md + meta.json + evals.json）
- [ ] 3. 编写精炼 SKILL.md（≤500 行，建议 60–180 行，第三人称 description 含 WHAT + WHEN）
- [ ] 4. 补齐 meta.json（domain/layer/roles/maturity=seed/relations/benchmark_sources）与 evals.json（含 kpi_metrics）
- [ ] 5. Agent 本轮主动运行 doctor --sync（或 doctor + sync-readme + sync --apply），0 错误、100% 路由回归后默认自动软链挂载到 Antigravity 与 Cursor（含 Rules），无需反复向用户确认
- [ ] 6. 回复中简明汇报体检结果与已自动挂载的软链清单（默认不挂载 Claude Code，除非用户显式要求）
```

### 常用命令

```bash
cd "$DEV_SKILL_ROOT"

# 1. 创建新 Skill 骨架（严格三级路径）
python3 scripts/skillctl.py new 20-ops/01-analytics/my-new-skill --summary "一句话能力边界"

# 2. 全量体检 + 重建索引 + 路由回归 + 一键同步 README 并默认软链挂载到 Antigravity & Cursor
python3 scripts/skillctl.py doctor --sync

# 3. 单独预览或执行默认双端同步（默认 target=default 即 Antigravity + Cursor，且默认含 Rules）
python3 scripts/skillctl.py sync --dry-run
python3 scripts/skillctl.py sync --apply
```

## 3. 编写质量红线

- **命名一致性**：目录名 = frontmatter `name` = `meta.json.id` = `evals.json.skill_id`，全小写连字符，≤ 64 字符。
- **渐进式披露**：`SKILL.md` 严控 ≤ 500 行；细分渠道/品类/公式长表放入 `references/`，确定性计算/校验封装进 `scripts/`。
- **零个人路径硬编码**：禁止在活跃 `SKILL.md` 与 `rules/` 中写死 `/Users/<name>/.../dev-skill`，统一使用 `$DEV_SKILL_ROOT`。
- **零秘钥入库**：API key 统一存 `~/.config/dk-skills/<skill>/api_key.local` 或环境变量，`lint` 自动拦截。
- **默认软链自动挂载（Antigravity + Cursor）**：修改既有 Skill 因已通过软链直连实时生效，无需重复同步；凡新增/改名/归档 Skill 或修改 Rules，Agent 通过 `doctor`（0 错误、100% 路由回归）后直接默认执行 `sync --apply`（默认仅同步 Antigravity 与 Cursor，不挂 Claude Code），同步后简明汇报结果即可，禁止把命令丢给用户自己跑或反复弹窗求确认。
- **Rule 与 Skill 分离**：必须始终生效的简短红线放 `rules/<core|dev|ops|pub>/*.mdc`；按需触发的完整工作流放 `skills/`。
