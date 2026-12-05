# Skill 研发体系演进日志

## 2026-12-05 — v2.1.24 升级全链路游戏经营分析与统一经分 SDK v0.4.0 闭环（`game-telemetry-analytics` v1.2.0）

- **`20-ops/01-analytics/game-telemetry-analytics`**（v1.2.0，`validated -> battle-tested`）：围绕 `publish_sdk v0.4.0`、`analytics-ingest v2` 与 `game-analysis`（DWD 6 张日聚合事实表 + 跨游戏 `dim_user_identity` 归因关联 + 双向时钟纠偏 + 分广告位真实 eCPM/抖音校准 + `/api/ai/v1/*` 语义层 API）更新事件字典（`boot_milestone`、`attribution_touchpoint`、`ad_entry_show`/`request`/`error`、`level_*`、`currency_change`、`purchase_complete`、`app_error` 等）与接入排查红线。

## 2026-12-05 — v2.1.23 建立 Foundation 级「QA 品质绿灯标识 → 后续迭代默认自动发版至微信体验版 + CDN」工作室研发标准

将「测试/QA 确认音乐、音效、美术、玩法机制、数值、UI 审美、工程与底座 8 维品质全部达标后打上绿灯标识，此后每次 Feature/版本迭代默认自动走完整微信体验版 + CDN 发版流」正式固化为工作室 `00-foundation` 底座与全局必遵规则：

- **全局必遵规则升级（`rules/dev/build-after-change.mdc`）**：确立双阶段研发交付标准——未绿灯项目仅做本地构建/单测；凡落盘 `<工程>/docs/release-greenlight.json`（`"greenlight": true`）的绿灯项目，后续每次非纯文档迭代须在本轮内自动完成「本地构建/单测/TDD 门禁 → 四端版本号同步 → 影子工程导出微信（不关 GUI）→ 增量上传 CDN 并验活 HTTP 200 → 经开发者工具 HTTP v2 自动上传微信开发/体验版」，任一门禁失败 Fail-Closed 熔断。
- **跨项目零硬编码一键发版脚本（`wechat-minigame-export/scripts/release_wx.mjs`，v1.3.0）**：支持任意 Unity/团结（自动探测 `WxMiniGame.Export`、复用热影子目录、自动改写相对 `file:..` UPM 路径）与 PixiJS/TS 工程，一条命令完成四端版本号同步 → 影子导出 → CDN 增量上传 → `upload_wx.mjs` 微信直传与预览码生成，并支持 `--require-greenlight` 门控。
- **8 维总门禁绿灯签发与晋升 `battle-tested`（`game-release-readiness-gate` v1.2.0）**：`audit_release_readiness.py` 新增 `--stamp-greenlight`（全绿落盘 `docs/release-greenlight.json`）、`--check-greenlight`（快速检测绿灯状态）与 `--ship`（全绿直连 `release_wx.mjs`）。
- **Foundation 上下文与路由联动**：更新 `templates/game-context.md`、`game-product-context` 与 `studio-router`（研发迭代前自动检查 `docs/release-greenlight.json` 自动衔接发版流）。
- **`code_4`（《刷宝大侠》）全链路实证**：使用通用 `release_wx.mjs` 自动完成 `v1.0.2` 四端版本同步、影子导出微信小游戏、CDN 首包 `5f8f9a9d65efb22e.webgl.data.unityweb.bin.txt`（`27.63 MB`，HTTP 200）增量上传、微信开发版直传（实传 `5.38 MB`）及预览二维码生成，并通过 30/30 严审正式签发 `code_4/docs/release-greenlight.json`。

## 2026-12-05 — v2.1.22 沉淀业界顶尖小游戏启动 Loading 工业化标准、团队可复用视觉套件与统一合成管线（`minigame-ui-ux` v1.4.0，`xiaochu2` v2.0.1 实证）

彻底终结各游戏手写代码绘制粗糙适龄绿/蓝方块、生硬半透黑底矩形盒与漏标软著版本号的旧做法，以 `code_2` 为基准进一步升级并固化为全工作室默认研发管线（先在《灵宠消消塔》`xiaochu2` `v2.0.1` 实机上线上线验真，再全量回流技能库）：

- **团队可复用矢量级 Loading 通用套件（`minigame-ui-ux/assets/loading/` + `scripts/render_loading_kit.py`）**：
  - 通过矢量 SVG + 无头 Chrome 确定性渲染 13 件高分透明 PNG 套件，供全工作室所有项目直接复用：
    - 官方 **T/CADPA 1—2021** 适龄提示徽章（修正旧文档颜色错配：`cadpa_8.png` 绿 `8+`、`cadpa_12.png` 蓝 `12+`、`cadpa_16.png` 黄 `16+`）；
    - 三套雕塑感进度条轨道槽（`bar_slot_gold.png` / `bar_slot_jade_gold.png` / `bar_slot_modern.png`，内窗精确对齐 `600×18 px`，装饰总宽 `≤ 770px` 保 21:9 零裁切）；
    - 运行时可复用光泽填充条与流光星芒（`bar_fill_*.png` / `bar_head_glow.png`）；
    - 底部无缝大气暗场渐变底板（`plate_bottom_obsidian.png` / `plate_bottom_jade.png`，零硬边黑盒、零顶部接缝）与《健康游戏忠告》菱纹饰线（`divider_*.png`）。
- **声明式统一封面合成器与三屏安全区验收器（`minigame-ui-ux/scripts/compose_loading_cover.py`）**：
  - 由单游戏 `loading-cover.json` 驱动，遵循真实资质 **「有多少加多少，无则自动隐藏，严禁伪造」** 规范（必含著作权人/48 字忠告/动态版本号，按实有持证自动编排软著登记号、软著版本、证书号、小程序备案号、版号与未来 IP 授权声明，并按 `≤ 792px` 自动折行防 21:9 裁切）；
  - 单一真相源输出 `1080×1920`（`720×1280 × 1.5`）Unity 运行时纯净底图与带同步版本号 `vX.Y.Z` 的微信启动封面，自动像素级对齐 `game.js` `loadingPageConfig`，并生成 `9:16 / 19.5:9 / 21:9` 三屏安全区模拟验收图。
