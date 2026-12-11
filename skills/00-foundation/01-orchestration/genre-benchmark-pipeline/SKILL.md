---
name: genre-benchmark-pipeline
description: >-
  Orchestrate the Tier-0 multi-dimension competitor benchmark workbench and
  5-stage industrial game production pipeline: 10-dimension weighted industry
  scoring (T0-T4 tiering), UI fineness 7-knife microscope (beyond mechanical
  100-score audit floors), lifecycle-sliced competitor video analysis, 4-table
  underwater teardown (15m FTUE, 14-day economy, tiered audio dopamine, BD vs
  boss counters), multimodal asset/system production, deterministic FTUE/14-day
  simulation + visual screenshot gates, and soft-launch 5-funnel surgery. Use
  when benchmarking a game against Tier-0 genre leaders, evaluating current
  industry standing or UI fineness gaps, planning a systematic full-aspect
  upgrade, or codifying a reusable competitor benchmark workbench.
---

# 品类顶级对标工作台与五阶段工业化研发管线（Genre Benchmark Pipeline）

用于解决两个核心命题：① **知己知彼，客观定位现状**——通过跨项目统一的「十维顶级对标工作台 + UI 精细度微观 7 刀」标尺，把任意一款工作室游戏放到品类 T0 标杆面前做实证打分与 ROI 排期（不盲从机械 100 分自动化体检、不照抄重度混变老路）；② **工业化系统跃迁**——把差距转化为可执行、可仿真、可验真的五阶段 Sprint 流水线并回流沉淀。

## 适用边界

- **做什么**：
  - **Stage 0（十维顶级对标工作台）**：用统一 10 大通用维度（`D1–D10`，权重 100%）+ UI 精细度微观 7 刀（`K1–K7`）完成 T0–T4 客观定档，自动产出 Markdown 体检报告、离线交互式 HTML 雷达仪表盘与 PNG 对比图，并按 ROI 排出「先追核心短板、再放大差异化长板」路线图。
  - **Stage 1–5（五阶段工业化流水线）**：统筹「分生命周期竞品视频拆解 → 水下四表建模 → 资产/系统工业化量产 → 15 分钟 FTUE 与 14 天三画像仿真 + 实机多态视觉门禁 → 买量五维漏斗外科手术」闭环。
- **不做什么**：
  - 不替代具体专精 Skill 的底层执行（生图走 `vertex-media`/`game-art-pipeline`，短音效走 `game-sfx-gen`，动效手感走 `gameplay-feel-juice`，UI/字体走 `minigame-ui-ux`）。
  - 不允许跳过实证截图/源码/数据直接拍脑袋打分，更不允许把「无重叠无报错 100 分机械及格」误报为「T0 顶级商业美术精细度」。

## 执行清单（Stage 0 → Stage 5）

- 评分标尺与 UI 精细度微观 7 刀细则见 [references/tier0-benchmark-rubric.md](references/tier0-benchmark-rubric.md)
- 水下四表与工业化模板见 [references/pipeline-templates.md](references/pipeline-templates.md)

```
- [ ] Stage 0: 十维顶级对标工作台定档（D1–D10 实证打分 + UI 精细度 7 刀 + ROI 追赶路线图）
- [ ] Stage 1: 分生命周期竞品切片采样（前15m / D3中期 / D7-14卡点 / 商业化弹窗）
- [ ] Stage 2: 产出「水下四表」可执行规格（FTUE节拍 / 14天三画像经济 / 音画多巴胺 / BD克制）
- [ ] Stage 3: 多模态工业化量产（UI材质活景 / 纸娃娃IK与怪动画 / 商业采样音效与响度审计）
- [ ] Stage 4: 双门禁硬验收（15m FTUE + 14天三画像仿真单测 + 影子构建多态截图目检）
- [ ] Stage 5: 小流买量真实验证 + 五维漏斗归因手术 + 跨项目回流 $DEV_SKILL_ROOT
```

