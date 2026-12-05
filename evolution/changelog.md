# Skill 研发体系演进日志

## 2026-12-05 — v2.1.6 全域美术管线与抠图技能默认统一升级为 BiRefNet（`birefnet-general`）杜绝白边

- **`10-dev/03-art-audio/remove-background`**（v1.2.0）：将 `birefnet-general`（`CPUExecutionProvider`）升级为全品类游戏资产唯一默认模型，`isnet-anime` 降级为极少数特例人工回退项，严禁默认用 `isnet-anime` 或手写 flood-fill / 色键导致抗锯齿白边与宽画幅地贴误抠；`rembg_single.py` / `rembg_batch.py` 内置 `--alpha-cutoff 12` 清理边缘微弱白尘杂点。
- **`10-dev/03-art-audio/game-art-pipeline`**（v1.3.1）：Step 3–5 批量抠图命令切换为 `-m birefnet-general`，`crop_trim.py` 同步内置 `--alpha-cutoff 12` 防杂点拖大包围盒，Step 6 新增深色底板边缘零白边目检红线。

## 2026-12-05 — v2.1.5 回流 `mori-rosa` AI 3D 载具自动拆轮、独立转向滚转与 360° 贴地 Contact AO 实证经验

- **`10-dev/03-art-audio/colab-gpu-studio`**（v1.2.0）：在 `references/ai3d-hunyuan3d-blender.md` 新增第 4 节并入库 `scripts/rig_truck_wheels.py`，系统沉淀 Hunyuan3D 单块融合载具在 Blender 5.2.1 下的 D 形轮拱 `EXACT` 布尔挖空 + 外侧浮空碎壳清理、高辨识度 3D 越野轮（顶点色保留）、`bake_space_transform=False` 导出前 180° Z 轴对齐防 Unity 倒车陷阱、以及 Unity 轮体分离挂点（车体弹簧侧倾、四轮贴地独立转向滚转）与离屏 RT 360° 贴地阴影 + 四轮 Contact AO 配方。
- **`10-dev/02-engine/unity-tuanjie`**（v1.4.1）：在 `references/pitfalls.md` 新增两项实机高复用红线——离屏 3D-in-2D 载具零悬浮阴影与多子件局部包围盒归一化规范、以及 MCP Play Mode 验收必扫 TMP SDF 缺字警告（防生僻字/Emoji 静默变空格）。

## 2026-12-05 — v2.1.4 沉淀《墨火问剑》放置刷宝 ARPG 数值架构与防崩盘实战指南

- **`10-dev/01-design/game-balance-economy`**（v1.2.0）：新增 [`references/idle-arpg-loot-balance.md`](../skills/10-dev/01-design/game-balance-economy/references/idle-arpg-loot-balance.md)，回流 `code_4`（《墨火问剑》对标《无尽宝藏》）实证验证的 4 大刷宝数值架构与 6 项确定性 NUnit 回归断言——双曲线防御减伤 $D/(D+160\cdot 1.30^{s-1})$（含 Boss 蓄力重砸破盾心跳律）、指数关卡/Boss/爬塔曲线对齐玩家指数成长、三桶属性聚合与硬上限封顶（唯一 `CalcHeroPower` 真源防漂移）、20 阶炼炉爆率曲线 + 双防非酋保底（10 紫 / 28 橙）+ 幸运科技质量迁移、以及 100% IAA 词缀洗炼/锁词条与 2/4/6 套装长线消耗闭环；同步清理 `meta.json` 个人绝对路径漂移。

## 2026-12-05 — v2.1.3 沉淀微信真机「开开发调试正常/变GM，关开发调试失效」系统性根因与 CloudBase 主备域名铁律