- **规则与排障清单同步加固**：升级 `rules/dev/minigame-base-kit-mandatory.mdc` 第 8 条强制引用团队可复用 Loading 套件；同步在 `unity-tuanjie/references/wechat-project-checklist.md` 沉淀 Unity WeChatWASM 真机非调试态 CDN 域名必须同时加入微信 `request` 与 `downloadFile` 双白名单（否则冷启动报 `url not in domain list`）的实证红线。
- **`xiaochu2`（《灵宠消消塔》`wx53b03390106eff65` `v2.0.1`）实证上线**：Real-ESRGAN 4× 超分主视觉 KV 与清边 Logo + 复用 `jade_gold` 玉金套件与官方 `8+` 徽章 + 补齐真实软著全量信息（`2026SR0617816` / `V1.0.0` / `软著登字第17832097号`）+ 重构 `LoadingScreenView.cs` 实现微信与 Unity 零跳变无缝衔接；9 组 C# 程序集全绿、30/30 NUnit 单测通过、11/11 统一底座严审通过，已完成影子导出、CDN HTTP 200 验活并自动上传微信 `v2.0.1`。

## 2026-12-05 — v2.1.21 升级 `game-tdd-test-agent` & `com.studio.test-harness` 至 v2.2.0：新增跨容器文字防撞、角色纸娃娃像素贴合与 4× 特写、引导点击穿透闭环与启动单封面洁净度审计（`code_4` 92 屏实证）

针对《刷宝大侠》（`code_4`）真人试玩中暴露出的四类旧版测试未覆盖盲区（启动前杂乱战斗封面与 Unity 闪屏/弹窗、帽子/头盔未贴合与马尾穿模、跨容器横幅与极端词缀 UI 压字、武学引导点进去落错页签且界面内无引导），将全套检测能力沉淀升级至 `com.studio.test-harness` **v2.2.0**：

- **跨容器文字碰撞与纵距压线（`UiLayoutAuditor.cs`）**：新增 `CROSS_CONTAINER_TEXT_COLLISION`、`TEXT_VERTICAL_GAP_CRAMPED`、`EMPTY_CONTENT_PANEL` 以及 `LoadingOverlay` 顶层不透明作用域识别，拦截跨容器横幅撞压波次点、词缀撞勾选框、魂晶数字压球、引导框压文字与空白壳体页面。
- **角色纸娃娃像素级贴合审计与 4× 局部特写拼图（`AuditModels.cs` / `render_audit_report.py`）**：新增 `RigAttachmentSpec` / `CaptureRigAttachmentSample`、`RIG_PART_DETACHED`、`RIG_PART_OVERHANG_GAP`、`RIG_HAIR_CLIPPING_HELMET`、`RIG_SPRITE_WHITE_ARTIFACT` 与 `rig_closeup_<profile>.png`，在真实屏幕投影下校验帽子/头盔帽檐高度、前护颊悬空、全包战盔马尾穿模与贴图孤立残丝杂点。
- **引导点击穿透契约 & 启动单封面洁净度（`DualResAuditRunner.cs` / `render_audit_report.py`）**：新增 `AuditScenario.VerifyFlowContract`（实机触发 `Button.onClick.Invoke()` 校验落点子页签、可点目标按钮与界面内连续引导）及 `BOOT_UNITY_SPLASH_ENABLED`、`BOOT_MONITOR_MODAL_ENABLED`、`BOOT_UNITY_LOGO_VISIBLE`、`BOOT_PRELOAD_COVER_MISMATCH`；同步支持 `augmented_report.json` 持久化，确保 Before/After 结案对比完整保留启动与纸娃娃基线指标。
- **`code_4` 92 屏（46 场景 × 双分辨率）实证**：首轮 RED 基线精准拦出 **72 项根因（143 P0 / 135 P1 / 5 P2，均分 77.7）**，全量修复后清零至 **0 P0 / 0 P1 / 0 Console Err（均分 100.0，最低分 98.0）**，45/45 EditMode 单测与 11/11 统一底座严审全绿。

## 2026-12-05 — v2.1.20 升级 `game-greenlight-selection` 至 v1.2.0：补齐 `V6` 国内饱和度红线、活题材 Plan A/B/C 矩阵、零纸片平移演示视频标准与老板可视化决策看板工具

针对 `code_5` 试点中「实查淘汰老旧沙画红海 + 抽象彩块升维活题材 + 杜绝静态纸片平移 + 老板多方案可视化对比决策」的真实复盘，将全套顶级选品与可视化决策能力固化进 Stage 0 管线：

- **国内双端饱和度红线 `V6`**：在 `iaa_greenlight_scorer.py` 与 `cgo-role-and-scorecard.md` 强制校验母玩法国内上线月数与换皮数（超 4 月且 ≥10 换皮自动封顶窗口分 ≤6；超 6 月且 ≥25 换皮无结构性融合直接一票否决）。
- **Stage 0.25 活题材包装与演示视频 6 条硬红线（`references/living-theme-and-demo-craft.md`）**：明确要求每次立项至少产出 Plan A/B/C 三套活题材方案，并明文禁止静态单帧 PNG 纸片人物平移，强制采用多帧序列循环或 2D 多节骨骼/软体挤压形变动态表现。
- **跨项目可视化老板决策看板脚本（`scripts/build_decision_board.py`）**：一键编译三方案并排交互式 `decision_board.html`（实景大图 + 同屏视频播控 + 6 维评分 + 双平台财务卡片）与 2160×1460 横向对比大图。

## 2026-12-05 — v2.1.19 补齐确定性音频母带管线 `master_audio.py` 与 `code_4` 8 维 30/30 全绿闭环（含跨工程 UPM/底座/微信 80082 修复）

将工作室音频后处理从“仅文档规范 + 新生成单轨压限”升级为可对任意存量/新生成音频目录一键执行的广播级母带闭环，并在 `code_4`（《刷宝大侠》）上跑通 8 维上线体验门禁 **30/30 PASS（0 P0 / 0 P1）**：