### Stage 0：业界顶级竞品十维对标工作台（知己知彼标准件）
任意游戏在立项评审、大版本封板或需要评估「当前处于业界什么水平、离 T0 标杆差在哪」时，统一运行确定性工作台脚本（零外网依赖、强制每维附实证依据）：

1. **初始化计分卡模板**：
   ```bash
   python3 "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/genre-benchmark-pipeline/scripts/benchmark_workbench.py" \
     --init "<工程>/docs/XX-benchmark-scorecard.json"
   ```
2. **实证打分（必须拆开「机械及格线」与「商业精细度」）**：
   - 先用 `read_file` 裸眼审视最新真机/双分辨率截图（主城、养成、商城/抽卡、实时战斗），结合源码、单测与真实线上数据，按 [references/tier0-benchmark-rubric.md](references/tier0-benchmark-rubric.md) 为 `D1–D10`（首印象与 UI 精细度 15%、角色动画与音画 12%、核心循环与高潮 15%、FTUE 10%、策略深度 10%、中长线终局 10%、轻量化减负与玩家体面度 8%、社交裂变 8%、商业化效率 6%、工程稳定性 6%）打分；
   - 同步用 **UI 精细度微观 7 刀**（`K1 材质厚重感与统一光源` / `K2 单主美画风线稿统一` / `K3 动态活景与微光生命力` / `K4 字体艺术化与数字仪式感` / `K5 战斗舞台层次与打击质感` / `K6 品质梯度与贵气渴望感` / `K7 信息密度与视觉呼吸感`）解剖 `D1`，彻底打破「自动化 UI 审计 100 分却一眼不如 T0 精致」的错觉；
   - **对标维度统一，解法不照搬**：轻量化 IAA 路线在 `D7（轻量化减负与玩家体面度）` 允许并鼓励大幅反超重度混变 T0 竞品，其余短板按 ROI 优先攻克。
3. **一键生成三件套（Markdown 体检报告 + 离线交互 HTML 雷达工作台 + PNG 雷达图）**：
   ```bash
   /usr/bin/python3 "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/genre-benchmark-pipeline/scripts/benchmark_workbench.py" \
     --input "<工程>/docs/XX-benchmark-scorecard.json" \
     --out-md "<工程>/docs/XX-十维对标体检报告.md" \
     --out-html "<工程>/docs/XX-benchmark-workbench.html" \
     --out-png "<产物目录>/benchmark_radar_7knives.png"
   ```
   （若需输出 PNG 雷达图，macOS 优先 `/usr/bin/python3` 以调用系统 Pillow；无 Pillow 时自动降级只输出 Markdown 与含纯 SVG 雷达图的 HTML 仪表盘。）

### Stage 1：分生命周期竞品视频采集与结构化拆解
- **痛点纠偏**：单看几段高光录屏只能抄到水面 UI；必须按 **4 个生命周期切片**（`0–15m 新手首局`、`D3 BD成型与换装`、`D7–D14 卡点与社交`、`激励视频/礼包触发瞬间`）采集 2–3 款品类 T0 标杆（调用 `game-research-ref` + `asset_manager`），输出秒级「时间轴事件表」。

### Stage 2：「水下四表」可执行逆向规格
在动大规模美术与系统代码前，必须把拆解结果落盘到 `<工程>/docs/` 的 4 张硬规格表：
1. **前 15 分钟 FTUE 渐进解锁表**：`t=0s` 隐藏/锁住非核心入口（禁未解锁红点泛滥），配非阻塞呼吸引导与解锁依赖防软锁。
2. **14 天三画像经济与成长边界表**：定义零广告休闲 / 标准 6 广告 / 重度 10 广告三类画像的 D1/D7/D14 关卡、战力、养成阶梯与首 Boss TTK（12–25s）。
3. **情绪与音画多巴胺分层表**：规划 15–20 轨商业采样音效 + BGM Ducking 与 Boss 紧张态切轨。
4. **BD 触发链与 Boss 机制克制表**：至少定义 3 条差异化流派与 3 类 Boss 克制机制，保障长线策略深度。

