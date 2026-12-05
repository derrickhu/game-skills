---
name: game-greenlight-selection
description: >-
  Top-tier IAA minigame greenlight and product-selection orchestration pipeline
  (Stage 0 before game-product-context and genre-benchmark-pipeline): defines
  the Chief Greenlight Officer (CGO) mandate, runs global-to-WeChat/Douyin
  arbitrage track scanning, enforces 5 fatal vetoes, scores candidates on a
  6-axis 100-point rubric with deterministic IAA unit-economics stress testing
  (cash-only vs 180-day incentive ROAS, eCPM decay, breakeven CPI), and governs
  the 14-day Gate 0A/0B/0C creative-first and prototype kill funnel. Use when
  selecting a new IAA game concept, evaluating greenlight feasibility, running
  Stage-0 product selection, or deciding Go/Pivot/Kill before full production.
---

# IAA 游戏顶级立项选品与投资决策管线（Stage 0: Game Greenlight Selection）

本技能是工作室工业化研发管线的 **Stage 0 总闸门**（位于 `game-product-context` 与 `genre-benchmark-pipeline` 之前）。目标不是“头脑风暴点子”，而是以**顶级 IAA 立项专家（Chief Greenlight Officer, CGO）**的资本配置与风控视角，在动用数周研发人力前，用确定性数学与 14 天低成本证伪闭环，**高效筛杀 80% 伪需求，锁定赔率最高的纯 IAA 爆款靶点**。

## 1. 顶级立项专家（CGO）定位与适用边界

- **核心定位**：**不对称赔率下的资本配置官 + 第一止损杀手（Chief Capital Allocator & Chief Kill Officer）**——既不是只看玩法酷炫的主策划，也不是只盯单日 CTR 的投手，而是对「**买量成本 CPI × 留存曲线 LT × 日均有效展示 IPU × 衰减后 eCPM × 平台现金/广告金政策 × 团队交付速度**」最终赔率负责的决策大脑。
- **做什么**：
  - 盘点工作室既有产品组合与资产/技术不公平优势（防内部同质化内耗）；
  - 扫描全球（AppMagic/Sensor Tower 迁徙窗）+ 微信畅玩榜/人气榜 + 抖音新游/内容热榜 + 买量素材大盘，完成 **12 候选 → 3 深评 → 1 试点（12:3:1）** 漏斗筛选；
  - 执行 **5 条一票否决红线** + **6 维 100 分制量化评分** + **确定性纯 IAA 单位经济压力测试**（严区分微信 `50% 现金 + 35%/40% 广告金` 与抖音 `90% 现金 + 投放金`，算清现金回本与含激励回本双账）；
  - 统筹 **Gate 0A（纸面经济拍板）→ Gate 0B（3 秒概念吸量视频 + 7 天可玩白盒切片）→ Gate 0C（小流真数据 Go/Pivot/Kill 终裁）** 14 天低成本闭环。
- **不做什么**：
  - 不替代具体系统策划与数值表（立项拍板后交由 `game-design-doc` + `genre-benchmark-pipeline`）；
  - 不替代上线期投放账户实操（交由 `ua-campaign-ops`，且严格遵守 Draft-Only 红线）；
  - **纯 IAA 铁律**：无版号项目严禁把 IAP 内购作为盈利前提，一切财务模型必须按 100% IAA 算正；严禁编造任何未实测数据（必须严格标注 `[行业基准]` / `[模型推演]` / `[实测数据]`）。

## 2. Stage 0 三道门禁工作流（14 天精锐漏斗）

完整 CGO 能力模型、大厂决策机制拆解、6 维逐档评分锚点与 2026 双端 IAA 赛道基准库见 [references/cgo-role-and-scorecard.md](references/cgo-role-and-scorecard.md)；立项评审报告与 7 天测款验收模板见 [references/gate-0-templates.md](references/gate-0-templates.md)；**活题材包装矩阵（Plan A/B/C）与老板级演示视频 6 条硬红线（零静态纸片平移）**见 [references/living-theme-and-demo-craft.md](references/living-theme-and-demo-craft.md)。

```
- [ ] Gate 0A（Day 1–2，纸面选品与经济过筛）：
      1) 盘点工作室已有项目组合、引擎/美术/底座优势与组合风险敞口
      2) 扫描 8–12 个当前赛道，强制执行国内双端饱和度实查（V6），锁定高赔率玩法内核与候选方向
      3) 编写候选 JSON，运行 scripts/iaa_greenlight_scorer.py 执行 6 票否决 + 6 维评分 + 三情景 IAA 经济压测
      4) 产出 <工程>/docs/00-立项选品评审报告.md
- [ ] Gate 0.25（Day 2–4，玩法内核 × 活题材 Plan A / B / C 可视化决策包）：
      1) 拒绝死板抽象方块！针对已锁定玩法内核，至少产出 Plan A / B / C 三套差异化「活题材」包装方案（含实景主概念图）
      2) 严格遵循 references/living-theme-and-demo-craft.md（严禁静态 PNG 纸片平移，必须具备骨骼蠕动/软体形变/多帧循环）制作高质感 15s 演示视频
      3) 运行 scripts/build_decision_board.py 输出交互式 decision_board.html + 三方案横向对比大图，供老板一眼横向拍板
- [ ] Gate 0B（Day 3–9，Creative-First 吸量预演 + 7 天真手感切片）：
      1) 吸量前置：先出 3 条 15s 核心循环演示视频（联动 ua-creative-factory），验 3 秒视觉奇观与 ≥10 个钩子脚本产能
      2) 7 天核心白盒（联动 game-prototype-floors F1–F3）：实装核心机制、前 5 关、关键 ASMR/打击反馈与 ≥3 个原生激励点
      3) 团队盲测过闸：不看文档 10 秒上手、第 3 关通关后主动想点下一关、WebGL 首帧与帧率无硬伤
- [ ] Gate 0C（Day 10–14 / 体验版小流真数据终裁）：
      1) 接入最小埋点（加载/关卡/广告/留存）与合规启动屏，跑小额真实流量或抖音达人内容测款
      2) 对照硬门禁给出终裁：
         - GO：达标 → 初始化 <工程>/docs/00-game-context.md 并转入 genre-benchmark-pipeline 全速工业化量产
         - PIVOT：仅单维短板 → 限 1 次 7 天定向外科手术，复测不过即杀
         - KILL：吸量或核心留存双崩 → 48 小时果断封档，经验回流 $DEV_SKILL_ROOT
```