- **`10-dev/03-art-audio/game-sfx-gen`（v1.3.0）**：新增零三方依赖确定性母带脚本 `scripts/master_audio.py`，支持 BGM 两遍 EBU R128（`-16.4 LUFS` / `-1.5 dBTP` / 可选等功率无缝循环交叉淡化）、环境底噪（`-20.5 LUFS`）、UI 点击音（保高频瞬态 + 0ms 前导裁剪）与战斗/爆装 SFX（自适应峰均比收紧 `<= 18 dB` + `-1.8 dBFS` 峰值限位 + `-10.5 dBFS` RMS 上限防相对 BGM 突跳 + 15ms 防爆音淡出），内置 16kHz PCM 后验门禁并在 `code_4` 20 轨上实证将声学告警由 **10 → 0**；固化「严禁 `ffmpeg -write_xing 0` 破坏 LAME gapless 头导致 24ms 起音延迟」与微信来电/切后台音频恢复红线。
- **`10-dev/04-platform/minigame-save-liveops`**：修复 `scripts/audit_base_kit.py` 对 `noEngineReferences: true` 纯逻辑仿真 `.asmdef`（如 `ShadowForge.Sim.asmdef`）的误报，确保采用 `Assembly-CSharp + 纯 Sim asmdef` 架构的 Unity 工程 11/11 精准通过。
- **`10-dev/05-qa/game-tdd-test-agent`**：更新 `scripts/install_test_harness.py` 生成的影子工程同步逻辑，自动将 `Packages/manifest.json` 中的相对 `file:..` UPM 依赖（如 `com.gp.publish-sdk`）改写为绝对路径，彻底杜绝 `/tmp/*_shadow` 构建找不到本地 UPM 包；同时修复 `publish_sdk` `WxRuntimeDriver.cs` 顶层 `using WeChatWASM;` 宏保护，消除 macOS Standalone Audit Player 编译 `CS0246` 报错。
- **`10-dev/05-qa/game-release-readiness-gate`（v1.1.0）**：在 `code_4`（`v1.0.1`）上达成 **30/30 PASS（0 P0 / 0 P1）**（底座 11/11、20 轨母带 + 微信中断恢复 + 双轨开关、44 屏 100.0 分、45/45 EditMode 单测、10.65MB 代码包与 27.69MB CDN HTTP 200），并内置微信新 AppID `80082`（未开通 `UnityPlugin wxe5a48f1ed5f544b7`）5 秒一键开通诊断指引。

## 2026-12-05 — v2.1.7 回流 AI 3D 人形自动绑骨 + 8 向多动作赛璐璐图集管线与 Colab `kernels`/CUDA 13.0 避坑实证

- **`10-dev/03-art-audio/colab-gpu-studio`**（v1.3.0，`validated -> battle-tested`）：在 `references/ai3d-hunyuan3d-blender.md` 新增第 5 节并入库 `scripts/bake_humanoid_8dir_atlas.py`，沉淀经 `mori-rosa` 5 大丧尸兵种 + Boss（85 只同屏 93~96 DrawCalls）实机验真的「A-Pose + BiRefNet → Hunyuan3D-2 → Blender 5.2.1 17 骨自动绑骨 + 角色空间骨骼方向求解 + 双层漫画墨线（3D 反面外扩 + 2D 抗锯齿外部描边）→ 2048×2048 8 向 12 帧图集与精准脚底锚点」完整方案；同步补充 Colab 避坑 #6（卸载 `requirements.txt` 残留孤儿包 `kernels` 防毒害 `setuptools`、CUDA 13.0 `_check_cuda_version` 绕过与客户端强制校验 `texture_ready: true`）。
- **`10-dev/02-engine/unity-tuanjie`**（v1.4.2）：在 `references/pitfalls.md` 新增「新导入 2048 图集同拍未吃新 `AssetPostprocessor` 导致 `mip=12` 发虚与微信导出白名单双处同步」红线。

## 2026-12-05 — v2.1.6 全域美术管线与抠图技能默认统一升级为 BiRefNet（`birefnet-general`）杜绝白边

- **`10-dev/03-art-audio/remove-background`**（v1.2.0）：将 `birefnet-general`（`CPUExecutionProvider`）升级为全品类游戏资产唯一默认模型，`isnet-anime` 降级为极少数特例人工回退项，严禁默认用 `isnet-anime` 或手写 flood-fill / 色键导致抗锯齿白边与宽画幅地贴误抠；`rembg_single.py` / `rembg_batch.py` 内置 `--alpha-cutoff 12` 清理边缘微弱白尘杂点。
- **`10-dev/03-art-audio/game-art-pipeline`**（v1.3.1）：Step 3–5 批量抠图命令切换为 `-m birefnet-general`，`crop_trim.py` 同步内置 `--alpha-cutoff 12` 防杂点拖大包围盒，Step 6 新增深色底板边缘零白边目检红线。

## 2026-12-05 — v2.1.5 回流 `mori-rosa` AI 3D 载具自动拆轮、独立转向滚转与 360° 贴地 Contact AO 实证经验

- **`10-dev/03-art-audio/colab-gpu-studio`**（v1.2.0）：在 `references/ai3d-hunyuan3d-blender.md` 新增第 4 节并入库 `scripts/rig_truck_wheels.py`，系统沉淀 Hunyuan3D 单块融合载具在 Blender 5.2.1 下的 D 形轮拱 `EXACT` 布尔挖空 + 外侧浮空碎壳清理、高辨识度 3D 越野轮（顶点色保留）、`bake_space_transform=False` 导出前 180° Z 轴对齐防 Unity 倒车陷阱、以及 Unity 轮体分离挂点（车体弹簧侧倾、四轮贴地独立转向滚转）与离屏 RT 360° 贴地阴影 + 四轮 Contact AO 配方。
- **`10-dev/02-engine/unity-tuanjie`**（v1.4.1）：在 `references/pitfalls.md` 新增两项实机高复用红线——离屏 3D-in-2D 载具零悬浮阴影与多子件局部包围盒归一化规范、以及 MCP Play Mode 验收必扫 TMP SDF 缺字警告（防生僻字/Emoji 静默变空格）。

## 2026-12-05 — v2.1.18 沉淀微信游戏圈四步授权闭环与 WeChatWASM 桥接三项根因自动补丁（`code_2` 实证回流）

针对微信小游戏真机「已加游戏圈却领不到奖励、即便已开启隐私授权弹窗仍静默失败」的跨项目隐患，完成客户端、Unity WeChatWASM 桥接层与发版工具全链路加固并升级工作室通用基础设施：

- **定位并自动修补 WeChatWASM 导出层三大隐藏缺陷**：
  1. `unity-sdk/resType.js` 中 `AuthSetting: {}` 未标 `anyKeyWord`，导致 `WX.GetSetting` / `WX.OpenSetting` 回传 C# 前把 `scope.gameClubData` / `scope.userInfo` 全部删空；在 `wechat-minigame-export/scripts/upload_wx.mjs` 内置幂等 `patchUnityWeChatSdkBridge()`，所有 Unity 游戏上传前自动对 `utils.js` 透传 `AuthSetting`（同时在 `publish_sdk` `WxRuntimeDriver.OfferOpenSettingRecovery` 增加空表兜底）。
  2. `sdk.js` 在 `getGameClubData` 自动剥离空/`null` `subKey`，向微信传规范 `[{ type: 1 }, ...]`。
  3. `sdk.js` `WX_OneWayFunction` 的 `fail(res)` 在 `formatResponse` 删字段前将 `errno` / `errCode` 拼入 `errMsg`，避免 `errno 112`（MP 后台《用户隐私保护指引》未声明「收集你的游戏圈信息」）被静默吞掉。
