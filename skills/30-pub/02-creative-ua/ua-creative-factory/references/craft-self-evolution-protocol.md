# 视频内容自迭代演化协议（Latest Build × Live Trend Radar × Craft Escalation）

本协议将工作室的视频制作管线从「**凭固定经验套老模板**」升级为「**每次必追游戏最新版本 + 每次必先侦察实时热梗与业界最新爆款 + 持续抬升工艺上限 + 数据实证自动淘汰老工艺**」的自演化工业体系。

---

## 一、制片前双强制前置门禁（Gate 0，未过禁止写脚本/合成）

### Gate 0A · 游戏最新版本实机鲜度门禁（Latest-Build-Only）
每次为任意游戏制作新视频前，**严禁默认复用目录里躺着的旧版 `pure_30fps.mp4`**，必须执行确定性检查：
```bash
python3 "$DEV_SKILL_ROOT/skills/30-pub/02-creative-ua/ua-creative-factory/scripts/check_creative_freshness.py" \
  --project <游戏工程绝对路径> \
  --footage <当前纯实机母带.mp4> \
  --trend-brief <本轮侦察单.md>
```
判定标准（Fail-Closed）：
1. 读取目标游戏工程最新版本号（`package.json` 或 Unity `ProjectSettings/ProjectSettings.asset`）与最新视觉/玩法提交（`src/`、`Assets/`、`public/`、`minigame/` 近期 Git Commit）；
2. 对比母带旁路元数据 `<stem>.capture_meta.json`（含 `game_version`、`git_commit`、`captured_at`）及文件修改时间；
3. **凡游戏版本号已升、或存在晚于录屏时间的视觉/UI/角色/关卡/特效提交 → 一律判定 `STALE` 拦截**，必须先按 `gameplay-promo-pipeline` 从最新构建重录真 30fps 无水印纯实机，并写出新版 `.capture_meta.json`（同时刷新公开达人领料站 `/creator-kit` 母带！）。

### Gate 0B · 当日实时热梗 × 业界最新素材双侦察（Scout-First）
**严禁闭门造车吃老本！** 每次写新片脚本前，必须先联网执行两类实时侦察并沉淀 1 份轻量《本轮热梗与业界对标侦察单》（有效期 ≤ 7 天）：
1. **实时热梗雷达（`search_web`）**：
   - 检索当周抖音/快手/视频号/小红书高频热梗、反转对话句式、打工人/睡前/情侣/怀旧情绪热点；
   - 提炼 1–2 个能自然嫁接到本游戏核心爽点的热梗表达（拒绝生硬硬套和过时半年的老烂梗）。
2. **业界最新爆款视频素材对标（`search_web` + `game-research-ref`）**：
   - 检索近 14 天微信小游戏/抖音小游戏同品类（消除/合成/塔防/模拟经营/找物等）最新跑量 Top 视频素材；
   - 拆解对方**前 3 秒如何抓停、镜头如何切入真机、用了什么新剪辑/分屏/音效/配音手法**，明确本轮我们要**超越或吸收的 1 个具体工艺点**。

侦察单必须包含固定四段（`check_creative_freshness.py` 会自动校验字段完整性与 7 天时效）：
```markdown
# 本轮热梗与业界对标侦察单（YYYY-MM-DD · <game_key>）
- 游戏最新版本：<vX.Y.Z @ git_short_hash>（本版本最值得展示的新卖点/新美术/新关卡）
- 今日实时热梗：<1-2 条刚搜到的真实热梗 + 来源/语境 + 嫁接方式>
- 业界最新爆款参考：<1-2 条近 14 天同赛道跑量素材拆解（前3秒/节奏/音效/剪辑亮点）>
- 本轮工艺突破目标：<至少 1 项 craft-evolution-ledger.json 中的 frontier_experiments ID，如 G4_LIVE_HOT_MEME_DUAL_VOICE>
```

---

## 二、工艺世代演化机制（不断叠高上限 + 坚决淘汰老工艺）

工作室所有视频制作技法统一在 [`craft-evolution-ledger.json`](craft-evolution-ledger.json) 中按 **三态生命周期** 管理：

| 状态池 | 含义与执行纪律 |
| :--- | :--- |
| **`active_standards`（当前现役基线）** | 全工作室每支视频必须无条件守住的最低工艺地板（如最新版 30fps 实机、自然光真人 2fps 验帧、5 轨 -14 LUFS 混音、通透 `native_bar`、双 100 分门禁） |
| **`frontier_experiments`（前沿突破试验田）** | 为持续拉高制作上限而设立的新工艺候选（如热梗双人快剪对话、第一人称滑屏无缝切真机、前 3 秒上下分屏手残 vs 满分对比、0.5s ASMR 音效先导、同母带双钩子平行赛马）。**每批新片至少实战验证 1 项！** |
| **`retired_techniques`（永久淘汰黑名单）** | 已被实证低效、穿帮或被新世代全面碾压的老制作方式（如静态截图 zoompan、廉价 2D 卡通开场、10 秒平板长句口播、彩光眼皮提示词、24fps 套 zoom_in、卖惨文案、沿用旧版本录屏）。**`check_creative_freshness.py` 与代码评审一票否决，严禁回潮！** |

---

## 三、48h / 每周自迭代演化闭环（真正自进化，而非一次性文档）

每批新片经 GameOS 自动分发满 **48 小时**（及每周五全盘复盘）后，执行 4 步自动演化写回：
1. **拉真数据**：调用 `game-analysis`（`/api/publishing/channels/overview` + `/api/publishing/portfolio`）按 `creative_id` 和工艺标签拉取五平台真实播放、互动率与同期微信搜一搜新增。
2. **胜负裁决**：
   - **晋升（Promote → `active_standards`）**：某项 `frontier_experiments` 新技法在真实流量池跑赢同平台历史均值 `≥ 1.5x`（或显著拉升互动/完播），正式晋升为新的现役标准，抬升整个工作室的默认工艺下限！
   - **变异（Mutate）**：播放持平但某平台互动亮点突出，保留亮点微调参数继续小批测试；
   - **淘汰（Retire → `retired_techniques`）**：某项旧套路/旧钩子连续 2 批低于同平台基线 50% 或触发平台降权/观众审美疲劳，立即从现役降级移入 `retired_techniques` 永久封存，绝不浪费算力再拍！
3. **写回账本与基因库**：
   - 更新 `ua-creative-factory/references/craft-evolution-ledger.json`（`current_generation`、`active_standards`、`retired_techniques`、`evolution_history`）；
   - 同步更新 `ai-publishing-os/references/creative-gene-bank.json` 与 `evolution/changelog.md`。
4. **验证并全端生效**：运行 `skillctl.py doctor`、`sync-readme`、`sync --apply` 并推送 `$DEV_SKILL_ROOT`，让下一次任意 Agent 制作任何游戏的视频时，自动站在最新的工艺天花板上开工！
