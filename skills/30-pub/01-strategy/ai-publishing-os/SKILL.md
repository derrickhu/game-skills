---
name: ai-publishing-os
description: >-
  Orchestrate the studio's AI-Agent-Driven Game Publishing & 15-Game Matrix Acquisition Ecosystem
  (Scout -> Capture -> Forge -> Channel & Matrix -> Growth Analyst -> Evolution). Builds daily
  ready-to-post human Dispatch Boxes (15 min/day human cadence), manages cross-game UnionID matrix
  routing via GameOS, runs 48h autonomous creative-gene evolution & Boss Decision Cards (Draft-Only),
  and scales winning acquisition loops across all studio games. Use when launching or operating the
  AI publishing ecosystem, building daily/weekly multi-platform dispatch packs, configuring cross-game
  matrix traffic loops, or running 48h publishing evolution reviews.
---

# AI 驱动游戏发行与多游矩阵获客操作系统（`ai-publishing-os`）

本 Skill 是工作室 `30-pub` 发行域的**顶层 AI Agent 生态总控**，负责把「市场侦察 → 实机采录 → 多模态创意生产 → 全渠道直发箱与 15 游矩阵调度 → GameOS 48h 裁决 → 基因库跨游进化」串成**可持续沉淀、越跑越强的获客生态**。

> **铁律**：AI 承担 **85%–90%** 的重活（侦察、录屏、剪片、配图文、装归因、出直发箱、调矩阵草案、48h 算账进化）；人只做 **10%–15%** 的高杠杆动作（真实账号 15 分钟发直发箱、外部合作确认、每周 30 分钟拍板与所有花钱动作 `Draft-Only` 审批），**严禁黑产群控自动登录发号或越权动预算**。

---

## 一、6 大专职发行 Agent 协同编排

| 序号 | Agent 角色 | 复用下游 Skill / 脚本 | 核心产出 |
|---|---|---|---|
| 1 | **Scout Agent（爆款侦察官）** | `game-research-ref` + Web 巡检 + 游戏圈/热评 | 每周 5–8 个同品类高完播 3 秒钩子与热词，写入 `creative-gene-bank.json` |
| 2 | **Capture Agent（实机采录官）** | `gameplay-promo-pipeline` | 锁 30fps 无杂讯高光实机母带（反杀/割草/出金/Boss/失败反转） |
| 3 | **Forge Agent（多模态创意工坊）** | `ua-creative-factory` + `vertex-media` + `colab-gpu-studio` | 一源多出：9:16 短视频、小红书 3:4 精排图集、5:4 分享卡、5 人设达人防查重切片包 |
| 4 | **Channel & Matrix Agent（渠道与矩阵官）** | `channel-creator-publishing` + `scripts/build_dispatch_box.py` + GameOS `/api/publishing/matrix` | 生成标准化「今日 15 分钟直发箱」（含文案/口令/UTM）+ 调度 15 游共享 `UnionID` 跨游互推 |
| 5 | **Growth Analyst Agent（经分裁决官）** | `publishing-attribution-loop` + `scripts/evolve_publishing_loop.mjs` + GameOS `/api/publishing/digest` | 每 48h 自动输出 1 页《老板作战决策卡》（赢家/衰减/漏水/矩阵/oCPX 3 门禁，严守 Draft-Only） |
| 6 | **Evolution Agent（生态进化官）** | `references/creative-gene-bank.json` + GameOS `/api/publishing/decision-cards` | 淘汰连续低效基因，繁殖 `winning` 钩子变体，并把跑通的模板沉淀至 `game-skills` 供全矩阵新游 Day 1 复用 |

---

## 二、标准执行流程（单游戏接入到生态滚雪球）

### Step 1 · 游戏声明式接入（`<project>/publishing-os.json`）
新游戏只需在根目录放置 1 份轻量 `publishing-os.json`（定义 `game_key`、`display_name`、`galaxy`、`brand_account`、`cadence`、`media_sources`、`gift_codes`、`matrix_sources`），即可 100% 接入整套生态，零代码硬编码。

### Step 2 · 一键生成「今日 15 分钟直发箱」（给人类接口人零摩擦执行）
```bash
python3 "$DEV_SKILL_ROOT/skills/30-pub/01-strategy/ai-publishing-os/scripts/build_dispatch_box.py" \
  --project <游戏工程路径> \
  [--date YYYY-MM-DD] \
  [--cadence light_15min|boost_30min]
```
产出目录：`<project>/store/dispatch_box/YYYY-MM-DD/`
- `00_今日15分钟执行卡片.md`：按平台列好「传哪个文件 + 3 选 1 标题 + 正文 + 话题 + 置顶口令评论 + 勾选框」；
- `01_微信视频号/`、`02_小红书/`、`03_B站/`、`04_微信游戏圈与商店/`、`05_达人与换量私信包/`：成品音视频与 `post_copy.txt` 均就地备齐；
- `dispatch_manifest.json`：机器可读分发台账（供归因校验与 GameOS 同步）。