- **游戏圈四步同步与错误精准分流**：在 `unity-tuanjie/references/pitfalls.md`、`wechat-project-checklist.md` 与 `minigame-save-liveops/references/cloud-save-and-ads.md` 固化「`RequirePrivacyAuthorize` → `GetSetting` + `Authorize('scope.gameClubData')` / `OpenSetting` → `GetGameClubData` → 后端解密」闭环，明确区分 `112`（隐私指引未声明）、`privacy permission is not authorized`（未同意隐私弹窗，严禁误匹配 `"authorize"`）与 `auth deny`。
- **`code_2`（《宋江别慌张》）全量实证**：113/113 EditMode 单测全绿，`biehuang-api` 已更新部署（新增 `biehuang_wxSessions` 同步诊断落库）且 `/health` HTTP 200，`v1.0.4` 一条龙阴影导出、CDN HTTP 200 验活并自动上传至微信公众平台。

## 2026-12-05 — v2.1.17 新增全维度游戏上线体验完整性门禁与微信全绿自动发版闭环 `10-dev/05-qa/game-release-readiness-gate`（v1.0.0，`validated`）

补齐工作室从“分项 QA 检查”到“整包发体验版给负责人验玩”的最后一道总闸门，把基础能力底座、BGM/SFX 声学质量、美术画质、4 层 UI 审美、玩法手感、工程性能、活服埋点与微信包/CDN 统一收拢为自动化门禁，全绿自动衔接微信版本上传并输出《负责人体验版验收单》：

- **新增 `10-dev/05-qa/game-release-readiness-gate`（v1.0.0，`maturity: validated`）**：
  - **业界顶级 8 维 42 项完整性清单 `references/industry-experience-checklist.md`**：对标 Nintendo Lotcheck / 腾讯微信小游戏 WeTest / Supercell & Habby IAA / EBU R128 移动音频与 WCAG 2.1 标准，并固化《负责人微信体验版 5 分钟终验清单》（只验高价值主观体验）。
  - **零三方依赖自动化审计与自动发版总控 `scripts/audit_release_readiness.py`**：串联 `audit_base_kit.py`（11 项基础底座）+ 新增 **16kHz PCM `ffmpeg`/`ffprobe` 全音频声学实测**（循环 BGM、5 大核心动词 SFX、哑音废条、首部死静音延迟 `<=35ms`、响度与峰均比、未压缩大 WAV 及微信切后台/来电音频中断恢复）+ 美术 ASTC 4×4/字库/动作/5:4 分享图与启动封面校验 + `com.studio.test-harness` 4 层实机账本与 L4 6 维评分核验 + `Missing Script`/`Update()` GC/单测 XML/帧耗时预算 + `upload_wx.mjs --check`；仅当全部 **P0 == 0** 且指定 `--auto-upload` 时自动调用 `wechat-minigame-export/scripts/upload_wx.mjs` 上传微信版本并生成 `READINESS_REPORT.md` 与 `TRIAL_HANDOFF_CARD.md`。
- **双项目真机工程实测验真**：在 `code_4`（25/30 PASS，精准拦出统一包未迁移与 `ProceduralSfx.cs` 缺微信音频中断恢复 2 项真 P0，以及 BGM 偏轻 `-25.6dB` / `hit.mp3` 峰均比 `20.8dB` 等 11 处声学 P1）与 `xiaochu2`（21/30 PASS，精准拦出 `boss.mp3` 121ms / `pet_skill.mp3` 80ms 短音效前导静音延迟与 2 处动态版本号缺口）上全链路实测通过，零报错零误判。
- **联动更新**：接入 `studio-router`、`game-qa-verification` 与 `wechat-minigame-export`，经 `skillctl.py doctor`、`sync-readme` 与 `sync --apply` 自动同步至 Antigravity 与 Cursor 双端。

## 2026-12-05 — v2.1.16 融合升级 `game-tdd-test-agent` 至 v2.1.0 并晋升 `battle-tested`（双项目 94 屏实证：新增画风色域/舞台反差/0.35s 动画活力与 `code_4` 44 屏全绿闭环）

在 `xiaochu2`（50 屏）与 `code_4`（《刷宝大侠》，44 屏）两个不同画风与架构（`.asmdef` vs `Assembly-CSharp`、根级工程 vs `unity/` 子目录）的 Unity/团结 商业小游戏中完成跨项目交叉验真，将 `10-dev/05-qa/game-tdd-test-agent` 与 `com.studio.test-harness` 合并升级至 **v2.1.0** 并正式晋升为 **`maturity: battle-tested`**：

- **合并补齐 31 项 L1+L2+L3 确定性硬校验 + L4 体验硬门禁**：
  - 完整保留 `xiaochu2` 沉淀的 `FOCAL_ART_OCCLUDED` / `DECOR_ART_COLLISION` / `SIBLING_ELEMENT_COLLISION` / 容器限域实拍 WCAG 2.1 对比度（含描边补救） / `ORPHAN_LINE_WRAP` / `DEAD_SPACE_IMBALANCE` / `DEBUG_UI_LEAK` / `--ux-review` 6 维评审门禁；
  - 融合新增 `IAestheticAuditDriver` & `ArtStyleProfile`（按画风声明过曝/霓虹/对比度上限）、`STAGE_FROZEN_ANIMATION`（0.35s 双帧实机动画活力差值防静态木桩）、`STAGE_FLAT_CONTRAST`（主舞台冷暖与明暗动态跨度）、`PALETTE_STYLE_DRIFT`、`DEAD_VOID_BAND`、`TEXT_TOO_SMALL`、`TEXT_CRAMPED_PADDING`、`PLACEHOLDER_PRIMITIVE_LEAK`、`RED_DOT_SPAM`（精准过滤灰态波次圆点）、`BUTTON_NO_FEEDBACK`、`TYPOGRAPHY_FRAGMENTATION`、孤儿标点换行（尾行独留 `！/。`）、单屏 `0-100` 综合审美分与 `--gate aesthetic`；
  - 修复 `Studio.TestHarness.Runtime.asmdef` `autoReferenced: true`（零污染兼容 `Assembly-CSharp` 工程）、`ResolveActiveScopeRoot` 直挂 `PhoneRoot` 全屏弹窗/面板作用域、`.scene` 兜底与 `install_test_harness.py` 跨工程脚手架。