- **跨项目根因复盘与源头统一修复**：`code_3` 与 `code_2` 均踩过微信真机关闭「开发调试」后被 `request 合法域名` 白名单拦截的坑——工作室全线小游戏公众平台统一登记的是 `*.service.tcloudbase.com`，但 `code_2/CloudConfig.cs`、`game-analysis`（`GameManageClient.ts` / `ManagePage.tsx`）与 `publish_sdk`（`PublishAuth.ts` / `PublishAuthTypes.cs` / `auth-protocol.md`）误将未入白名单的 `*.ap-shanghai.app.tcloudbase.com` 设为首选域名且无 `status == 0` 兜底，导致关调试后 `Backend` 登录失败或旁路 `GameManage` fail-closed 失活失去 GM。已将全线主域名统一为 `*.service.tcloudbase.com` 并补齐 `status == 0` 自动回退 `AltUrl`（会话记忆）与 Unity 微信 API 条件编译直调。
- **沉淀到通用技能与门禁文档**：
  - `10-dev/04-platform/minigame-save-liveops`（v1.3.1）：`references/cloud-save-and-ads.md` 新增 §9.3「微信真机 `request 合法域名` 铁律、CloudBase 双域名主备回退与 IL2CPP 微信直调」；
  - `10-dev/02-engine/unity-tuanjie`：`references/pitfalls.md` 与 `references/wechat-project-checklist.md` 新增该高频踩坑条目与「非调试态实机验收」前置检查；
  - `10-dev/05-qa/game-qa-verification`：`references/self-check-unity.md` 与 `references/self-check-pixi.md` 新增 `ap-shanghai.app.tcloudbase.com` 静态扫雷命令与关开发调试真机门禁。
  - 同步沉淀微信游戏圈 `WX.GetGameClubData` 必须显式传 `subKey = ""`（防 WeChatWASM 桥接保留嵌套 `null` 被参数校验拒掉）、统一 `Synced` 事件防 `OnShow` 竞态吞刷新、交互态直调 `RequirePrivacyAuthorize` 与 `auth deny → OpenSetting` 引导。
  - 新增 `minigame-save-liveops`（v1.3.2）§10「微信官方隐私弹窗与原生按钮标准接入规范」并联动更新 `unity-tuanjie` / `game-qa-verification` / `minigame-release-compliance`：固化揭封面即拉起 `WX.RequirePrivacyAuthorize` + 全工程共享单一 `PrivacyAgreed`（含 25s 看门狗）、`WXUserInfoButton` 打开即自动预铺与 `OverlayWatcher` 防穿透、`WXUserInfoButton`（物理像素）与 `WXGameClubButton`（CSS 逻辑像素）坐标系区分、`OpenSetting → GetUserInfo` 拒权自动恢复闭环。

## 2026-12-05 — v2.1.2 固化主/旁路隔离统一发行登录（publish_sdk + OpenID/UnionID/认领码）与改后部署验活研发管线

- **`rules/dev/build-after-change.mdc`**：新增线上服务部署必做要求——改动 `game-analysis`（CloudRun）、`publish_sdk/cloudfunctions/*` 或各游戏 `*-api` 云函数后，构建/单测通过必须直接部署上线并实测 HTTP 200 验活，不再停留在本地 build 让用户看不到效果；涉及微信开发者工具联调的团结小游戏改动同步导出并上传 CDN。
- **`10-dev/04-platform/minigame-save-liveops`（v1.3.0）**：在 `references/cloud-save-and-ads.md` 与 `SKILL.md` 新增第 9 节「统一发行登录主路径、OpenID/UnionID 获取与旁路 GM 管控（全游戏必接管线）」——固化主/旁路物理隔离（登录走独立无状态 `publish_sdk/publish-auth` 或各游戏自有 `*-api` 透传 `unionId`，严禁挂到旁路 `game-analysis`）、`[Identity]` 启动必打本地日志（含命中缓存）、合规设置页 ID 复制 + 版本号 5 连点 6 位认领码（自动重登破 7 天缓存刷 UnionID）、以及 `game-analysis` 同时支持 UnionID 全局通配与单游戏 OpenID / 8 位短码双轨配置。

## 2026-12-05 — v2.1.1 补齐 Antigravity Unity MCP / CloudBase MCP 插件托管与工程一键升级脚手架

