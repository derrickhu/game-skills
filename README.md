# game-skills — 游戏工作室全域 Agent Skill 操作系统（开发 · 运营 · 发行）

面向多引擎、多平台游戏研发、活服运营与全域发行的**四域纵深分层、确定性治理、可自迭代演化** Agent Skill 统一基石仓库（当前 **v2.0.0**），遵循 `agentskills.io` 开放标准，单一真源同时驱动 **Cursor / Antigravity / Claude Code**。

## 1. 架构理念（团队实战基石 × 2026 业界顶级范式）

1. **开放标准 + 三级渐进披露**（`agentskills.io` / `skills.sh`）：`SKILL.md`（≤500 行）+ `references/`（细分品类/渠道/政策按需加载）+ `scripts/`（零依赖确定性计算与审计脚本，杜绝模型心算与幻觉）。
2. **四域三级正交分层 + 角色 Profile 裁剪**：彻底告别单轴研发流水线拥挤，统一采用 `skills/<domain>/<layer>/<skill-id>/`（`00-foundation` 基座 / `10-dev` 开发 / `20-ops` 运营 / `30-pub` 发行 / `99-archive` 归档），按角色 Profile（`dev-unity` / `dev-pixi` / `ops` / `pub` / `producer` / `full`）精准挂载，单会话仅加载 13–23 个强相关 Skill。
3. **研运发共享上下文基石**（融合 `coreyhaines31/marketingskills`）：每款游戏在 `<工程>/docs/00-game-context.md` 维护一份精炼真源，对齐「买量承诺 = 商店首屏 = 前 3 分钟实机体验」。
4. **分域强护栏与工程纪律**（融合 `obra/superpowers`、`Unity-Technologies/skills`、`appeeky/ua-skills`、`Innate-Labs/gameops`）：
   - 研发红线：改后必 Build、画质优先走 CDN、Vertex 代理防漂移、分引擎防坑与自测门禁；
   - 运营红线：零编造数据（结论必附口径/时间窗/脚本输出）、活服热更必过 Schema 校验与一键回滚；
   - 发行红线：买量投放一律 **Draft-Only（禁自动烧钱）**、48h 止损规则、无版号严禁内购、禁侵权素材。
5. **内轮实战沉淀 + 外轮业界雷达**：显式区分三阶成熟度（`battle-tested` / `validated` / `seed`）守住团队实战含金量；通过 `evolution/industry-radar.json` + 分域 KPI A/B 盲测（`eval-plan`）保持体系持续走向业界领先。

## 2. 全域分层目录地图

<!-- SKILLCTL:BEGIN -->
> 以下统计与目录地图由 `python3 scripts/skillctl.py sync-readme` 自动编译自 `registry.json`（Schema `2.0.0`）。

- **Skill 总数**：**55**（活跃 **54** / 归档 **1**）
- **域分布**：基座 `00-foundation` (**8**) · 开发 `10-dev` (**29**) · 运营 `20-ops` (**7**) · 发行 `30-pub` (**10**) · 归档 `99-archive` (**1**)
- **成熟度分布（活跃）**：`battle-tested` (**35**) · `validated` (**10**) · `seed` (**9**)
- **分域红线 Rules**：**12** 条 | **知识关系边**：**242** 条