### Stage 3：多模态资产与系统工业化量产
按 Stage 0 算出的 ROI 排期分 Sprint 推进，每条产线绑定硬校验脚本：
- **地基与合规首屏**：业界标准启动 Loading（`minigame-ui-ux`）+ 商业采样 SFX（`game-sfx-gen` + `ffmpeg volumedetect` `-0.5 ~ -3.5 dB`）+ FTUE 渐进解锁 + 确定性仿真框架。
- **视觉精细度与手感跃迁**：按 UI 7 刀定向治理（手绘材质贴图替代纯色圆角矩形、统一画风线稿、2D Shader 扫光与环境微光活景、艺术字标题与打击层叠 VFX，`game-art-pipeline` / `minigame-ui-ux` / `game-vfx-pipeline` / `gameplay-feel-juice`）。
- **长线深度与轻社交裂变**：百关后终局跑道、周赛云榜、聚义堂/好友借将与群榜等轻协作闭环（`liveops-event-and-config` + `social-viral-retention`）。

### Stage 4：自动化数值仿真 + 实机多态视觉门禁（Zero-Blind-Ship）
- **确定性仿真门禁**：在引擎测试集内直接驱动真实核心 `GameSession` / `BattleSim` 跑通「15 分钟 FTUE 零软锁」与「14 天三画像长线经济审计」，强制拦截软锁与指数通膨。
- **实机多态视觉门禁**：走影子构建自动抓取至少 4 态真机截图（`00_loading_screen`、`t=0s` 新手纯净锁态、解锁/抽卡高潮态、中后期全解锁满界面态），用 `read_file` 逐张裸眼对照 UI 7 刀目检。

### Stage 5：小流真实验证、五维漏斗手术与资产回流
- 研发封板后进入小流验证（联动 `publishing-gtm-economics` / `ua-creative-factory` / `game-telemetry-analytics` / `liveops-ab-and-release`），严格区分 **`[实机截图]` / `[源码实查]` / `[确定性仿真]` / `[行业基准]` / `[生产数据]`**，按「吸量 CTR → 加载完播 → 15m 留存 → D1 留存 → D7 & ROAS」五维漏斗逐刀止血。
- **跨项目沉淀飞轮**：单项目计分卡、HTML 工作台与实证报告放 `<工程>/docs/`；通用方法论与脚本回流 `$DEV_SKILL_ROOT` 并执行 `python3 "$DEV_SKILL_ROOT/scripts/skillctl.py" doctor --sync`（0 错 + 100% 路由回归 + 双端同步）。

## 关键约定与避坑

- **严禁拿「机械体检 100 分」当「T0 顶级精致」**：无重叠/达对比度仅代表工程及格（`~70 分`）；不跑 UI 7 刀就给 `D1` 打 `85+` 属于自欺欺人。
- **对标维度统一，商业化解法差异化**：轻量化 IAA 产品严禁为了追分照搬重度滚服氪金逼肝设计；须以 `D7` 轻量化减负为护城河，以 `D1/D2/D3/D8` 体验追平 T0。
- **仿真必须驱动真实代码，绝不伪造线上指标**：严禁 Excel 手算替代码仿真，严禁混写仿真值与真实线上留存/ROAS。

## 验证标准

- `<工程>/docs/` 留存本轮 `XX-benchmark-scorecard.json`、Markdown 对标体检报告与离线交互 HTML 工作台，且每条分值标注实证口径标签。
- UI 精细度 7 刀均附具体界面截图诊断与可执行轻量化提质方案；ROI 路线图可落到具体 Sprint。
- 15m FTUE 与 14 天三画像仿真单测 100% 通过；多态实机截图已逐张目检；通用沉淀已通过 `skillctl.py doctor --sync`。