- **`code_4`（《刷宝大侠》）44 屏全量闭环实证**：
  - 初轮基线拦出 **2,036 P0 + 682 P1**（518 处微信子集缺字、84 处胶囊遮挡与 154 处底栏侵入、44 处魂晶祭坛裁切、110 处羊皮纸低对比度、242 处 6 套贴图缺 9-Slice、218 处触控热区偏小、主界面任务条与聊天气泡互叠 65%、5 组字图微碰撞与武学横幅孤儿标点 `！`）；
  - 根因清零后达到 **44/44 屏 0 P0 / 0 P1 / 0 P2 / 0 Console Err**，审美均分 **0.0 → 100.0**，6 维玩家体验评分 **16.3 → 28.5 / 30（+12.2）**，45/45 EditMode 单测全绿，微信 0 字节生产导包（10.63 MB）与首包 CDN HTTP 200 验活通过。

## 2026-12-05 — v2.1.15 沉淀 Stage 0「顶级 IAA 游戏立项选品与投资决策管线」（`00-foundation/01-orchestration/game-greenlight-selection`）

补齐工作室工业化研发管线最前置的 **Stage 0 选品总闸门**（位于 `game-product-context` 与 `genre-benchmark-pipeline` 之前），面向纯 IAA 小游戏团队确立标准化的立项专家定位、扫盘淘汰与财务压测体系，并以 `code_5` 作为首个试点跑通 Gate 0A：

- **新增顶层编排技能 `00-foundation/01-orchestration/game-greenlight-selection`（v1.0.0，`maturity: seed`）**：
  - **顶级立项专家（CGO）定位手册 `references/cgo-role-and-scorecard.md`**：界定 CGO 为「不对称赔率下的资本配置官 + 第一止损杀手」，拆解 Voodoo/SayGames/Supercent/豪腾/腾讯/莉莉丝决策哲学与五大认知死穴，固化 2026-08-20 微信 IAA 分成（`50% 现金 + 180天 35% / 30天 40% 广告金`、`累计活跃>3分钟`、`畅玩玩家权益`）与抖音 IAA 分成（`60% 自然 / 90% 投广现金 + 5% 投放金`）硬口径、eCPM 阶梯衰减曲线与 6 维 100 分逐档锚点。
  - **零依赖确定性评分与压测脚本 `scripts/iaa_greenlight_scorer.py`**：强制执行 5 条一票否决（含 V2 自动财务拦截）、6 维加权评分、eCPM 阶梯衰减折算，以及悲观/基准/乐观三情景下的微信裸现金 ROAS、微信 180 天含激励 ROAS、微信 30 天 vs 180 天选档对比、抖音投广 ROAS、K 因子自然量摊薄与盈亏平衡 CPI 测算。
  - **14 天 Gate 0A / 0B / 0C 低成本测款止损模板 `references/gate-0-templates.md`**：固化 Creative-First 3 秒概念视频预演、7 天可玩切片 6 项盲测硬检与 Gate 0C 小流 Go/Pivot/Kill 终裁表。
- **联动更新**：接入 `studio-router` 基座域总路由表，并通过 `skillctl.py doctor`、`sync-readme` 与 `sync --apply` 自动挂载至 Antigravity 与 Cursor 双端。

## 2026-12-05 — v2.1.14 将小游戏通用基础底座升级为「唯一统一包强制接入」标准（`com.gp.publish-sdk` / `@gp/publish-sdk` v0.2.0）

彻底消除“文档虽有规范但各游戏仍靠复制粘贴/手写导致反复漏项与协议漂移”的结构性隐患，将全部通用基础能力收拢进工作室唯一统一包并在 Rule 与审计脚本中强制唯一入口：

- **统一包全量升级（`publish_sdk` v0.2.0）**：
  - **Unity UPM 包 `com.gp.publish-sdk`**（`packages/sdk-unity`）：拆分为零外部依赖核心程序集 `Gp.PublishSdk.asmdef`（内置零依赖 `PublishJson`、`CloudBaseHttpClient` 双域容灾、`PublishAuthClient` + `[Identity]`、`LocalDualSlotStore` 主备双槽、`PublishAnalyticsClient` 经分队列与死信、`GameManageClient` 远程 GM/短码/6 位认领码、`WxPrivacyGate`、`WxClipboard`、`WxLoadingPage`、`FiveTapTrigger`、`ComplianceConstants` 与一站式 `PublishSdk` 入口）+ 可选微信驱动 `Gp.PublishSdk.WeChat.asmdef`（安装 `com.qq.weixin.minigame` 时自动编译并通过 `SubsystemRegistration` 注册 `WxRuntimeDriver`，附 `link.xml` 防 IL2CPP 裁剪）。
  - **TS 统一包 `@gp/publish-sdk`**（`packages/sdk-ts`）：同步补齐 `CloudBaseHttpClient`、`DualSlotStorage`、`PublishAnalyticsClient`、`GameManageClient`、`FiveTapTrigger`、`WxPrivacyGate`、`copyToClipboard`、`hideWxLoadingPage` 与 `HEALTH_GAME_NOTICE`，并通过 `tsc` 与 Vitest 5/5 单测。
- **标准与门禁收紧为「仅限统一包接入」**：
  - 更新常驻红线 `rules/dev/minigame-base-kit-mandatory.mdc`、`minigame-save-liveops`（v1.5.0）、`unity-tuanjie`、`pixijs-ts-minigame` 与 `self-check-unity.md` / `self-check-pixi.md`。
  - 升级 `audit_base_kit.py` 至 **v2.0（11 项硬门禁）**：新增 `0a` 强制校验 `manifest.json`/`package.json` 依赖统一包及 `.asmdef` 引用、`0b` 静态拦截业务代码内拷贝统一包文件或硬编码 CloudBase 域名/经分/GameManage/微信隐私与剪贴板重复实现。
- **`xiaochu2` Unity 工程标杆实证**：接入 `com.gp.publish-sdk` 并删除工程内拷贝的 `PublishSdk/` 与 `WxPrivacyGate.cs`（净消 ~1,200 行重复代码）；9 个程序集（含零外部依赖 `Gp.PublishSdk` 与真实微信 `Gp.PublishSdk.WeChat`）全绿编译、29/29 NUnit 全过、`audit_base_kit.py v2.0 --strict` **11/11 全绿**。