## 3. 五条一票否决红线（Fatal Vetoes）

任一候选触发以下任意一条，**直接判定 `KILL`，禁止进入详情讨论**：

| 编号 | 红线名称 | 触发条件（满足即毙） |
|---|---|---|
| `V1` | **合规与版权死线** | 无版号但经济模型依赖 IAP；擦边未授权第三方 IP 角色/原图/名称；依赖虚假提现或诱导误点 |
| `V2` | **单位经济倒挂死线** | 基准情景下，**含激励 30 日盈亏平衡 CPI < 赛道中位 CPI × 0.75**，或 **含激励回本周期 > 45 天** |
| `V3` | **3 秒不可理解死线** | 静音看 3 秒实机/概念视频无法瞬间看懂目标、操作与爽点（买量 CTR 必崩） |
| `V4` | **激励点非原生死线** | 缺少 ≥4 个玩家心甘情愿触发的自然痛点激励位，只能靠强插屏或死局硬卡逼看广告 |
| `V5` | **产能与窗口错配死线** | 7–14 天出不了核心可玩切片，或 45 天内完不成商业上线版，或强依赖海量手工关卡/非本团队擅长的高模 3D 管线 |
| `V6` | **国内双端饱和度死线** | 必须实搜微信/抖音母玩法**首发月数与在投换皮数**：凡国内已爆发 **`> 4 个月` 且仿品 `≥ 10 款`** 的单机制老品类（如螺丝/挪车/箭头/沙画/纯 Pixel Flow 换皮），若未做出**跨机制化学耦合或强题材美学代差**，窗口分强制封顶 `≤ 6/15` 并拦截单机制换皮 |

## 4. 六维 100 分量化评分卡（加权总分制）

- **总分裁决线**：`≥ 78 分` 且 0 票否决 → **`GO（进入 Gate 0B）`**；`65–77 分` → **`WATCH / 备选赛马`**；`< 65 分` → **`KILL`**。
- **六维权重**：
  1. **吸量与内容传播力（25 分）**：3 秒视觉奇观、一眼懂规则、抖音切片/主播整活/微信群裂变潜质、预估 CPI 竞争力；
  2. **原生 IAA 变现结构（20 分）**：痛点激励点密度（≥4 处）、日均自然有效展示（目标 5–9 次/日，不靠强制插屏）、目标人群 eCPM 质量；
  3. **长线留存与 180 天激励适配（20 分）**：局外轻养成/收集/建造/排行能否支撑 D7 ≥ 12%、D30 ≥ 4%，吃满微信 2026「180 天 35% 长线激励」与「畅玩玩家权益」；
  4. **赛道窗口期与差异化代差（15 分）**：海外 1–4 个月迁徙窗或国内未固化蓝海 + 明确微创新代差（严避已卷死的普通螺丝/挪车/箭头）；
  5. **团队基因与组合互补（10 分）**：现有引擎/AI 美术音效/Base Kit 复用度、研发周期可控性、与工作室既有项目人群/品类互补不内耗；
  6. **风控与扩张弹性（10 分）**：版权零隐患、程序化/AI 可批量产关防内容枯竭、微信+抖音双端及海外 Web 一鱼多吃弹性。

## 5. 确定性 IAA 立项评分与经济压测脚本

禁止凭感觉心算 LTV / ROAS / 评分。每次选品必须构建候选 JSON 并运行确定性脚本输出实证表格：

```bash
python3 "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/game-greenlight-selection/scripts/iaa_greenlight_scorer.py" \
  <candidates.json> --out <project>/docs/00-立项经济测算明细.md
```

脚本强制执行：
- **5 票否决硬拦截**（含财务公式自动触发 `V2`）；
- **eCPM 阶梯衰减校准**（第 1–3 次 100%、4–6 次 78%、7–10 次 58%、>10 次 40%，杜绝「15 次广告 × 满额 eCPM」的纸面幻觉）；
- **微信双账（50% 裸现金 vs 50% 现金 + 35%/180天或 40%/30天广告金）+ 抖音双账（60% 自然现金 / 90% 投广现金 + 5% 投放金）+ K 因子自然量摊薄**全自动对比。

## 6. 交付与衔接门禁

- 报告必须落盘至 `<工程>/docs/00-立项选品评审报告.md`（严禁写进工作区公共 `docs/`），所有非实测数字显式标注 `[行业基准]` 或 `[模型推演]`；
- Gate 0A 必须给出**单一明确 #1 主推判断**（禁止模棱两可“都不错都可以做”），并附 14 天 Gate 0B/0C 验收红线与止损条件；
- 经决策人拍板后，立即调用 `game-product-context` 落盘 `<工程>/docs/00-game-context.md`，并按需串联 `game-prototype-floors`、`ua-creative-factory` 与 `genre-benchmark-pipeline`。