- **`game-skills` 插件原生托管 `mcp_config.json`（`scripts/skillctl.py`）**：
  - `sync --target antigravity` 按当前 Profile 动态生成 `~/.gemini/config/plugins/game-skills/mcp_config.json`：包含 `unityMCP`（`http://127.0.0.1:8080/mcp`，Streamable HTTP）与自动探测本机路径的 `cloudbase` MCP（`@cloudbase/cloudbase-mcp`，`INTEGRATION_IDE=antigravity`），并自动避让全局 `~/.gemini/config/mcp_config.json` 同名配置避免冲突；
  - `check-sync` 与 Antigravity 生命周期 Hook 同步覆盖 `mcp_config.json` 漂移检测。
- **`10-dev/02-engine/unity-tuanjie`（v1.4.0）**：
  - 新增零依赖脚本 `scripts/setup_unity_mcp.py`，支持一键为单个或批量团结/Unity 工程安装/升级 `com.coplaydev.unity-mcp#v10.3.0` 并检查本地 `8080` 端口连通性；
  - 更新 `references/unity-mcp-verification.md`，升级推荐版本至 `v10.3.0` 并明确与官方 `using-unity` 插件的分工边界。

## 2026-12-05 — v2.1.0 沉淀跨项目解耦的实机运营素材自动化管线 `30-pub/03-channel-aso/gameplay-promo-pipeline`

将微信小游戏真实后台上传实证打通的「实机录制 → 海报/封面/分享卡渲染控体积 → 真 30fps 流畅推广视频合成 → 渠道硬规格与字数自动审计」完整流水线彻底剥离项目耦合与个人路径，沉淀为跨引擎、跨渠道通用 Skill：

- **新增 `30-pub/03-channel-aso/gameplay-promo-pipeline`**（v1.0.0，`maturity: validated`）：
  - **四阶段完全解耦**：① 分引擎实机采集适配（Unity/Tuanjie APFS 影子克隆 + `Time.captureFramerate=30` 零录屏权限/不关 GUI 锁帧录制、PixiJS/Web、通用 MP4 输入，见 `references/engine-capture-adapters.md`）→ ② JSON Manifest 驱动的无头 Chrome + Lanczos + ffmpeg 最优霍夫曼二分控体积渲染器（`scripts/render_promo_assets.py`，内置 9 类可插拔模板及 `custom_html` 扩展口，零 Pillow 依赖）→ ③ 真 30fps 流畅视频合成器（`scripts/compose_promo_video.py`，同源产出竖版通用、横版品牌舞台与 0 秒纯实机画面，内置时长窗硬护栏与真游戏音轨混音）→ ④ 声明式平台合规审计器（`scripts/audit_promo_pack.py` + `scripts/platform_specs.json`，内置 `wechat_mp` / `taptap` / `douyin` / `steam` 规格表，零代码扩展新渠道）。
  - **实测微信 MP 后台硬红线固化**（`references/platform-specs.md`）：通用封面 `650×250 ≤80KB`（无文字/Logo/蒙层、左侧安全区避让）、详细推广图 `720×1280` & `1280×720 ≤200KB ×3`、5:4 分享图 `500×400`、推广视频严格 `10–20s` H.264+AAC 且恒定 30fps、游戏推广文案 `≤8字`、每条视频独立推广文案 `≤20字`。
- **联动更新**：在 `studio-router`、`storefront-aso-cro` 与 `scripts/skillctl.py` 的 `30-pub` 意图词表中接入交叉引用，保持「策略归 `storefront-aso-cro`、实机物料工业化生产归 `gameplay-promo-pipeline`」的清晰职责边界。
- **核心基础规则与默认自动挂载升级**：
  - 将默认同步目标收敛为 **Antigravity + Cursor**（`--target default`，默认不再同步 Claude Code，仅显式传 `--target claude/all` 时启用）；
  - 写入基础红线 [rules/core/dev-skill-flywheel.mdc](../rules/core/dev-skill-flywheel.mdc) 与 `skill-author`/`skill-evolver`：修改既有 Skill 靠软链直连实时生效；新增/归档 Skill 或修改 Rules 通过 `doctor` 后直接自动执行 `skillctl.py sync --apply`（并支持一键 `doctor --sync`），同时将 `antigravity_sync_hook.py` 升级为静默自动补齐 Antigravity 与 Cursor 软链及 `AGENTS.md`，消除手动同步与反复确认摩擦。