## 2026-12-05 — v2.1.13 升级 `game-tdd-test-agent` 至 v2.0.0：4 层业界顶配体验与审美测试 Agent（视觉遮挡 + 实拍 WCAG 对比度 + 实战交互 + 玩家 6 维建设性评审）

针对 v1.0 仅覆盖基础重叠/溢出、仍可能漏放“血条与名匾压怪物脸、实拍对比度泛白、动态战斗状态溢出、全面屏中部空洞与玩家体验细节”的覆盖盲区，将 `10-dev/05-qa/game-tdd-test-agent` 与 `com.studio.test-harness` 全面升级至 **v2.0.0**：

- **L2 审美、遮挡与实拍像素硬校验（新增 7 项，总计 24 项）**：`FOCAL_ART_OCCLUDED`（绘制序+等比主视觉遮挡）、`DECOR_ART_COLLISION`（弹层 `×` 撞标题云纹）、`SIBLING_ELEMENT_COLLISION`（卡片内字撞充能条/锁图标）、`TEXT_LOW_CONTRAST`（实拍 GPU 截屏容器内局部像素 WCAG 2.1 对比度 + 描边补救验算）、`ORPHAN_LINE_WRAP`（短标签/昵称单字孤儿换行）、`DEAD_SPACE_IMBALANCE`（全面屏 >18% 主视觉垂直断层空洞）、`DEBUG_UI_LEAK`（正式态禁露 GM 按钮）。
- **L3 动态交互实战剧本**：实操驱动矮宽杂兵/高挑 Boss 双体型战斗、技能满能就绪态、技能气泡弹窗、真实施法掉血/破防角标态与十连抽揭晓结算屏。
- **L4 玩家视角 6 维评审与建设性优化门禁**：新增 [`references/ux-critic-rubric.md`](../skills/10-dev/05-qa/game-tdd-test-agent/references/ux-critic-rubric.md) 与 `--ux-review` / `--min-ux-score` 硬门禁，强制输出并落地 P0/P1/P2 建设性玩家体验升级提案。
- **`xiaochu2` 50 屏全量实证**：将 v1.0 误报全绿版本精准拦成 **19 P0 + 51 P1**，根因重构并落地全套玩家体验升级后清零至 **50/50 屏 0 P0 / 0 P1 / 0 P2 / 0 Console Err**，6 维玩家体验综合分从 **18.0 → 28.3 / 30**，`npm run unity:verify` 29/29 全绿。

## 2026-12-05 — v2.1.12 沉淀「小游戏通用基础能力底座八件套」常驻红线 Rule 与一键体检脚本 `audit_base_kit.py`

针对新立项与重构项目在通用基础设施（登录、云存档、经分、旁路远程 GM/5 连点认领码、微信官方隐私门/防穿透原生按钮、剪贴板、合规设置页、广告/转发与合规启动页）上容易分散在多个 Skill 参考页、导致频繁漏接的系统性痛点，将通用基础底座正式提升为全局常驻红线与自动化门禁：

- **新增常驻红线 `rules/dev/minigame-base-kit-mandatory.mdc`（`alwaysApply: true`）**：固化任意 Unity/团结 与 PixiJS/TS 小游戏进入 F5 外壳/重构/提审阶段默认必接的「基础底座八件套」与交付前必跑的一键体检命令。
- **升级 `10-dev/04-platform/minigame-save-liveops`（v1.4.0）**：新增零依赖跨引擎确定性静态体检脚本 `scripts/audit_base_kit.py`（自动识别 Unity / PixiJS，输出 9 项 PASS/FAIL 证据表及 `--strict` 门禁退出码），并联动更新 `unity-tuanjie`、`pixijs-ts-minigame` 与 `game-qa-verification/references/self-check-unity.md`。
- **`xiaochu2`（Unity 重构版）实证闭环**：用 `audit_base_kit.py` 一次性抓出并补齐旁路 `GameManageService`（远程 GM 白名单 + 8 位短码 + 版本号 5 连点 6 位认领码）、`WxPrivacyGate`（揭封面即调 `WX.RequirePrivacyAuthorize` + 25s 看门狗）、`WX.SetClipboardData`、`WXUserInfoButton` 防穿透与拒权恢复、合规设置页四件套及启动页 CADPA 8+ 适龄标，最终 9/9 全绿通过。

## 2026-12-05 — v2.1.11 沉淀跨项目 Unity 自闭环 TDD 测试 Agent 底座与技能 `10-dev/05-qa/game-tdd-test-agent`

针对游戏开发与重构中“肉眼可见 UI/布局/字库/9宫格/安全区问题多轮返工”的痛点，沉淀一套可跨 Unity/Tuanjie 工程一键复用的白盒自闭环测试 Agent 管线并在 `xiaochu2`（Unity 重构版）完成全量实证清零：

- **新增 `10-dev/05-qa/game-tdd-test-agent`（v1.0.0，`maturity: validated`）**：
  - **可复用零侵入 UPM 底座 `assets/com.studio.test-harness/`**：全部源码由 `defineConstraints: ["STUDIO_TEST_HARNESS"]` 隔离（正式包/微信包 0 字节污染）；提供无水印 macOS 影子构建器 `AuditBuildAndRunEditor`、强制后台运行防失焦的 `DualResAuditRunner`、17 项确定性白盒审计器 `UiLayoutAuditor`（含二进制 TTF/OTF `cmap` 真缺字检测、9-Slice 变形、LRU 白块、胶囊/底栏安全区、长屏黑边、按钮重叠/遮挡/无 Raycast）及 `render_audit_report.py`（红框标注、去重根因 `issue_ledger.json`、TDD 门禁退出码 `--gate p0|p1|all`、Before/After 视觉差异图与单份结案报告）。
  - **一键跨工程安装器 `scripts/install_test_harness.py`**：一行命令即可将 `com.studio.test-harness`、工程专属 `AuditDriver` 骨架与影子构建 CLI 跑批脚本装进任意 Unity 工程（零硬编码个人路径）。
  - **`xiaochu2` 全闭环实证**：40 屏（20 界面/弹窗 × `std_9x16` & `tall_195_wx`）基线检出 **38 P0 + 159 P1**（图鉴 12 张 LRU 自驱逐白块、`MaShanZheng` 缺字、爬塔按钮重叠、长屏顶部 196px 黑带、20 处底栏安全区侵入、12 张贴图缺 9-Slice），经 TDD 自闭环修复 + 实图复核微调（血条/体力条 9-Slice 内缩对齐）后全部清零至 **0 P0 / 0 P1 / 0 Console Err**，产出 36 张 Before/After 实机对比图。
