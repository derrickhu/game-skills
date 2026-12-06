---
name: liveops-event-and-config
description: >-
  Design minigame LiveOps event calendars (7-day newbie goals, sign-in, weekend
  sprints, seasonal passes, holiday events), author backward-compatible remote
  configuration JSON schemas, and run automated pre-release boundary checks
  before pushing to CloudBase or CDN. Use when planning live events, generating
  remote event configs, or validating online configuration safety.
---

# 活服活动日历与远程热更配置（LiveOps Event & Config）

借鉴 `Innate-Labs/gameops` 与 AWS Game LiveOps 范式，结合团队 CloudBase / CDN 远程配置架构，将小游戏高频活动策划与热更发布做成**结构化、可自动校验、零发错奖励事故**的确定性流程。严格遵守 `rules/ops/liveops-config-safety.mdc`。

## 1. 适用边界

- **做什么**：规划月度/双周活服活动日历（七日目标、签到、周末冲榜、战令/通行证、累计看广告里程碑、回流礼包）、编写热更配置 JSON Schema、用脚本校验时间窗/时区/奖励上限与旧客户端兼容性。
- **不做什么**：不直接执行灰度分流统计检验（交由 `liveops-ab-and-release`），不替代核心战斗公式平衡（联动 `game-balance-economy`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md` 与当前经济日产出预算（联动 `game-balance-economy`），锁定活动目标（拉次留 / 拉 7 留 / 提人均广告 / 提付费）
- [ ] Step 2: 参考 `references/event-templates-minigame.md` 选型并排定不冲突的活动日历（明确主活动 + 副活动节奏）
- [ ] Step 3: 生成带 `schemaVersion`、`timezone: "Asia/Shanghai"`、`minClientVersion` 与 `killSwitch` 的热更配置 JSON
- [ ] Step 4: 运行 `scripts/validate_liveops_config.py` 强制校验时间倒挂、互斥重窗、未知道具 ID、奖励超上限与空字段
- [ ] Step 5: 输出「测试白名单验证步骤 + 1 分钟回滚快照路径」后才允许推送远程配置
```

## 3. 确定性校验脚本

```bash
# 校验热更活动 JSON 的时间窗、时区、互斥重叠、道具 ID 与奖励安全上限
python3 "$DEV_SKILL_ROOT/skills/20-ops/02-liveops/liveops-event-and-config/scripts/validate_liveops_config.py" \
  <events.json> --max-reward-qty 50000
```

## 4. 关键参考与避坑

- 小游戏高频活服活动模板与奖励节奏：[references/event-templates-minigame.md](references/event-templates-minigame.md)
- 多风格商店皮肤屋、局内轻祝福试穿与三大场景触发式限时活动规范（含防骚扰与纯 IAA 双轨标准）：[references/multi-style-shop-and-trigger-offers.md](references/multi-style-shop-and-trigger-offers.md)
- **兼容铁律**：老版本客户端不认识的新活动 `type` 必须静默跳过，绝不抛异常阻塞进主界面；活动总产出严禁突破既有经济体系的日产出上限，防止通胀破坏长线留存。