```text
game-skills/
├── rules/                                  # [L0] 分域全局红线（core / dev / ops / pub）
├── skills/
│   ├── 00-foundation/         # 基座域（元治理、总路由与共享上下文） (8)
│   │   ├── 01-orchestration/ (6)
│   │   │   ├── game-greenlight-selection      [○] 顶级IAA小游戏立项选品与投资决策管线（Stage 0）：立项专家CGO定位、国内饱和度V…
│   │   │   ├── game-product-context           [○] 维护研运发三域共享的项目上下文单一事实源（docs/00-game-context.md）…
│   │   │   ├── genre-benchmark-pipeline       [●] 品类顶级对标与五阶段工业化研发管线：分阶段竞品视频拆解、水下四表逆向、多模态工业化量产、1…
│   │   │   ├── parallel-worktree-dev          [●] 多任务并行开发隔离与串行合入发版标准：同级 git worktree + macOS AP…
│   │   │   ├── plan-and-review                [★] 复杂需求轻量任务规划、拆分可执行步骤与两阶段代码自审（Spec -> Code Quali…
│   │   │   └── studio-router                  [★] 研/运/发四域两级总路由器（自动识别业务域、工程指纹与任务意图，兼容旧名 gamedev-…
│   │   └── 02-governance/ (2)
│   │       ├── skill-author                   [★] 在 game-skills v2.0 四域三级仓库中规范化创建、修订、校验与多端同步（Cu…
│   │       └── skill-evolver                  [★] Skill 体系双轮演化：研运发踩坑回流、漂移审计、分域 KPI 盲测、三阶成熟度晋升与业…
│   ├── 10-dev/                # 开发域（策划、双引擎、AI 美术音频、多端平台与工程 QA） (29)
│   │   ├── 01-design/ (5)
│   │   │   ├── game-balance-economy           [★] 战斗/经济数值调优、放置刷宝 ARPG 主数值五道诚实门禁（乘区 eDPS+eHP 诚实战…
│   │   │   ├── game-design-doc                [★] 立项方案、系统策划案、重构方案与制作人通用首版上线范围/内容跑道/经济闭环标准件及工程 d…
│   │   │   ├── game-level-design              [★] 跨品类娱乐化兴趣曲线六拍模型（钩子→探索谷→新能力→抬头→Boss高潮→泄压）、弹药/目标…
│   │   │   ├── game-prototype-floors          [●] 单问题白盒快速原型验证与 F1-F6 六层游戏品质底线（运行包 Done Gate）
│   │   │   └── game-research-ref              [★] 海内外热门游戏榜单调研、asset_manager 高清参考视频采集与竞品玩法拆解
│   │   ├── 02-engine/ (6)
│   │   │   ├── gameplay-feel-juice            [★] 跨引擎打击感、全操作强感知战力正反馈闭环（操作前0误差预计战力+全殿堂置顶里程表滚字战力条…
│   │   │   ├── minigame-ui-ux                 [★] 竖屏安全区、胶囊避让、黄金5级大字阶(26px硬底线/34-40px动词巨钮/去技能小字/…
│   │   │   ├── paperdoll-2d-ik-rig            [★] 2D 纸娃娃换装骨骼与整图多部件分件骨骼标准：2-Bone IK / Foot-Lock …
│   │   │   ├── pixijs-ts-minigame             [★] PixiJS + TS + Vite 架构解耦、微信/鸿蒙真机运行时、性能缓存防坑、新手指…
│   │   │   ├── portrait-minigame-standard     [★] 手机竖屏小游戏（9:16 / 1080x1920）统一视口、Unity 相机 Pillar…
│   │   │   └── unity-tuanjie                  [★] 团结/Unity 2022.3 C#、多系统长线解耦可扩展架构（注册表/IStatCont…
│   │   ├── 03-art-audio/ (7)
│   │   │   ├── colab-gpu-studio               [★] 基于 Google Colab GPU（A100/L4/T4）部署远程开源音画视频（Min…
│   │   │   ├── game-anim-pipeline             [★] 基于视频抽帧对齐的角色逐帧循环动画（走路/飞行）生产与展示台对比导入
│   │   │   ├── game-art-pipeline              [★] 端到端美术管线 + 零裁切fit-inside立绘装框与双指标质检、画面质感统一与冷暖分层…
│   │   │   ├── game-sfx-gen                   [★] ElevenLabs 批量生成游戏短音效 + 三层混合物理建模短音效管线 + 确定性 EB…
│   │   │   ├── game-vfx-pipeline              [★] 业界顶级 2D 战斗/技能特效管线：黑底光学提取、亮底双通渲染、左锚定 0% 割裂全阵天穹…
│   │   │   ├── remove-background              [★] rembg 零白边透明抠图红线：默认统一使用 BiRefNet (birefnet-gen…
│   │   │   └── vertex-media                   [★] 通过 Vertex AI（走 Clash 7897）按决策表生成图片、BGM 音乐、视频与…
│   │   ├── 04-platform/ (6)
│   │   │   ├── minigame-cdn-subpkg            [★] 首包/分包/ArtCdn 与构建前 CDN dry-run、打包 Hook 模板
│   │   │   ├── minigame-multiplatform-build   [★] PixiJS 与 Unity/团结多平台隔离构建、微信/抖音双 SDK 影子导出、侧边栏/…
│   │   │   ├── minigame-save-liveops          [★] 小游戏通用基础能力底座八件套——强制唯一统一包接入（com.gp.publish-sdk …
│   │   │   ├── taptap-minigame-adapt          [★] TapTap Android 裸 JSC + 自绘 WebGL 小游戏适配 7 条铁律与 …
│   │   │   ├── wechat-devtools-logs           [★] 读取本机微信开发者工具日志与模拟器启动诊断，排查 80051、编译与启动报错
│   │   │   └── wechat-minigame-export         [★] 跨项目零硬编码微信+抖音双端统一自动发版流水线（release_minigame.mjs …
│   │   └── 05-qa/ (5)
│   │       ├── game-perf-memory               [★] 小游戏启动/过场提速、Unity 微信切页零 1-2s 卡顿六步架构、点击零延迟六件套、并…
│   │       ├── game-qa-verification           [★] 分引擎（Pixi/Unity/微信小程序）开发前防坑与交付前自测门禁、Feature 视觉…
│   │       ├── game-release-readiness-gate    [★] 业界顶级 8 维全量游戏上线完整性体检门禁（基础底座/音频BGM与SFX声学/美术画质/4…
│   │       ├── game-tdd-test-agent            [★] 业界顶配 4 层跨引擎游戏测试 Agent：L1 几何/字体/安全区/56px触控 + L…
│   │       └── systematic-debugging           [★] 四阶段系统化根因排错法：复现取证、归因追踪、单变量假设验证、纵深防御与踩坑回流
│   ├── 20-ops/                # 运营域（埋点看板、活服活动、A/B 灰度、商业化与社区增长） (7)
│   │   ├── 01-analytics/ (1)
│   │   │   └── game-telemetry-analytics       [★] 标准化小游戏埋点事件字典（publish_sdk v0.4+）、game-analysis…
│   │   ├── 02-liveops/ (3)
│   │   │   ├── liveops-ab-and-release         [○] 线上 A/B 实验样本量估算、双比例显著性检验与小游戏四段式灰度放量/热修回滚 SOP
│   │   │   ├── liveops-data-iteration         [●] 顶级游戏运营数据驱动版本迭代闭环：经分实测体检、5维漏斗与6大反模式诊断、分层活服处方、I…
│   │   │   └── liveops-event-and-config       [●] 小游戏活服活动日历、多风格商店皮肤屋与场景触发式限时活动设计，及远程热更配置 Schema…
│   │   ├── 03-monetization/ (1)
│   │   │   └── minigame-monetization-ops      [★] 小游戏主动决策式高质感 IAA 商业化 UX、广告点位漏斗与 eCPM 诊断、每日观影豪礼…
│   │   └── 04-community/ (2)
│   │       ├── player-community-ops           [○] TapTap 评分与差评归因闭环、微信游戏圈冷启动、抖音评论区维护与去官腔版本 DevLo…
│   │       └── social-viral-retention         [○] 微信/抖音小游戏合规社交裂变分享卡、群排行助推、抖音侧边栏复访与微信订阅消息召回闭环
│   ├── 30-pub/                # 发行域（商业测算、买量素材、可玩广告、投放风控、ASO/达人与合规） (10)
│   │   ├── 01-strategy/ (2)
│   │   │   ├── publishing-attribution-loop    [●] 四轨全渠道归因协议（广告/UTM/微信Scene/口令码反向染色）、创意基因台账、全渠道成…
│   │   │   └── publishing-gtm-economics       [○] 发行立项单位经济测算（CPI 吸量测试、幂律 LTV/ROAS/回本周期仿真）与 Soft…
│   │   ├── 02-creative-ua/ (3)
│   │   │   ├── playable-ad-pipeline           [○] 可玩广告 Playable Ads 全流程：3 秒微循环设计、复用 PixiJS 玩法切片…
│   │   │   ├── ua-campaign-ops                [○] 腾讯广告/巨量引擎/TikTok/Meta 买量计划架构、48h 止损与安全放量审计（严格…
│   │   │   └── ua-creative-factory            [●] AI 买量创意工厂：爆款拆解、3 秒钩子/短剧/副玩法反差 3x3 分镜脚本、联动 Ver…
│   │   ├── 03-channel-aso/ (3)
│   │   │   ├── channel-creator-publishing     [●] 全渠道曝光与合作发行：微信视频号挂链加热金循环、CPS联运/换量、工作室矩阵互推、小红书/…
│   │   │   ├── gameplay-promo-pipeline        [●] 基于游戏真实实机自动化生产并校验微信/TapTap/抖音/Steam 渠道运营素材、推广图…
│   │   │   └── storefront-aso-cro             [○] 微信搜索/TapTap 商店页与预约转正/Steam 及海外双端 Icon、五图、宣传视频…
│   │   └── 04-compliance/ (2)
│   │       ├── game-softcopyright-pipeline    [●] 一句话完成游戏软著全套材料生产与合规校验（真实控游采图、60页纯代码源程序PDF与精确页码…
│   │       └── minigame-release-compliance    [★] 微信/抖音/TapTap 提审清单、TapTap 敬请期待改正式上线、一体化软著材料校验、…
│   └── 99-archive/            # 归档域（已淘汰，不同步任何 Agent） (1)
│       └── 00-deprecated/ (1)
│           └── gemini-image-gen               [●] 已废弃的旧 Gemini API Key 生图脚本（已由 vertex-media 全面替…
├── schemas/                                # v2.0 meta.json / evals.json Schema
├── templates/                              # Skill 脚手架 + 共享 00-game-context.md 模板
├── scripts/skillctl.py                     # v2.0 统一治理 CLI（两级路由 + 多端同步）
├── evolution/                              # backlog.json · changelog.md · industry-radar.json
└── registry.json                           # 全仓编译索引与关系图
```