- **联动更新**：接入 `studio-router` 开发域路由表，并通过 `skillctl.py doctor`、`sync-readme` 与 `sync --apply` 自动挂载至 Antigravity 与 Cursor 双端。

## 2026-12-05 — v2.1.10 固化「经分接入 = 埋点 + 白名单 + 正式图标 + 流量主收入定时任务」一站式闭环（`game-telemetry-analytics` 晋升 `validated`）

解决以往新游戏接入 `game-analysis` 经分时只接事件上报、事后漏配 `analytics-ingest` 白名单与微信/抖音流量主收入定时任务导致反复返工的痛点：

- **`20-ops/01-analytics/game-telemetry-analytics`（v1.1.0，晋升 `maturity: validated`）**：新增 [`references/game-analysis-onboarding-checklist.md`](../skills/20-ops/01-analytics/game-telemetry-analytics/references/game-analysis-onboarding-checklist.md) 7 步一站式闭环清单（客户端时序 → `analytics-ingest` `ANALYTICS_GAME_KEYS` 白名单 → `games.ts` / `ecpm.ts` / `SCENE_LABELS` 登记 → 同风格正式 Icon 多规格落盘与 `icons:check` → 本地 `.env` 与线上 CloudRun `WECHAT_PUBLISHER_GAME_MAPPINGS_JSON` / `DOUYIN_PUBLISHER_GAME_MAPPINGS_JSON` 收入定时任务同步 → `publish-auth` & 平台导出配置对齐 → 构建、CloudRun 部署保 VPC 与 `/api/health` `publisherSync` 验活）。
- **`10-dev/04-platform/minigame-save-liveops`**：同步联动提醒，在接入 `publish_sdk` + `game-analysis` 时一并完成收入定时任务闭环，绝不拆分返工。
- **`code_4`（《刷宝大侠》）实证验真**：补齐水墨重剑正式 Icon（1024/512/256/144 + `game-analysis/public/game-icons/mohuo.png`）、替换经分游戏名与 `wechatAppId`、`analytics-ingest` 白名单追加 `mohuo`、线上 `game-analysis` CloudRun 接入 `mohuo` 微信流量主每小时收入定时任务并部署验活通过。

## 2026-12-05 — v2.1.9 将「业界标准启动 Loading 界面（游戏名 + 适龄标 + 进度条 + 48 字健康忠告）」前置固化进研发、QA 与软著全管线

补齐小游戏立项研发期易漏做启动 Loading 合规首屏（拖到软著/提审才临时补做）的系统性短板，将该标准同步沉淀进 5 个核心 Skill 形成事前强制门禁：

