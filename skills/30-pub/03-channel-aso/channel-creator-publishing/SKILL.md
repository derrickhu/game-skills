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
- [ ] Step 3: 搭建 **公开达人领料站（`/creator-kit/:gameKey`）+ 30fps 无水印纯实机母带**：
      - 每个主力游戏公开托管「真 30fps 无水印/无 GM/无黑边纯实机母带 + 100/100 标杆 v6 样片 + 5 平台防查重脚本 + CPS 合作指引」，让中腰部/尾部达人免沟通 1 分钟拿料开剪；
      - 用 `scripts/build_tracking_links.py` 与 `gen_creator_brief_pack.py` 生成标准 UTM、矩阵热配与差异化口令（严禁为未做游戏内兑换 UI 的游戏编造假口令）；
- [ ] Step 4: 严守 **五平台冷启破池差异化铁律** 并按 GameOS 实证闭环放量：
      - **微信视频号**：自然冷启第一主力池，核心瓶颈在于打通小游戏挂载卡片（解决 `unavailable_not_bo`）与首评互动撬动二阶流量池；
      - **小红书**：聚焦「睡前 / 通勤 / 摸鱼 / 强迫症解压」生活方式第一人称切口（避免硬广功能介绍）；
      - **抖音 / 快手**：严禁同账号重复标题连发测试片压权重，坚持 3 秒真人老梗反差 + 错峰发布 + 0 分钟首评置顶；
      - **B 站**：15 秒快节奏买量片天然水土不服，专做 45–90 秒「独立开发实录 / 听劝改版前后对比」中视频；
      - 经 `publishing-attribution-loop` 在 `game-analysis` 按渠道组、达人、主动搜一搜与百新变现复盘，淘汰低效渠道并放大赢家阵地
```

## 3. 全渠道追踪链接与矩阵互推配置脚本

```bash
python3 "$DEV_SKILL_ROOT/skills/30-pub/03-channel-aso/channel-creator-publishing/scripts/build_tracking_links.py" \
  <distribution_plan.json> --out-dir <out_dir>/tracking
```

## 4. 关键参考

- 微信视频号挂链加热金永动机、CPS 推荐组件与联运换量、工作室矩阵互推及小红书/B站口令码 SOP：[references/wechat-channels-cps-matrix-playbook.md](references/wechat-channels-cps-matrix-playbook.md)
- 抖音游戏发行人计划（CPM/CPA/CPS）实操、AI 达人脚本防查重矩阵与 2026 国内+出海全渠道政策对照：[references/douyin-creator-and-channels.md](references/douyin-creator-and-channels.md)