> 成熟度图例：`[★] battle-tested`（跨项目实证黄金基石）· `[●] validated`（单项目真机/线上验真）· `[○] seed`（吸收业界标杆新建，待实战验真晋升）
<!-- SKILLCTL:END -->

## 3. 日常治理与多端同步命令（`scripts/skillctl.py`）

```bash
export DEV_SKILL_ROOT="/path/to/game-skills"
cd "$DEV_SKILL_ROOT"

# 全仓健康体检（Schema v2.0 lint + 漂移拦截 + 重建 registry + 路由回归 + 业界雷达状态）
python3 scripts/skillctl.py doctor

# 自动刷新 README.md 技能地图与统计
python3 scripts/skillctl.py sync-readme

# 查看业界前沿标杆巡检状态
python3 scripts/skillctl.py radar

# 新建 Skill 骨架（严格三级 <domain>/<layer>/<skill-id>）
python3 scripts/skillctl.py new 20-ops/01-analytics/my-skill --summary "一句话能力边界"

# 两级分层路由模拟（支持 --domain dev|ops|pub 与 --project 工程指纹）
python3 scripts/skillctl.py route "抖音小游戏发行人计划选 CPM 还是 CPA" --domain pub
python3 scripts/skillctl.py route "TapTap 黑屏怎么根因排查" --project /path/to/xiaochu2

# 实战踩坑 / 运营发行突破一键入演化池
python3 scripts/skillctl.py capture --layer 30-pub/02-creative-ua --skill ua-creative-factory \
  --priority P1 --title "短剧前 3 秒冲突钩子实测 CTR 翻倍配方" --reason "实投验证有效"

# 生成含分域 KPI 的 With-Skill vs Baseline A/B 盲测评测卡
python3 scripts/skillctl.py eval-plan ua-campaign-ops

# 检查多端是否存在未同步差异（Antigravity 生命周期 Hook 自动调用，Agent 改完后主动触发）
python3 scripts/skillctl.py check-sync --target all --profile full --include-rules --json

# 按角色 Profile 多端同步（Cursor 软链 + Antigravity 原生插件 ~/.gemini/config/plugins/game-skills 含 hooks.json + Claude Code 软链）
python3 scripts/skillctl.py sync --target all --profile full --include-rules --dry-run
python3 scripts/skillctl.py sync --target all --profile full --include-rules --apply
```

## 4. 秘钥与合规安全约定

- 任何 API Key（`api_key.local`、`.env`、`sa.json`、`*.key` 等）严禁进入仓库（`.gitignore` + `lint` 双重拦截）。
- 本机秘钥统一存放在 `~/.config/dk-skills/<skill>/api_key.local` 或 `~/.config/vertex/config.json`。
- 活跃 Skill 与全局 Rules 禁止硬编码个人绝对路径指向 `dev-skill` / `game-skills`，统一使用 `$DEV_SKILL_ROOT`。
