---
name: studio-router
description: >-
  Two-tier master router across the four-domain dev-skill v2.0 Studio Skill OS
  (00-foundation, 10-dev, 20-ops, 30-pub). Detects business domain, project
  engine fingerprint, and task intent, then loads only the minimal matching
  skills in priority order. Use when starting a cross-cutting game dev, liveops,
  or publishing task, switching projects, or when unsure which skill in
  dev-skill to apply.
---

# Studio Router（研 · 运 · 发全域两级总路由器）

当任务横跨多个工程、引擎或业务域（开发 / 运营 / 发行）时，按「**Tier-1 识别域与工程指纹 → 读取共享上下文 → Tier-2 叠加最少必要 Skill**」执行，避免上下文膨胀与跨领域误触发。

## 1. Tier-1：业务域与工程指纹识别

### 1.1 优先核查游戏真实生命周期状态（GameOS + 上下文）、公司主体档案与品质绿灯标识
- **生命周期状态先查（Stage-First Gate）**：涉及任意游戏研发迭代、上线标准体检、策划或运营/发行方案前，必须先核对 **GameOS**（`game-analysis` 版本中心过审/上线版本状态与 `/api/ai/v1/studio-summary`、`game-facts`）及 `<工程>/docs/00-game-context.md`（缺失则先调用 `game-product-context` 建档），明确游戏处于 `prototype / pre_launch / in_review / soft_launch / live_scaling` 哪一阶段。**未上线/过审中游戏严禁越阶段设计「流失老玩家回归召回、多赛季跨服」等后置功能**，必须聚焦 `producer-v1-launch-scope-standard.md` 的 v1.0 全维度上线必达项。
- **公司主体与本地账号保险箱真源**：凡涉及公司名称、统一社会信用代码、注册地址、开户行、微信认证/备案联系人、多端 AppID 对照表或本地开发账号管理，统一查阅 [references/studio-company-profile.md](references/studio-company-profile.md) 及本机脱敏 CLI（`studio-vault/vault_cli.py`，数据库位于 `~/.config/luckygua-studio-vault/vault.db`，仅本机 `127.0.0.1:4399` 可管理，**严禁将任何密码/Secret/API Key/身份证号写入 Git 仓库**）。
- **Foundation 绿灯自动发版检测**：涉及任意游戏工程的研发迭代（Feature / 数值 / 美术 / 音效 / Bug 修复）时，先检查 `<工程>/docs/release-greenlight.json`；若 `"greenlight": true`，表明 QA 已确认音乐/音效/美术/玩法机制/数值/UI/工程 8 维品质全部达标，本轮改动验收通过后**默认自动衔接 `wechat-minigame-export/scripts/release_wx.mjs`**（四端版本号同步 → 影子导出微信 → CDN HTTP 200 → 自动上传微信体验版通道），无需用户每次口头催促。

### 1.2 研发引擎指纹（互斥，一次只选一个）

| 检测信号 | 目标引擎 | 加载引擎 Skill |
|---|---|---|
| `ProjectSettings/ProjectVersion.txt` 存在（如 `code_2`, `code_3`, `mori-rosa`） | 团结 / Unity 2022.3 LTS | `unity-tuanjie` |
| `package.json` 含 `pixi.js` / `vite`（如 `xiaochu2`, `jiancai-rosa`, `code_1`） | PixiJS + TS + Vite 小游戏 | `pixijs-ts-minigame` |
| `project.godot` 存在 | Godot | 按需通过 `skill-author` 新建 |
| `asset_manager` / `game-analysis`（GameOS） / `dev-skill` | 工具链 / AI 原生平台与运营 / 元治理 | 直接进入对应业务域 Skill |

## 2. Tier-2：四域精准路由表