## 2026-12-05 — v2.0.2 回流 `mori-rosa` 免费 Colab 混元 3D-2 + Blender 5.2 混合 3D-in-2D 漫画管线实战

- **`10-dev/03-art-audio/colab-gpu-studio`**（v1.1.0）：新增轨道 C **Hunyuan3D-2 / 2mini + 本机 Blender 5.2.1**（纯 3 步隧道版 `notebooks/colab_hunyuan3d.ipynb`、`scripts/hunyuan3d_cli.py`、`scripts/process_truck_3d_poc.py`、`scripts/process_props_3d.py`、`references/ai3d-hunyuan3d-blender.md`），固化 5 大 Colab 避坑（`torch_constraints.txt` 防 `torchvision::nms` 错配、`transformers==4.46.3` 防 5.x DINOv2 key 失效、本地 NVMe 防 Drive FUSE `SafetensorError`、双子进程防 OOM、`HF_HUB_ENABLE_HF_TRANSFER` 清理）及 Blender 5.2 glTF `QUATERNION->XYZ` / Freestyle 外轮廓墨线 / Unity `ModelImporter.isReadable=true` 规范，并附 `mori-rosa` 9 件资产 Unity MCP 双分辨率实测结论（**B1 512×512 4×MSAA 实时 3D FBX + 独立旋转 3D 炮塔**在锐度、无级漂移与 46~51 DrawCalls 性能上完胜 B2 256px 32 向转盘）。

## 2026-12-04 — v2.0.1 迁移至 `game-skills` 仓库、修复多端同步并落地主动同步触发 Hook

- **统一迁移至 `game-skills` 单一真源**：完成从历史 `dev-skill` 到 `game-skills` 的全量同步与仓库切换，更新 `README.md`、`rules/core/dev-skill-flywheel.mdc`、`studio-router`/`skill-author` 元数据及 `DRIFT_RULES`（同步拦截 `dev-skill` 与 `game-skills` 个人绝对路径硬编码）。
- **升级 `scripts/skillctl.py sync` 原生支持 Antigravity 插件与主动同步检测**：
  - 默认将 `--target antigravity` 同步至 `~/.gemini/config/plugins/game-skills/`（维护 `plugin.json`、`hooks.json`、`skills/` 软链及 `--include-rules` 聚合生成 `rules/AGENTS.md` 并校核 24 KB 单文件上限）；同时兼容保留可选 `--antigravity-config` 写入官方 `entries` Schema；
  - 新增只读子命令 `check-sync` 与 Antigravity 生命周期脚本 `scripts/antigravity_sync_hook.py`（挂载 `SessionStart` + `Stop` 钩子，基于 `drift_hash` 去重防打扰）：一旦 `game-skills` 存在未同步差异，自动唤醒/提示 Agent 主动展示变更并向用户发起同步确认，由用户拍板，不再要求用户手动执行或主动追问；
  - 增强 `is_managed_repo_symlink` 清理逻辑，自动回收旧 `dev-skill` 迁移遗留的失效死链（如已更名的 `gamedev-router`）。

## 2026-12-04 — v2.0.0 升级为「开发 · 运营 · 发行」全域分层 Studio Skill OS，落地 13 个运营/发行/共享基石 Skill 与多端治理引擎

将 `dev-skill` 从单一研发技能库全面重构为**四域统一三级目录（`skills/<domain>/<layer>/<skill-id>/`）**的全生命周期游戏工作室 Skill 操作系统，100% 无损沉淀既有 31 个实战资产，并系统补齐运营（`20-ops`）与发行（`30-pub`）两大支柱：

