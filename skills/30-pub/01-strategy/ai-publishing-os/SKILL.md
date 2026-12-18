---
name: ai-publishing-os
description: >-
  Orchestrate the studio's AI-Agent-Driven Game Publishing & 15-Game Matrix Acquisition Ecosystem
  (Scout -> Capture -> Forge -> 5-Platform Auto-Publish & Creator Kit -> Matrix -> Growth Analyst -> Evolution).
  Operates the five-platform AI publishing pipeline (WeChat Channels, Douyin, Kuaishou, Xiaohongshu, Bilibili),
  builds public Creator Kits with 30fps watermark-free gameplay masters for CPS/Xingtu scaling, manages cross-game
  UnionID matrix routing via GameOS, runs daily 09:00 unattended AI briefs & 48h conversion-pulse evolution
  (Draft-Only), and scales winning acquisition loops across all studio games. Use when launching or operating the
  AI publishing ecosystem, building multi-platform video packs or Creator Kits, configuring cross-game matrix
  traffic loops, or running live publishing data & evolution reviews.
---

# AI 驱动游戏发行与多游矩阵获客操作系统（`ai-publishing-os` v2.4）

本 Skill 是工作室 `30-pub` 发行域的**顶层 AI Agent 发行总控（battle-tested）**，把「**实时热梗与业界最新爆款侦察** → **游戏最新版本真 30fps 实机采录** → **自迭代演化工艺工坊（不断叠高制作上限 + 淘汰老工艺）** → **五平台 AI 全自动错峰发片与身份失效首屏自愈** → **15 游矩阵互导** → **站外定时推送汇报 + 48h 数据裁决** → **工艺账本与技能仓自进化**」闭环化运行。

> **AI 原生人机分工原则**：官号自然流运营（侦察、最新版采录、成片、100/100 质检、五平台精编文案、黄金时段自动错峰发片、站外定时推送汇报、高潜可买量候选单提炼）由 **AI 全托管自动运行**；站点核心只向老板展示**纯净核心数据**与**全站首屏身份失效弹窗**（仅真正掉线或卡验证时弹窗，刷完码后端自动恢复后续队列；临期不打扰）。**付费买量预算/启停、微信/抖音商店提审发外网继续坚守人工确认红线，严禁绕过平台安全验证或越权动预算。**

---

## 一、顶级免费获客「四阶渐进式杠杆金字塔」

只靠 1 个工作室官号单打独斗无法突破冷启天花板；顶级小游戏发行必须按四阶杠杆逐层放大：

| 阶层 | 核心杠杆 | 目标量级 | 达标判据（真数据闸门） |
| :--- | :--- | :--- | :--- |
| **L1 官号五平台赛马** | 视频号 + 抖音 + 快手 + 小红书 + B站一源五吃，用 v6 真人老梗钩子 + 30fps 真机母带低成本测出高完播/高搜索赢家脚本 | 日曝光 `2,000–10,000` | 单条视频号突破 `500+` 播放、小红书突破 `100+` 播放，48h 微信主动搜一搜（`scene 1005/1006/1106`）显著抬升 |
| **L2 外部达人 × CPS 百倍放大** | 把 L1 跑赢的脚本、无水印 30fps 实机母带与样片沉淀至公开领料站（`/creator-kit/:gameKey`），撬动微信 CPS（30%–50% 分成）与抖音发行人计划招募 `50–100` 位中小游戏达人批量分发 | 日曝光 `30,000–300,000+` | `sv_video_authors >= 20`、CPS 有效出单达人持续复产、非官号搜一搜/直达新增占比超过官号 |
| **L3 矩阵内循环 + 社交裂变 + ASO** | 已发正式服的全矩阵游戏开启远端热配互推（高流量轻度游向高百新变现现金牛导流）+ 局内战败求助 5:4 分享卡 + 微信搜一搜关键词/五图优化 | 0 现金复利增长 `20%–40%` | 跨游矩阵点击→激活打通（`clicks > 0`）、老包缺 `launch_scene` 比例压至 `< 15%`、社交裂变进游率大幅跃升 |
| **L4 oCPX 三门禁付费放量** | 仅对同时通过「`click_id` 覆盖 `>= 90%` · 首关通关率 `>= 75%` · 广告曝光率 `>= 85%`」的赢家产品，生成 `Draft-Only` 小预算测试草案 | 规模化可控 ROI 放量 | 14 天百新变现稳定高于目标 CPI，且 D1 防自噬护栏为绿 |