- **`10-dev/02-engine/minigame-ui-ux`（v1.3.0）**：新增 [`references/loading-screen-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/loading-screen-standard.md)，明确竖屏启动 Loading 界面 6 项强制要素（9:16 留白主视觉 KV、安全区游戏大标题、左上 CADPA 适龄提示标、9-Slice 动态进度条 + 小贴士、国家新闻出版署标准 48 字《健康游戏忠告》、著作权人与版本号声明且严禁伪造版号）、1.2–1.6s 非阻塞淡出生命周期及 `SetProgressForInspect` 自动化定帧口。
- **`10-dev/01-design/game-prototype-floors` & `00-foundation/01-orchestration/genre-benchmark-pipeline`**：将合规启动 Loading 界面前移固化至 F5 外壳底线、Sprint 1 水下地基清单与 Stage 4 四态实机截图门禁（`00_loading_screen` 必检）。
- **`10-dev/05-qa/game-qa-verification`**：`references/self-check-unity.md` 与 `references/self-check-pixi.md` 同步新增启动 Loading 界面逐项核验项。
- **`30-pub/04-compliance/game-softcopyright-pipeline`（v1.2.0）**：`SKILL.md`、`references/live-capture-adapters.md` 与 `scripts/build_info_and_audit.py` 新增 `require_loading_shot`（默认开启）硬拦截，强制软著首图包含实机 Loading 界面；并在 `code_4`（全工程更名《刷宝大侠》）完成 `LoadingOverlayView.cs` 实装、38/38 单测、实机视觉修复与软著全套重制验收。

## 2026-12-05 — v2.1.8 回流 `code_4` Sprint 2 实证：3×3 BD×Boss 确定性克制矩阵与全怪物连续帧拼图视觉监督门禁

- **`00-foundation/01-orchestration/genre-benchmark-pipeline`**（v1.1.0，`maturity: validated`）：
  - 在 `references/pipeline-templates.md` 回流 `code_4` Sprint 2 实战验真的两套跨项目硬门禁：
    1. **3×3 BD 流派 × 首领机制确定性对位矩阵单测**（同装同资源强制断言对角线 `[i,i]` 克制流派 TTK 全面胜出：狂刃 `8.0s` 破炎魔护盾、墨风 `9.4s` 墨焰穿玄铁金身、霸体 `11.4s`/12 次反震反杀嗜血四连袭），配套首领预览一键切流派 UI、战中护盾/机制/叠层微章与 15 枚符文文案 100% 对齐审计；
    2. **零依赖 `ffmpeg tile=4x3` 全怪物连续动作帧拼图质检与两轮视觉监督返工闭环**（在 `code_4` 实机 40 图 + 60 帧全 5 怪巡检中主动拦下切关胜利横幅遮挡、右锚点一键切流派按钮重叠、长中文飘字截断与 Boss 击破硬编码称号 4 项真瑕疵并全部二次回归清零）。

## 2026-12-05 — v2.1.7 升级 `game-softcopyright-pipeline`（v1.1.0）：去 AI 味纯黑白普通 Word 版式与功能-源程序页码自动前后呼应

依据《墨火问剑》实测审阅反馈，彻底去除设计说明书的花哨彩色样式与 AI 套话，并打通说明书功能描述与 60 页源程序文档的精确页码互证：

- **纯黑白普通 Word `.docx` 版式（`scripts/build_doc_pdf.py`）**：全面取消彩色标题/彩条/彩色底纹框与斑马纹，统一采用 A4 对称边距、纯黑宋体（四号/小四/五号）、中文首行缩进两字、黑白实线网格表、黑白线框自适应架构图与纯白细黑框代码清单（智能规避 1–3 行孤立尾部折页）。
- **源程序 60 页精确页码索引与前后呼应引擎（`scripts/build_source_pdf.py` + `build_doc_pdf.py`）**：`build_source_pdf.py` 输出每个源码文件与代码行的 1–60 页映射表；`build_doc_pdf.py` 支持 `file + symbol` 大括号配对自动抽提真实关键代码（精准排除 `=>` 转发调用行）并自动标注 `（文件名，对应源程序文档第X-Y页）`，同时支持正文/表格 `{ref:file#symbol}` 强校验内联引用（无法落盘匹配即阻断，杜绝编造页码）。
- **去 AI 味工程写作门禁（`SKILL.md` + `scripts/build_info_and_audit.py`）**：新增 AI 营销套话词扫描告警、未解析 `{ref:...}` 阻断检查与最少关键代码段校验；`code_4`（《墨火问剑》）同步完成全本朴素工程语体重写与 25 页全页目检验收（23 张实机图 + 26 段真实关键代码，其中 25 段精确呼应 60 页源程序页码 + 正文 36 处页码互证，0 错误 0 告警）。

## 2026-12-05 — v2.1.6 沉淀跨项目品类顶级对标与五阶段工业化研发管线 `00-foundation/01-orchestration/genre-benchmark-pipeline`

基于 `code_4`（《墨火问剑》对标《无尽宝藏》《英雄没有闪》等品类 T0 竞品）Sprint 1 全链路实证落地，将「只抄表面 UI 易漏 60% 水下护城河」的行业痛点固化为一套跨引擎、可编排、带确定性双门禁的五阶段工业化研运发总管线：

- **新增 `00-foundation/01-orchestration/genre-benchmark-pipeline`**（v1.0.0，`maturity: validated`）：
  - **五阶段流水线编排**：① 分生命周期竞品切片采样（前 15 分钟 / D3 中期 / D7–D14 卡点 / 商业化触发瞬间）→ ② 「水下四表」可执行规格（15m FTUE 逐分钟渐进解锁、14 天三画像经济边界、15–20 轨情绪音画多巴胺分层、3 流派 × 3 机制 BD 克制矩阵，见 `references/pipeline-templates.md`）→ ③ 多模态资产与系统分 Sprint 并行量产（优先补齐音效/FTUE/仿真地基再铺视觉）→ ④ 确定性 15m FTUE + 14 天三画像仿真单测与影子构建多态截图目检（`00_ftue_start` / `00b_ftue_unlock_ceremony` / `midgame_full`）→ ⑤ 小流买量五维漏斗外科手术与跨项目回流 `$DEV_SKILL_ROOT` 飞轮闭环。
  - **`code_4` Sprint 1 实证验真**：
    - 商业采样音效库 19 轨（ElevenLabs + `ffmpeg volumedetect` 响度过闸 `-0.0 ~ -3.2 dB`，自动抓出并重制初版 `-11.7 dB` 静音 `click.mp3`）+ 连点升调 `PlayCombo` / 稀有度掉落音 + BGM Ducking / Boss 压迫切轨 + `ArtImporter` v14 音频分级压缩；
    - 10 项系统渐进解锁 + 非阻塞金色呼吸引导 + 解锁庆祝横幅 + 禁用未解锁红点 + 老存档兼容迁移，并修复 Quest 7/8 解锁倒置隐患；
    - 用真实 `GameSession + BattleSim` 编写 `ProgressionSimTests.cs`（15m FTUE + 14 天三画像仿真），直接拦截真机前不易察觉的 `BattleSim.BossReady` 在 `StageClear` 窗口重复刷第 1 关 Boss 的真实 Bug，同时消除线性英雄升级（D14 炸至 `HLv.790`）、分解粉尘膨胀与首日满境界通膨（37/37 单测 0.62s 全绿，macOS 构建 0 错，37 帧真机截图 0 异常且三态目检通过）。
- **联动更新**：接入 `studio-router` 基座域总路由表，并通过 `skillctl.py doctor --sync` 自动挂载至 Antigravity 与 Cursor 双端。

## 2026-12-05 — v2.1.5 沉淀跨引擎软著全自动出件流水线 `30-pub/04-compliance/game-softcopyright-pipeline`

复用工作室 12 款历史小游戏软著合规口径并在 `code_4`（《墨火问剑》）上完成全链路真机实测与两轮视觉质检迭代，将「一句出软著」沉淀为跨引擎、100% 配置驱动的通用自动化 Skill：

- **新增 `30-pub/04-compliance/game-softcopyright-pipeline`**（v1.0.0，`maturity: validated`）：
  - **四阶段确定性流水线**：① 实机运行并程序化控制游戏抓图（Unity/Tuanjie APFS 影子克隆 + 命令行 `-shots` 剧本、PixiJS/Web Playwright、微信模拟器等，见 `references/live-capture-adapters.md`）→ 强制 `read_file` 逐图视觉质检与清弹层迭代（严禁伪造图/线框占位）→ ② `scripts/build_source_pdf.py` 纯代码 60 页（前 30 + 后 30，52 行/页，词法级去注释/去空行/去 GM 及抓图测试方法，自动宽换行零截断）→ ③ `scripts/build_doc_pdf.py` 集成设计说明书（原生宋体 Regular/Bold 双字重、中英混排避头尾换行、原生矢量架构图 `arch_layers`、真机双竖图带边框配对、真实源码片段、零占位硬门禁）→ ④ `scripts/build_info_and_audit.py` 生成 `<简称>软著申请信息.txt` 并做 CPCC 360° 硬阻断审计 + PyMuPDF 全页拼图目检；支持 `scripts/run_pipeline.py` 一键串行出件与自带 Python 环境自动切换（`sc_common.py`）。
  - **`code_4`（《墨火问剑》）实证交付**：捕获 37 帧真机画面并在第 1 轮视觉巡检中定位/修复 `GameApp.RunAutoShots` 装备对比弹窗遮挡 Boss/胜利/设置页缺陷，最终精选 23 张 540×960 真机实景图交付 `软著源程序-墨火问剑-V1.0.0.pdf`（60 页 / 41 文件 / 16,260 纯代码行）、`软著文档-墨火问剑-V1.0.0.pdf`（16 页 / 23 图 / 矢量架构图）与 `墨火问剑软著申请信息.txt`，审计 0 错误 0 警告。
- **联动更新**：在 `minigame-release-compliance`、`studio-router` 与 `scripts/skillctl.py` 的 `30-pub` 意图词表中完成清晰分工（提审策略/前置备案/上线状态流转归 `minigame-release-compliance`，软著全套文档+源程序+实机截图出件归 `game-softcopyright-pipeline`）。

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