- **四域三级架构重构与无损迁移**：
  - `00-foundation/`（5）：`gamedev-router` 升级为两级总路由 `studio-router`（保留 `gamedev-router` 别名兼容），迁入 `plan-and-review`、`skill-author`、`skill-evolver`，并借鉴 `coreyhaines31/marketingskills` 新增研运发共享上下文基石 **`game-product-context`**（配套 `templates/game-context.md`）。
  - `10-dev/`（25）：既有 25 个实战研发 Skill 全部零损迁移落位，`05-qa-ops` 归纯为 `10-dev/05-qa/`。
  - `20-ops/`（6，**全新构建**，关闭 `EV-005`）：落地 `game-telemetry-analytics`（+ `check_funnel.py`）、`liveops-event-and-config`（+ `validate_liveops_config.py`）、`liveops-ab-and-release`（+ `ab_significance.py`）、`minigame-monetization-ops`（+ `monetization_diag.py`）、`player-community-ops`、`social-viral-retention`。
  - `30-pub/`（7，**6 新 + 1 迁入升级**）：迁入并强化 `minigame-release-compliance`（补齐 `references/privacy-and-rejection-guide.md`），新增 `publishing-gtm-economics`（+ `roas_simulator.py`）、`ua-creative-factory`、`playable-ad-pipeline`（+ `audit_playable.py`）、`ua-campaign-ops`（借鉴 `appeeky/ua-skills` 强财务护栏 + `ua_roas_audit.py`）、`storefront-aso-cro`、`channel-creator-publishing`（覆盖抖音游戏发行人计划 × 巨量星图与多端出海）。
  - `99-archive/00-deprecated/`（1）：归档历史淘汰项 `gemini-image-gen`。
- **分域红线层升级（`rules/` 5 → 8 条）**：拆分为 `rules/core/`、`rules/dev/`、`rules/ops/`、`rules/pub/`，新增运营数据零编造红线（`no-fabricated-metrics.mdc`）、热更配置安全红线（`liveops-config-safety.mdc`）、买量 Draft-Only 财务与无版号合规护栏（`ua-budget-and-compliance-guardrail.mdc`），并清除个人绝对路径硬编码漂移。
- **治理基建与持续领先引擎（`skillctl.py` v2.0 + Schema v2.0）**：
  - `meta.json` 新增 `domain`、`roles`、`maturity`（`seed` / `validated` / `battle-tested`）、`benchmark_sources` 与 `shared_context_reads`；
  - 升级两级路由（`--domain` + 工程指纹）、角色化 Profile（`dev-unity` / `dev-pixi` / `ops` / `pub` / `producer` / `core` / `full`）、多端同步（`--target cursor|antigravity|claude|all`）与 `sync-readme` 自动地图同步；
  - 新增 `evolution/industry-radar.json` 与 `skillctl.py radar` 命令，常态化追踪 7 大业界标杆与平台官方新政，同时登记 `EV-007` 推动首批运营/发行 Skill 在真实项目中完成 `seed → validated` 验真晋升。

## 2026-12-04 — v1.5.0 打通 Antigravity 原生挂载、补齐双引擎开发前防坑与交付前自测门禁，并回流 Pixi 性能/显存/加载实战经验

