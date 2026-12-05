---
name: genre-benchmark-pipeline
description: >-
  Orchestrate the 5-stage genre-top benchmark and industrial game production
  pipeline: lifecycle-sliced competitor video analysis, 4-table underwater
  teardown (15m FTUE, 14-day multi-archetype economy, tiered audio dopamine,
  BD vs boss counters), multimodal asset/system production, deterministic
  FTUE/14-day simulation + visual screenshot gates, and soft-launch 5-funnel
  surgery. Use when benchmarking a game against Tier-1 genre leaders, planning
  a systematic full-aspect upgrade, or codifying a reusable production pipeline.
---

# 品类顶级对标与五阶段工业化研发管线（Genre Benchmark Pipeline）

用于把一款「已可玩但像原型/换皮」的游戏，按可复用、可验证、可沉淀的工业化流水线系统性推升到**品类顶级竞品水准**，避免陷入「只照着竞品截图扒皮、却漏掉水下 60% 留存与商业化护城河」的盲区。

## 适用边界

- **做什么**：
  - 统筹「竞品调研拆解 → 水下四表建模 → 资产/系统工业化量产 → 15 分钟 FTUE 与 14 天三画像仿真 + 实机视觉门禁 → 买量验证与五维漏斗外科手术」五阶段闭环。
  - 将团队既有专精 Skill（调研、数值、美术、骨骼、音效、UI、QA、埋点、发行）编排成按阶段推进的 Sprint 流水线，并固化跨项目回流沉淀机制。
- **不做什么**：
  - 不替代各专业 Skill 的底层执行细节（具体生图走 `vertex-media`/`game-art-pipeline`，短音效走 `game-sfx-gen`，具体建包排错走引擎 Skill）。
  - 不允许跳过确定性数值仿真或实机视觉核验直接宣称达到「顶级品质」。

## 五阶段工业化流水线（执行清单）

详细表格模板、参数阈值与拆解清单见 [references/pipeline-templates.md](references/pipeline-templates.md)。

```
- [ ] Stage 1: 分生命周期竞品切片采样（前15m / D3中期 / D7-14卡点 / 商业化弹窗）
- [ ] Stage 2: 产出「水下四表」可执行规格（FTUE节拍 / 14天三画像经济 / 音画多巴胺 / BD克制）
- [ ] Stage 3: 多模态工业化量产（UI与冷暖分层 / 纸娃娃IK与怪动画 / 商业采样音效与响度审计）
- [ ] Stage 4: 双门禁硬验收（15m FTUE + 14天三画像仿真单测 + 影子构建多态截图目检）
- [ ] Stage 5: 小流买量真实验证 + 五维漏斗归因手术 + 跨项目回流 $DEV_SKILL_ROOT
```

### Stage 1：分生命周期竞品视频采集与结构化拆解
- **痛点纠偏**：单看几段零散高光录屏只能抄到水面 UI；必须按 **4 个生命周期切片**（`0–15m 新手首局`、`D3 BD成型与换装`、`D7–D14 卡点与社交`、`激励视频/礼包触发瞬间`）采集 2–3 款品类 T0 标杆（调用 `game-research-ref` + `asset_manager`）。
- 每个切片固定输出「时间轴事件表」（秒级首屏交互、按钮出现时机、卡点出现关卡、强迫/自愿看广告触发条件）。

### Stage 2：「水下四表」可执行逆向规格
在动大规模美术与系统代码前，必须把拆解结果落盘到 `<工程>/docs/` 的 4 张硬规格表（严禁停留在口头感受）：
1. **前 15 分钟 FTUE 渐进解锁表**：`t=0s` 隐藏/锁住非核心入口（仅展示里程碑锁徽章、禁未解锁红点泛滥），配非阻塞金色呼吸引导圈 + 气泡，严查前序任务与解锁依赖（杜绝解锁倒置软锁）。
2. **14 天三画像经济与成长边界表**：定义零广告休闲 / 标准 6 广告 / 重度 10 广告三类画像的 D1/D7/D14 目标关卡、战力、养成阶梯与首 Boss 心跳 TTK（如 12–25s）。
3. **情绪与音画多巴胺分层表**：规划 15–20 轨商业采样音效（点击/普攻/重击/暴击/技能/Boss/3 阶掉落/连点升调/解锁仪式/胜利）+ BGM 压低（Ducking）与 Boss 紧张态切轨。
4. **BD 触发链与 Boss 机制克制表**：至少定义 3 条差异化构筑流派（如暴击连斩 / 流血灼烧 / 护盾反伤）与 3 类 Boss 机制应对，确保长线策略深度。

