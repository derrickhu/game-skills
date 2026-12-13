---
name: publishing-attribution-loop
description: >-
  Establish and audit the end-to-end four-track game publishing attribution and
  BI feedback loop connecting publish_sdk and GameOS (game-analysis): deterministic ad
  click_id/gdt_vid, standardized UTM/matrix/CPS tracking links, WeChat scene
  semantic classification, cross-platform gift-code reverse backfill
  (Xiaohongshu/Bilibili/KOL), creative-gene registries, all-channel Blended
  ROAS cost ledgers, and automated 48h/weekly publishing reviews. Use when
  wiring channel attribution into GameOS (game-analysis), attributing Xiaohongshu/Bilibili
  or Video Channels traffic, auditing Blended ROAS across channels, or building
  the creative-to-BI feedback flywheel.
---

# 全渠道发行归因与 GameOS 回流闭环（Publishing Attribution Loop）

解决游戏发行最致命的断层——「**曝光发出去了，但 GameOS 看不清每个渠道、每个达人、每条创意钩子到底带来多少留存和真实收入**」。本技能以**四轨归因协议 + 创意基因台账 + 全渠道成本总账 + GameOS 反哺行动单**，把所有免费/合作/内容/买量渠道无缝回流到 **GameOS**（服务 `game-analysis`），再把真实胜负结果反哺给 `ua-creative-factory`、`channel-creator-publishing` 与 `ua-campaign-ops`。

## 1. 适用边界

- **做什么**：四轨归因标准落地（广告 `gdt_vid/click_id` + 标准化 `UTM/from_game/cps_id` + 微信 `scene` 语义字典 + 域外口令码 `redeem_attribution` 反向染色）、创意基因登记、全渠道成本/分成录入、归因资产上线前校验、拉取 `game-analysis /api/publishing/digest` 自动生成周度/48h 发行复盘行动单。
- **不做什么**：不直接制作海报视频（交由 `gameplay-promo-pipeline` / `ua-creative-factory`），不直接调用付费广告放量 API（严格遵守 `rules/pub/ua-budget-and-compliance-guardrail.mdc` Draft-Only 红线）。

## 2. 四轨归因闭环架构

```text
  [轨A 付费买量 gdt_vid/click_id]  [轨B 矩阵/CPS/视频号 UTM]  [轨C 微信 scene 语义字典]  [轨D 小红书/B站口令码反向染色]
                                           │
                                           ▼
                            publish_sdk 统一归因采集上报
                                           │
                                           ▼
                  GameOS 发行归因中台 (/api/publishing/*)
         ┌─────────────────┬───────────────────┬──────────────────┐
         ▼                 ▼                   ▼                  ▼
   7大渠道组 Cohort    创意基因排行         全渠道 Blended ROI   oCPX 转化回传
         └─────────────────┴───────────────────┴──────────────────┘
                                           │
                                           ▼
             scripts/generate_pub_review.py → 48h / 周度行动草稿
         (赢家放大 → channel/ua-ops | 衰减换钩子 → ua-creative | 漏水 → liveops)
```

## 3. 标准执行工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，确认产品已接入统一包 `publish_sdk`（`v0.4+`）且已在 `game-analysis/src/shared/games.ts` 登记
- [ ] Step 2: 参照 `references/four-track-attribution-spec.md` 为本次发行的全部渠道生成标准化追踪包：
      - 外部/矩阵/CPS 链接由 `channel-creator-publishing/scripts/build_tracking_links.py` 生成；
      - 买量/内容短视频创意由 `ua-creative-factory/scripts/batch_remix_ua_videos.py` 自动产出 `creative_registry.json`；
      - 小红书/B站/达人口播由 `gen_creator_brief_pack.py` 分配唯一口令码 `gift_code_attribution_map.json`
- [ ] Step 3: 上线/外发前运行 `scripts/validate_attribution_pack.py` 静态校验链接参数、口令码去重、渠道组枚举与创意基因完整性（0 错误放行）
- [ ] Step 4: 将 `creative_registry.json` 与 `gift_code_attribution_map.json` 导入 `game-analysis`（`/api/publishing/creatives` 与 `/api/publishing/gift-codes`），并在有支出时同步录入 `channel_cost_ledger`（`/api/publishing/costs`）
- [ ] Step 5: 进量后启用 **48 小时实时转化脉冲**与周度复盘：
      - **实时领先指标（微信/抖音主动搜一搜）**：单独拆出 `scene 1005/1006/1042/1053/1106` 作为短视频种草的即时转化风向标，不等 D+1 结算即可在 2–6 小时内判断爆款发片是否撬动真实搜索进游；
      - **`anon_id -> openid` 归因拼接**：客户端在静默登录拿到 `openid` 前上报的匿名归因记录必须与后续 `openid` 行为事件确定性关联，避免归因掉链；
      - **缺 `launch_scene` 老包排查门禁**：若全盘 `unknown_missing_scene` 占比 `> 30%`，严禁误判“内容没转化”，必须优先推动接入新版 `publish_sdk` 的线上包发外网补齐观测盲区；
      - 每 48h / 每周运行 `scripts/generate_pub_review.py` 或 GameOS `/api/publishing/portfolio`，按真实留存、百新变现（`rev_per_100_new_cny`）与 oCPX 三门禁（`click_id >= 90%` · 首关通关 `>= 75%` · 广告曝光率 `>= 85%`）反哺素材工厂、渠道投放或研发止血
```

## 4. 确定性工具脚本

```bash
PUB_ATTR="$DEV_SKILL_ROOT/skills/30-pub/01-strategy/publishing-attribution-loop/scripts"

# 1. 上线前校验追踪链接、域外口令码映射、创意基因台账与样本 scene 覆盖率
python3 "$PUB_ATTR/validate_attribution_pack.py" \
  --links tracking_links.json \
  --codes gift_code_attribution_map.json \
  --creatives creative_registry.json

# 2. 拉取 GameOS /api/publishing/digest 自动生成 48h/周度全渠道复盘与 Draft-Only 行动单
python3 "$PUB_ATTR/generate_pub_review.py" \
  --url "http://127.0.0.1:3001/api/publishing/digest?game_key=<game_key>&days=7" \
  --target-cpi 3.5 --target-d1 0.22 --target-roas 1.15
```

## 5. 关键参考与机器可读字典

- 四轨归因协议、7 大渠道组定义、口令码 7 天反向染色规则与 GameOS API 契约：[references/four-track-attribution-spec.md](references/four-track-attribution-spec.md)
- 微信小游戏 `scene` 场景值语义映射标准表：`scripts/wechat_scene_map.json`