### 00-foundation（基座域）
| 意图信号 | 加载 Skill |
|---|---|
| 选 Skill、跨城路由、体系分层、旧名 `gamedev-router` | `studio-router` |
| **Stage 0 立项选品与投资决策**（顶级 IAA 立项专家定位、扫盘、一票否决、6 维评分、微信/抖音双账经济压测、14 天 Gate 0A/0B/0C 测款止损） | `game-greenlight-selection` |
| 维护/初始化 `00-game-context.md`、对齐研运发卖点与定位 | `game-product-context` |
| 品类顶级竞品对标、五阶段工业化研发管线（水下四表/15m FTUE/14天仿真/漏斗闭环） | `genre-benchmark-pipeline` |
| 复杂多文件需求/运营或投放方案拆解与两阶段自审 | `plan-and-review` |
| 多任务并行开发隔离（同级 `git worktree` + APFS 秒级克隆 `Library`、热点文件拆分、串行 Merge Queue 与主分支串行发版锁） | `parallel-worktree-dev` |
| 造 Skill、改 Skill、归档、同步 Cursor / Antigravity / Claude | `skill-author` |
| 踩坑沉淀、漂移体检、A/B 盲测、成熟度晋升、业界雷达巡检 | `skill-evolver` |

### 10-dev（开发域）
| 意图信号 | 加载 Skill |
|---|---|
| 竞品调研、榜单分析、爬高清参考视频、玩法拆解 | `game-research-ref` |
| 立项方案、系统策划、品类避坑参考（塔防/消除二合） | `game-design-doc` |
| 白盒原型快验、F1–F6 品质底线、运行包 Done Gate | `game-prototype-floors` |
| 数值公式、经济循环、养成曲线、日产出预算与仿真 | `game-balance-economy` |
| 关卡设计、锯齿难度节奏、出怪/首帧密度、槽位压迫/色熵、多档 Bot 胜率校准 | `game-level-design` |
| 9:16 竖屏视口标准、双相机 Pillarbox、居中 Phone 容器 | `portrait-minigame-standard` |
| 2D 纸娃娃实时换装、2-Bone IK、Foot-Lock 零滑步步态 | `paperdoll-2d-ik-rig` |
| 主美定调、参考对标、整屏设计、配色不和谐、质感差、比稿或视觉评审 | 先用 `game-art-direction` 明确项目样板、屏幕职责和证据，再按需交给 UI、出图或动效。纯点评不进入构建发布 |
| 竖屏安全区、胶囊避让、商业漫画 UI、TMP 中文字体烘焙 | `minigame-ui-ux` |
| 打击感、顿帧、震屏、受击反馈、缓动与音画协同 | `gameplay-feel-juice` |
| 生图、改图、参考图出图 | 先按 [宿主生图规则](../../../rules/dev/vertex-image-proxy.mdc) 路由。Codex 和 Antigravity 优先使用内置生图模型，额度耗尽后才按需用 `vertex-media` |
| 生 BGM、生视频、TTS 配音 | `vertex-media` |
| 点名 Vidu、9–16 秒连续镜头、参考主体绑定音色、视频对口型 | `vidu-video-gen` |
| Colab GPU 算力、MiniMax-H3 视频、See-Through 拆层 PSD / UniRig | `colab-gpu-studio` |
| 宫格出图、切图、画面冷暖分层、精灵表/地图参考 | `game-art-pipeline` + `remove-background` |
| 2D 战斗/普攻/技能 AAA 特效制作、黑底光学去黑反预乘、亮底双通渲染、5 层打击编排与流畅攻速节奏 | `game-vfx-pipeline` |
| 角色逐帧走路/飞行循环动画、展示台队列 | `game-anim-pipeline` |
| 短音效（点击/受击/技能/拾取，ElevenLabs） | `game-sfx-gen` |
| 团结引擎微信导出（不关 GUI、影子工程参数化） | `wechat-minigame-export` |
| 微信开发者工具日志、80051、启动诊断 | `wechat-devtools-logs` |
| TapTap 安卓黑屏、裸 JSC 适配、WeTest 准入 | `taptap-minigame-adapt` |
| 首包超限、分包、ArtCdn、CDN dry-run 与上传 | `minigame-cdn-subpkg` |
| 微信/抖音/TapTap/快手/华为多端隔离打包与渠道差异 | `minigame-multiplatform-build` |
| 本地/CloudBase 云存档、激励视频 multiton、转发、GM 封锁 | `minigame-save-liveops` |
| 疑难 Bug/黑屏/闪退四阶段根因排错 | `systematic-debugging` |
| 分引擎防坑与交付自测门禁、构建单测新鲜证据闭环 | `game-qa-verification` |
| Unity 4 层审美与玩家体验 TDD 测试 Agent（L1 几何/字库 + L2 主视觉遮挡/实拍 WCAG 对比度/画风色域 + L3 战斗动画活力 + L4 6 维玩家评审，`com.studio.test-harness` v2.1） | `game-tdd-test-agent` |
| 发版前 8 维全量完整性体验体检清单（基础底座/BGM与SFX声学/美术/UI审美/玩法/性能/活服/包体CDN）与全绿自动上传微信体验版 + 负责人验收单 | `game-release-readiness-gate` |
| 启动/过场提速、并发限流、DrawCall、ASTC 显存与 GC | `game-perf-memory` |