### Stage 3：多模态资产与系统工业化量产
按优先级分 Sprint 并行推进，每条产线绑定硬校验脚本：
- **Sprint 1（水下地基与合规首屏 — 最先做）**：业界标准启动 Loading 界面（全屏主视觉 + 游戏名 + CADPA 适龄标 + 动态进度条 + 48 字《健康游戏忠告》 + 著作权人/版本号，详见 `minigame-ui-ux` 启动 Loading 规范）+ 商业采样 SFX 资产库（`game-sfx-gen` + `ffmpeg volumedetect` 响度过闸 `-0.5 ~ -3.5 dB` + 引擎分级压缩规则）+ FTUE 渐进解锁与解锁仪式 + 确定性仿真框架。
- **Sprint 2（视觉与手感跃迁）**：主战场冷暖分层（`game-art-pipeline`）、主角/怪物统一骨骼动作与受击反馈（`paperdoll-2d-ik-rig` + `game-anim-pipeline` + `gameplay-feel-juice`）、商业级 UI 视觉统一（`minigame-ui-ux`）。
- **Sprint 3（长线深度与社交竞争）**：BD 构筑与 Boss 机制实装、排行榜/公会/竞技场/赛季活动热更（`liveops-event-and-config` + `social-viral-retention`）。

### Stage 4：自动化数值仿真 + 实机多态视觉门禁（Zero-Blind-Ship）
- **确定性仿真门禁**：在引擎测试集（Unity EditMode NUnit / Pixi Vitest）内直接驱动**真实核心 `GameSession` / `BattleSim`** 跑通：
  1. **15 分钟 FTUE 零软锁测试**：逐帧模拟点击、穿装、任务领取、解锁、Boss 战，断言首 Boss TTK 合理、零卡死、无重复刷同关等状态机 Bug。
  2. **14 天三画像长线审计**：模拟离线收益、每日副本/活动/炼装/激励视频，打印 D1/D3/D7/D14 对照表，强制拦截战力/等级/货币指数通膨或早期毕业。
- **实机多态视觉门禁**：走影子构建（不关 GUI）自动抓取至少 4 态真机截图——**`00_loading_screen` 业界标准启动 Loading 屏（含游戏名、适龄提示、进度条与 48 字健康游戏忠告）**、**`t=0s` 新手纯净锁态**、**功能解锁庆祝仪式态**、**中后期全解锁满界面态**，必须用 `read_file` 逐张目检确认零重叠、零红点泄漏、零 `Missing Script`。

### Stage 5：小流真实验证、五维漏斗手术与资产回流
- 研发封板后进入小流验证（联动 `publishing-gtm-economics` / `ua-creative-factory` / `game-telemetry-analytics` / `liveops-ab-and-release`），严格区分 **`[确定性仿真]` / `[行业基准]` / `[实测数据]`**，按「吸量 CTR → 加载完播 → 15m 留存 → D1 留存 → D7 & ROAS」五维漏斗逐刀定位瓶颈。
- **跨项目沉淀飞轮（每完成一轮 Sprint 必做）**：
  - 单项目数据、调参表与实证截图写进 `<工程>/docs/XX-*.md`；
  - 经实测验证可复用的脚本、模板、公式红线沉淀回 `$DEV_SKILL_ROOT`（优先下沉对应 Skill 的 `references/`，确有独立编排边界才新增顶层 Skill）；
  - 每次沉淀跑 `python3 "$DEV_SKILL_ROOT/scripts/skillctl.py" doctor --sync`（保证 0 错 + 100% 路由回归 + 自动挂载 Antigravity/Cursor），并按实证晋升 `maturity`（`seed → validated → battle-tested`）。

## 关键约定与避坑

- **禁止「只抄水面不补水下」**：先做采样音效 + FTUE 渐进解锁 + 14 天仿真止血，再铺大规模换皮美术，避免精美外壳包着前 3 分钟劝退与第 3 天经济崩盘的空壳。
- **仿真必须驱动真实代码**：严禁用 Excel 手算替代代码仿真——`code_4` 实证显示，用真实 `BattleSim` 跑 15m FTUE 能直接抓出 `StageClear` 窗口期误点 Boss 无限复刷等逻辑真 Bug，以及线性升级公式在 D14 炸到 790 级的隐性通膨。
- **绝不伪造线上指标**：未上线测试前，仿真输出一律标明 `[确定性仿真]`，竞品留存/ROAS 目标一律标明 `[行业基准]`。

## 验证标准

- `<工程>/docs/` 内留存本轮对标拆解与仿真调参实证报告，明确区分 `[确定性仿真]` 与 `[行业基准]`。
- 商业 SFX 全部通过响度与时长机器审计（无 `-10 dB` 以下哑音废条）。
- 15m FTUE 与 14 天三画像确定性测试 100% 通过且无通膨/软锁；项目构建 0 错误且多态实机截图已逐张目检确认。
- 通用方法论已回流 `$DEV_SKILL_ROOT` 并通过 `skillctl.py doctor` 与双端同步校验。