---

## 二、6 大专职发行 Agent 协同编排

| 序号 | Agent 角色 | 复用下游 Skill / 底座 | 核心产出 |
|---|---|---|---|
| 1 | **Scout Agent（爆款侦察官）** | `game-research-ref` + 游戏圈/热评 + 48h 转化脉冲 | 锁定高完播老梗钩子与平台原生语境（视频号爽感 / 小红书睡前场景 / B站开发日志），写入 `creative-gene-bank.json` |
| 2 | **Capture Agent（实机采录官）** | `gameplay-promo-pipeline` + Playwright `canvas.captureStream(30)` | 零改游戏仓抓取真 `30fps` 无水印、无 GM、无黑边纯实机母带（同时供自产成片与外部达人二创） |
| 3 | **Forge Agent（多模态创意工坊）** | `ua-creative-factory` + `vertex-media`（Google Flow Veo 3.1 / Vidu TTS） | 产出「4.5s 真人老梗钩子 + 12s 零抖动 30fps 真机 + 5 轨混音 + 结尾口播游戏名/入口」1080p 成片，强制过 `audit_cinema_video.py --require-brand` **100/100** + 1fps 接触表目检 |
| 4 | **Channel & Matrix Agent（五平台与矩阵官）** | `channel-creator-publishing` + `release-runner/multi-platform-publisher.mjs` + GameOS `/creator-kit` & `/api/publishing/matrix` | 五平台 100 分精编文案入队（严禁假口令）、公开达人领料站上新、受托执行器 10 分钟静默保活 + 一键批准自动发片 + 15 游远端热配互导 |
| 5 | **Growth Analyst Agent（GameOS 增长裁决官）** | `publishing-attribution-loop` + GameOS `/api/publishing/portfolio` · `/exposure-funnel` & `/ecosystem-audit` | 每日 09:00 无人值守 AI 发行晨报 + **曝光→进游 48h 归因脉冲 & 6 大爆款基因实时赛马榜** + 15 游高单产低曝光点火雷达 + 防自噬 D1 护栏 |
| 6 | **Evolution Agent（生态进化官）** | `references/creative-gene-bank.json` + `references/five-platform-automation-pitfalls.md` | 依据真实播放/搜索/留存淘汰低效角度、繁殖赢家钩子变体，并持续把真机实证踩坑与方法论回流至 `$DEV_SKILL_ROOT` |

---

## 三、标准执行流程（从冷启到规模化扩量）

### Step 1 · 游戏生态体检与归因止血（先查底盘再放量）
先拉取 GameOS `/api/publishing/ecosystem-audit` 与 `/api/publishing/portfolio?days=14`：
- 核查 **缺 `launch_scene` 占比**（老版 SDK 若导致 `> 30%` 自然量归因失明，先推新版发外网补齐观测）；
- 核查 **14 天百新变现（`rev_per_100_new_cny`）与 oCPX 三门禁**，锁定「🔥主力放大」现金牛与「漏水待修」产品（首关通关 `< 75%` 或广告曝光率 `< 85%` 严禁盲目买量）。

### Step 2 · 最新版本实机采录 × 实时热梗业界侦察 × 自演化出片（100/100 门禁）
1. **最新版本实机校验（严禁老版本录屏）**：先跑 `ua-creative-factory/scripts/check_creative_freshness.py` 比对目标游戏最新版本号与近期视觉/玩法 Git 提交；凡游戏有更新，先按最新构建重录真 `30fps` 无水印纯实机母带并写 `.capture_meta.json`、同步刷新公开达人领料站（`/creator-kit/:gameKey`）；
2. **先搜当日热梗与业界最新爆款素材**：动笔前必须用 `search_web` + `game-research-ref` 检索当周短视频热梗与同品类近 14 天跑量 Top 素材，落盘《本轮热梗与业界对标侦察单》并从 `ua-creative-factory/references/craft-evolution-ledger.json` 挑选 ≥ 1 项 `frontier_experiments` 前沿技法，严禁触碰 `retired_techniques` 淘汰工艺；
3. 合成 1080p 成片并强制过 `audit_cinema_video.py --require-brand` **100/100** + 1fps 接触表目检，按五平台养号红线（抖音新号严格 1 条/天晚 19:00、快手 ≥6h、小红书零站外词 1 条/天、视频号 1–2 条/天、B 站 2 天 1 条）经 100/100 文案门禁与标题全量查重后**直接自动错峰排期发片**。

