---
name: channel-creator-publishing
description: >-
  Execute multi-channel game distribution and creator/KOL publishing across
  Douyin Game Creator Program x Xingtu (CPM/CPA/CPS task design, anti-saturation
  topic picking, AI-generated differentiated creator script packs), WeChat
  180-day incentives and Video Channels, TapTap/Kuaishou/Huawei channels, and
  overseas Web/Steam portals (Poki, CrazyGames). Use when launching creator
  campaigns, configuring Douyin 发行人计划 tasks, or planning multi-channel
  publishing strategy.
---

# 渠道矩阵发行与达人内容分发（Channel & Creator Publishing）

2026 年小游戏发行已形成「**微信守基本盘与长线复利 + 抖音星图/发行人内容破圈 + TapTap 口碑冷启动 + 多端/出海增厚长尾**」的立体打法。本技能聚焦低成本撬动达人内容流量与吃满各渠道官方激励政策。

## 1. 适用边界

- **做什么**：抖音「游戏发行人计划 × 巨量星图」任务设计（CPM/CPA/CPS 选型、避开内卷选题、批量为中小达人输出差异化防查重脚本包）、微信视频号/搜索/180 天激励联动、TapTap/快手/华为联运策略、出海 Poki/CrazyGames/Steam 渠道发行手册。
- **不做什么**：不直接执行付钱签单或 API 放款（遵守 `rules/pub/ua-budget-and-compliance-guardrail.mdc` Draft-Only 护栏），不替代工程打包脚本（交由 `minigame-multiplatform-build`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认主力变现模式（IAA/混变）、渠道优先级与可用发行预算
- [ ] Step 2: 制定多端曝光与合作阵地分工（参照 `references/douyin-creator-and-channels.md` 与 `references/wechat-channels-cps-matrix-playbook.md`）：
      - 微信阵地：吃满 180 天长线激励（3 分钟活跃门槛）+ 视频号自营挂链加热金自循环 + 视频号直播 CPS + 搜一搜/游戏圈/PC 桌面端；
      - 零现金/后付费合作杠杆：工作室多游矩阵互推（共享 `UnionID` + 远程热配）+ 微信 CPS 推荐组件/服务商分销（30%–45% 分成）+ 非竞品 1:1 联盟换量；
      - 抖音阵地：设计「游戏发行人计划」任务阶梯（冷启 CPM 冲声量 → 稳定期 CPA/CPS 按激活与收益结算）；
      - 域外种草与商店：小红书 KOC + B站独立开发 Vlog/挑战整活（统一配专属口令码反向染色归因）+ TapTap/华为/快手铺包
- [ ] Step 3: 用 `scripts/build_tracking_links.py` 统一生成全渠道标准 UTM 链接、矩阵互推远程配置与口令码表；配合 `ua-creative-factory/scripts/gen_creator_brief_pack.py` 按 5 类达人人设输出防查重脚本与实机切片包
- [ ] Step 4: 经 `publishing-attribution-loop` 在 `game-analysis` 按渠道组、达人、口令码复盘真实留存、LTV 与 Blended ROAS，淘汰低效渠道并放大赢家阵地
```

## 3. 全渠道追踪链接与矩阵互推配置脚本

```bash
python3 "$DEV_SKILL_ROOT/skills/30-pub/03-channel-aso/channel-creator-publishing/scripts/build_tracking_links.py" \
  <distribution_plan.json> --out-dir <out_dir>/tracking
```

## 4. 关键参考

- 微信视频号挂链加热金永动机、CPS 推荐组件与联运换量、工作室矩阵互推及小红书/B站口令码 SOP：[references/wechat-channels-cps-matrix-playbook.md](references/wechat-channels-cps-matrix-playbook.md)
- 抖音游戏发行人计划（CPM/CPA/CPS）实操、AI 达人脚本防查重矩阵与 2026 国内+出海全渠道政策对照：[references/douyin-creator-and-channels.md](references/douyin-creator-and-channels.md)