### Step 2b · 发布 CloudBase COS 高清在线审阅大厅（Boss 手机/浏览器秒看直链）
每次产出一批新素材（过 `audit_cinema_video.py` 100/100 门禁后），**必须**执行在线审阅发布并把 HTTPS 直链同步写入 GameOS `promo_creatives.preview_url`；附加 `--enqueue-channels` 即可自动推入 GameOS「🚀 视频号自动发行」待审核队列（严禁越权自动发片，默认 `pending_review`）：
```bash
node "$DEV_SKILL_ROOT/skills/30-pub/01-strategy/ai-publishing-os/scripts/publish_review_hub.mjs" \
  --spec <project>/store/phase2_launch_kit/manifests/review_hub_spec.json \
  --out-urls <project>/store/phase2_launch_kit/review_urls.json \
  --enqueue-channels
```
自动完成：上传 1080p MP4 / 封面 / 小红书图集 / 商店素材至 CloudBase COS CDN → 校验 HTTP 200 → 发布免登录全屏审阅大厅（`https://726f-rosa-env-d7grf78r5dbd37323-1414200063.tcb.qcloud.la/publishing/review/<game_key>/index.html`）→ 自动写入 GameOS「🚀 视频号自动发行」待审核发片单。

### Step 2c · 微信视频号 AI 原生全流程自动发片闭环（审核即发）
依托工作室本机常驻执行器 `cn.luckygua.release-runner`（`game-analysis/scripts/release-runner/wx-channels-publisher.mjs`）+ GameOS `/publishing`「🚀 视频号自动发行」工作台实现**老板仅需审阅点一次通过，后续全自动发布与数据回流**：
1. **一次性零密码扫码绑定**：老板在 GameOS 页内点「🔗 扫码绑定微信视频号」，Runner 实时截取 `channels.weixin.qq.com` 官方二维码弹窗展示，手机微信扫码后会话持久化落盘（`~/.config/luckygua-release-runner/wx-channels-sessions/`）并每 10 分钟静默保活 + 自动拉回粉丝/播放/点赞/评论数据；
2. **三模式审核拍板**：老板看片微调短标题/文案/#话题/挂载小游戏后，选「📝 仅传草稿箱（首跑验通推荐） / 🚀 立即自动发表 / 🕒 定时发表」点一键通过；
3. **自动上传 + 强验真回执**：Runner 自动从 COS 拉取 1080p 成片 → 穿透视频号微前端上传并等待真实转码完成 → 填正文/#话题/短标题 → 尝试挂载小游戏扩展链接 → 提交并回查 `post/list` 截全屏回执图回传 GameOS（若遇微信安全确认二维码，绝不绕过，实时回传扫码确认）。

### Step 3 · 15 游矩阵中控台调度（GameOS `/publishing` →「15 游矩阵中控台」）
按 3 大题材星系（`strategy_td` 策略塔防割草 / `casual_puzzle` 轻度休闲消除 / `narrative_dress` 治愈装扮剧情）在 GameOS 可视化配置 `source_game_key → target_game_key` 远程互推规则：
- 客户端通过 `GET /api/client/v1/game-config` 自动拉取 `cross_promo` 列表（无需重新发版即可开关、换推新游或调权重）；
- 跳转自动携带 `?utm_source=studio_matrix&utm_medium=<slot>&utm_campaign=<campaign>&utm_content=<creative_id>&from_game=<source>` 与专属口令码（如 `MAT01`）。

### Step 4 · 每 48 小时运行自主复盘与基因进化循环（推荐 `/schedule` 托管）
```bash
node "$DEV_SKILL_ROOT/skills/30-pub/01-strategy/ai-publishing-os/scripts/evolve_publishing_loop.mjs" \
  --project <游戏工程路径> \
  --game <game_key> \
  --days 7 \
  [--push-gameos] \
  [--update-gene-bank]
```
自动完成：
1. 拉取 GameOS 实时 7 大渠道组总账、创意基因排行、口令码反向染色、15 游矩阵 WAU 与点击→激活漏斗、oCPX 三项放量门禁；
2. 依据确定性规则对基因打分（`winning` / `fresh` / `fatiguing` / `retired`），可选更新跨游共享 `references/creative-gene-bank.json`；
3. 生成 1 页《老板 48h 作战决策卡》（`<project>/docs/pub_reviews/YYYY-MM-DD-decision-card.md` + `latest-decision-card.md`）；
4. 传 `--push-gameos` 时同步写入线上 `GameOS` `publishing_decision_cards`，负责人在 Web/小程序一键点 **「批准执行 / 暂缓」**。

---

## 三、参考资料与人机边界手册

- 工作室共享创意基因库：[references/creative-gene-bank.json](references/creative-gene-bank.json)
- 详细人机 RACI 权责表与每日/每周时间表：[references/human-ai-raci-playbook.md](references/human-ai-raci-playbook.md)

## 四、强制红线

1. **零编造数据**：所有新增、留存、eCPM、LTV、ROAS 结论必须来自 GameOS 实测库或官方回执，样本不足明示「样本不足」。
2. **Draft-Only 资金与外发红线**：AI 严禁自动登录视频号/小红书/B 站群控发帖，严禁自动开启付费买量、改预算或打开线上 oCPX 生产回传。
3. **不拿漏水产品猛灌付费流量**：若首关通关率 `< 75%` 或广告曝光率 `< 85%`，优先开出研发止血工单，保持免费/矩阵低成本验真。