### Step 3 · 五平台受托自动发片 + 智能错峰排期预演与挂链补齐
依托本机常驻执行器 `cn.luckygua.release-runner`（`multi-platform-publisher.mjs` + `wx-channels-publisher.mjs`）实现 5 平台（视频号 / 抖音 / 快手 / 小红书 / B站）独立持久化 Profile 保活与一键批准自动发布：
- 批量放量统一走 **「智能错峰排期预演与发射台」**（`POST /api/publishing/channels/jobs/preview-stagger` 透明预演 `2h/4h/6h` 间隔与全工作室跨游戏穿插 → 4 层零重复防线 → 自动跳过 `00:30–08:30` CST 凌晨窗 → 确认后由服务端时间门禁驱动 5 平台并行车道到点自动释出）；
- 详尽平台真机踩坑与错峰调度架构见：[references/five-platform-automation-pitfalls.md](references/five-platform-automation-pitfalls.md)；
- 视频号务必优先打通小游戏挂载关联（消除 `unavailable_not_bo`），同时保证结尾口播 + 置顶首评双引导微信搜一搜。

### Step 4 · 达人/CPS 杠杆 + 15 游矩阵热配 + 09:00 无人值守闭环
- 将 **「🤝 达人与 CPS 放量」** 置为 GameOS 发行中心一级支柱（与发行指挥舱、官号内容工厂、渠道与买量门禁、AI 晨报与体检并列为五大主航道）；
- 跑出高完播/高搜索赢家脚本（如实证均播 750 = 传统老梗 26.8 倍的 H6 玩法平替）后，立即核对 **高佣调价雷达**（确保微信 CPS / 抖音发行人线上真分成拉齐至 45%–55%），配置好官方商务直联卡，将 `/creator-kit` 全矩阵总站推给外部达人与 MCN 放大；
- 在 GameOS 维护 15 游远端 `cross_promo` 规则（并确保已接入矩阵的新版本及时发外网，避免规则挂空 `clicks = 0`）；
- 每日 09:00 自动产出 AI 发行晨报与 Boss 决策卡，48h 按真实数据 Keep / Pivot / Kill 并将实证经验回流技能仓。

### 兼容命令行脚本（单游戏离线直发箱 / 在线审阅大厅 / 进化脚本）
```bash
PUB_OS="$DEV_SKILL_ROOT/skills/30-pub/01-strategy/ai-publishing-os/scripts"

# 1. 生成单日离线直发箱（适合外包/达人手工协作场景）
python3 "$PUB_OS/build_dispatch_box.py" --project <游戏工程路径> [--cadence light_15min|boost_30min]

# 2. 发布 CloudBase COS 高清审阅大厅并同步入队待审
node "$PUB_OS/publish_review_hub.mjs" --spec <review_hub_spec.json> --out-urls <review_urls.json> --enqueue-channels

# 3. 48h 创意基因复盘与进化
node "$PUB_OS/evolve_publishing_loop.mjs" --project <游戏工程路径> --game <game_key> --days 7 --push-gameos --update-gene-bank
```

---

## 四、参考资料与强制红线

- **五平台 AI 自动发片与冷启破池实证防坑手册**：[references/five-platform-automation-pitfalls.md](references/five-platform-automation-pitfalls.md)
- **工作室共享创意基因库**：[references/creative-gene-bank.json](references/creative-gene-bank.json)
- **人机 RACI 权责表与节奏模板**：[references/human-ai-raci-playbook.md](references/human-ai-raci-playbook.md)
- **红线**：① 零编造指标；② 所有花钱/提审/发外网动作严格人工确认（`Draft-Only`）；③ 零绕过平台登录/风控验证码；④ 严禁编造假口令码；⑤ 不给未过 oCPX 三门禁的漏水产品盲灌付费流量。