- **原生打通 Antigravity 技能发现**：新增 `~/.gemini/config/skills.json`，将 `dev-skill/skills/` 下全部 7 个活跃层级（30 个活跃 Skill，排除 `99-archive`）零拷贝直接挂载至 Antigravity 渐进披露体系，实现 Cursor 与 Antigravity 共享单一真源。
- **`05-qa-ops/game-qa-verification`**（v1.2.0）：新增分引擎开发前防坑与交付前自测门禁清单 [`references/self-check-pixi.md`](../skills/05-qa-ops/game-qa-verification/references/self-check-pixi.md) 与 [`references/self-check-unity.md`](../skills/05-qa-ops/game-qa-verification/references/self-check-unity.md)，将「仅查构建通过」升级为「设计前防坑 + 静态扫雷 + 性能/显存/并发/生命周期/实机视觉全量自测」。
- **`02-engine/unity-tuanjie`**（v1.3.0）：对称补齐 [`references/pitfalls.md`](../skills/02-engine/unity-tuanjie/references/pitfalls.md)，按编译导出、WebGL/WASM GC 与显存、UI/TMP 双分辨率、视觉/音频/活服汇总高频踩坑对照表。
- **`02-engine/pixijs-ts-minigame`**（v1.2.0）与 **`05-qa-ops/game-perf-memory`**（v1.1.0）：回流 `jiancai-rosa` 实证验证的 7 类高复用 Pixi 工程规范——60 FPS `ticker` 禁状态迁移深拷贝与 `WeakSet` 快路径、禁每帧 `Graphics.clear()` 重建与微纹理合批、常驻主场景及高频固定页底壳 `keepPaths` 保活 + 闲时分帧预热防闪兜底、新增大场景统一进离场回收并清切片缓存、过场最小首屏阻塞集 + 全局 `downloadFile` 并发信号量（≤6）防撞微信 10 连接限制、复用容器 `onExit` 先摘除防 `_parentID` 空指针、以及 `128×128` 逐像素高斯 `Texture.fromBuffer`（`PMA+LINEAR`）柔光配方。
- **`rules/dev-skill-flywheel.mdc`**：明确「开工前查引擎 `pitfalls.md` → 交付前走分引擎 `self-check` → 实证后回流 `dev-skill`」三段式闭环。

## 2026-12-03 — v1.4.0 回流 `mori-rosa` 商业化画面、UI/TMP、Unity MCP、音频、云存档与软著实战经验

遵循 Context Budget 红线（保持活跃顶层 Skill 28/28 不膨胀），将 `mori-rosa`（《末日囤货狂》）全周期实机改造中验证有效的方法论精准下沉至 6 个既有 Skill 的 `references/` 与主文档，并正式关闭演化项 **`EV-003`**：

- **`03-art-audio/game-art-pipeline`**（v1.3.0）：新增 [`references/visual-hierarchy-and-color-layering.md`](../skills/03-art-audio/game-art-pipeline/references/visual-hierarchy-and-color-layering.md)，系统总结「2D/2.5D 画面质感统一与冷暖分层方法论」——地面压低饱和度并偏冷（`_SatScale=0.78`、`_GroundTint=(0.86,0.90,0.88)`）托起中景暖木建筑与前景高对比主角、R/G 双通道林缘/深林腐蚀遮罩配方、禁全屏浑浊暖黄滤镜、连续底面去接缝与统一 Art Bible/墨线四刀流自检表。
- **`02-engine/minigame-ui-ux`**（v1.2.0）：新增 [`references/comic-ui-polish-and-tmp.md`](../skills/02-engine/minigame-ui-ux/references/comic-ui-polish-and-tmp.md)，沉淀竖屏 `Width-First`（`matchWidthOrHeight=0`）与 Design Token 字号底线（≥18px）、防进度条畸形/文字偏移重叠排查清单、下半屏轻抽屉原则，以及 Unity TMP 中文字体子集烘焙两大深坑（`FontEngine.UnloadAllFontFaces()` 防句柄缓存乱码 + `AlwaysIncludedShaders` 注册 `Distance Field` 防微信端粉块）。
- **`02-engine/unity-tuanjie`**（v1.2.0，关闭 `EV-003`）：新增 [`references/unity-mcp-verification.md`](../skills/02-engine/unity-tuanjie/references/unity-mcp-verification.md)，固化 Unity MCP Play Mode 运行、Console 零错检查、双分辨率（`1170×2532` + `720×1280`）截图 6 项视觉红线、Missing Script 零容忍，以及团结引擎微信小游戏认证包名标识符四处同步修改规范。
- **`03-art-audio/game-sfx-gen`**（v1.2.0）：补充三层音轨响度基线（BGM `-16.4 LUFS` / 环境底噪 `-20~-21 LUFS` / 短 SFX `-0.5~-3.5dB` 且防 `-40dB` 近哑音废条）、Unity 分级压缩（UI 保留 `44100Hz DecompressOnLoad`）及微信来电/切后台音频恢复监听。
- **`04-platform/minigame-save-liveops`**（v1.2.0）：在 `references/cloud-save-and-ads.md` 补充 Unity/团结端本地主备双槽轮转、128B Base64 网格压缩、12 小时离线结算（负向倒计时离线暂停）以及 CloudBase `tcb:CreateCloudBaseGWAPI` 必设 `PathTransmission: 1` 等实操踩坑。
- **`06-release/minigame-release-compliance`**（v1.1.0）：新增 [`references/softcopyright-guide.md`](../skills/06-release/minigame-release-compliance/references/softcopyright-guide.md)，固化「玩法 + 实机图 + 源码」一体化说明书结构、竖屏双图并排与防孤立表头/标题控制、去竞品词/去 32 位密钥自动扫描与登记表字数精准校验。
- **全局规则层新增 [`rules/dev-skill-flywheel.mdc`](../rules/dev-skill-flywheel.mdc)**（同步写入本机 Antigravity 全局规则 `~/.gemini/config/GEMINI.md`）：建立全项目通用「先查 `dev-skill` 下限参考 → 主动探索更高上限不死板照搬 → 实机验证成功后再回流更新」双向飞轮规范。