### 20-ops（运营域）
| 意图信号 | 加载 Skill |
|---|---|
| **顶级运营数据驱动版本迭代总控**（GameOS 实测体检、5 维健康分卡、6 大反模式诊断、分层活服方案、ICE 排期与 Keep/Revert 闭环） | `liveops-data-iteration` |
| 埋点字典设计、GameOS（`game-analysis`）数据看板、留存/LTV/关卡漏斗诊断 | `game-telemetry-analytics` |
| 签到/七日/赛季/通行证活动日历、远程热更配置 Schema 与校验 | `liveops-event-and-config` |
| A/B 实验样本量与显著性检验、灰度放量、告警与热修回滚 | `liveops-ab-and-release` |
| IAA 激励/插屏点位、eCPM 诊断、微信 180 天/畅玩权益、混变 IAP 定价 | `minigame-monetization-ops` |
| TapTap 评价/差评归因、微信游戏圈、公告 DevLog、社区口碑 | `player-community-ops` |
| 社交裂变分享卡、群排行/好友助推、抖音侧边栏与订阅召回 | `social-viral-retention` |

### 30-pub（发行域）
| 意图信号 | 加载 Skill |
|---|---|
| 发行立项测算、吸量 CPI 测试、LTV/ROAS 回本周期与 Soft-Launch 门禁 | `publishing-gtm-economics` |
| 四轨全渠道归因协议（广告/UTM/微信Scene/小红书B站口令码反向染色）、创意基因台账与 GameOS BI 回流复盘 | `publishing-attribution-loop` |
| 买量短视频脚本、3 秒钩子/短剧反差、AI 批量出片、5 天素材衰减迭代 | `ua-creative-factory` |
| 可玩广告 Playable Ads、MRAID/微信抖音试玩规范、Pixi 轻量化切片 | `playable-ad-pipeline` |
| 腾讯广告/巨量/千川/TikTok/Meta 买量结构、48h 止损与 ROAS 复盘（草稿优先） | `ua-campaign-ops` |
| 微信搜索/TapTap 商店页、预约转正、Icon 五图宣传视频 ASO/CRO | `storefront-aso-cro` |
| 微信/TapTap/抖音/Steam 实机运营素材包：30fps 实机录制、封面/推广图/5:4 分享卡、10–20s 流畅推广视频与规格校验 | `gameplay-promo-pipeline` |
| 抖音游戏发行人计划/星图达人矩阵、AI 达人脚本包、多端/出海渠道政策 | `channel-creator-publishing` |
| 一句话全自动出游戏软著材料：实机自主跑游戏采图、60页纯代码源程序PDF、一体化设计说明书PDF、申请信息与合规审计 | `game-softcopyright-pipeline` |
| 微信/抖音/TapTap 提审清单、敬请期待改正式上线、软著规则、版号与隐私合规 | `minigame-release-compliance` |

## 3. 加载顺序与命令行验证

1. **红线层优先**：`rules/<domain>/*.mdc` 始终生效。
2. **组合顺序**：共享上下文（如需）→ 规划/排错纪律（如需）→ 引擎（互斥选 1）→ 领域 Skill（按需 1–3 个）→ 验收门禁。
3. **命令行验证路由**：

```bash
python3 "$DEV_SKILL_ROOT/scripts/skillctl.py" route "<用户需求>" --domain ops
python3 "$DEV_SKILL_ROOT/scripts/skillctl.py" route "<用户需求>" --project "<游戏工程路径>"
```