## 2026-12-03 — v1.3.0 新增 Colab 远端 GPU 工作站 Skill（视频生成 + 2D 拆层/抠图/微动效）

从 `game2D_duanju` 真实部署与美术实机验收实战中抽象出跨项目可复用技能 **`03-art-audio/colab-gpu-studio`**：

- **双 Notebook + 双零依赖本机 CLI 资产入库**：
  - `notebooks/colab_minimax_h3.ipynb` + `scripts/h3_video.py`：MiniMax-H3（海螺 3.0）音画同出视频远端服务，固化 40G A100 + 83.5G RAM 防 OOM 混量化配方（Qwen3-VL NF4 GPU + Transformer INT8 CPU `block_level` + `use_stream=False` + `reference_image_short_edge=1024`）及 25 分钟空闲自动释放看门狗。
  - `notebooks/colab_2d_studio.ipynb` + `scripts/studio_2d.py`：See-Through / BiRefNet / LivePortrait / Qwen-Image-Layered 四合一 2D 工作站，固化 Python 3.13 下 `uv` 3.12/3.10 隔离环境、`MPLBACKEND=Agg`、`-e ./common` 目录修复、BiRefNet Drive 损坏缓存自动恢复及 T4 (`sm_75`) `fp16` MemEfficient SDPA 补丁。
- **三份实战深度参考（`references/`）**：
  - `colab-ops-playbook.md`（Colab GPU 选型、隧道/异步队列契约、新模型扩展范式）；
  - `video-minimax-h3.md`（帧对齐、Audio-Gate `-26.5dB` 自动换 Seed 重试、RMS 字幕自动对齐、画风一致性）；
  - `art2d-studio-engines.md`（6 类部署报错根因修复，及关键实机复盘：风格化 2D 立绘慎用 LivePortrait + SimplePlane、非统一姿势立绘不可硬切纸娃娃、坚持「1 角色真机验收后再批量铺开」）。
- **同步演进台账**：更新 `gamedev-router` 意图表、关系图边及 `evolution/backlog.json`（登记 `EV-006` 持续验证 See-Through 拆件绑骨与 UniRig 3D 自动绑骨）。

## 2026-12-01 — v1.3.0 沉淀竖屏视口标准与 2D 纸娃娃 IK 骨骼动作体系

- **新增 `02-engine/portrait-minigame-standard`**：沉淀 9:16 / 1080×1920 竖屏标准底座（双相机清屏 + Pillarbox + 居中 `Phone` 容器 + 三分辨率实机验收）。
- **新增 `02-engine/paperdoll-2d-ik-rig`**：沉淀自 `code_4`（《暗影锻锋》）的 Spine 级 2D 换装纸娃娃工程标准（6 段解剖无缝衔接、2-Bone Analytical IK 四肢屈伸、物理 Foot-Lock 零滑步接地步态、3/4 朝右肩后扛剑与手剑一体层级切换、四拍爆发挥砍、以及连续 8 帧+2.5 倍特写质检 SOP）。
- 同步更新 `gamedev-router` 意图表与 `registry.json`，路由回归 100%。

## 2026-12-01 — v1.2.0 回流本机实战经验增强现有 Skill（A 类）

不新增顶层 Skill，全部下沉到既有 Skill 的 `references/` 并升级 SKILL/meta/evals：

- **`pixijs-ts-minigame`**：微信/鸿蒙真机运行时、Tutorial 三件套、踩坑速查。
- **`minigame-save-liveops`**：云存档竞态、`multiton` 激励广告、启动转发、GM 四层封锁。
- **`minigame-ui-ux`**：胶囊/安全区真机细则、UI 案例拆解方法。
- **`game-art-pipeline` / `remove-background`**：提示词三条硬经验、精灵表 QC、分层地图、等距装修、抠图选型红线。
- **`unity-tuanjie` / `wechat-minigame-export`**：微信工程前置清单、`-buildTarget`、任意工程参数化影子导出。
- **`minigame-multiplatform-build` / `minigame-cdn-subpkg`**：先 tt 后 wx、抖音差异、CDN dry-run 与 Hook 模板。
- **`game-balance-economy`**：日产出预算与 `[balance]` 调参检查清单。
- 同步更新 `gamedev-router` 意图表；`EV-004`（导出泛化）在参数化参考中落地。

## 2026-12-01 — v1.1.0 融合业界顶级研发 Skill（superpowers / Unity 官方 / awesome-gamedev / skill-creator）

- **补齐工程纪律层**（融合 `obra/superpowers`）：
  - 新增 `00-meta/plan-and-review`：复杂需求轻量拆解计划 + 两阶段自审（Spec Compliance → Code Quality）。
  - 新增 `05-qa-ops/systematic-debugging`：四阶段根因排错法，禁止盲改碰运气。
  - 强化 `05-qa-ops/game-qa-verification`：引入「未见本轮新鲜命令输出严禁宣称通过」铁律。
- **补齐原型与品质底线**（融合 Unity 官方 `craft-game-floors` + `prototype-fast`）：
  - 新增 `01-design/game-prototype-floors`：单问题白盒原型 + F1–F6 品质底线与运行包 Done Gate。
- **补齐小游戏高频通用系统与主力品类模板**：
  - 新增 `02-engine/minigame-ui-ux`（竖屏安全区、微信/抖音胶囊避让、uGUI/Pixi 双端 UI 规范）。
  - 新增 `04-platform/minigame-save-liveops`（版本化存档迁移、CloudBase、激励视频互斥与防刷）。
  - 在 `01-design/game-design-doc/references/` 下沉两份品类避坑模板（塔防肉鸽、消除/二合），控制顶层 Skill 噪音。
- **升级自迭代引擎与 Context Budget 控制**（`scripts/skillctl.py`）：
  - `sync` 新增 `--profile full|core|unity|pixi`，支持按当前主力引擎/场景精准挂载，自动卸载非当前 profile 的旧软链。
  - `lint` 增加 Context Budget 哨兵（顶层活跃同步 Skill > 28 时告警提醒下沉 `references/` 或切 Profile）。
  - 新增 `eval-plan <skill-id>`：一键生成 With-Skill vs Baseline A/B 盲测评测卡与 assertions 打分表。
  - 新增 `capture`：一键将实战踩坑沉淀写入 `evolution/backlog.json`。

## 2026-12-01 — v1.0.0 体系建库与全量纳管

- 建立 7 层分目录体系（`00-meta` → `06-release` + `99-archive`）与 `rules/` 红线层。
- 纳管本机全部 8 个现有 Skill 与 4 条全局 Rules，其中 `gemini-image-gen` 归档至 `99-archive`。
- 修复 `game-art-pipeline` 生图优先级漂移与 `game-sfx-gen` 秘钥隔离读取。
- 落地确定性治理 CLI `scripts/skillctl.py`（`lint` / `build-registry` / `route` / `test-routing` / `new` / `sync` / `doctor`）。
