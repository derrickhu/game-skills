# Skill 研发体系演进日志

## 2026-12-20 — gameplay-feel-juice v1.8.5 连续消除与剩余量

- 补充单次停手、快速连点和结算三个时点的进度检查，以及总量合并和逐笔揭晓的适用范围。一次团结引擎播放复测覆盖三盘，低帧率真机仍待验证。

## 2026-12-19 — wechat-minigame-export v1.7.1 微信包同步源码

- 微信包版本曾前进而远端主干仍停在旧提交。对已授权绑定的主工作区，在导出验收后、上传前同步本版提交并核对远端 SHA。已有包上传只做校验。隔离 Git 仓库回归覆盖成功、脏改、目标变更、并发、冲突、独立分支和只读检查。

## 2026-12-19 — wechat-minigame-export v1.7.0 按项目回读微信版本记录

- 已获授权的工程可单独启用版本中心回读。登记前核对项目与已有版本，登记后核对最新记录，区分微信上传成功和管理端未确认。实测单项目补报及只读复核，本地覆盖重复、冲突、超时和旧列表。未启用的工程保留原行为。

## 2026-12-19 — game-qa-verification v1.4.4 团结小游戏内嵌字体复核

- 补充 macOS 下 UnityFS v8 首包原始 TTF 检查。用编辑器可见但两个字重同缺字、源码已更新但仍为旧包、新包包含补字文件三类样本验证。仅为本地诊断，保留 TMP、转换字体与分包项目的独立验证方式。

## 2026-12-19 — minigame-save-liveops v1.8.1 远程 GM 与双槽隔离

- 修正入口说明和测试中仅允许开发工具的旧口径。补充撤权、同一清档请求重放、跨端条件写和双槽测试隔离案例。团结引擎模拟账号及本地数据库验证，不扩大真机结论。
- 审计在缺少 Assets/Scripts 时识别模块化 Unity 项目，保留原标准路径优先级。

## 2026-12-18 — vertex-media v1.2.0 按宿主选择图片生成工具

- 修正全局规则、总路由和美术管线中互相强化的旧优先级。Codex 与 Antigravity 直接使用内置生图，明确耗尽额度且还有图要做时，按需用 Vertex 继续。其余宿主、音视频与短音效的流程不变。
- 移除把内置优先误报为过期的检查，覆盖旧规则、两个宿主和非图片任务。Codex 已有内置出图实证。Antigravity 仅验证规则加载，不主动消耗额度测试切换。

## 2026-12-18 — game-sfx-gen v1.5.1 短音效引擎内起音

- 团结引擎 2022.3.62t8 隔离工程同配置对照。按钮 MP3 源文件声学审计正常，导入后首个有效采样在 2222。43 条 MP3 导入后为 40.3 至 51.3 毫秒。更换单声道 44.1 kHz PCM 源后，全库 56 条均在 0 至 4 个采样内过满幅 1% 阈值。已保留两条车笛的原始音色与时长。未测手机端输出延迟。
- 记录实际动作时序后发现连续装箱的落座和下一次打包同帧。把连续箱子的声音移到封口动作，复测相隔 150 毫秒。增加引擎内起音和动作取证步骤，说明源文件增大、回退条件与适用边界。

## 2026-12-18 — minigame-ui-ux v1.33.1 微信首包阶段验收

- 换装游戏的引擎截图有动态拉链，手机冷启下载时却只有插件色条和两段提示。新增原生中段、引擎交接、可操作三处取证，区分真机和模拟器。
- 微信开发者工具 2.02.2603302 与 WXGameKit 1.3.6 限速复测见 47% 拉头和 90% 交接。该版本回调以数字区分开始和结束，CallMain 触发两次。实测增加重复回调保护后无二次绘制异常。事件取值须按插件版本复查。
- 本例复用封面，新增三张本地进度小图和绘制开销。首帧绘制失败保留默认层。新版尚未在手机实测，缓存写满和慢网下载另行记录。

## 2026-12-18 — minigame-cdn-subpkg v1.5.0 美术替换后的旧资源检视

- 收录 EV-061。每次美术替换都要核查旧项的残留与保留理由。整套重构增加全量构建、发布清单和实际请求对照。开发通用规则和 Codex 路由共用一份检视清单，细节由 minigame-cdn-subpkg 维护。
- 一款换装小游戏从 1.0.83 到 1.0.84 清掉 2D 回退，压缩启动数据从 66,241,748 降至 54,974,496 字节，美术分包从 33 个减至 28 个。20 组同尺寸同场景截图完全一致。隔离工程连云端观察到启动预取的 9 张旧立绘均未请求。包含弱网超时样本，未测手机端流量。
- 用实际微信构建、CDN 索引和引擎请求运行 scripts/check_retired_assets.py，分别在产物、清单、请求中注入退役项并模拟缺失必需图，四项均返回失败。成本是保留重构基线和整理可比标识。路径复用、动态资源、共享资源和旧客户端可能造成误判，脚本只读，不能代替运行验证和人工确认。

## 2026-12-18 — wechat-minigame-export v1.6.6 微信上传与版本上报分开授权

- 增加单次环境变量 `WX_SKIP_RELEASE_REPORT=1`。当授权只覆盖微信时，完成原有上传与本地回执校验后跳过独立 GameOS 上报。该设置不影响 CDN、微信包检查和其他渠道，代价是版本中心没有这条记录。
- 只执行上报分支的本地隔离测试，模拟上报函数在开关为 1 时调用 0 次，在未设置或为 0 时各调用 1 次。移除本次设置可恢复原行为。插件注册故障另存 EV-060，未把重启工具设为默认步骤。
- 微信开发者工具窗口关闭后，原上传任务和回查均超时。一次经确认的同版本重试使用 `WX_CLEAN_UPLOAD=1`，逐文件比对通过，主包 2.43 MB、WASM 4.79 MB，微信回执和本地记录一致，GameOS 请求跳过。仅在确认需要隔离上传时开启。默认路径保持原样，需额外临时磁盘空间和 diff。

## 2026-12-17 — minigame-ui-ux v1.33.0 启动页信息与美术分开验收

- 修正《花花妙屋》启动页复核中发现的矛盾。信息表、适龄原件、版本来源和交接校验共用，构图、题字、进度表现、字体和排版由游戏决定。预设主题与坐标只作示例。保留底座审计和导出逻辑。
- 依据为 PixiJS 五种尺寸截图和冷启动录屏。增加换题材与左右手动作复核，未推断真机或其他引擎效果。

## 2026-12-17 — gameplay-feel-juice v1.8.4 连续收集的目标分配与中断

- 补充留场玩法的分格进度验收，覆盖并发、重复刷新、撤回与最后一枚入位。依据双画幅播放模式对照，未推断手机帧耗，成熟度不变。

## 2026-12-17 — 游戏美术指导与独立评审

- 新增 game-art-direction v0.1.0，保持 seed。项目样板区分用户取舍和当前版本。以真实整屏、单变量实验和反例复核。附离线对照工具和来源说明。
- studio-router 与 Codex 入口区分点评、视觉工作与纯技术任务。补充 game-release-readiness-gate 的完整性体检触发词，保留原发布条件。
- minigame-ui-ux 和 game-art-pipeline 将单项目参数限于案例，保留旧实现索引。game-tdd-test-agent 区分技术检查与风格意见。skill-evolver 补充结论适用范围与复测要求。
- 一组同关匿名静帧中，有无技能的独立评审都更倾向柔色版本，也都指出金币可能误导。带技能的评审说明了反例和可逆试改。暂不能归因于技能，未验证真实玩家、动效或跨项目效果。EV-047 保持待复核。

## 2026-12-16 — 固定网格单列换图

- game-art-pipeline v1.11.2 补充多表单列替换、非目标格 RGBA 比对和跨皮肤引导复查。实测四帧更新，其余 24 格逐像素一致，三套皮肤均复核。

## 2026-12-16 — 透明图下沿检查

- remove-background v1.2.1 增加暗色和彩色下沿的只读抽检。金属底座样本从 389/419 降至 0/712，运行画面确认浅边消失。白毛和浅色材质仍需人工判断。

## 2026-12-16 — 结算交互的前置状态

- game-qa-verification v1.4.3 在 Pixi 自测清单区分截图注入和交互验证。实际重进目标关再构造失败，避免胜利进度已推进造成重试误报。三种浏览器视口通过，真机视频仍需单验。

## 2026-12-16 — Pixi 7 按钮滑出取消

- pixijs-ts-minigame v1.2.2 补充松手事件分派与可取消控件的指针检查。在本机 WebGL 中复现滑出松手跳页，按监听分支确认后，三个视口各六个入口均可取消。保留按下即生效的交互，原生控件另验。

## 2026-12-16 — 按底图格心验证触控

- game-qa-verification v1.4.2 补充 Pixi 烘焙棋盘的独立取样、边列点击与实际落子断言。EV-034 已在本机运行时复测，保留真机和换图复核边界。

## 2026-12-16 — 验证局部高光可见性

- gameplay-feel-juice v1.8.3 增加缩小观看、局部高光单独开关、对齐帧与多组峰值检查。实测值仅用于说明采样方法。

## 2026-12-16 — 完成后持续展示

- gameplay-feel-juice v1.8.2 补充超出短反馈并发上限、停手跨周期、拆组和恢复的验证方法。区分计时采样分配与整帧开销。

## 2026-12-16 — 区分整理完成留场和消除退场

- gameplay-feel-juice v1.8.1 补充同盘动作取样、落位粒子遮挡和交互中断检查，收窄光柱与飞星的适用场景。基于团结引擎双屏比实测，未验证真机帧耗。

## 2026-12-16 — 补充装扮变体跨页回归

- game-qa-verification v1.4.1 在 Unity 自测清单加入具体变体 ID 与穿戴结果的核验。记录部分库存、快速切换、色名覆盖、列表位置和奖励预览的复测范围与代价。

## 2026-12-16 — 固定关卡批量换图与 WXGameKit 导出检验

- game-art-pipeline v1.11.1 记录独立贴图映射、同屏近色复查与重导验证。千关选款和配方未变，真机开销另测。
- wechat-minigame-export v1.6.5 按微信实际入口加载 framework.js，检查启动配置、真实导入表和远程首包。实包通过，缺导入与错误哈希副本都被拦截。其他 SDK 仍待采样。

## 2026-12-19 — v2.1.109 新增全局硬规则 `video-craft-freshness-and-evolution.mdc`，升级 `ua-creative-factory`（v1.4.0）与 `ai-publishing-os`（v2.4.0）：建立「最新版本实机 × 实时热梗与业界爆款前置侦察 × 工艺世代自迭代演化」闭环

基于全司官号全面转入 AI 原生全托管后的实盘经验与品质升级要求，将“禁止凭老经验做旧版录屏视频、必须每次先看最新游戏版本与业界最新素材、持续叠加新工艺并淘汰老套路”固化为跨项目永久标准与确定性门禁：

- **新增全局硬规则 [`rules/pub/video-craft-freshness-and-evolution.mdc`](../rules/pub/video-craft-freshness-and-evolution.mdc)**（`alwaysApply: true`）：强制三道前置铁律——最新版本实机、先搜热梗与业界最新爆款再写脚本、每批至少实测 1 项前沿工艺并实证淘汰老方式。
- **`30-pub/02-creative-ua/ua-creative-factory`（v1.4.0，`battle-tested`）**：
  - 新增 [`references/craft-self-evolution-protocol.md`](../skills/30-pub/02-creative-ua/ua-creative-factory/references/craft-self-evolution-protocol.md) 与机读工艺世代账本 [`references/craft-evolution-ledger.json`](../skills/30-pub/02-creative-ua/ua-creative-factory/references/craft-evolution-ledger.json)（三态管理 `active_standards` 现役基线 / `frontier_experiments` G4 前沿试验田 / `retired_techniques` 永久淘汰黑名单）；
  - 新增确定性前置门禁脚本 [`scripts/check_creative_freshness.py`](../skills/30-pub/02-creative-ua/ua-creative-factory/scripts/check_creative_freshness.py)：自动比对游戏工程最新版本号/视觉提交与录屏 `.capture_meta.json`（过期即 Fail-Closed 拦截）、校验 7 天内热梗与业界对标侦察单及 G4 突破目标、并静态拦截 `cinema_spec.json` 中的淘汰老工艺。
- **`30-pub/01-strategy/ai-publishing-os`（v2.4.0，`battle-tested`）**：
  - 升级为 AI 原生全托管模式（官号自动错峰发片 + 全站身份失效首屏弹窗与刷后自动恢复 + 临期零打扰 + 站外定时推送汇报），将最新版实机与热梗业界侦察前置写入 Step 2 强制流水线。

## 2026-12-17 — v2.1.108 升级 `minigame-ui-ux`（v1.32.0）：启动 Loading 页按游戏画风定制体系（`theme: "custom"`）

- 升级 [`skills/10-dev/02-engine/minigame-ui-ux/scripts/compose_loading_cover.py`](../skills/10-dev/02-engine/minigame-ui-ux/scripts/compose_loading_cover.py)（100% 向下兼容 `jade_gold`/`gold`/`modern`，保留官方 T/CADPA 1—2021 `≥ 110px` 徽章底线）并扩充 [`references/loading-screen-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/loading-screen-standard.md) §1.3：支持 `theme: "custom"`、`customAssets`（`plate: "gradient"|path|"none"`、`slot`/`fill`/`head` 专属手绘进度条、`divider: "dots"|"none"|path`）、`bottomGradient` 场景取色暖透柔雾底衬、`fonts` 按游戏气质选用开源字体（如 `ZCOOLKuaiLe.ttf` + `LXGWWenKai-Medium.ttf` 替代死板宋体）、`style` 字效与 `outputs.jpegQuality/jpegSubsampling` 主包控体。
- 基于《别捞水果》（`hot-pot`）全链路实证：以手绘水彩卡皮巴拉海滨果坊主视觉 + 蜂蜜木槽/果昔渐变填充/轻晃小草莓 + 暖可可柔雾 + 快乐体/文楷忠告替换旧版通用暗青玉金启动屏，主包封面由 563KB 降至 446KB（省 117KB），并在 9:16 / 19.5:9 / 21:9 三屏安全区预览与 PixiJS 无头浏览器实机四视口复核全部像素级对齐。

## 2026-12-17 — v2.1.107 新增工作室硬规则 `no-procedural-ui-drawing.mdc` 并升级 `minigame-ui-ux`（v1.31.0）：严禁代码/程序手画 UI 控件（渐进式加载工艺手册）

基于《灵宠消消塔 2》（`xiaochu2`）实机对标 T0 概念稿暴露的「程序绘制扁平属性进度条 / 黑底星级椭圆胶囊 / 细窄旧横幅 / 内卡压住卷轴边幅 / 主角未站于圆盘正中心」根因复盘，将其升级为全工作室永久强制红线 + 渐进式加载实施手册：

- **新增全局硬规则 [`rules/dev/no-procedural-ui-drawing.mdc`](../rules/dev/no-procedural-ui-drawing.mdc)**（`alwaysApply: true`）：
  - 全工作室严禁以代码/程序几何（`UiSprites.Pill` / `RoundedPanel` / `drawRoundedRect` / 纯色矩形）绘制任何可见血条、进度条、英雄名牌、顶部横幅、按钮、星级底托或装饰边框；仅允许透明点击热区、全屏暗场遮罩与柔和光晕/接地影使用程序几何；
  - 保持全局规则精炼，要求所有 UI 施工前**渐进式按需加载** `minigame-ui-ux/references/zero-procedural-ui-art-standard.md`。
- **`10-dev/02-engine/minigame-ui-ux`（v1.31.0，`battle-tested`）**：
  - 新增 [`references/zero-procedural-ui-art-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/zero-procedural-ui-art-standard.md)：固化全量真美术贴图替代清单、9-Slice 卷轴/外框 `innerPad >= railPx + 24px` 净留白分层数学公式、圆形石台/莲台脚底居中站位法则及交付前 5 项一票否决自检单。

## 2026-12-16 — v2.1.106 升级 `game-art-pipeline`（v1.11.0）与 `colab-gpu-studio`（v1.3.1）：沉淀固定视角 2D 预渲染 vs AI 3D 建模选型硬边界、恒定 PPU 棋子动作关键帧与主角 10 帧无缝过渡工艺

基于《彩珠五连》（`caizhu-rosa`）从 Colab Hunyuan3D + Blender 建模推倒全面切换回「高精 2D 皮克斯预渲染 + 2.5D 单应透视 + 分层角色动作」并在微信小游戏实测 60fps / 0 Jank / 14.5MB 整包完胜的完整实证，回流跨项目选型与动画标准：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.11.0，`battle-tested`）**：
  - 扩充 [`references/perspective-25d-board-and-pieces.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/perspective-25d-board-and-pieces.md) §一（选型判断树）、§二 Step 6（纯 2D 分层角色动画工艺）及 §三（暗底动作质检门禁）：
    1. **2D 预渲染+2.5D vs AI 3D 建模（Hunyuan3D）第一闸门**：固定 28° 俯视角休闲棋盘/小物件严禁盲上 Hunyuan3D（微距贴图易发灰发泥丢高光且扩皮重做成本高），直接用 2D 电影级预渲染 + 2.5D 单应透视 + 三瓣纯高斯软影完胜；仅 360°/32 向转向或真 3D 物理碰撞才走 3D 管线；
    2. **棋盘小棋子「恒定 PPU 扩边动作帧 + 角色性格波浪」**：7 角色仅各补 1 张同源高潮动作帧（`224×224` 扩边画布对齐 `192×192` 待机格 + 锚点数学换算锁死底边像素，展翅/举手向外舒展零头身缩水），配合 `waveIndex * 28ms` 左右波浪接力与 `front ↔ action` 快切，仅增 ~300 KB 即达商业大作手感；
    3. **舞台 C 位主角「10 帧无缝过渡序列带 + 离地阴影分离 + 连消续播守卫」**：基于双参考对批量生成 6 张物理过渡帧（蓄力→蹬地起身→起跳→空中左右挥爪摆尾→落地缓冲）+ 2 张零位移待机微表情（眨眼/歪头），画质远胜 720p 视频压缩帧且 0 外部视频账单，运行时帧间插值并锁死台面高斯阴影随离地高度缩放，杜绝硬切跳帧与影子浮空。
- **`10-dev/03-art-audio/colab-gpu-studio`（v1.3.1，`battle-tested`）**：
  - 在 `SKILL.md` §4 实战血泪红线新增第 2 条，明确禁止对固定视角休闲棋盘/小物件盲目启动 Colab Hunyuan3D 3D 建模，交叉指向 `game-art-pipeline` 的 2.5D 透视工艺规范。

## 2026-12-15 — v2.1.105 升级 `minigame-save-liveops`（v1.8.0）与双引擎防回档门禁：沉淀老玩家「一朝回档至 1 级」四层防回档铁律与静态检视脚本

基于《扫荡菜场》（`jiancai-rosa`）线上 10 名安卓微信老玩家清缓存后突发回档至 1 级的全链路法医级复盘（精确还原 `cacheOnly` 超时生成内存 1 级空档 → 进场注册 `onHide` → 迟到拉云调 `wx.restartMiniProgram()` → 安卓微信重启触发 `onHide` 将内存旧空档反写覆盖高进度云档且保留 `remoteUpdatedAt` → 服务端仅验时间戳放行原地覆写），沉淀全工作室跨引擎防回档铁律与自动检视门禁：

- **`10-dev/04-platform/minigame-save-liveops`（v1.8.0，`battle-tested`）**：
  - 在 [`references/cloud-save-and-ads.md`](../skills/10-dev/04-platform/minigame-save-liveops/references/cloud-save-and-ads.md) 新增 §3.1「老玩家『一朝回档至 1 级』四层防回档铁律」并同步 `SKILL.md`、`meta.json` 与 `evals.json`：
    1. **Layer 1 · 重启冻结锁与先重载再重启**：云档导入触发 `restartMiniProgram()` 前必先置 `cloudReloading` 冻结锁、冻结云上行与写盘、`reloadFromDiskWithoutDirty()` 立即刷新内存档、同步刷盘主档与 `cloud_meta` 再重启，`onHide`/`onMemoryWarning`/`beforeunload` 首行拦截；
    2. **Layer 2 · `cacheOnly` 空档零写盘、零误补 `tutorialStep=99` 与写盘原子序**：`cacheOnly` 空档仅驻内存不落盘标脏，主档写盘失败严禁单独推进 `cloud_meta`；
    3. **Layer 3 · 客户端 + 服务端双端「单调进度防回退熔断」**：客户端启动合并与上行前校验单调进度防回退；服务端 `POST /save/push` 对非 GM 清档的进度回退统一拒写并返回 **`409 STALE_UPDATE + reason: 'PROGRESS_REGRESSION'`**（兼容已发版旧客户端直接自愈拉回云档）；
    4. **Layer 4 · 服务端覆写前历史快照表（`*_playerData_history`）**：里程碑升级、GM 清档/强制覆写前及每 6 小时自动异步落盘历史快照，杜绝单文档原地 `update` 零留痕。
  - 升级 [`scripts/audit_base_kit.py`](../skills/10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py)：新增 P0 静态检视项 **`2b. anti_rollback_guard`**，自动扫描任意工程的 `restartMiniProgram` 重启冻结锁、客户端进度防回退/合并、以及 `cloudfunctions/*-api` 服务端 `PROGRESS_REGRESSION` 熔断与 `*_playerData_history` 历史快照覆盖情况。
- **`10-dev/02-engine/pixijs-ts-minigame` & `10-dev/05-qa/game-qa-verification`**：
  - 同步补充 `pixijs-ts-minigame/references/pitfalls.md`、[`self-check-pixi.md`](../skills/10-dev/05-qa/game-qa-verification/references/self-check-pixi.md) 与 [`self-check-unity.md`](../skills/10-dev/05-qa/game-qa-verification/references/self-check-unity.md) 的防回档自检条目及 `restartMiniProgram` 静态扫雷命令。

## 2026-12-15 — v2.1.104 升级 `game-art-pipeline`（v1.10.0）：沉淀「2.5D 真透视立体棋盘 × 单应映射 × 纯高斯接地投影 1:1 复刻原型图」通用工艺

基于休闲棋盘游戏 1:1 复刻电影级俯拍概念原型的实机迭代与 2× 局部放大验收实证，提炼适用于全品类 `N×N` 网格棋盘（消除/五连/合成/排序/战棋）的跨引擎通用方法论：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.10.0，`battle-tested`）**：
  - 新增 [`references/perspective-25d-board-and-pieces.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/perspective-25d-board-and-pieces.md) 并登记于 `SKILL.md` references 索引及 `meta.json`：
    1. **空盘去物法 + 2× 单应投影 + GI 光照图乘算烘焙**：严禁让 AI 直接画 `N×N` 格线；直接从概念原型去物保留 28° 立体空托盘，2× 超采样逆单应投射精确 `N×N` 倒角瓷砖（预裁圆角垫暖缝杜绝四角黑针孔），再从空盘内底提取真实斜射窗光与内壁 AO 光照图乘算叠回，1 DrawCall 达成电影级立体木盘；
    2. **运行时 3×3 正逆单应矩阵（±0.05px）**：统一归一化梯形四角坐标驱动落子、点击反算、后排 `0.91×` → 前排 `1.07×` 近大远小缩放、`Y-Sorting` 前遮后与真梯形高亮；
    3. **28° 同倾角 3/4 棋子 × 统一底线对齐 × 三瓣纯高斯接触影**：彻底弃用生硬矢量椭圆线与中心偏高遮挡阴影，改用 `exp(-d²)` 三瓣纯高斯软影精准锚定棋子真实底缘、离地跳跃锁地缩放，并统一复用至悬浮圆盘按钮；
    4. **透明容器防穿帮与缺失系统键补齐法则**：透明预告玻璃管采用垂直三段仅拉伸纯玻璃中段 + 硬裁切 `mask` + 重力底堆；原型未画的返回键按画面已有功能圆盘同材质家族 1:1 配套设计并齐平微信胶囊避让双侧 HUD；
    5. **2× 局部放大三件套自检门禁**：交付前强制放大抽检砖缝边缘、棋子底缘投影、预告管与系统键边距。

## 2026-12-15 — v2.1.103 跨领域回流 4 项通用原则：`gameplay-feel-juice`（v1.7.0）、`game-vfx-pipeline`（v1.4.0）、`game-art-pipeline`（v1.9.0）、`wechat-minigame-export`（v1.6.5）

提炼多轮商业休闲体验升级与实机审校的跨项目通用设计原则与工程红线（剥离单品绑定，统一沉淀至既有 Skill 对应参考文档）：

- **`10-dev/02-engine/gameplay-feel-juice`（v1.7.0，`battle-tested`）**：
  - 扩充 [`references/diegetic-micro-interaction-standard.md`](../skills/10-dev/02-engine/gameplay-feel-juice/references/diegetic-micro-interaction-standard.md)（新增铁律七、铁律八与 8 问自检）及 `SKILL.md` §6：
    1. **成组消除三联多巴胺闭环**：主体纯正主色（低饱和深黑/象牙白映射香槟金）双通能量柱 + 微幅震屏 → 实体 3D 星/勋章错峰贝塞尔飞入顶栏进度点真实世界坐标 → 顶栏弹跳与主角/萌宠欢呼联动；
    2. **场景化状态告警与极简棋盘 + 活体主场景微交互**：低步数/危急态用容器 9-Slice 内沿柔和红光脉冲取代挡屏警告文本，开局说明条首击即消；主场景主角/萌宠铺设按钮下方隐形点击热区，触发专属互动动作与爱心星芒；
    3. **切屏转场「气质同源」原则（实机反面教训）**：严禁将竞品冷蓝/高饱和街机几何波浪格硬套入暖调治愈/精品屋题材（显廉价且氛围割裂）；暖调休闲/装扮/经营类优先采用**单层柔光暖香槟/奶油丝绒幕（`CanvasGroup` `≤ 0.45s`）+ 柔和丝缎扫光 + 1 枚轻摆主题 3D 徽章**，同空间子页优先走零幕布平滑推镜。
- **`10-dev/03-art-audio/game-vfx-pipeline`（v1.4.0，`battle-tested`）**：
  - 扩充 [`references/vfx-prompt-and-shader-bible.md`](../skills/10-dev/03-art-audio/game-vfx-pipeline/references/vfx-prompt-and-shader-bible.md) §2.1 & §3.4 及 `SKILL.md` §2：
    1. **纯白单色运行时染色 VFX 零灰边提取法**：黑底纯白光学母图扣除 `0.055` JPEG 噪底后将有效像素 RGB 强制锁定为纯白 `(1,1,1)`，运行时按任意主题色 `Image.color` 染色在中/高明度底板实测 `0.00%` 灰黑外边；
    2. **WebGL / 微信小游戏 UI Additive 永不裁剪标准**：`.shader` 与 `.mat` 同置 `Resources/Shaders/` 与 `Resources/Materials/` 并通过 `Resources.Load<Material>` 缓存加载，配「底层 `AlphaBlend` 锁纯色 + 顶层 `Additive` 给白热光芯」双通渲染。
- **`10-dev/03-art-audio/game-art-pipeline`（v1.9.0，`battle-tested`）**：
  - 扩充 [`references/overseas-casual-tactile-art-standard.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/overseas-casual-tactile-art-standard.md) 原则 5.4 与附录 4：沉淀高密度 2.5D/3D 棋盘物件「极值保护色彩提纯（豁免纯白与深黑）× `3.5–4.5px @ 512px` 同色系深色柔韧外轮廓 × 协调冷色投影」幂等批量抛光原则，以及功能道具与核心棋子同棚拍 3D 统一标准。
- **`10-dev/04-platform/wechat-minigame-export`（v1.6.5，`battle-tested`）**：
  - 在 `SKILL.md` §6 增补两条实证避坑：① DevTools 旧项目窗口在 `rsync --delete` 后导致 `/v2/upload` 卡死 3 分钟，先调 `/v2/close?project=...` 释放句柄即可 ~12s 秒传；② 自研字体项目须在 `MiniGameConfig.asset` 与导出脚本双处锁死 `PreloadWXFont = false`，杜绝模拟器 `"不支持获取系统字体"` 报错。

## 2026-12-14 — v2.1.102 升级 `minigame-ui-ux`（v1.30.0）：沉淀「Unity uGUI 双字重商业圆体 × 零重影 12 向圆周同色系字效 × 图文按钮光学居中标准」

结合《一裙又一裙》（`game2D_cat` `v1.0.45`）微信 iOS 真机字体发糊重影根治与全游戏 11 页 Unity MCP 实机验收实证（`21/21` EditMode 单测通过、微信体验版上线验证）：

- **`10-dev/02-engine/minigame-ui-ux`（v1.30.0，`battle-tested`）**：
  - 在 [`references/handcrafted-ui-and-display-typography.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/handcrafted-ui-and-display-typography.md) 新增 §3.5「Unity uGUI 零重影 12 向圆周字效与双字重商业排版规范」并更新 `SKILL.md` §3、验收清单、`meta.json` 触发词及 `evals.json`：
    1. **禁 `Outline + Shadow` 叠挂 10 倍重影，浅底深字零描边**（根治高分屏文字发糊头号原因）；
    2. **双字重开源圆体套件（Heavy × Medium）**：SIL OFL `ResourceHanRoundedCN-Heavy`（标题/CTA/HUD 数字）× `Medium`（副标题/正文/说明），全仓 YAML/源码自动扫描零缺字裁剪并同步刷新 `.ttf.meta` `fontNames`；
    3. **单组件零 GC 12 向圆周描边 + 立体底沿 + 纵向高光渐变（`CrispCandyText` 范式）**，并固化绿/青/粉/金/棕五色釉面按钮的同色系深描边色板；
    4. **图文按钮整体光学居中**：按真实 `preferredWidth` 联合居中 `[3D图标 + gap + 文案]`，统一替换扁平白三角为 3D 视频播放徽章；
    5. **全屏结算遮罩 `alpha = 1.0` 防透底脏影**与展示卡座+独立数量胶囊规范。

## 2026-12-14 — v2.1.101 升级 `gameplay-feel-juice`（v1.6.0）：沉淀跨项目通用「场景原生微交互、克制留白与货币飞入 HUD 闭环原则」

提炼多玩法融合休闲项目的交互细节迭代实证，确立面向全品类可复用的六条顶层操作反馈设计原则（剥离单品耦合，统一沉淀至 `gameplay-feel-juice`）：

- **`10-dev/02-engine/gameplay-feel-juice`（v1.6.0，`battle-tested`）**：
  - 新增 [`references/diegetic-micro-interaction-standard.md`](../skills/10-dev/02-engine/gameplay-feel-juice/references/diegetic-micro-interaction-standard.md) 并登记于 `SKILL.md` §6，固化六大跨项目通用方法论与交付前 6 问自检清单：
    1. **物体本体优先、材质决定反馈**：严禁拿万能爆炸星芒/染色爆汁贴图跨玩法硬糊，按液面、瓷器、干木/叠放、卡牌/翻牌、真实破坏五类材质独立匹配原生微动态与无偏色高透珍珠白水纹；
    2. **起手 0ms 双向呼应与链式因果**：操作刚起飞瞬间远端目标槽同步放大闪亮，落位向下传递弹性压扁、掀牌触发下层牌翻亮弹醒，并通过 `WeakMap` 管理微动画基态防连点缩放漂移；
    3. **节点完成三拍演出与同列零穿插**：按「原地轻晃喜悦 → 同列纵向安全退场（杜绝横滑压盖邻盘）→ 新目标入场落座并闪亮锁视」编排，严禁父子双补间重影；
    4. **克制留白去静态彩带贴纸团**：中小节点完成禁贴大坨彩带贴纸遮挡主体与数字，改用边角手绘印章与稀松独立微星点；
    5. **局内货币飞入 HUD + 顶栏原地 `+N` 闭环**：彻底取代局内长段文字横幅与 Toast，通过通用货币栏组件暴露图标世界坐标与 `showGainPopup(amount)` 统一全游体验；
    6. **听觉材质分层与 5 阶五声音阶防疲劳**：材质独立拟音 + 5 阶五声音阶升调 + 2 路复音池 + `35–45ms` 防叠音节流 + `<10ms` 首部静音母带校准。
  - 同步更新 `meta.json` 版本与触发词、`evals.json` 路由回归用例。

## 2026-12-14 — v2.1.100 抽离升维 `game-art-pipeline`（v1.8.1）与 `minigame-ui-ux`（v1.29.1）：提炼跨品类通用「海外头部休闲美术顶层设计原则与资产生成指南」

去除单品细节绑定，将海外一线休闲视觉实践升维为面向全品类新立项与资产生产的通用设计原则与思考框架：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.8.1）**：重构 [`references/overseas-casual-tactile-art-standard.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/overseas-casual-tactile-art-standard.md)，确立开局「双方案概念比稿 → 一页纸视觉北极星 → 大环境到控件顺序串联」思考路径、五大通用美术设计原则（60-30-10 日间通透秩序、真实材质反差与统一光源、高纯度去白雾与自色相暗部色彩观、三层实体落地感、实景拼板可读性验收）及 6 条 AI 资产生成自查清单，将具体引擎/Blender/Shader 落地参数收拢至通用速查附录。
- **`10-dev/02-engine/minigame-ui-ux`（v1.29.1）**：升维 [`references/handcrafted-ui-and-display-typography.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/handcrafted-ui-and-display-typography.md) §3.4 与 §4 为跨品类通用的「中文字形与数字粗度气质统一原则」与「情感活景视窗 × 实体装裱棋盘 × 冷暖对撞高对比交互控件」三段式局内 UI 架构原则。

## 2026-12-14 — v2.1.99 升级 `game-art-pipeline`（v1.8.0）与 `minigame-ui-ux`（v1.29.0）：沉淀「海外头部休闲游戏商业美术、3D 盲盒手办防发白色彩科学与三段式活景舞台 UI 标准」

结合《一裙又一裙》（`game2D_cat` `v1.0.40 → v1.0.42`）对标海外头部商业休闲游戏（*Tail Team* / *Royal Match* / *Buses Away* / PopMart 盲盒美学）的彻底视觉重塑实证（从冷紫平面风推翻升级为「阳光蜜桃奶油 × 晴空薄荷精品屋」，连续完成双方案概念比稿定调、22 款 2.5D 棋盘裙装去白雾高饱和重烘、底部道具升级青瓷奶油 3D 陶瓷圆台+深梅子白字胶囊、实时 3D 角色五材质解耦与自色相深影 Shader 防发白、三层真实落地投影，全量通过 21/21 EditMode 单测、Unity MCP 多穿搭实拍与微信体验版 `v1.0.42` 验收）：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.8.0，`battle-tested`）**：
  - 新增 [`references/overseas-casual-tactile-art-standard.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/overseas-casual-tactile-art-standard.md) 并登记于 `SKILL.md`，系统沉淀 5 大跨项目方法论：
    1. **商业休闲 60-30-10 日间微缩美学与大改先出双方案完整概念稿定调**（去冷紫暗沉、去 2D 贴纸粗黑/白边、等比 `FitCover` 零拉伸）；
    2. **Blender 2.5D 棋子防发白高饱和烘焙配方**：清零 `Sheen Weight = 0.0`、`Ambient 0.34–0.38`、`Warm Key 3.0–3.2`、高跨度糖果色板、原模保留内嵌 RGB 贴图防遮罩黑块、强制在真实棋盘底色上生成全览 QA 图目检；
    3. **实时 3D 盲盒手办 Shader 防发白与自色相色彩科学**：借助 `_SurfaceWeights + tex.a` 逐像素解耦头发（解除平涂 + 天使环缎光）、面部/颈臂瓷肌（独立暖桃次表面阴影禁冷灰）、亮漆皮鞋、纯白领口豁免与有色布料；用 `paleBoost` 给浅色面料定向防漂白，用自色相深影 `pow(baseCol, 1.42)` 与三通道等比例褶皱压深彻底根治「黄裙暗部偏灰绿」；取消全局纯白 `_RoomFill` 改用单侧窗光补边 + 背光天鹅绒收边；
    4. **三层真实落地投影规范与 WebGL 防崩溃红线**：双瓣鞋底 Contact AO（`alpha 0.82–0.86`）+ 顺主光斜射 Cast Shadow（`alpha 0.45–0.52`）+ 伴生摆件独立贴地影（弹跳时 `y = baseY - bounce` 反向钉地）；严禁 `CreatePrimitive(Quad)` 避免 WebGL 裁切 3D Physics 报 `MeshCollider` 缺失；
    5. **三档色阶穿搭实机连验门禁**（浅黄 + 中青 + 深红 + 局内顶部小舞台同验）。
  - 同步更新 `meta.json` 触发词与 `evals.json` 路由回归用例。
- **`10-dev/02-engine/minigame-ui-ux`（v1.29.0，`battle-tested`）**：
  - 在 [`references/handcrafted-ui-and-display-typography.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/handcrafted-ui-and-display-typography.md) 新增 §3.4「Unity uGUI 零缺字混合圆体子集打包法（`~135 KB`）」与 §4「海外头部休闲『活景顶部舞台（20%–24% 且切局内保活 3D 角色不卡帧）× 立体木框 9-Slice 棋盘 × 底部冷暖对撞 3D 陶瓷圆台道具座 + 深色高对比白字胶囊（`≥9:1`，PIL `alpha_composite` 防破损）』局内三段式排版标准」；
  - 同步更新 `SKILL.md` §3、`meta.json` 实证真源与触发词、`evals.json` 路由回归用例。

## 2026-12-13 — v2.1.98 升级 `pixijs-ts-minigame` 至 v1.2.2：沉淀微信分包冷启动竞态与 `TextureCache` 永久拉黑防坑

结合《别捞水果》（`hot-pot` `v1.0.60`）真机发版后「星光果徽图标全游消失、本地与同分包其他图均正常」的根因定位与修复（`GameClubWelfareOverlay` 构造函数在 `loadGachaAssetsSubpackage()` 前抢载分包图标触发 `onerror` 并被 `TextureCache.failed` 整局永久拉黑）：

- **`10-dev/02-engine/pixijs-ts-minigame`（v1.2.2）**：在 [`references/pitfalls.md`](../skills/10-dev/02-engine/pixijs-ts-minigame/references/pitfalls.md) 的「加载 / 资源 / 显存」表顶补充该微信真机冷启动分包竞态防坑条目（`TextureCache.load` 自动按路径前缀 `ensureSubpackageForAssetPath` + 并发 `inflight` 去重 + 短冷却替代永久失败黑名单）。

## 2026-12-13 — v2.1.97 升级 `ai-publishing-os` 至 v2.3.0：沉淀「五平台真实会话倒计时与视频号假 Cookie 预警」「达人公开总站 × 商务直联 × 高佣调价雷达」与「5 大一级支柱 CPO 发行架构」

结合 `GameOS`（`game-analysis`）Phase 9 架构体检与交互重构（线上实时 7,107 播带动当日新增同比 `+29.3%`、H6 玩法平替均播 750 达传统喜剧 26.8 倍；实测揪出微信视频号 Cookie 虚标 9600h 但服务端 2–14h 即踢出的核心坑，以及微信后台默认 30% 分佣与达人话术错位、公开领料站缺商务直联卡等真实转化断点），将三项关键发行工程标准沉淀至 `30-pub`：

- **`30-pub/01-strategy/ai-publishing-os`（v2.3.0，`battle-tested`）**：
  - [`references/five-platform-automation-pitfalls.md`](../skills/30-pub/01-strategy/ai-publishing-os/references/five-platform-automation-pitfalls.md) 新增 §5「五平台会话真实生命周期、假 Cookie 陷阱与主动提前续期架构」与「外部达人四步真闭环（防工具台空转）」规范；
  - 更新 `SKILL.md` 与 `meta.json`，固化 GameOS 发行中心 5 大一级支柱（含「达人与 CPS 放量」一级化）、全站顶部实时会话雷达与高佣调价对照标准。

## 2026-12-13 — v2.1.96 升级 `ai-publishing-os` 至 v2.2.0：沉淀「跨批次防撞车错峰顺接」「曝光→进游 48h 基因赛马漏斗」与「高单产现金牛 30fps 影子采录点火 SOP」

结合 `GameOS`（`game-analysis`）Phase 8 实战闭环（五平台总播放突破 `7,043` 带动当日实时新增较昨日同时段 `+23.7%`；APFS 影子克隆零改仓补齐百新 #2《一裙又一裙》与 #3《灵宠消消塔》真 30fps 实机母带与 100/100 样片；实测解决跨批次错峰槽位撞车与百条排队防饥饿排序；上线曝光→进游 48h 归因脉冲 & 6 大基因实时赛马榜及达人自助认领 1-Click 外联台）：

- **`30-pub/01-strategy/ai-publishing-os`（v2.2.0，`battle-tested`）**：
  - [`references/five-platform-automation-pitfalls.md`](../skills/30-pub/01-strategy/ai-publishing-os/references/five-platform-automation-pitfalls.md) 升级 §4 错峰调度标准：新增 `existingPlatformLatestSlotMs` 跨批次顺接防撞车机制（新批次自动接在已有错峰槽位与冷却窗之后）及「立即单优先 → `scheduled_at ASC`」队列防饥饿排序铁律；
  - 更新 `SKILL.md` 与 `meta.json`，固化「曝光→进游 48h 基因赛马漏斗（`/api/publishing/exposure-funnel`）」与「高百新低曝光现金牛优先点火」闭环。

## 2026-12-13 — v2.1.95 升级 `ai-publishing-os`（v2.1.0）与 `ua-creative-factory`（v1.3.1）：沉淀「热游/经典玩法平替借势（H6）」与「4 层防重 × 跨游穿插 × 黄金时段智能错峰放量」架构

结合 `GameOS`（`game-analysis`）Phase 7 实时数据复盘（五平台官号播放 1 小时内从 `3,242` 翻倍至 `6,656`，其中小红书由 `414` 跃升至 `3,516`，核心爆点为经典玩法/热游平替切口单条 `349–2,631` 播放，较普通产品硬广放大 `5–30` 倍；同时上线只读「智能错峰排期预演与发射台」支持 `2h/4h/6h` 与全工作室跨游戏穿插），将两项高杠杆发行能力回流沉淀至 `30-pub`：

- **`30-pub/01-strategy/ai-publishing-os`（v2.1.0，`battle-tested`）**：
  - [`references/creative-gene-bank.json`](../skills/30-pub/01-strategy/ai-publishing-os/references/creative-gene-bank.json) 新增赢家基因 **`H6_COMPARATIVE_SUBSTITUTE`（热游/经典玩法平替借势）**，记录 `349–2,631` 播放实证与「客观共鸣手感、绝不拉踩竞品」合规边界；
  - [`references/five-platform-automation-pitfalls.md`](../skills/30-pub/01-strategy/ai-publishing-os/references/five-platform-automation-pitfalls.md) 新增 §4「一键智能错峰放量与 4 层零重复防线标准架构」，固化 4 层防重闸门、跨游轮询穿插、`[00:30, 08:30)` CST 凌晨禁发顺延、服务端时间门禁 + 5 平台并行车道、人工覆盖清零旧 `scheduled_at` 与发射前只读预演台规范。
- **`30-pub/02-creative-ua/ua-creative-factory`（v1.3.1，`battle-tested`）**：
  - [`references/hook-formulas-2026.md`](../skills/30-pub/02-creative-ua/ua-creative-factory/references/hook-formulas-2026.md) 扩充为 **7 大高转化创意钩子原型**，正式纳入第 7 原型 `comparative_substitute` 及零拉踩合规红线。

## 2026-12-13 — v2.1.94 新增核心红线 `platform-naming-gameos.mdc`：全智能层统一规范工作室 AI 原生平台命名为 `GameOS`

按工作室架构定位升级，将自研 AI 原生研运发一体化平台（数据看板与埋点归因、AI 语义接口、版本发版中心、五平台内容自动发行、15 游矩阵、成员/权限管理与管理端）在 `game-skills` 全智能层统一规范命名为 **`GameOS`**（底层技术服务/代码仓/路由标识保持 `game-analysis`、`/game-analysis/api/...`、`babySaver`、`analytics-ingest` 不变）：

- **新增全局常驻红线 [`rules/core/platform-naming-gameos.mdc`](../rules/core/platform-naming-gameos.mdc)**：明确 `GameOS` 平台及各核心模块（GameOS 数据看板 / GameOS 埋点 / GameOS 版本中心 / GameOS 发行中心 / GameOS 管理中心 / GameOS 移动管理端）统一称呼规范，废止「经分站点/经分平台/经分 Web/经分后台」等零散旧称（仅在路由触发词与评测用例保留旧词向下兼容），同步提供产品名与底层技术标识对照表。
- **全仓 Rules 与核心 Skills 对齐**：同步更新 `rules/dev/build-after-change.mdc`、`rules/dev/minigame-base-kit-mandatory.mdc`，以及 `studio-router`、`wechat-minigame-export`、`minigame-multiplatform-build`、`minigame-save-liveops`、`pixijs-ts-minigame`、`unity-tuanjie`、`game-qa-verification`、`game-release-readiness-gate`、`game-telemetry-analytics`、`liveops-data-iteration`、`ai-publishing-os`、`publishing-attribution-loop`、`channel-creator-publishing` 的文档、元数据摘要与脚本输出文案，并重编同步 Antigravity 与 Cursor 双端 Rules。

## 2026-12-13 — v2.1.93 发行域三大主力 Skill 晋升 `battle-tested`：沉淀五平台 AI 自动发片防坑手册、四阶免费获客杠杆、48h 实时搜一搜转化脉冲与公开达人领料站 SOP

结合 `game-analysis` AI 发行中台 Phase 1–5 五平台全自动发片（微信视频号 / 抖音 / 快手 / 小红书 / B站）、15 游实时生态体检、48h 转化脉冲与 3,242 真实播放冷启复盘，将跨项目实战验证的顶级发行方法论正式沉淀回流至 `30-pub` 发行域：

- **`30-pub/01-strategy/ai-publishing-os`（v2.0.0，`validated -> battle-tested`）**：
  - 重写 `SKILL.md` 为五平台 AI 发行总控 v2.0，确立「L1 官号五平台赛马 → L2 公开达人领料站 × CPS 百倍放大 → L3 跨游远端矩阵 + 社交裂变 + ASO → L4 oCPX 三门禁付费放量」四阶渐进式免费获客杠杆金字塔；
  - 新增 [`references/five-platform-automation-pitfalls.md`](../skills/30-pub/01-strategy/ai-publishing-os/references/five-platform-automation-pitfalls.md)：完整沉淀五大平台真机实证防坑（含快手 `POST /rest/pc/authority/account/current` 鉴权、`qr|scan` 二维码防误抓、`#react-joyride-portal` 首传新手蒙层清理；视频号 `unavailable_not_bo` 挂载诊断；抖音原地假在线与 `work_list` 入库验真；小红书闭影发布胶囊与 `xsec_token` 首评；B 站 `gaia-vgate` 风控与 45–90s 开发日志调性；严格零假口令纪律）；
  - 更新 [`references/creative-gene-bank.json`](../skills/30-pub/01-strategy/ai-publishing-os/references/creative-gene-bank.json)（v2），回流视频号 362–381 播放清屏爽感、小红书 55–80 播放睡前解压（硬广的 15–20 倍）与 v6 真人老梗钩子实证记录。
- **`30-pub/01-strategy/publishing-attribution-loop`（v1.2.0，`validated -> battle-tested`）**：
  - 新增 48h 实时转化脉冲（微信/抖音主动搜一搜 `scene 1005/1006/1042/1053/1106` 领先风向标）、`anon_id -> openid` 确定性归因拼接及「缺 `launch_scene` 占比 `> 30%` 优先发新版止血」排查门禁。
- **`30-pub/03-channel-aso/channel-creator-publishing`（v1.2.0，`validated -> battle-tested`）**：
  - 固化「公开自取达人领料站（`/creator-kit/:gameKey`）+ 真 30fps 无水印纯实机母带」工业化达人放量基建，以及五平台冷启破池差异化铁律（禁重复标题刷抖音/B 站压权重）。

## 2026-12-13 — v2.1.92 升级 `minigame-ui-ux` 至 v1.28.0：沉淀「禁程序椭圆文字框（去 AI 味红线）与信息裸排优先五级漏斗」

结合《别捞水果》（`hot-pot` `v1.0.48`）全游专项治理实证（彻底清除新机制解锁页 `[🧊 不可交付订单]` `[⚠ 勿误入暂存碟]` 类程序绘制椭圆文字框、4 大玩法失败复活页双层程序套娃卡与程序灰椭圆次钮、过关连胜椭圆泡、局内暂停双圆角盒及扭蛋汇总椭圆芯片，改为菱星细线 + 裸排大图标/字色字号对比，或复用手绘羊皮条/石质按钮/红金丝带贴图，全态 WebGL 验收通透度显著提升），将「去 AI 椭圆框与文字精简裸排」固化为全工作室通用红线：

- **`10-dev/02-engine/minigame-ui-ux`（v1.28.0，`battle-tested`）**：
  - 升级 [`references/integrated-panel-design-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/integrated-panel-design-standard.md) 新增**原则六「严禁程序椭圆文字框（Web Pill Chip），落实五级信息表达漏斗（L0 图形替代 → L1 裸排字号/字色/轻细线 → L2 美术资源图底托 → L3 世界观个性造型 → L4 实体轮廓只留给真按钮）」**，并将「查 AI 椭圆文字框」列为一票否决自检项；
  - 同步更新 `SKILL.md` §2、`meta.json` 触发词与真源引用、`evals.json` 路由与断言用例。

## 2026-12-12 — 新增 `vidu-video-gen`（v1.0.0，seed）

- 将本机 Vidu 视频、指定音色配音、音效与对口型脚本同步至 `10-dev/03-art-audio`，保留批量清单、积分估算、任务恢复和旧 Vertex 命令入口。`vertex-media` 仍是通用默认，Vidu 用于指定平台、长单镜、绑定音色和对口型。
- 双端同步将旧目录中的本地配置迁到用户配置区。视频和音频均可无密钥离线试跑；不自动重发计费请求。离线测试不代表线上模型可用性或实时价格已验证。

## 2026-12-12 — v2.1.91 升级 `ua-creative-factory`（v1.2.0）：Cinema Forge v3.1 强制口播「游戏名 + 登录入口」与 8 维零撞车/零截断质检门禁

结合《宋江别慌张》（`code_2` / `biehuang`）发行工作台 4 支旗舰短视频全量实听审计（4 支中 3 支全片未语音念出游戏名、仅说视频号专属「点左下角」导致抖音/小红书/B站观众不知道游戏名与登录入口，H2 尾段配音重叠 0.90s，H4 尾句超长截断至「求…」），将「前中段有梗 + 结尾必口播游戏名与搜索入口」固化为全工作室硬性门禁：

- **`30-pub/02-creative-ua/ua-creative-factory`（v1.2.0）**：
  - 升级 [`scripts/forge_cinema_video.py`](../skills/30-pub/02-creative-ua/ua-creative-factory/scripts/forge_cinema_video.py) 至 Cinema Forge v3.1：
    - 新增 `inspect_and_guard_voiceovers()` Fail-Closed 门禁：出片前自动 `ffprobe` 实测每条配音时长，拦截配音互撞（重叠 `> 0.12s`）与尾句截断（距片尾余量 `< 0.10s`），并强制校验 `game_name` + 全平台通用搜索/登录口播词 + 合规敏感词清零；
    - 升级尾帧 CTA 卡片，新增醒目微信绿搜索入口胶囊（`entry_line`）与单行不折行搜索按钮，彻底替代「点左下角」单一话术；
    - 自动输出旁路审计元数据 `.cinema_meta.json`。
  - 升级 [`scripts/audit_cinema_video.py`](../skills/30-pub/02-creative-ua/ua-creative-factory/scripts/audit_cinema_video.py) 为 **8 维自动化品质与品牌口播门禁**：在原有 6 维音画指标基础上新增 `brand_name_and_entry_vo`（口播游戏名 + 入口 + 0 违禁词）与 `vo_timing_no_clip`（配音零重叠零截断），支持 `--require-brand` 强拦截；
  - 同步更新 `SKILL.md` 与 `references/hook-formulas-2026.md` 固化「有梗更要有名有入口」标准。

## 2026-12-12 — v2.1.90 升级 `wechat-minigame-export`（v1.6.4）：彻底根治 macOS `/tmp` 清理毁坏影子 `Library/Artifacts` 致微信包静默缺图事故

结合《刷宝大侠》（`code_4` `v1.0.36–v1.0.38`）线上体验版角色/武器/贴图大面积丢失实证诊断（`/tmp/c4_wx_shadow/Library/Artifacts` 遭 macOS `/tmp` 定时清理删毁数百个哈希文件，团结 batchmode 打印 `Unregistered 1491/425/282 artifacts that had missing hashed content file(s)` 却仍返回 exit 0，导致 `Resources/Art` 实打张数从 416 张暴跌至 180–289 张），完成全工作室永久防呆加固：

- **`10-dev/04-platform/wechat-minigame-export`（v1.6.4，`battle-tested`）**：
  - 升级 `scripts/release_minigame.mjs`：默认影子目录永久迁出 `/tmp/` 至 `~/Library/Caches/studio-minigame-shadows/<slug>_{wx,dy}_shadow`（同 APFS 卷保留秒级 CoW 克隆且免受 `/tmp` 清理器删毁）；
  - 新增 `auditUnityExportResourcesCompleteness()` 导出后强门禁：自动解析团结导出日志中的 `missing hashed content file` 与 `Build Report` 逐文件比对 `Assets/Resources/Art/**/*.{png,jpg,jpeg}`，一旦缺失任意 1 张原图立即自动清空影子 `Library` 执行 100% 纯净重导自愈，二次仍缺失则 Fail-Closed 熔断阻断 CDN 与体验版上传。

## 2026-12-12 — v2.1.89 升级 `minigame-ui-ux`（v1.27.0）与 `minigame-release-compliance`（v1.4.1）：修复官方 `T/CADPA 1—2021` 适龄标识矢量源与微信备案适龄一致性红线

结合《刷宝大侠》（`code_4` / `wx4a84339b407db603`）微信小游戏备案初审实证驳回（`所提供文字或截图中，适龄提示标记、《健康游戏忠告》，存在信息不全、不准确或不一致`，`违规图示` 红框精准标出旧版启动图左上角自绘白底蓝字 `12+` 徽章，叠加 MP 后台 `适龄提示` 尚未配置），完成跨项目根治升级：

- **`10-dev/02-engine/minigame-ui-ux`（v1.27.0）**：
  - 将 `assets/loading/` 替换为中国音数协 `T/CADPA 1—2021` 官方原版纯路径矢量源文件（`cadpa_8.svg` / `cadpa_12.svg` / `cadpa_16.svg`，标准黑框+实色绿 `#67C13D`/蓝 `#1497DB`/黄 `#FFB840` 块+白字 `8+/12+/16+` 与白字衬线 `CADPA` + 白底黑字「适龄提示」），更新 `scripts/render_loading_kit.py` 直接由官方矢量光栅化，彻底淘汰自绘反色样式；
  - 更新 `scripts/compose_loading_cover.py` 强制 CADPA 徽章最小宽度 `>= 110px`（`1080×1920` 严格满足国标 `>= 屏幕短边 1/10 = 108px`）。
- **`30-pub/04-compliance/minigame-release-compliance`（v1.4.1）**：
  - 在 `references/wechat-registration-and-filing-sop.md` 新增 `[Gate 0.5] 适龄提示` 门禁与 §1.5「适龄提示标记与《健康游戏忠告》零驳回铁律」，明确 MP 后台先提交适龄分级（禁 `未设置` 贴 `12+`）、严禁自绘反色标识及适龄说明表单禁特殊符号/句末冗余标点规范。

## 2026-12-12 — v2.1.88 升级 `studio-router` 与 `minigame-release-compliance`：接入公司公开主体档案与本机 Studio Vault 脱敏查询协议

建立独立本机离线开发账号与公司资质管理站点 `studio-vault`（仅监听 `127.0.0.1:4399`，SQLite 数据库隔离存放于 `~/.config/luckygua-studio-vault/vault.db` 权限 `0600`，代码仓零明文凭据），并在 `game-skills` 沉淀脱敏公开真源使全域 Skill 统一感知公司主体与 19 款小游戏 AppID 矩阵：

- **`00-foundation/01-orchestration/studio-router`**：
  - 新增 [`references/studio-company-profile.md`](../skills/00-foundation/01-orchestration/studio-router/references/studio-company-profile.md) 并登记于 `SKILL.md` §1.1，固化深圳幸运呱科技有限公司公开工商主体、统一社会信用代码、备案联系人偏好（徐艳 / 电子营业执照首选）、CloudBase 统一 CDN 域名、19 款小游戏公开 AppID/原始 ID 对照表及本机 `studio-vault` 脱敏 CLI/API 查阅协议，严守密钥零入库红线；
- **`30-pub/04-compliance/minigame-release-compliance`**：
  - 在 `SKILL.md` §2.5 微信认证环节关联公司主体真源与电子营业执照首选约定。

## 2026-12-12 — v2.1.87 升级 `minigame-release-compliance` 至 v1.4.0：沉淀微信小游戏资质与两段备案全流程 SOP、跨模块零重复备料校验器与 MP Token 保活四门禁巡检

结合《刷宝大侠》（`code_4` / `wx4a84339b407db603`）在微信公众平台（`mp.weixin.qq.com`）真实全链路提审与小游戏备案提交实证（一次过关「服务类目 → 资质提交已完成 → 电子公章签署 → 4 大必填板块 + 6 大系统全披露 + 20 张唯一实机截图直提 `submitgameintro` 成功进入平台审核中」，并实测捕获跨模块相同截图哈希硬拦截、类目词表差异与未设类目锁死基本设置/备案入口等真实卡点），同时打通 `game-analysis` 微信 MP 会话 Token 保活巡检：

- **`30-pub/04-compliance/minigame-release-compliance`（v1.4.0，`battle-tested`）**：
  - 新增 [`references/wechat-registration-and-filing-sop.md`](../skills/30-pub/04-compliance/minigame-release-compliance/references/wechat-registration-and-filing-sop.md) 并登记于 `SKILL.md` §2.5，固化微信无版号企业小游戏 5 门禁状态机（服务类目 → 并行资质提交/小游戏备案/微信认证 → 小程序 ICP 备案 → 版本发布）、`单机` vs `联网` 判定红线、免费电子公章扫码签署规则、Step 2 文案/截图规格与 6 大商业化/联网系统零隐瞒披露范式，以及「小程序备案完成前严禁改名或迁移主体」红线；
  - 新增确定性校验脚本 [`scripts/prepare_wechat_filing_materials.py`](../skills/30-pub/04-compliance/minigame-release-compliance/scripts/prepare_wechat_filing_materials.py)：上传前自动批量转出 `60KB–5MB` 清晰 `JPG`，强制执行**跨模块 SHA-256 零重复去重**、字数上下限（`30/50–800`）与纯 IAA 无版号敏感词拦截（Fail-Closed）；
  - 联动 `game-analysis/scripts/release-runner/wx-mp-session.mjs` 新增 `buildWechatFilingGuideUrl` / `parseWechatFilingGuideText` / `probeWechatMpFilingHeadless` 与 `--wx-filing` 命令，复用一游一独立持久化 MP Cookie/Token 会话仓实现**零扫码备案四门禁进度巡检 + 滑动续期保活**；
  - 同步更新 `meta.json` 触发关键词与 `evals.json` 路由评测用例。
  - 同步更新 `SKILL.md` §3、`meta.json` 实证真源与触发词。

## 2026-12-12 — Codex 接入与 gameplay-feel-juice 1.6.0

- 新增独立 Codex 全局入口，复用四域注册表、分引擎自测和微信体验版流程。同步不会执行上传。
- [可中断的同组提示与连续收集反馈](../skills/10-dev/02-engine/gameplay-feel-juice/references/collection-feedback.md) 收录引擎播放模式验证的按下复位、连续操作与结算防重入。保留真机验证边界。

## 2026-12-12 — 升级 `colab-gpu-studio` 至 v1.5.0：沉淀「AI 发型头锁定金标准脸面板嫁接」

《一裙又一裙》（`game2D_cat`）Wave-2 10 个 Hunyuan 发型头被反馈「又小又丑，都不是一个人」，根治后 Blender 全量 QA（10 头 × 3 染色正面 + 环视）通过：

- **`10-dev/03-art-audio/colab-gpu-studio`（v1.5.0）**：在 [`references/ai3d-hunyuan3d-blender.md`](../skills/10-dev/03-art-audio/colab-gpu-studio/references/ai3d-hunyuan3d-blender.md) 新增 §7，固化以下做法：
  - 锁定金标准脸面板，UV2 表情层 1:1 保留；
  - 颅骨椭球拟合在脸后面；
  - 头发壳按头皮地标非均匀放大；
  - 用「金标准可见皮肤窗口」决定 AI 皮肤是删除还是重涂成头发；
  - 皮肤判定靠饱和度而不是 Alpha；
  - 「假发帽」把发底涂成可染色头发；
  - 三色分件渲染 + 射线逐格采样定位缺陷。

## 2026-12-12 — 升级 `colab-gpu-studio` 至 v1.4.0：沉淀「3D 黏土人纸娃娃手指 / 袖口断层根治铁律」

结合《一裙又一裙》（`game2D_cat` `v1.0.20`）真机反馈「手指、手臂与袖子连接处断开不流畅」的根治实证（Unity MCP 250% 特写复测通过）：

- **`10-dev/03-art-audio/colab-gpu-studio`（v1.4.0）**：在 [`references/ai3d-hunyuan3d-blender.md`](../skills/10-dev/03-art-audio/colab-gpu-studio/references/ai3d-hunyuan3d-blender.md) 新增 §6，固化 6 条做法：拇指用余弦凸弧代替挤出、分件切面深藏袖内并垂直臂轴、袖身与袖口单管焊接加卷边内收、袖臂共用贝塞尔轴线和 Frenet 截面、肩-臂权重逐数值一致、Solidify 模拟描边做 250% 特写 QA。

## 2026-12-12 — v2.1.86 升级 `minigame-ui-ux` 至 v1.26.0：沉淀「一体化低噪二级面板设计铁律（去程序套娃框、图先于字、一体手绘美术、页签分流与重点聚焦）」

结合《别捞水果》（`hot-pot` `v1.0.29`）每日签到与营业目标面板实机重构验收（将 25+ 处程序 `drawRoundedRect` / `drawCircle` 嵌套碎框与 145+ 字杂乱说明重塑为 10 件套一体化夏日果店手绘看板、双书签页签智能落页、全量奖励真实大图标 + 粗体 `×N` 直出、手绘翡翠印章替代已签灰字、单屏文字压降 ≥ 60% 且全部美术归入分包实现 `0 KB` 微信主包增量），提炼为全工作室通用的二级面板设计标准：

- **`10-dev/02-engine/minigame-ui-ux`（v1.26.0）**：
  - 新增 [`references/integrated-panel-design-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/integrated-panel-design-standard.md) 并登记于 `SKILL.md` §2，固化五大硬性原则（禁程序套娃框改用同源一体手绘美术、奖励 100% 真实图标 + 粗体 `×N` 图先于字、多系统双书签页签智能分流、3 级重点聚焦与文字压降 ≥ 60%、亮色奶油纸面外缘 Flood-Fill 防穿孔抠图 + 分包零主包增量 + `9:16` 暗罩外延）、反模式对照表与 6 项交付自检清单；
  - 同步更新 `meta.json` 触发词与实证真源、`evals.json` 面板重构路由评测用例。

## 2026-12-12 — v2.1.85 升级 `genre-benchmark-pipeline` 至 v2.0.0（晋升 `battle-tested`）：沉淀跨项目「业界顶级竞品十维对标工作台」与「UI 精细度微观 7 刀」标尺

结合《宋江别慌张》（`code_2` `v1.5.0`）对标品类 T0 标杆《永远的蔚蓝星球》的全维度实证体检（揭穿「机械双分辨率 UI 体检 100.0 分」与「裸眼商业精细度 71.0 分」的代差，定位出材质/统一光源、单主美线稿、动态活景扫光等 7 项精确美术工艺差距，同时量化轻量化 IAA 在减负体面度维度 `+23` 分的差异化护城河），沉淀全工作室可复用的知己知彼标准工作台：

- **`00-foundation/01-orchestration/genre-benchmark-pipeline`（v2.0.0，`battle-tested`）**：
  - 新增 [`references/tier0-benchmark-rubric.md`](../skills/00-foundation/01-orchestration/genre-benchmark-pipeline/references/tier0-benchmark-rubric.md)：固化全品类通用 T0–T4 五档行业坐标、10 大加权对标维度（`D1–D10`，权重 100%）、「UI 精细度微观 7 刀（`K1–K7`）」显微镜标尺与「对标维度统一、轻量化解法差异化」战略守则；
  - 新增零外网依赖确定性工作台脚本 [`scripts/benchmark_workbench.py`](../skills/00-foundation/01-orchestration/genre-benchmark-pipeline/scripts/benchmark_workbench.py)：强制校验 100% 权重与实证依据，自动计算加权总分/T0–T4 定档/加权拖累分/ROI 追赶优先级，一键生成 Markdown 体检报告、离线自包含交互式 HTML 仪表盘（纯 SVG 十维雷达 + UI 7 刀对比图 + ROI 看板）与 1600×960 PNG 雷达对比总图；
  - 更新 `SKILL.md` 新增 Stage 0 编排入口，扩充 `meta.json` 路由关键词与 `evals.json` 回归断言。

## 2026-12-11 — v2.1.84 加固 `wechat-minigame-export`（v1.6.3）：补齐 DevTools 多窗口上限 `/v2/close` 二级自愈与上传前分包索引刷新

结合《灵宠消消塔》（`xiaochu2` v2.33.1）实机卡「初始化中」排障实证（本机 DevTools 同时开满 15 个小游戏窗口时，克隆新暂存目录重传会触发 `已经打开多个项目窗口了 (code 10)`）：

- **`10-dev/04-platform/wechat-minigame-export`（v1.6.3）**：
  - `scripts/release_minigame.mjs`：微信影子 `rsync` 回写后自动规范 `wasmcode/` 文件权限（`0600 → 0644`）并刷新 mtime；
  - `scripts/upload_wx.mjs`：上传前新增 `ensureUnitySubpackageUploadReadiness()` 主动触发 `wasmcode/` 目录重扫并关闭 `ignoreUploadUnusedFiles/ignoreDevUnusedFiles`；`findDroppedSubpackages()` 触发自愈时，若隔离暂存目录遇多窗口上限报错，自动回退 `/v2/close` 关闭该工程陈旧窗口重建索引并原目录重传，仍异常则硬熔断。

## 2026-12-10 — v2.1.83 根治微信开发者工具 Electron v2.02 常驻窗口静默漏打 `/wasmcode/` 分包（`0.00 MB` → 真机 `load wasm failed!`）并落地 Fail-Closed 隔离重传保险丝

结合《末日囤货狂》（`mori-rosa` `v1.0.20 → v1.0.21`）真机报 `Error: <Error: load wasm failed!>` / `still waiting runDependencies, ids=["wasm-instantiate"]` 实证排障：对照主目录与影子目录 `/v2/preview` 打包体积，定位到微信开发者工具 GUI 长期打开项目后，外部 `rsync --delete` 替换 `wasmcode/<md5>.wasm.br` 会导致 DevTools 窗口内存状态与 `WeappLocalData`（含 `ignoreDevUnusedFiles: true`）陈旧，即使调用 `/v2/resetfileutils` 仍仅上传 `13 B`（`/wasmcode/=0.00 MB`）而静默丢弃 `6.25 MB` WASM 二进制：

- **`10-dev/04-platform/wechat-minigame-export`（v1.6.2）**：
  - 在 `scripts/upload_wx.mjs` 新增 **`findDroppedSubpackages()` Fail-Closed 实传分包体量对账**与 **`createCleanUploadStageDir()` APFS 零拷贝干净隔离目录自动重传**（显式强制 `ignoreUploadUnusedFiles = false` / `ignoreDevUnusedFiles = false`），无需关闭用户 GUI 即可绕过 DevTools 脏缓存补齐完整 `wasmcode` 分包，二次对账仍缺失则直接熔断报错；
  - 同步于 `mori-rosa` `v1.0.21` 实测验真（自动检出 `6.25 MB → 0.00 MB` 并一键隔离重传至 `TOTAL=8.62 MB | /wasmcode/=6.25 MB`），并在 `SKILL.md` §6 沉淀完整避坑条目。

## 2026-12-10 — v2.1.82 沉淀《末日囤货狂》`v1.0.10–v1.0.12` 美术与 UI 全面升级实证：清透异形顶饰 UI、2048 锐利 SDF 防双重加粗、废土战斗「晴日破败」多城区差异化与离屏 3D 载具 `1024 MSAA + Alpha 涂装蒙版`

结合《末日囤货狂》（`mori-rosa` `v1.0.10 → v1.0.12`）多轮视觉原型对比与 Unity MCP 双分辨率实机验收实证（二级面板彻底告别暗沉割裂与糊字、丧尸城五大战区从 `L=0.207 / dark=91.4%` 跃升至 `L=0.524 / dark=8.2%` 并落地 5 色零贴图增量实时涂装），提炼跨项目可复用美术与 UI 标准件：

- **`10-dev/02-engine/minigame-ui-ux`（v1.25.0）**：
  - 在 `references/comic-ui-polish-and-tmp.md` §3 新增第 4 条「杜绝粗体 TTF 叠加 `FontStyles.Bold` 双重加粗糊团 + `2048×2048`（`pt=64, pad=10, Sharpness=0.28`）高清 SDF 图集 + 零模糊硬投影」；
  - 新增 §5.3「面板与大世界同画风融合 + 异形手绘顶饰 + `2× Retina (PPU=200) ASTC_4x4 Q100` + 高饱和 Ben-Day 漫画半调品质卡」，彻底破解二级面板发暗、方正、与主世界割裂的通病；
  - 在 `references/ui-case-method.md` 新增第 6 条「视觉原型多维试色 × 异形定调闭环（先选调再铺量）」。
- **`10-dev/03-art-audio/game-art-pipeline`（v1.7.0）**：
  - 在 `references/visual-hierarchy-and-color-layering.md` 新增 §7「废土/末日战斗场景『晴日破败（Daylight Ruined）』改造与多城区差异化方法论」（破败靠裂纹/野草/锈车/残垣结构叙事而非压黑屏幕；多套优秀原型直接收编为递进章节生态矩阵；敌怪高对比着装 + `+15%~20%` 体型 + `ASTC_4x4 Q100` 保黑线）；
  - 新增 §8「2.5D 游戏中离屏 3D 载具/单位融入 2D 手绘世界标准」（`1024×1024` + `4× MSAA` 离屏 RT、零新增贴图 `*_albedo.png` Alpha 通道涂装蒙版实时换色保护黑线与轮胎、平滑法线切线烘焙无裂缝漫画描边 + 轻盈脚底定位环）。

## 2026-12-10 — v2.1.81 固化「微信 `readCompressedFile` 100 MB 解压硬上限 + `Resources/` 重复未压缩 `SpriteAtlas` 源图零画质损治理」与 `< 96 MB` Fail-Closed 门禁

结合《末日囤货狂》（`mori-rosa` v1.0.12 → v1.0.13）微信真机启动报错 `资源下载失败: readCompressedFile:fail convert native buffer parameter fail. native buffer exceed size limit` 实证根因剖析与修复验收（将 273 张图集源 PNG 从 `Resources/ForestArt/` 迁至非 Resources 目录 `AtlasSources/`、4 张 `ASTC_4x4` `SpriteAtlas` 迁入 `Resources/Atlases/` 由运行时缓存加载并修正 9 张 3D 载具/炮塔 `_albedo` 误跳过压缩问题，**零画质损失**将解压后 `data.bin` 从 `102.66 MB` 压降至 `59.91 MB`（立减 `42.75 MB` / `-41.6%`），CDN `.br` 降至 `50.82 MB`，Unity MCP 四场景实拍 + 微信导出 + CDN HTTP 200 全绿）：

- **`10-dev/02-engine/unity-tuanjie`（v1.5.1）**：在 `references/pitfalls.md`「性能、GC 与显存（WebGL / WASM）」顶部固化 `readCompressedFile` 100 MB Native Buffer 硬悬崖、`Resources/` 留存未压缩 `SpriteAtlas` 源图双份膨胀陷阱及 `AtlasSources/` + `Resources/Atlases/` + `< 96 MB` 强门禁标准解法。
- **`10-dev/04-platform/minigame-cdn-subpkg`（v1.4.0）**：在 `SKILL.md` §2 补全 CDN 模式下仍受微信 100 MB 解压 Native Buffer 硬限约束的红线与零画质损瘦身规范，并顺带清理 `meta.json` 遗留个人绝对路径。

## 2026-12-09 — v2.1.80 升级 `minigame-ui-ux` 至 v1.24.0：确立全工作室「高定 9-Slice 雕金珐琅胶囊/铭牌标准（全面禁绝程序裸画平面胶囊）」

响应负责人对全游胶囊/标签质感的审美升级要求（严禁再用 `RoundRect` / `drawRoundedRect` 裸画平面单色胶囊或用扁平椭圆冒充行动钮），沉淀全工作室可直接复用的高定手绘雕金珐琅 9-Slice 胶囊套件与自动化烘焙管线：

- **`10-dev/02-engine/minigame-ui-ux`（v1.24.0）**：
  - 新增通用 6+1 语义资产套件 `assets/pill_kit/`（`pill_{obsidian,gold,crimson,jade,azure,ivory,neutral}.png`，`256×64`、9-slice `(48,0,48,0)`，经 `gemini-3.1-flash-image` 统一手绘雕金珐琅质感 + `birefnet-general` 无白边抠图 + 100% 镜像对称与中段均质零接缝拉伸烘焙）；
  - 新增确定性题材重烘焙脚本 [`scripts/bake_pill_9slice.py`](../skills/10-dev/02-engine/minigame-ui-ux/scripts/bake_pill_9slice.py)（自动切行 + BiRefNet 去白边反预乘 + 左右镜像对称 + 中段均质化 + 3 宽度深色底板自检图）；
  - 新增 [`references/luxury-9slice-pill-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/luxury-9slice-pill-standard.md) 并登记于 `SKILL.md` §3，固化「高度 `>= 24px` 胶囊全面禁绝程序裸画」「行动钮必走立体 3D 釉面钮」「`scale = h / 64` 端帽防变形法则」与双引擎接入规范（同步于 `code_2` v1.2.0 全面落地验真）。

## 2026-12-09 — v2.1.79 确立「默认仅自动发微信体验版、抖音严格按需手动触发」全工作室发版标准

响应工作室灰度测试节奏优化（迭代改动一律先在微信体验版测通确认 OK，后续再由负责人主动发起抖音打包上传，避免每次小改重复跑双端重型导出与占用抖音测试通道）：

- **`rules/dev/build-after-change.mdc`**：将自动发版硬标准收口为 **WeChat-First Default, Douyin On-Demand**——常规开发/灰度迭代默认**只自动打包上传微信体验版（`--platform wx`）**，严禁默认附带打包或上传抖音（禁止默认跑 `--platform all` / `--platform dy`）；`npm run build` 内秒级 `DOUYIN_MINIGAME` 编译与 `.jslib` 静态校验照常保留防回归；仅在用户明确提出发抖音体验版/测试版时才触发 `--platform dy` 全闭环无头上传（并澄清 `upload_wx.mjs --preview` 仅出预览码不传开发版）。
- **`10-dev/04-platform/wechat-minigame-export`（v1.6.1）** & **`10-dev/04-platform/minigame-multiplatform-build`（v1.3.1）**：同步对齐 §7 / §3 触发纪律，确保所有多端构建与发版技能与全局规则 100% 一致。

## 2026-12-08 — v2.1.78 升级 `wechat-minigame-export` 至 v1.6.0：沉淀「微信小游戏全矩阵免扫码提审与单手机发外网全链路（腾讯官方 `@weadmin/minigame-helper`）」

结合工作室 16 款微信小游戏全矩阵实测（确认微信开放平台第三方平台禁止小游戏代开发授权、`mp.weixin.qq.com` 二维码禁止相册选图识别；实证腾讯官方 `@weadmin/minigame-helper@0.1.53` 经 1 次扫码后将全局会话持久化至 macOS Keychain `weixin-minigame-helper`，按独立隔离 `project.config.json` 自动覆盖全部 16/16 款小游戏；实测《灵宠消消塔》v2.21.0 零扫码真实提审成功，且通过线上 CloudRun → 本机 LaunchAgent Runner 完成《灵宠消消塔》与《宋江别慌张》4~5 秒免扫码端到端同步）：

- **`10-dev/04-platform/wechat-minigame-export`（v1.6.0）**：
  - 新增 [`references/wechat-mobile-zero-qr-release.md`](../skills/10-dev/04-platform/wechat-minigame-export/references/wechat-mobile-zero-qr-release.md) 并登记于 `SKILL.md` §8，固化微信第三方平台与二维码相册识别两条官方硬边界、腾讯官方 `@weadmin/minigame-helper` Keychain 一次登录全矩阵互通架构、独立隔离 workspace 防污染与 AppID 硬断言防串号机制、`submit_version_by_agent` 前置标记与必填项、`initialize_progress.versionSubmitState` 老游戏防误报过审口径、LaunchAgent 常驻保活运维命令，以及过审后通过微信官方「小程序助手」单手机免扫码发外网闭环；同步清理 `meta.json` 个人绝对路径。

## 2026-12-08 — v2.1.77 回流手绘平面哑光 UI 去厚重标准、Unity 进度条 `Filled` 拉伸根治、日间视觉舒适度定量门禁、2.5D 手绘河道配方、微信 iOS `PIXI.Ticker.maxFPS` 永久黑屏与团结 Hub 路径识别修复

合并沉淀 `mori-rosa`（`v1.0.5 ~ v1.0.9` 对标《水世界》全链路实证）、`game2D_duanju`/`xiaochu2` 真机排错经验与本机抖音发版适配修复：

- **`10-dev/02-engine/minigame-ui-ux`（v1.23.0）**：在 `references/comic-ui-polish-and-tmp.md` §2 固化「`Sliced` 底槽(`R`) → 同心 `Sliced Mask`(`R-pad`) → `4×4 SolidWhite Filled`」根治圆角进度条被 `Image.Type.Filled` 拉成尖椭圆漏暗角；新增 §5「去厚重」纯平面哑光手绘 2D UI 体系（根除 3D 高光胶囊/粗黑硬边/铆钉/按钮字粗描边/PIL 透明挖洞）；在 `references/ui-case-method.md` 新增 4× 局部放大取证与视觉舒适度对比清单。
- **`10-dev/03-art-audio/game-art-pipeline`（v1.6.0）**：在 `references/visual-hierarchy-and-color-layering.md` 新增 §5「日间视觉舒适度定量门禁」（实机全屏 `L ∈ [0.46, 0.58]`、暗像素 `L<0.30 <= 18%`、背景 Sobel 噪点 `<= 0.042` + 80/20 概括背景与双方案 A/B 原型对比先定调）与 §6「2.5D 手绘漫画河道四层 WebGL1 安全渲染配方」。
- **`10-dev/02-engine/pixijs-ts-minigame`（v1.2.1）**：在 `references/pitfalls.md` 与 `references/wechat-harmony-runtime.md` 固化微信 iOS 严禁设 `PIXI.Ticker.maxFPS`（须用 `wx.setPreferredFramesPerSecond`）与 60Hz `PIXI.Text` 回读发烫综合治理。
- **`10-dev/04-platform/wechat-minigame-export`**：修复 `scripts/release_minigame.mjs` 的 `resolveTuanjieBinary()` 漏扫 `/Applications/Tuanjie/Hub/Editor/<ver>/Tuanjie.app/Contents/MacOS/Tuanjie` 的问题，新增按工程 `ProjectSettings/ProjectVersion.txt` 精确匹配团结/Unity Hub 版本与自然版本号倒序回退（确保 `2022.3.62t18 > 2022.3.62t8`）。

## 2026-12-08 — v2.1.76 升级 `minigame-release-compliance` 至 v1.3.0：沉淀「抖音小游戏注册、资质提审与无版号两段备案标准 SOP 与备料校验脚本」

结合《一裙又一裙》（`game2D_cat`，新注册 AppID `ttf71881a5696951e307`）与已过审上线参考项目《花花妙屋》在抖音开放平台（`developer.open-douyin.com`）的真实全链路控制台巡检、创建小游戏、基础信息 + 600×600 无圆角图标 + 电子软著 PNG + 9 项自审自查报告一次提审成功实证，沉淀跨项目可复用抖音注册提审标准件：

- **`30-pub/04-compliance/minigame-release-compliance`（v1.3.0）**：
  - 新增 [`references/douyin-registration-and-filing-sop.md`](../skills/30-pub/04-compliance/minigame-release-compliance/references/douyin-registration-and-filing-sop.md) 并登记于 `SKILL.md` §3，完整固化无版号 IAA 小游戏 5 阶段串行门禁（创建拿 AppID → 基础信息+软著+自审自查 1–2 工作日 → 首次版本提审 + 解锁适龄提示 → 小游戏备案 ~20 工作日 → ICP 备案 ~20 工作日 → 上线开流量主）、电子软著 PDF 直转 PNG 免另盖公司章规范、`600×600` 无圆角无水印图标规范、双口径字数铁律（简介 1 汉字=2 字符上限 30 汉字、详细介绍 130–148 汉字双口径兼容且禁「微信」字样、适龄提示 4 项短描述禁 `/` `|` 空格与句末标点），以及跨站 `用户隐私保护指引` 人工接力协议；
  - 新增确定性零硬编码备料校验脚本 [`scripts/prepare_douyin_materials.py`](../skills/30-pub/04-compliance/minigame-release-compliance/scripts/prepare_douyin_materials.py)，一键将电子软著 PDF 渲染为 ≤ 5 MB PNG、校验/裁切 600×600 无圆角图标并 fail-closed 拦截文案超长/跨平台词/适龄提示句末标点违规。

## 2026-12-08 — v2.1.75 升级 `gameplay-feel-juice` 至 v1.5.0：沉淀「秘境/副本全链路四态仪式、差异化实景与防吞点/防秒退标准」

结合《刷宝大侠》（`code_4` v1.0.28 对标《无尽宝藏》《英雄没有闪》秘境体系全面重构——根治 `0.75s` 周期重建吞点击、满战 `0.15s` 秒杀未淡完背景即弹回主线草地、无专属场景与 Boss 血条、战后无结算闭环等 7 大痛点，经 `139/139` EditMode 单测含 11 条新增秘境/锁血/选层/金盾/30 天跑道用例 + `112/112` 双分辨率审美 TDD `100.0 / 99.9` `0 P0 / 0 P1` + 4 组 Before/After 与实景图版逐帧裸眼验收）回流跨项目通用标准件：

- **`10-dev/02-engine/gameplay-feel-juice`（v1.5.0）**：新增 [`references/dungeon-ceremony-and-anti-instant-exit.md`](../skills/10-dev/02-engine/gameplay-feel-juice/references/dungeon-ceremony-and-anti-instant-exit.md) 并登记于 `SKILL.md` §5，固化秘境/副本六大铁律：① `DungeonIntro (≥1.15s)` 开场仪式 + 0 帧瞬切专属背景 + 清主线残余飘字；② 满战防秒杀阶段锁血爆裂阀（如 4 段 `75/50/25/0%` 爆晶喷泉）与每条副本独立差异化机制；③ `DungeonResult` 大结算停留与一键连冲下一层（通过 `HoldDungeonResultForUi` 解耦无头经济仿真）；④ 大厅免周期重建零吞点 + 纯 IAA 每日限次补票 + 自由选层/3 词缀胶囊/图标化掉落；⑤ 战中隐藏主线关卡牌、专属 2 行顶栏与 10 管 Boss 血条+专属护盾条双栏零重叠；⑥ 全链路 8 屏双分辨 TDD 与裸眼拼版验收门禁。

## 2026-12-08 — v2.1.74 升级 `game-art-pipeline` 至 v1.5.0：沉淀「3D + 2.5D 微缩沙盘混合工艺（Museum Tabletop Diorama Craft）」

结合《三国占城令》（`code_5` v0.1.0 Style A 瓷玉微缩沙盘垂直切片实机验真：Tuanjie 2022.3.62t16 真 3D 倒角青瓷砖 + 宋代青瓷江水着色器 + 岛屿入水投影 + 合围迷你长城与实体暖金灯笼 + 24 张 BiRefNet 零白边手办建筑/武将/光学特效，经 EditMode 6/6 单测 + 14/14 声学音频门禁 + 双分辨率 7 态真实 GPU 对比概念图逐张目检闭环），沉淀跨项目微缩沙盘混合渲染标准件：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.5.0）**：新增 [`references/diorama-3d-25d-craft.md`](../skills/10-dev/03-art-audio/game-art-pipeline/references/diorama-3d-25d-craft.md)，固化 4 层 3D+2.5D 空间分层合同（低频青瓷水面 + 岛屿入水软阴影 + 真 3D 倒角砖/拱桥/合围垛口城墙与双层实体暖灯笼 + 保真宽高比 2.5D 手办精灵）、仅亮外倒角环的可建前沿提示、半透明保纹理受击闪白（`0.48×` 暖金混合防建筑成白纸片）、`anchorMax.x` 圆角进度条防 9-slice 折痕及全面屏启动页零割裂满铺法；同步清除 `meta.json` 个人绝对路径。

## 2026-12-07 — v2.1.73 升级 `minigame-multiplatform-build` 至 v1.2.0：沉淀 Unity/团结 微信+抖音双 SDK 影子隔离导出、抖音侧边栏/桌面强合规与无微信编译门禁

结合《灵宠消消塔》（`xiaochu2` v2.20.0 抖音全量功能适配与 Unity 抖音发版管线建设：零 `Wx.dll` 纯净 `DOUYIN_MINIGAME` 程序集编译通过、56/56 NUnit + 406/406 Vitest + 50×2=100 帧双分辨率 GPU 审美门禁 `100.0/100` `P0=0/P1=0/P2=0` 含 3 组抖音专项界面肉眼验收），将 Unity/团结 多平台发版与抖音渠道差异沉淀为跨项目标准：

- **`10-dev/04-platform/minigame-multiplatform-build`（v1.2.0，`engines` 扩展支持 `unity-tuanjie`）**：
  - 固化 **Unity 微信/抖音双 SDK 影子隔离模式**（抖音独立影子目录自动剔除 `com.qq.weixin.minigame` 与 `WX-WASM-SDK-V2`，挂载 `ThirdParty/DouyinSDK` 后执行 `-buildTarget WebGL` 导出，同步隔离 `unity_dy/` 专属 CDN 并接入 `tt-minigame-ide-cli` 自动预览/上传）；
  - 固化 **抖音审核 3 条硬标准**（`tt.checkScene({ scene: 'sidebar' })`、`scene==='021036' && launch_from==='homepage' && location==='sidebar_card'`、`tt.onShow` 实时刷新弹窗状态）、首页右翼「侧边栏 + 桌面」置换「游戏圈」且 fail-closed 拦截 `GameClub`、`.jslib` 桥接 `tt.createInnerAudioContext()` 原生流式 BGM、以及无微信 SDK 的 `DOUYIN_MINIGAME` 本地编译门禁。
  - 同步清理 `meta.json` 中遗留的个人路径字面量。

## 2026-12-07 — v2.1.72 补强底座静态审计门禁强制核查 `loading-cover.json` 套件接入（`minigame-save-liveops` `audit_base_kit.py`）

针对老工程《宋江别慌张》（`code_2`）因沿用早期手绘 PIL 私脚本而未自动迁移至工作室 Loading v2.0 套件的问题，将 `loading-cover.json` 校验纳入底座体检第 8 项 P0 强门禁，并同步完成 `code_2` 全面升级回迁（验证 `code_2` / `code_4` / `xiaochu2` 三工程第 8 项全绿）：

- **`10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py`**：第 8 项 `loading_compliance` 除校验统一包 `ComplianceConstants`、`AppVersionInfo`、`WxLoadingPage.Hide` 外，强制核查工程存在有效 `loading-cover.json`（含规范 `ageRating` ∈ `{8+,12+,16+}` 与非空 `compliance.copyrightOwner`），杜绝任意新老工程继续使用手绘粗糙适龄色块或私有封面脚本。

## 2026-12-07 — v2.1.71 沉淀「宽檐斗笠/罩式帽前后双层三明治包头防浮空标准」（`paperdoll-2d-ik-rig` v1.3.0）

结合《刷宝大侠》（`code_4` v1.0.26 根治 T3 玄竹黑斗笠“仍感觉飘在头上”的真实光学病根，经 128/128 EditMode 单测 + 98/98 双分辨率审美 TDD `100.0/100` `P0=0 / P1=0` + 4× 实机 Before/After 特写肉眼验收）回流跨项目 2D 纸娃娃防浮空方法论：

- **`10-dev/02-engine/paperdoll-2d-ik-rig`（v1.3.0）**：升级 `SKILL.md` §7，阐明「单层仰视斗笠底腔覆盖在头前会触发人眼悬空错觉」的本质原因，固化**前后双层包头三明治架构**（`HelmetBack order=Head-1` 承接暗色后内檐压在耳后与颅后 + `HeadBase order=Head` 置身帽内 + `Helmet order=Head+1` 仅留校平尖顶与微下垂弧形前檐直扣眉骨上沿，缩放收至 `~1.85×–2.0×` 头宽并同步保证装备槽图标洁净零杂影）。

## 2026-12-06 — v2.1.70 沉淀「主动决策式高质感 IAA 商业化标准」与「业界标准 Feature 视觉前后对比 QA 门禁」（`feature-visual-qa-gate.mdc` + `minigame-monetization-ops` v1.3.0 + `game-tdd-test-agent` v2.7.0 + `game-qa-verification` v1.4.0）

结合《宋江别慌张》（`code_2` v1.0.8，针对线上 `v1.0.7` 漏斗数据落地每日观影豪礼、L2 局内极速精简直达浮条与平权双选决策卡、花荣首抽一键上阵升级与软引导防洪：局内极速决策卡总字数从 ~115 字压至 `<28` 字降幅 75%、视觉自检拦截闭环 4 项瑕疵、119/119 EditMode 单测 + 双分辨率 0 异常 + 2,150 字形 0 缺字验真），对标 Habby / Supercell / Riot / 微信头部 IAA 团队，回流两项跨项目通用标准件：

- **升级 `20-ops/03-monetization/minigame-monetization-ops`（v1.3.0，晋升 `battle-tested`）**：新增 [`references/choice-first-iaa-ux.md`](../skills/20-ops/03-monetization/minigame-monetization-ops/references/choice-first-iaa-ux.md)，固化「把清晰功能决策直接摆在玩家面前」五大铁律：① 局内零暗幕零挡怪精简直达浮条（`≤12` 字 + 右侧直点开启 + 8 秒淡出）；② `<30` 字极简平权双选决策卡（图形化阶梯进度 + 等高平权双按钮，零暗黑模式灰字退路）；③ 100% 原生画风融合与零廉价促销感；④ 单点工具激励 × 每日观影豪礼（1/3/6/10 宝箱）≤10 字轻徽章联动；⑤ 红点严格单一口径（仅计免费项与已达档宝箱，严禁对未看可选视频挂红点）。
- **新增核心研发规则 `rules/dev/feature-visual-qa-gate.mdc`**：确立跨引擎（Unity/团结 + PixiJS/TS）核心 UI / HUD / 引导 / 商业化 Feature 的 4 步视觉 QA 门禁（改前锁 BEFORE 基线 → 9:16 + 19.5:9 微信胶囊安全区双分辨率复拍与 0 异常/0 缺字校验 → 并排拼版与肉眼自检闭环 → 单页 Before/After 测试交接验收包），并在 `rules/dev/build-after-change.mdc` 挂钩。
- **升级 `10-dev/05-qa/game-tdd-test-agent`（v2.7.0）与 `game-qa-verification`（v1.4.0）**：新增零硬编码跨项目对比拼版器 [`scripts/compose_qa_diff.py`](../skills/10-dev/05-qa/game-tdd-test-agent/scripts/compose_qa_diff.py) 与标准测试交接模板 [`templates/feature-qa-handoff.md`](../skills/10-dev/05-qa/game-tdd-test-agent/templates/feature-qa-handoff.md)，同步更新 Unity / PixiJS 分引擎自测清单并修复 `game-qa-verification` 第 5 条与 `git-sync-after-change.mdc` 的口径一致。

## 2026-12-06 — v2.1.69 落地「6 站式全渠道发行与经分数据回流管线（`30-pub` 全面工业化升级 + 新增 `publishing-attribution-loop`）」

围绕「全渠道低成本曝光（微信生态/视频号挂链加热金/CPS 联运与联盟换量/工作室多游矩阵互推/小红书与 B 站种草）+ 3×3 AI 买量短视频批量出片 + 经分 `game-analysis` 四轨归因闭环」，打通 `30-pub` 全部 6 站发行管线：

- **新增 `30-pub/01-strategy/publishing-attribution-loop`（v1.0.0，`validated`）**：沉淀四轨全渠道归因协议（广告 `click_id/gdt_vid` > 标准化 `UTM/from_game/cps_id` > 微信 `scene` 语义字典 > 域外 7 天口令码 `redeem_attribution` 反向染色不覆盖付费点击）、7 大渠道组统一枚举与 `game-analysis /api/publishing/*` 契约，配套 [`scripts/wechat_scene_map.json`](../skills/30-pub/01-strategy/publishing-attribution-loop/scripts/wechat_scene_map.json)、[`scripts/validate_attribution_pack.py`](../skills/30-pub/01-strategy/publishing-attribution-loop/scripts/validate_attribution_pack.py) 与 [`scripts/generate_pub_review.py`](../skills/30-pub/01-strategy/publishing-attribution-loop/scripts/generate_pub_review.py)。
- **升级 `30-pub/02-creative-ua/ua-creative-factory`（v1.1.0，`validated`）**：新增零依赖 3×3 模块化竖屏买量视频批量裂变工厂 [`scripts/batch_remix_ua_videos.py`](../skills/30-pub/02-creative-ua/ua-creative-factory/scripts/batch_remix_ua_videos.py)（自动打 `creative_id` 并输出 `creative_registry.json/csv`）与 5 人设防查重达人脚本/口令码生成器 [`scripts/gen_creator_brief_pack.py`](../skills/30-pub/02-creative-ua/ua-creative-factory/scripts/gen_creator_brief_pack.py)。
- **升级 `30-pub/03-channel-aso/channel-creator-publishing`（v1.1.0，`validated`）**：新增 [`references/wechat-channels-cps-matrix-playbook.md`](../skills/30-pub/03-channel-aso/channel-creator-publishing/references/wechat-channels-cps-matrix-playbook.md) 与全渠道标准追踪链接/工作室矩阵互推远程配置生成器 [`scripts/build_tracking_links.py`](../skills/30-pub/03-channel-aso/channel-creator-publishing/scripts/build_tracking_links.py)。
- **强化商业门禁与操盘联动**：`publishing-gtm-economics/scripts/roas_simulator.py` 增加产品漏水阀拦截闸门（`--l1-pass-rate`/`--ad-penetration`）与全渠道 Blended CPI/ROAS；`ua-campaign-ops/scripts/ua_roas_audit.py` 原生兼容 `game-analysis /api/publishing/digest` JSON 输入；`storefront-aso-cro` 补齐微信搜一搜 SEO 与 PC 桌面端适配清单；同步接入 `studio-router` 与 `skillctl.py` 域路由词表。

## 2026-12-06 — v2.1.68 升级「竖屏移动端 UI 黄金 5 级字阶与按钮视觉尺度标准 v2.0（26px 硬底线 / 34–40px 动词巨钮）」与测试底座可选运行时 `26px` 门禁（`minigame-ui-ux` v1.22.0）

结合《刷宝大侠》（`code_4` v1.0.24，1:1 像素级对标《无尽宝藏》《英雄没有闪》全游升级 392 处 UI 文本与 105 枚按钮：全游字号中位由 `24px` 跃升至 **`28.0px`**、按钮字号中位由 `24px` 跃升至 **`32.0px`**、换装双卡主钮跃升至 **`38/40px`** 且剥离红晶收益为独立微章、居中弹窗扩宽至 `956px`、战斗技能带移除 5 条底部小字、全游 0 非豁免 `< 26px` 文本与 721 汉字双 TTF `cmap` 0 缺字，经 **123/123 EditMode 单测 + 98/98 双分辨率 GPU 审美 TDD `100.0/100`（`P0=0, P1=0, consoleErr=0`）+ 1:1 三栏对比肉眼复核** 验真）回流两项跨项目标准件：

- **`10-dev/02-engine/minigame-ui-ux`（v1.22.0）**：升级 [`references/portrait-readability-and-anti-clutter.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/portrait-readability-and-anti-clutter.md) 与 `SKILL.md` §2 至 v2.0 标准，确立 T0–T4 黄金 5 级字阶（`42–48 / 34–40 / 28–32 / 27–30 / 26px 硬底线`）、「2–4 字纯动词大钮 + 消耗收益外置微章」法、居中弹窗 `956px` 黄金宽比、主屏技能带去底部小字法则及宽槽脉冲防右溢准则。
- **`10-dev/05-qa/game-tdd-test-agent`（`com.studio.test-harness` 兼容升级）**：在 `ArtStyleProfile` 与 `DualResAuditRunner` 增加向后兼容的可选字段 `minReadableFontDesignPx`（默认 `0` 保持既有项目 0 破坏，竖屏新标准项目可设为 `26f` 在 9:16 + 19.5:9 真机实拍中自动对非启动屏强制校验 `≥ 26px` 有效设计字号）。

## 2026-12-06 — v2.1.67 升级 `com.studio.test-harness` v2.5.0（全屏+滚动列表 `TEXT_ONLY_REWARD_COPY` 门禁）与红点单一口径规范（`game-tdd-test-agent` v2.6.0）

结合《灵宠消消塔》（`xiaochu2` v2.19.0，根治章节宝箱红点假可领闭环、将新秀加速弹窗汉字量由 216 降至 90 `-58.3%` 且 24 枚图标全面图形化、将排行冲榜奖励全部升级为货币图标胶囊，经 54/54 NUnit + 5/5 Vitest + 11/11 Base Kit + v2.5.0 47×2 双分辨率 GPU 审美门禁 **100.0/100 · 0 P0/P1/P2** 验真）回流两项防复发硬门禁：

- **`10-dev/05-qa/game-tdd-test-agent`（v2.6.0）+ `com.studio.test-harness`（v2.5.0）**：在 `UiLayoutAuditor.cs` 新增 **`TEXT_ONLY_REWARD_COPY`** 确定性 P1 检查，全屏（含 `ScrollRect` 内部）自动拦截 `奖励：xxx×N` 纯文字奖励清单，填补此前 `VERBOSE_AI_COPY` 跳过滚动列表的盲区；同步提醒各项目保持本地 `com.studio.test-harness` 与技能仓同步升级。
- **`10-dev/02-engine/minigame-ui-ux`**：在 [`references/anti-ai-copy-and-visual-clarity.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/anti-ai-copy-and-visual-clarity.md) 明确固化「严禁纯文字奖励墙与密字任务卡（必须用图标 Buff 徽章 + 货币图标胶囊）」及「红点外显与弹窗内真领奖按钮单一口径红线」。

## 2026-12-06 — v2.1.66 沉淀「主屏图元/石墩画风色素线稿锁定」与「全量四阶战力分层单一大厅零空榜标准」（`minigame-ui-ux` v1.21.0）

结合《灵宠消消塔》（`xiaochu2` v2.18.0，以宋风青绿彩墨重绘首页 8 枚大图标与 4 套雕花白玉/青玉/紫金莲台石墩，同时升级 CloudBase 生产库 455 真实玩家实时四阶境界分层并统一 `RankHallView` + `CatchupHubModal`，经 53/53 NUnit + 5/5 云端 Vitest + 11/11 Base Kit + 47×2 双分辨率 GPU 审美门禁 **100.0/100 · 0 P0/P1/P2** 与人工双端实拍全检）回流两项跨项目核心标准：

- **`10-dev/02-engine/minigame-ui-ux`（v1.21.0）**：
  - 扩充 [`references/flagship-home-lobby-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/flagship-home-lobby-standard.md) §3「主屏图元与地图石墩画风色素线稿锁定」：要求侧翼图标与地图石墩与主场景/底栏严格同色素、同哑光矿物质地、同细暖墨线稿（严禁塑料糖果高光与粗黑贴纸感），建筑化雕花石台并与邻关三星/关名保持清晰净空。
  - 扩充 [`references/flagship-leaderboard-hall-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/flagship-leaderboard-hall-standard.md) §5「全量真实战力四阶分层 + 单一大厅零割裂」：禁止老服仅靠新注册 `cohortId` 分桶导致幽灵空榜，统一采用实时战力四阶单索引分区（0 空榜、0 库迁移）+ 顶部五枚境界切换丸 + 晋级差值条 + 全游统一入口，并固化新境界文案子集字库 0 缺字检查。

## 2026-12-06 — v2.1.65 沉淀「业界顶级竖屏主城首页布局、双翼无框 3D 精雕大图标与轻量化静音宝箱规范」（`minigame-ui-ux` v1.20.0）

结合《灵宠消消塔》（`xiaochu2` v2.17.0，对标 *Royal Match / Survivor.io / 向僵尸开炮 / 寻道大千 / AFK Journey* 重塑首页主屏，52/52 NUnit + 11/11 Base Kit + 47×2 双分辨率 GPU 实拍审美门禁 **100.0/100 · 0 P0/P1/P2** + 8 枚 BiRefNet 零白边 3D 仙侠大图标人工质检全过）沉淀跨项目首页主屏规范：

- **`10-dev/02-engine/minigame-ui-ux`（v1.20.0）**：新增 [`references/flagship-home-lobby-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/flagship-home-lobby-standard.md) 并在 `SKILL.md` §6 登记，固化五大主城铁律：① 底部黄金拇指区归属唯一超大呼吸主行动 CTA（严禁被 `1000×130px` 宝箱大黑框霸占）；② 章节宝箱收轻为顶匾下方 `46px` 精致丝带（外包 `58px` 透明触控热区，全通收全后自动收敛为极低调 `38px` 静音玉印）；③ 左右双翼功能分流 + `104px` 无框悬浮 3D 精雕大图标 + 环境柔影 + 与粗描边浮字严格 `4px` 分区零碰撞；④ 同屏严禁图标廉价复用（如 `EXP` / 重复宝箱图）；⑤ 地图中景清除重复「未解锁」文字污染，强化当前关透明全身队长与山顶 Boss 徽标。

## 2026-12-06 — v2.1.64 沉淀「制作人首版上线范围、内容跑道与经济闭环标准件」（`game-design-doc` v1.2.0 + `game-release-readiness-gate` v1.2.1）

结合《刷宝大侠》（`code_4` v1.0.23 纯 IAA 首版上线全面审查与 Sprint A+B 实装——关闭死货币秘境令闭环、消除累计 3 次永久 2× 变现漏水改每日阶梯倍速+每日观影里程碑+100% 真实终身荣誉、扩容 36 阶境界/14 项真 7 日/16 项成就/8 档闯关豪礼、新增跨系统 8 任务+5 宝箱每日活跃骨架、接入全系统阶段动态缩放经济与 5×/8×/10× 魂晶高倍爆发阀、补齐首领惜败「宗师护佑+Top-2 变强诊断」并经 **123/123 EditMode 单测（含 1:1 真实物理 30 天三画像仿真，顺手捕获并根治妖王悬赏盲目覆盖神装导致战力倒退缺陷）+ 98/98 双分辨率 TDD 审美 100.0/100（0 P0/P1/P2）+ 11/11 统一底座严审**验真）提炼为跨品类、任意系统数通用的制作人版本规划标准件：

- **`10-dev/01-design/game-design-doc`（v1.2.0）**：新增 [`references/producer-v1-launch-scope-standard.md`](../skills/10-dev/01-design/game-design-doc/references/producer-v1-launch-scope-standard.md) 并在 `SKILL.md` §2 登记，确立制作人版本范围与内容规划四大标准模块：① **三刀切范围法**（v1.0 必达 vs v1.1 快迭代 vs v2.0 放量 Cut List）；② **「55/80/15」内容跑道黄金法则**与四类必备内容轴（主推进/中长期阶梯/阶段里程碑/每日活跃粘合骨架）；③ **经济与跨系统联动六大红线**（零死货币、阶段动态缩放、高阶吞吐阀、商业化零漏水与真实特权、战败破壁诊断闭环、零公式漂移与零反向覆盖）；④ **确定性 30 天三画像仿真硬门禁**与开工 6 问 / RC 8 项一票否决自检表。
- **`10-dev/05-qa/game-release-readiness-gate`（v1.2.1）**：在 D5/D6/D7 上线门禁中同步强化内容跑道（D7/D14 无触顶）、零死货币、30 天三画像仿真与纯 IAA 商业化零漏水核验，使制作人标准件贯通「开工设计 → 发版放行」全闭环。

## 2026-12-06 — v2.1.63 沉淀「全游无圆框体积背光角色展示与四阶宝石全画幅立绘卡标准」（`minigame-ui-ux` v1.19.0 + `liveops-event-and-config` v1.1.2）

结合《灵宠消消塔》（`xiaochu2` v2.16.0 制作人直指「霓裳与灵宠背后圆框很丑」后的全游系统性视觉重构实证，40/40 NUnit + 11/11 Base Kit + 44×2 双分辨率 GPU 实机审美门禁 **100.0/100 · 0 P0/P1/P2** + 人工逐张终审全过），将跨项目角色展示美学规范沉淀回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.19.0）**：新增 [`references/ringless-character-showcase-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/ringless-character-showcase-standard.md) 并在 `SKILL.md` §6 登记，确立三大硬性反模式（禁用带圆环描边的通用光晕、禁用 AI 舞台原画中的发光圆圈、禁用脚下同心圆靶环底座及展位内嵌方底头像）与三大业界顶级替代支柱（纯多阶高斯体积漫射背光 + 地台光池与接地接触影、四阶宝石全画幅辐射光束收集卡 + `0.615` 金属细线天鹅绒铭牌、全游全身透明立绘统一）。
- **`20-ops/02-liveops/liveops-event-and-config`（v1.1.2）**：在 [`references/multi-style-shop-and-trigger-offers.md`](../skills/20-ops/02-liveops/liveops-event-and-config/references/multi-style-shop-and-trigger-offers.md) 追加第 8 条「全舞台零圆框 + 零同心靶环地台」硬性铁律。

## 2026-12-06 — v2.1.62 沉淀「Unity/团结多系统长线解耦、原子跨系统联动与可扩展框架标准」（`unity-tuanjie` v1.5.0）

结合《刷宝大侠》（`code_4` v1.0.22）全工程技术架构深度审查与重构实证——系统性消灭 49 处散落红点重算与 24 处手写属性/解锁/任务样板、2,157 行 `GameSession` 与 2,801 行 `BattleHudView` 巨型单文件、过程式 210 行战力函数以及跨 6 文件的解锁/锁标硬编码漂移，经 **117/117 EditMode 单测**（含 5 项新增 `ArchitectureFrameworkTests` 动态注册第 11 套系统实证）+ **98/98 双分辨率 TDD 审美门禁（100.0/100 · 0 P0/P1/P2）** + **11/11 统一底座严审**验真后回流：

- **`10-dev/02-engine/unity-tuanjie`（v1.5.0）**：新增 [`references/modular-live-service-architecture.md`](../skills/10-dev/02-engine/unity-tuanjie/references/modular-live-service-architecture.md) 并在 `SKILL.md` §1 登记，确立六大长线可扩展技术基座：① `noEngineReferences` 纯 C# 仿真隔离；② `CommitMutation(MutationFlags)` 原子重入提交管道 + `SessionEventBus` 强类型实时订阅（埋点/视效/解锁零漏报）；③ `FeatureRegistry` 与 `QuestGoalRegistry` 声明式单一真源（解锁/首赠/红点/HUD 锁标/远程熔断零漂移）；④ 零 GC 可插拔 `IStatContributor` 战力管线 + 内置 `EvaluatePowerBreakdown` 消融表；⑤ `SaveMigrator` 幂等迁移 + `JsonUtility` 友好键值扩展包（支持单调合档）+ 模块化 `DailyResetService`；⑥ 热点大类领域 `partial` 拆分与 `ArchitectureFrameworkTests` 架构防火墙。

## 2026-12-06 — v2.1.61 补强多风格商店高质感 7 条审美铁律、3 秒极简扫读、秒级实时倒计时与关窗双入口重开规范（`liveops-event-and-config` v1.1.1）

结合《灵宠消消塔》（`xiaochu2` v2.15.0 制作人实机验片反馈与推翻重铸，40/40 NUnit + 43×2 双分辨率 GPU 实拍 `100.0/100 · 0 P0/P1/P2`）追加跨项目高质感落地红线至 [`multi-style-shop-and-trigger-offers.md`](../skills/20-ops/02-liveops/liveops-event-and-config/references/multi-style-shop-and-trigger-offers.md)：
- 外缘零留白 9-Slice 框 + 四色同轮廓琉璃胶囊按钮 + 立体视频播放徽章（禁混排方框/圆胶囊与生硬 `▶`）+ `HorizontalLayoutGroup(childControlWidth=true)` 杜绝图文贴字；
- 商店统一底部全宽底栏释放绝对 C 位给换装主角 + 碎片坊市 100% 对齐十连抽卡宝石光束四阶品质大卡 + 砍掉 60% 冗余小作文；
- 零 GC 1Hz 实时倒计时驱动器（持久化结束时间戳）+ 首页左侧实时倒计时常驻钮与商店特惠重开条双入口防流失。

## 2026-12-06 — v2.1.60 沉淀「循序渐进零跳步主线/无尽任务链与全系统一键直达联动标准」（`game-balance-economy` v1.5.1）

结合《刷宝大侠》（`code_4` v1.0.21）主线任务系统重构实证——根治旧版 20 条硬编码任务跳世界之树 5 级（4→6）、跳第 4/6/7 关首领（3→5→8）、跳第 2 境（1→3）、漏解锁仙盟、多数系统无引导且第 20 条后断档的体验断层，经 `QuestContinuityTests` 前 200 条严格 `+1` 不变量校验（112/112 EditMode PASS）与 98 屏双分辨率实机审美门禁（**100.0/100 · 0 P0/P1/P2**）验真后回流：

- **`10-dev/01-design/game-balance-economy`（v1.5.1）**：升级 `SKILL.md` §3 与 `references/idle-arpg-loot-balance.md`（新增 §1.9 与回归清单 #13），确立五大任务与系统联动硬纪律——① 核心成长轴（炼炉/世界之树、关底首领、境界）严格 `+1` 零跳步 + 启蒙链后确定性 5 步循环无尽生成器永不断档；② 每个解锁节点唯一对齐四处文案真源，且紧跟 1~2 步实操任务与单一真源 `GetQuestTargetRoute` 一键直达目标殿堂及精准子页签；③ 100% 累计型防软锁计数 + 老存档状态兜底 + 双端合档单调取大；④ 第 3 关起解耦倒计时锁首领机制；⑤ 前 200 条任务 `+1` 连续性与全系统实操闭环自动化单测守门。

## 2026-12-06 — v2.1.59 新增「多任务并行 Worktree 隔离、串行合入队列与主分支唯一串行发版锁」全工作室工程标准（`parallel-worktree-dev` v1.0.0 + `wechat-minigame-export` v1.4.0 + `rules/core/parallel-task-isolation.mdc`）

针对多对话窗口/多 Agent 并行推进同一游戏工程（如 `xiaochu2` 同时改商店活动与 GM 清档/编队拖拽）暴露出的四大并发踩踏痛点（大文件交织不可拆提交、`tmp/unity_verify` 编译缓存互踩、Unity `Library/` 锁死与版本/体验版并发覆盖），落地跨项目零依赖工程标准与自动化护栏：

- **新增基座技能 `00-foundation/01-orchestration/parallel-worktree-dev`（v1.0.0，`maturity: validated`）**：
  - 通用 CLI [`scripts/wt_task.mjs`](../skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs)（`status / start / land / clean`）：在主仓**同级目录深度**创建 `.wt-<repo>-<slug>`（保障 `file:../publish_sdk` 与 `file:../../../publish_sdk` 相对路径零改写无脏 diff），利用 macOS APFS Copy-on-Write（`cp -c -R`）1~2 秒零额外空间克隆 Unity `Library/` 与 `node_modules/` 并清除 Unity 锁文件；`land` 内置跨进程原子 `merge.lock` 串行队列（校验主工作区洁净 → `fetch` 对齐 `origin/main` → `rebase` 遇冲突自动 `--abort` 停机汇报 → 变基后 Fail-Closed 二次门禁复验 → `ff-only` 推 `main` → 自动清理 worktree）。
  - 新增 [`references/parallel-and-release-architecture.md`](../skills/00-foundation/01-orchestration/parallel-worktree-dev/references/parallel-and-release-architecture.md)，确立热点 C# 类按域 `partial` 拆分、单测一功能一文件、子集 `.ttf` 合入后统一重建等架构防冲突规范，以及 `/teamwork` 与 `wt_task.mjs` 的场景分工。
- **升级 `10-dev/04-platform/wechat-minigame-export`（v1.4.0）**：在 `scripts/release_wx.mjs` 内置**主分支/主工作区守卫**（默认拦截在 `task/*` 或 linked worktree 直接覆盖体验版，紧急联调可显式传 `--allow-branch-release`）与**项目级跨进程串行发版排队锁**（`~/.config/wechat-devtools-upload/locks/<repo>.lock`，自动排队与死 PID/超时锁自愈，获锁后再递增四端版本号），彻底消除并发发版撞号与影子目录踩踏。
- **新增全局规则 `rules/core/parallel-task-isolation.mdc`** 并同步对齐 `git-sync-after-change.mdc`、`build-after-change.mdc` 与 `studio-router`。

## 2026-12-06 — v2.1.58 沉淀跨项目「多风格商店皮肤屋 + 皮肤局内显性存在感 + 场景触发式限时活动」体系并晋升 `liveops-event-and-config` 至 `validated`（v1.1.0）

结合《灵宠消消塔》（`xiaochu2` v2.14.0，40/40 NUnit + 43/43 双分辨率 GPU 实拍审美门禁 **100.0/100 · 0 P0/P1/P2** + `validate_liveops_config.py` 0 错 0 警 + 微信体验版自动发版）实证沉淀跨项目商店商业化与活服活动范式：

- **`20-ops/02-liveops/liveops-event-and-config`（v1.1.0，maturity `seed → validated`）**：新增 [`references/multi-style-shop-and-trigger-offers.md`](../skills/20-ops/02-liveops/liveops-event-and-config/references/multi-style-shop-and-trigger-offers.md) 并在 `SKILL.md` §4 登记：
  - **四套差异化主题视觉矩阵**（赤焰朱金 / 月华银霜 / 云霞青瓷 / 玄墨鎏金）+ 4 项 GPU 审美硬性防坑（`9:16` 舞台窗在 `RectMask2D` 内等比原比例裁切杜绝 `IMAGE_DISTORTED`、悬浮顶额标题直挂卷轴防溢出、锁态按钮深底亮字高对比+按压弹动、新增国风字重建子集 TTF）；
  - **皮肤双层价值与局内 4 重显性存在感**：图鉴全局 `+1.5%` 攻血（5 套上限 `+7.5%` 严守克制策略公平）+ 1/3/5 套里程碑 + 穿戴轻战术祝福 + 战场全身/光环/宠槽边徽/招式横幅 + **免费试穿 1 局**低摩擦转化钩子；
  - **三大场景触发式活动（新人初遇 72h / 卡关克制破局 / 破境典藏礼）与防骚扰护栏**：`MaxAutoPopupsPerDay=1` + `24h` 冷却 + `KillSwitch` 秒关 + 无版号纯 IAA 双轨与 `iapPriceCny` 未来混变预留。

## 2026-12-06 — v2.1.57 沉淀业界顶级「主数值五道诚实战力与零废系统门禁」及「全操作强感知战力正反馈闭环」（`game-balance-economy` v1.5.0 / `gameplay-feel-juice` v1.4.0）

结合《刷宝大侠》（`code_4` v1.0.20）全战力系统深度主数值复盘与实机正反馈闭环重构——精准定位旧版四大结构性内伤（伪加和战力致 `CP/TrueCombatIdx` 漂移 `6.66×` 与 6 件套贡献 `0.0%`、5 饰品同质化致 D14 暴击超溢 `197%` 浪费、纯平直心法/剑灵中后期被稀释至 `1.7%` 且口径漂移、`PowerSurgeBanner` 被 `CurrentDrawer != None` 强制隐身导致殿堂内升级零战力感知）——经全周期消融审计（`M10/D1/D3/D7/D14` 5/5 门禁 GREEN）、107/107 EditMode 自动化不变量单测与双分辨率实机审美门禁验真后回流沉淀为全工作室通用标准：

- **`10-dev/01-design/game-balance-economy`（v1.5.0）**：升级 `SKILL.md` 与 `references/idle-arpg-loot-balance.md`（新增 §1.8 与回归清单 #12），确立 **主数值五道诚实战力门禁**——① 真实乘区 `eDPS + eHP` 诚实战力公式（全周期 `CP/TrueCombatIdx` 离散度 `≤ 1.45×`）与计入套装羁绊的 `PreviewEquipPowerDelta`（杜绝单件微涨拆散 6 件套反降战力）；② 饰品副属性分流 + **软超溢转化**（暴击 `> 78%` 按 `1.8×` 转暴伤封顶 `520%`，吸血 `> 28%` 按 `2.0×` 转最大生命 `%` 封顶 `+20%`）；③ 生命周期系统占比黄金预算（装备核心 `≥ 42%`、槽位强化 `15%–32%`、伙伴/剑灵分段斜率+光环 `12%–32%`、心法/符文/灵晶/赐福/仙盟/套装零僵尸系统 + 三端单一真源）；④ 确定性多节点（`M10→D14`）生命周期消融审计脚本与 NUnit 门禁。
- **`10-dev/02-engine/gameplay-feel-juice`（v1.4.0）**：新增 [`references/action-power-feedback-standard.md`](../skills/10-dev/02-engine/gameplay-feel-juice/references/action-power-feedback-standard.md) 并升级 `SKILL.md` §4，确立 **全操作强感知战力反馈四铁律**——① 操作前零副作用 0 误差 `预计战力 +Δ (+X%)` 预演；② 严禁被殿堂/弹窗隐身的全局最顶层 `PowerSurgeBanner`（`SetAsLastSibling()` + `EaseOutCubic` 里程表滚字 + 连点累加与涨幅 `%`）；③ 对象本体原地 `+战力/+攻/+血` 浮标 + 体态光效 + 升调连击 SFX；④ 单次点击可感知边际收益底线与双门禁自动化回归守护。

## 2026-12-06 — v2.1.56 净化升级「头像个人中心一体枢纽」标准：去外层齿轮、去手动云同步、去设置内 Debug 入口（`minigame-ui-ux` v1.18.0 + `audit_base_kit.py` + `rules/dev/minigame-base-kit-mandatory.mdc`）

应制作人拍板进一步打磨玩家视角纯净度，升级并固化为全工作室通用研发标准：

- **外层头像零装饰干扰**：首页左上角头像+昵称保持纯净一体，不再叠加外层齿轮小图标，点击直接展开「个人中心」。
- **个人中心零基础设施/研发噪音**：移除面向玩家的「云端存档状态 / 立即同步」行（云存档本就应在后台默认静默自动完成），同时彻底移除弹窗底部的「调试工坊 / Debug / GM」按钮，底部仅保留整行纯净动态版本号（静默绑定 3 秒 5 连点唤起隐藏「账号诊断信息」窗）。
- 同步升级 `minigame-ui-ux`（v1.18.0、`references/avatar-profile-hub-standard.md`）、`rules/dev/minigame-base-kit-mandatory.mdc`、`game-release-readiness-gate` 清单与 `audit_base_kit.py` Check #6。

## 2026-12-06 — v2.1.55 补齐业界顶级「战斗倍速（Speed-up）纯 IAA 限时+封顶分层商业化标准」（`minigame-monetization-ops` v1.2.0）

结合 2025–2026 微信小游戏头部塔防/肉鸽纯 IAA 发行最佳实践与《宋江别慌张》（`code_2`）推广池首日实盘（84.9% 零广告多数 vs 过首关玩家均时 26.2 分钟），补齐此前广告点位矩阵缺失的「战斗倍速商业化分层标准」：

- **`20-ops/03-monetization/minigame-monetization-ops`（v1.2.0）**：升级 `SKILL.md` 与 `references/iaa-ecpm-and-placements.md`（新增 §1.5），确立纯 IAA 战斗倍速黄金模型——① 第 1 关免费试玩 `1.5×` 建锚保通；② 第 2 关起回归 `1.0×` 制造落差，看 1 次激励直接升档解锁 `2.0×`（并兼容自由切换 `1.0×/1.5×/2.0×`，杜绝“收回 `1.5×` 只换 `1.5×`”剥夺感与“两档套娃连看”）；③ 采用「单次 15–20 分钟限时窗口 + 当日看满 2 次升今日全天、次日重置」最优粒度，兼顾破零转化（35%–55%）、在线时长拉升（吃满微信 180 天激励 3 分钟门槛）与次留/7留保护，同时严禁纯 IAA 单局逼看、1 次永久送完或无条件全程免费 `1.5×`。

## 2026-12-06 — v2.1.54 沉淀跨项目「旗舰全屏多榜大厅架构与交互标准」（`minigame-ui-ux` v1.17.0）

结合《宋江别慌张》（`code_2`）与《灵宠消消塔》（`xiaochu2` v2.13.0，4 榜真数据上线 + 453 存量玩家全量回填 + 双分辨率 39/39 实机审美门禁 **100.0/100 · 0 P0/P1/P2**）实证沉淀跨项目排行榜升级范式：

- **`10-dev/02-engine/minigame-ui-ux`（v1.17.0）**：新增 [`references/flagship-leaderboard-hall-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/flagship-leaderboard-hall-standard.md) 并在 `SKILL.md` §6 登记：确立全屏 2-1-3 荣耀高台殿堂替代旧式窄弹窗、四榜全民覆盖矩阵（爬塔/主线/战力/图鉴 + 智能默认落地榜）、点击检视主力阵容名片、每日点赞领奖 + 原地刷新、四榜 24 档个人冲榜进度宝箱、单调高水位上报与存量回填协议，以及 4 项 GPU 审美防坑规范（高台热区避让右肩点赞钮、漂浮卷轴标题直挂牌匾防 `TEXT_OVERFLOW`、全屏 5~6 级统一字阶与 `ScrollSafeClickable`）。

## 2026-12-06 — v2.1.53 确立业界顶级「头像个人中心一体枢纽」与低频设置收口标准（`minigame-ui-ux` v1.16.0 + `rules/dev/minigame-base-kit-mandatory.mdc`）

应制作人要求对标业界顶级小游戏主城极简范式，沉淀并实证于《灵宠消消塔》（`xiaochu2`）：主城不再为「设置/音效」等低频功能单占独立按钮位，统一收口至左上角玩家头像+昵称一体化点击区（配右下角微型齿轮徽章），点击直接展开四区「个人中心」弹窗（玩家名片+微信原生授权防穿透+玩家 ID 复制+3 项实时战绩 / 音乐音效滑条+持久化触感震动开关 / 云存档立即同步+隐私授权+好友分享 / 动态版本号 5 连点账号诊断+条件调试入口），同时解决微信未授权时首页原生按钮劫持头像导致无法进设置的死锁并释放主城边栏空间，经 **双分辨率实机 UI 审计 GREEN（0 P0 / 0 P1 / 0 consoleErr，avgAesthetic 99.9）+ 11/11 Base Kit 严审**验真后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.16.0）**：新增 [`references/avatar-profile-hub-standard.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/avatar-profile-hub-standard.md) 并在 `SKILL.md` §2 登记头像枢纽入口规范、四区弹窗标准结构与验收清单。
- **`rules/dev/minigame-base-kit-mandatory.mdc`**：升级第 6 条为「头像『个人中心』一体枢纽与合规设置四件套（主城免独立设置钮）」。

## 2026-12-06 — v2.1.52 新增全局规则「改完验证通过必须同步推送远端」（`rules/core/git-sync-after-change.mdc`）

应制作人要求，杜绝已验证完成的 Feature、Bug 修复与 Skill 沉淀滞留本地未同步到远端的问题，新增全局红线规则：

- **`rules/core/git-sync-after-change.mdc`**（`alwaysApply: true`）：确立「先过构建/单测/门禁 → 洁净暂存（严禁凭证与缓存产物）→ 先拉齐再提交 → 自动 `git push` 推送远端 → 回报分支与 Commit 短哈希」全流程，禁止强推与冲突硬盖，并同步联动 `rules/core/dev-skill-flywheel.mdc` §3。

## 2026-12-06 — v2.1.51 回流《刷宝大侠》v1.0.17 剑灵阁对标《无尽宝藏》低密度 4×2 大卡重构、8 大剑灵实机动效与「解锁即送自动出战」主流程闭环（`minigame-ui-ux` v1.15.2）

针对《刷宝大侠》（`code_4`）剑灵阁实机体验对标《无尽宝藏》提出的「降低信息密度、把 8 大剑灵动画都做起来、解锁后即送首发剑灵让玩家直接跑通核心主流程」全面升级，完成：① 战场 `SpiritRigView` 彻底替换几何占位块为 8 大手绘水墨透明立绘 + 差异化待机/振翅/游龙/三段施法 + 3D 绕体灵珠 + 多发弹道/治愈/护盾波纹；② 剑灵阁大舞台 `UiSpiritStageAnimator` 活体展示与点触试演绝技（原地更新顶栏禁 0.75s 销毁重建动画复位）；③ 4×2 全幅品阶大立绘方阵（卡片零按钮，仅高对比亮金 `主`/翠玉 `助` 角标 + 等级 + 星级名）+ 底部一站式出战/升级/升星操作条；④ 解锁剑灵阁幂等赠【青霜剑灵】自动主战出战 + 唤灵符 ×3，经 **91/91 EditMode 单测 + 94/94 双分辨率 v2.4 实机审美与动画活力门禁 100.0/100** 验真后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.15.2）**：在 `references/anti-ai-copy-and-visual-clarity.md` §五新增第 5 条 **「伙伴/剑灵养成页低密度范式与解锁即送跑通主流程」**（舞台高留白与原地刷新防动画重置、4×2 全幅大卡零内嵌按钮 + 统一底栏、解锁即送首发伴战与免费召唤券拒空壳页）。

## 2026-12-06 — v2.1.50 回流《刷宝大侠》v1.0.16 策划黑话（如「减负」）UI 零泄露铁律、前期一节点一系统与延迟自动换装节奏及货币所见即所得反馈（`minigame-ui-ux` v1.15.1 / `game-tdd-test-agent` v2.5.1）

针对《刷宝大侠》（`code_4`）v1.0.15 真机体验反馈的三大核心体验细节——① 顶栏魂晶/铜钱无明显来源缓慢增长（实查为普通小怪每 3 杀静默增发稀缺魂晶且击杀铜钱/分解红晶均零飘字反馈）；② 界面多处直露策划体验目标黑话（`减负中` / `自动减负` / `一键开启已解锁减负`）；③ 前期功能扎堆解锁且自动换装释放过早（树 2 级即解，剥夺了前期手动换装变帅与做任务过关打首领的核心爽感）——完成全链路调优并经 **90/90 EditMode 单测 + 94/94 双分辨率实机审美门禁 100.0/100** 验真后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.15.1）**：升级 `references/anti-ai-copy-and-visual-clarity.md`，新增 **「体验目标词直露禁区」**（严禁把 `减负/心流/痛点/商业化/防卡死` 等设计目标写在玩家 UI 上）、**「一节点最多解一系统 + 延迟自动换装至中前期」**节奏原则与 **「货币增长 100% 战场视觉因果」**铁律。
- **`10-dev/05-qa/game-tdd-test-agent`（v2.5.1）**：升级 `com.studio.test-harness/Runtime/UiLayoutAuditor.cs` 的 `AiSlopCopyTokens` 词库，永久将 `"减负"`、`"心流"`、`"痛点"`、`"商业化"`、`"防卡死"` 纳入 `VERBOSE_AI_COPY` P1 自动化拦截门禁。

## 2026-12-06 — v2.1.49 回流《刷宝大侠》v1.0.15 运行期云档温和合并铁律（禁破坏活战首领/小怪/待点弹窗）（`minigame-save-liveops` v1.7.3）

针对《刷宝大侠》（`code_4`）v1.0.14 真机实测暴露的「点击第 2 关首领挑战后首领出场即消失、装备对比弹窗还没点就消失、小怪走动中偶尔凭空消失」三大并发同步根因——后台 `409 STALE_UPDATE → Import` 在玩家实时战斗期间无条件执行全量 `ReloadFromSave`（触发 `Enemies.Clear()` / `ActiveModalLoot = null` / `ResetVisualsAfterReload()`），即便本地原本领先云端亦强行重置战场——完成三层隔离改造（`SoftMergeFromCloud` + `BattleSim.SoftSyncMetaFromSave` + `SaveManager.ApplyCloud(out changedFromLocal)` 差量静默 + 仅启动期/远端 GM `wipeEpoch` 清档才重建战场），并同步完成首领单管逐条退血 + 独立底部护盾金条、装备对比弹窗不被新功能解锁卡顶掉队列以及武学殿技能符文页与克制红点重构，经 **89/89 EditMode 单测 + 94/94 v2.4 实机审美门禁 100.0/100 + 31/32 全维准出门禁**验真后回流：

- **`10-dev/04-platform/minigame-save-liveops`（v1.7.3）**：在 `references/cloud-save-and-ads.md` 新增 §6.4 **「运行期 `409 STALE_UPDATE` 云档合并严禁破坏活战/Boss/待点弹窗铁律」**，明确区分启动 Loading 期全量读档、跨端 GM 清档（`WipedRemotely`）与运行期无破坏温和合并（`SoftMergeFromCloud`）。

## 2026-12-06 — v2.1.48 回流《灵宠消消塔》v2.12.0 全身 Shader 材质融合状态特效标准、左锚定 0% 割裂全阵天穹护壁与测试 Agent 三大审美防盲一票否决红线（`game-vfx-pipeline` v1.3.0 / `game-tdd-test-agent` v2.5.0）

针对《灵宠消消塔》（`xiaochu2`）v2.11.0 真机体验深度复盘暴露出的三大典型视觉与审美盲区——① 更换首页新地图底图后旧关卡路径全盘脱轨、节点浮于草丛瀑布悬崖上；② 居中封闭椭圆全队护盾在左上/左下角直接将后排 3 只灵宠拦腰割裂；③ 怪物灼烧/破防/增益仅靠往未变色原画上贴扁平卡通贴纸（3 团假火苗 🔥、漫画冷汗、黑边箭头）显得廉价失真且旧测试 Agent 盲给 `100.0/100`——完成全链路重构（全 8 关像素级对齐白玉石阶正中、WebGL 1.0 安全 `PetTowerVolumetricShield` 左锚定超椭圆全阵护壁 `_SanctuaryMode=1`、8 向内轮廓检测 `PetTowerSpriteBend` 全身六通道材质融变 Shader + 手绘流动火环/猩红碎甲阵/3D 鎏金星环与骨骼物理联动），经 **74/74 双分辨率 GPU 实机 100.0/100 + 逐张肉眼特写验真 + 35/35 NUnit + 11/11 Base Kit 严审**后回流升级全工作室审美与测试标准：

- **`10-dev/03-art-audio/game-vfx-pipeline`（v1.3.0）**：新增 [`references/whole-body-status-vfx-standard.md`](../skills/10-dev/03-art-audio/game-vfx-pipeline/references/whole-body-status-vfx-standard.md) 并全面重写 §1.3——① **彻底废止廉价贴纸式 Debuff/Buff**，确立对标《原神 / 第七史诗 / 阴阳师》的 **4 层全身材质融合状态标准**（Phase A 基底材质浸染 → Phase B 8 向内轮廓自发光/Voronoi 裂纹/熔岩热点 + 前后手绘光学体积层 + 物理骨骼醉晃/热颤响应）；② 确立多排阵型 **左锚定超椭圆天穹护壁（`_SanctuaryMode=1`，`yScale=0.74, pow=2.8`，`pivot=(0,0.5)`）** 数学零割裂标准，确保前后排全员 4 角 `r < 0.84` 且 L3 灵晶仅沿右侧迎敌弧壁巡游不挡脸。
- **`10-dev/05-qa/game-tdd-test-agent`（v2.5.0）**：升级 `SKILL.md` 与 `references/ux-critic-rubric.md`，新增 **三大审美防盲一票否决红线**——`MAP_PATH_OFF_ROAD`（换图必重采路径并双分辨率核验 100% 踩在石阶/道路正中）、`BARRIER_SLICES_ALLY`（护盾亮边切穿任意被保护角色即判 P0 否决）、`CHEAP_STICKER_STATUS_VFX`（国风/厚涂角色仅贴卡通贴纸充当灼烧/破防/增益且本体 0% 融合变色强制 ≤ 2.0 分打回），杜绝自动化几何满分掩盖肉眼审美硬伤。

## 2026-12-06 — v2.1.47 回流《刷宝大侠》v1.0.14 全游去 AI 说教图形化标准、文字-框体协调自动化 TDD 门禁、资源点击获取引导卡与升级倒计时防云端合并重置铁律（`minigame-ui-ux` v1.15.0 / `game-tdd-test-agent` v2.4.0 / `minigame-save-liveops` v1.7.2）

针对《刷宝大侠》（`code_4`）v1.0.13 真机体验反馈并明确要求沉淀为跨项目通用标准的六大系统性问题——「全游存在过多 AI 说教味过细文案（把玩家当小白）且应以图形化/UI 直观表达优先」、「部分文字与外框不协调（顶栏资源条折成 2 行、符文卡 3 行挤框且单字 `秒` 孤行、剑灵技能黑框贴边、大卡片空留白）且旧测试小组漏检」、「世界之树 2→3 级倒计时中途突然重置」、「点击红晶/铜钱/魂晶不应错跳世界之树/商店，应弹获取途径与一键前往引导卡」、「前期节奏与装备掉率应再快一点迅速凑齐首套装备钩子」、「新功能解锁指引卡停留偏短且易被装备掉落抢断」——完成全链路根治、升级 `com.studio.test-harness` 至 **v2.4.0** 并经全量单测与 94 屏双分辨率实机审美门禁验真后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.15.0）**：新增 [`references/anti-ai-copy-and-visual-clarity.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/anti-ai-copy-and-visual-clarity.md)，确立全工作室四条硬标准——① **图形化 > 数值 > 世界观短句 > 按需 `?` 详情**（严禁 `全免充零氪`/`纯IAA`/`防非酋`/`配置 v20`/`循环：A→B→C`/`点古殿牌匾` 等研发黑话与保姆说教，取消进入各系统弹全屏黑罩小作文）；② **顶栏货币/资源点击必出图形化「用途 + 获取途径 + 一键前往」引导卡**；③ **前期首套可视装备空槽优先钩子 + 新功能解锁卡 `≥ 18s` 充裕停留且暂缓掉落装备抢断**；④ **单行横条零折行与卡片四边呼吸留白规范**。
- **`10-dev/05-qa/game-tdd-test-agent`（v2.4.0，`com.studio.test-harness` v2.4.0）**：升级 `UiLayoutAuditor.cs` 补齐旧测试小组漏检的三大 P1 硬门禁——① **`TEXT_FRAME_MISMATCH`**（拦截单行窄框意外折成 2+ 行、多行文字垂直占框 `>90%` 或四边留白 `<4.5px` 严重挤框）；② **多段 `ORPHAN_LINE_WRAP` 增强**（不再跳过含 `\n` 文本，逐段拦截自动折行尾行单字孤行如 `秒`）；③ **`VERBOSE_AI_COPY`**（自动拦截研发黑话、AI 说明书套话与单行横条 `>44` 字长句）。
- **`10-dev/04-platform/minigame-save-liveops`（v1.7.2）**：在 `references/cloud-save-and-ads.md` §6.3 固化 **关键倒计时（世界之树/建筑升阶）防云端合并重置三件套**——发起/加速立即原子落盘 `SaveNow()` + `SaveManager.LiveSnapshotProvider` 以最新内存活档参与云合并 + `MergeCloudSave` 单调保留最高等级与活跃/更早完工倒计时 + UI 原地跳秒刷新禁整窗销毁重建。

## 2026-12-06 — v2.1.46 回流《灵宠消消塔》v2.11.0 战场直觉化特效体系：血条专属翠玉回血涌升、全队 5 宠 5 层护盾迎敌受击与怪物显性 Debuff 表情标准（`game-vfx-pipeline` v1.2.0 晋升 `battle-tested`）

针对《灵宠消消塔》（`xiaochu2`）v2.10.0 真机体验反馈的「加血特效不应刷在宠物身上、应在血条处呈现直观的血量上升感；护盾应整体罩住 5 只宠物且怪物攻击直接打在护盾上；怪物身上应有显性的 Debuff 表情；不同增益/减益应在战场上清晰呈现」四大核心战场直觉化诉求，完成 14 张 4× 超采高轮廓状态/表情贴图、WebGL 1.0 安全 `PetTowerVolumetricShield.shader`（5 层全队护盾迎敌受击六角涟漪 + 8 向破盾碎晶）、血条翠玉涌升预告带与流光横扫及全量差异化状态舞台控制器重构，并经 **74/74 双分辨率实机 GPU 100.0/100（0 P0 / 0 P1 / 0 P2，含新增 `battle_shield_buff_debuff` 与 `battle_heal_bar` 实机验收帧）+ 35/35 NUnit + 11/11 Base Kit 严审**验真后回流：

- **`10-dev/03-art-audio/game-vfx-pipeline`（v1.2.0，`validated → battle-tested`）**：新增 §1.3 **「战场直觉化表现：血条加血涌升、全队护盾迎敌受击与怪物显性表情标准」**——固化：① 心珠/治疗导流直飞血条增长端 + 血条内亮翠涨血预告带/流光横扫/沿血条上升翡翠 `+` 十字（彻底告别在宠物区堆莲花）；② 群体 5 层护盾按全员真实包络罩住阵型（中心 `Alpha ≤ 0.02` 不糊角色、水平程序化脚底光环零变形）且怪物攻击弹道物理击中护盾迎敌外壁爆出定向六角涟漪与格挡飘字、破盾 8 向碎晶抛飞；③ 怪物显性表情（眩晕蚊香螺旋+绕头三星、破防裂盾下箭+冷汗、灼烧缠身火舌、威吓受惊冷汗、狂暴青筋怒标 `💢`、敌方琥珀护壁）与我方全队增伤/单属性精准强化/必暴星芒/转珠沙漏/封技符锁/禁疗碎心全覆盖可视化标准。

## 2026-12-06 — v2.1.45 回流《刷宝大侠》v1.0.13 分布式多端 GM 清档防复活 `wipeEpoch` 墓碑标准与「所见即所打」弹道/剑雨时序对齐（`minigame-save-liveops` v1.7.1 / `game-balance-economy` v1.4.1）

针对《刷宝大侠》（`code_4`）真机体验反馈的「清档后拿起第 1 件装备时本地内存瞬间冒出大量旧装备与旧铜钱」与「怪物走着走着会突然消失」两大深水根因，通过线上 `mohuo_playerData` 实证取证锁定核心真凶——**后台在线的微信开发者工具模拟器在 `/save/wipe` 裸删文档 4 秒后以 `existing == null` 重新 `insert` 了 Lv.35/20 万铜钱旧档，进而触发真机拿装推档 `409 STALE_UPDATE → MergeCloudSave` 瞬间复活旧档并重置战场清空走动中的怪物**，叠加天幕飞剑/剑气波/剑灵光弹在特效飞到前即第 0 帧提前扣血与切场 0 帧硬删——经线上双端竞态实测（旧端推档 `409 WIPED_BY_OTHER_CLIENT` 100% 拦截）+ **85/85 EditMode 单测 + 92/92 实机 GPU 审美 100.0** 验真后回流：

- **`10-dev/04-platform/minigame-save-liveops`（v1.7.1）**：升级 `references/cloud-save-and-ads.md` §6.2，确立 **多端 GM 清档单调递增 `wipeEpoch` 墓碑铁律**——严禁云函数 `/save/wipe` 裸 `.remove()` 留空洞，必须原子递增 `wipeEpoch` 并以新档/墓碑 `set()` 覆写文档；`/save/push` 校验 `clientWipeEpoch < serverWipeEpoch` 直接返 `409 WIPED_BY_OTHER_CLIENT` 永久阻断旧端/模拟器回写，客户端收到更高代际走无合并权威覆盖（`ReplaceWithCloudAuthoritative`）自动自清，同时彻底清零战斗瞬态队列与视觉缓存。
- **`10-dev/01-design/game-balance-economy`（v1.4.1）**：补强 `references/idle-arpg-loot-balance.md` §1.7「所见即所打」时序与射程双对齐法则（飞剑雨/剑灵光弹按真实飞行到达耗时延迟结算并精确锁 `SpecificTargetId`、剑气波随波前分近远段命中、近战/旋风/裂地射程贴合视觉特效边界、非击杀切场平滑淡出 `TriggerFadeOut`）。

## 2026-12-06 — v2.1.44 回流《灵宠消消塔》v2.10.0 Unity 微信单线程 WASM 切页零 1–2s 卡顿六步架构、清晰零糊字战斗数字与单/十连品质卡框一致铁律（`game-perf-memory` v1.3.0 / `gameplay-feel-juice` v1.3.1）

针对《灵宠消消塔》（`xiaochu2`）v2.9.0 真机体验反馈的「Unity 端点击灵宠/立绘与开始战斗等按钮仍卡顿 1–2 秒、总伤害字太粗发糊、单抽缺少与十连一致的稀有度颜色卡片、首页宝箱按钮档次偏低、灵珠需保持原版并提清」五大问题，逐层实测定位出 Unity 微信单线程 WASM 下的**六连主线程同步阻塞**并完成全链路根治，同步完成零膨胀清晰伤害字重烘、原版 6 灵珠无损 `256×256 RGBA32` 还原、雕塑感缎金「查看宝箱」按钮与单抽/十连统一稀有度卡片，经 **70/70 双分辨率实机 GPU 100.0/100（0 P0 / 0 P1 / 0 P2，0 consoleErr，新增 `gacha_single_result` 单抽卡门禁）+ 35/35 NUnit + 11/11 Base Kit 严审**验真后回流：

- **`10-dev/05-qa/game-perf-memory`（v1.3.0）**：固化 **Unity 微信小游戏切页/点按钮零 1–2s 卡顿六步架构**——① `PrewarmSprites` 严禁同步循环 `Resources.Load` 单帧上传多张 1080p 底图，统一走 `Resources.LoadAsync` 每帧 1 张并留 1 帧喘息；② 百卡图鉴/编队网格彻底替换 `GridLayoutGroup`/`ContentSizeFitter`/双次 `ForceRebuildLayoutImmediate` 为 O(1) 手动定位 `ScrollRect` + 首帧仅建首屏可见 `12–15` 张（`<10ms` 直出）+ 协程每帧 `6–10` 张渐进挂载，清洗完透明头像后移除每卡 Stencil `Mask`；③ 开战与编队多处状态变更用 `RunWithDeferredSave(0.35–0.45s)` 合并为单次防抖写盘（EditMode 单测保持同步）；④ 首页空闲期分帧预热自定义 WebGL GLSL 着色器（1×1 透明预编译）与 27 张战斗特效表；⑤ CDN 专属路径短路 `Resources.Load` + `KnownNotInResources` 缓存 + 下载并发限流 `≤6`（高优 LIFO）+ `MaxTextureDecodesPerFrame = 2` 防集中解码卡死；⑥ 切页先 `old.SetActive(false)` 下一帧再 `Destroy(old)` 拆分 GC，并将非战斗热图 LRU 适度放宽至 `140` 配合队伍与详情邻页预热。
- **`10-dev/02-engine/gameplay-feel-juice`（v1.3.1）**：补齐两条实证红线——① 雕刻战斗数字与汉字徽章（如 `总伤害`）**禁叠过厚 `plump` 膨胀与内圈亮边**，确保 `0/6/8/9` 孔洞与中文笔画高缩放下依然清晰锐利不发糊；② **单抽与十连 100% 品质卡框一致铁律**——单抽（含新宠与重复碎片转化）在翻牌与结算页均直出与十连同系的 R 绿 / SR 蓝 / SSR 紫 / UR 橙金完整立绘品质卡，杜绝无框素底掉档。

## 2026-12-06 — v2.1.43 回流《刷宝大侠》v1.0.12 四项跨项目通用标准：GM 本地+远端物理删档强制门禁 / 轻薄贴身立体护盾比例与通透度红线 / 全技能独立冷却零饿死轮换与屏内命中可视性守恒（`minigame-save-liveops` v1.7.0 / `game-vfx-pipeline` v1.1.1 / `game-balance-economy` v1.4.1）

针对《刷宝大侠》（`code_4`）真机体验反馈并要求沉淀为工作室通用标准的五大问题——「GM 清档只清本地、重进被云档复活（须标准化为本地+云端全清）」、「新功能需自然易懂、首次入场一句说清玩法并支持按需 `?` 探索」、「战斗中未打到的怪物莫名消失」、「护盾特效范围过厚像假塑料球」、「自动战斗疑似仅护盾自动放、其它技能不自动」——完成云函数 `/save/wipe` 实测上线与全链路重构，经 **84/84 EditMode NUnit 单测 100% PASS（含 15m FTUE 零软锁、3×3 流派克制矩阵、全 5 技能 30s 零饿死轮换、屏外零隐身杀怪与 GM 双端清档守卫）+ 92/92 双分辨率实机 GPU 审美 TDD（0 P0 / 0 P1）+ 11/11 Base Kit 严审**验真后回流：

- **`10-dev/04-platform/minigame-save-liveops`（v1.7.0）& `rules/dev/minigame-base-kit-mandatory.mdc` §4**：升级全工作室 GM 清档红线与 `audit_base_kit.py`（检查项 #4 新增「GM 云端清档同步」独立强制子项，严禁只清本地）——明确必须具备二次防误触确认、`_wiping` 防抖上行熔断锁、本地双槽 + `SyncMeta` + 新手/迎新引导位全清、云函数鉴权物理删档 `POST /save/wipe`（附 `forceOverwrite`/`forceWipe` 兜底）以及离线清档重启持久化 `forceOverwrite` 防幽灵复活闭环。
- **`10-dev/03-art-audio/game-vfx-pipeline`（v1.1.1）**：升级 `references/volumetric-shield-aura-methodology.md` 与 `SKILL.md` §1.2，补齐 **防塑料厚球贴身轻薄比例红线**——护盾外廓紧贴角色身形（`~1.35×` 身宽，禁 `2.3×` 臃肿大球），前罩陡峭菲涅尔（`pow ≥ 3.2`）保中心极净通透（Alpha ≤ `0.02`）、晶格仅限外弧边缘与受击涟漪显现、背壳 Alpha 压至 `≤ 0.26`、外轮廓边收细至 `≤ 0.42`。
- **`10-dev/01-design/game-balance-economy`（v1.4.1）**：在 `references/idle-arpg-loot-balance.md` 新增 §1.7 与第 11 项回归断言——固化 **全技能独立冷却零饿死自动轮换**（`RageCost = 0` + `1.2–1.5s` 自动公共间隔 + 智能条件护盾 + 怒气转非阻塞增伤引擎 + Boss 开场大招蓄势错峰）、**显式 `AutoCastSkills` / `IsPaused` 暂停冻结与自动模块即时生效同步**，以及 **`MaxVisibleCombatX` / `MaxKnockbackX` 屏内可见区命中与击退双夹紧**，根治未露面怪物屏外隔空被杀与莫名消失。

## 2026-12-05 — v2.1.42 回流《灵宠消消塔》v2.9.0 全量 400 张角色立绘/头像零裁切零方框质检闭环与首页「章节通关宝箱」弹窗标准（`game-art-pipeline` v1.4.0 / `minigame-ui-ux` v1.14.0）

针对《灵宠消消塔》（`xiaochu2`）v2.8.0 真机体验反馈的「雷纹玉蝉等宠物全身立绘头尾被左右切掉变半身像，需全量排查并重出立绘与头像」及「首页点击获取奖励直接跳去宠物详情不合理，应改为可点开查看全部内容与已获得状态的章节宝箱弹窗」两大体验问题，完成全量 100 只灵宠 400 张贴图修复（32 张基础立绘 + 81 张觉醒立绘含 9 张重绘高清觉醒图 + 31 张方框/裁切头像，**400/400 零裁切零方框**）、Style A 首页宝箱入口与「章节通关宝箱」总览弹窗重构、CDN 宠物子包增量同步与 `?v=290` 强缓存穿透，并通过 **68/68 双分辨率 GPU 100.0/100（0 P0 / 0 P1 / 0 P2，0 consoleErr）+ 35/35 NUnit + 11/11 Base Kit 严审**后回流：

- **`10-dev/03-art-audio/game-art-pipeline`（v1.4.0）**：固化 **角色立绘零裁切 `fit-inside` 装框铁律**（禁止将 `1:1` 角色原图中心裁切进 `4:5` 框，强制等比装框且四边留足 `≥5%` 透明安全边距）、**4 边直切率（`<3%`）× 外接框填充比 `bbox_fill`（全身 `<82%` / 头像 `<85%`）双指标自动化质检门禁**、纯色平底重绘 + `birefnet-general`（CPU `--alpha-cutoff 12`）与封闭内腔残底目检流程，以及线上 `ArtCdn` 替换贴图必配增量清单上传与 `?v=` 版本号缓存穿透标准。
- **`10-dev/02-engine/minigame-ui-ux`（v1.14.0）**：在 §2 固化 **「章节/阶段奖励必走宝箱总览弹窗」交互标准**——主界面以鎏金宝箱视觉锚点呈现，点击弹出独立总览弹窗一屏展示全部真实配置奖励（镇箱大奖全身立绘 + 累计货币/资源卡 + 关卡里程碑珠串 + 逐项明确 `✓ 已获得` / `已领 X/Y` 印章 + 下一关直达 CTA），角色详情降级为卡片内 `≥56px` 可选副按钮；同步沉淀主线路径引导气泡（如「从这里出发!」）全节点标签碰撞避让算法。

## 2026-12-05 — v2.1.41 回流《奶油捏捏消》v1.6.0 跨品类「娱乐化兴趣曲线」六拍方法论、1:1 弹药目标守恒律与手绘主界面 UI / 内嵌圆体艺术字标准（`game-level-design` v1.2.0 / `minigame-ui-ux` v1.13.0）

针对《奶油捏捏消》（`code_5`）真机体验反馈并明确要求抽象为全工作室跨品类复用方法论的三大核心升级——「主界面按钮/布局/字体需摆脱程序化与 PingFang 黑体、直接对标头部商业精品手绘质感」、「局内泡泡机弹药数须与上方奶油怪数量精确对应提升策略计数含金量」、「抽象沉淀短剧与顶级娱乐共通的『兴趣曲线』（黄金钩子 → 舒缓探索谷 → 新能力/特殊道具逐步引入 → 策略抬头 → Boss 演出高潮 → 狂欢泄压）并清晰落地 30 关递进曲线」——完成全链路重构并通过 **15/15 Vitest（含全 25 个非变色关 1:1 守恒与 30 关零幽灵色铁律单测）、30 关 4 档 Bot 严格门禁 0 P0（Hard/Boss 胜率梯度 Random `8.6%` → Greedy `40.0%` → Smart `78.2%` → Smart+1 道具 `100.0%`）、11/11 Base Kit 严审、16/16 三分辨率 60fps 实玩与逐屏手绘主界面验收 + 微信官方 AppID `wxea7d98de649f5f58` `v1.6.0` 实传**后回流：

- **`10-dev/01-design/game-level-design`（v1.2.0，晋升 `battle-tested`）& `10-dev/01-design/game-design-doc`**：新增 [`references/interest-curve-and-mastery-arc.md`](../skills/10-dev/01-design/game-level-design/references/interest-curve-and-mastery-arc.md)，抽象沉淀跨品类（消除/Jam、塔防肉鸽、RPG/SRPG、二合/模拟经营、短剧同源节奏）通用的 **「娱乐化兴趣曲线六拍模型」**（Hook 黄金钩子 → 舒缓探索谷 → 新能力/道具亮相 → 策略整合抬头 → Boss 演出高潮 → 狂欢泄压与下幕钩子）与 **「资源/弹药 ↔ 目标 1:1 严格守恒律」**（彻底清除 `1.5×–3.2×` 冗余弹药与 `0-HP` 幽灵色，让 3 合 1 进化 2× 效率转化成空槽红利，并固化 CI 单测模板）。
- **`10-dev/02-engine/minigame-ui-ux`（v1.13.0）**：新增 [`references/handcrafted-ui-and-display-typography.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/handcrafted-ui-and-display-typography.md)，确立对标 *Royal Match* / *Gossip Harbor* 的 **手绘主界面焦点件标准**（3D 品牌 Logo、雕塑感主开始钮、花纹陶瓷关卡铭牌、拉丝复古金顶栏胶囊、蕾丝瓷碟边栏徽章、雕花大理石吧台底栏 6 件套全部走纯手绘定制 + 外缘 Flood-Fill 防伤奶油内芯去白边抠图）与 **分包内嵌 SIL OFL 开源圆体双字集标准**（站酷快乐体 + 资源圆体 Heavy，自动扫描源码裁剪 `~600 KB` 放 `art_ui` 本地分包实现 **`0 KB` 微信主包成本**，Web `FontFace` + 微信 `wx.loadFont` 返回值双轨强同步加载 + 纵向光泽渐变/厚描边/软投影）。

## 2026-12-05 — v2.1.40 回流《灵宠消消塔》v2.8.0 微信点击零延迟六件套、精准锁敌连贯受击与 Q 萌爆裂战斗字/512px 高清灵珠标准（`game-perf-memory` v1.2.0 / `gameplay-feel-juice` v1.3.0 / `unity-tuanjie` v1.4.5）

针对《灵宠消消塔》（`xiaochu2`）v2.7.0 真机体验反馈的「战斗胜利页未统一风格、字体需更 Q 萌且上板区高连击伤害不够粗不够炸裂、攻击路线对怪物中心不够准且受击效果不够连贯明显、登录后点按钮存在延迟卡顿、局内转珠清晰度不足」五大核心体验诉求，完成端到端重构并通过 **62/62 双分辨率实机 GPU 100.0/100（0 P0 / 0 P1 / 0 P2，含全新 Style A 战斗胜利/失利结算页与 512px 琉璃灵珠实拍）+ 34/34 NUnit + 11/11 Base Kit 严审 + 61/61 音频母带 0 告警**验真后回流：

- **`10-dev/05-qa/game-perf-memory`（v1.2.0）& `10-dev/02-engine/unity-tuanjie`（v1.4.5）**：固化**微信小游戏登录/首页零点击延迟六件套**——① 全量短 SFX 开启 `AudioImporterSampleSettings.preloadAudioData = true` + 启动分帧预热核心音效；② 程序化 9-Slice SDF 从 `160×160 Color[]` 压缩为紧凑 `24–68px` + 四象限对称镜像 + `Color32[]`（算力提速 ~25×、GC 降 ~80×）并启动期预热常用底板与动态字体图集；③ 选关/切章/体力恢复/音量滑条改用防抖 `SaveDeferred`（`onHide`/退出强冲刷）；④ 登录后异步 `GmChanged` 仅静默补挂热区，严禁 `BuildScene()` 重建整页打断首击；⑤ 3× Retina 屏按短边 3.2% 自适应 `EventSystem.pixelDragThreshold`（`18–48px`）；⑥ 确立棋盘珠与高频局内核心图标严禁沿用 `128×128` 8-bit 索引色（`mode=P`），统一升至 `512×512 RGBA32` + `ASTC 4×4` 质量 100。
- **`10-dev/02-engine/gameplay-feel-juice`（v1.3.0）**：沉淀**精准锁敌连贯受击编排与 Q 萌超粗爆裂打击字标准**——① 全部普攻/大招弹道聚焦怪物实时胸腹中心（离散 ≤ `±14–26px`），多段弹体逐发触发怪物微型白闪、方向性击退与贴身受击十字光环/火花，主命中叠 `22–45ms` 单体受击顿帧 + 白热转元素闪光 + 1024px 骨骼空间 `~110px` 实感后仰；② 采用免费商用 OFL Q 萌字体体系（站酷快乐体 + 思源柔黑 Bold/Medium/Heavy + `LilitaOne` 2× 欧氏圆膨厚描边与 3D 投影），并在上板区高连击/回合总伤害后叠加放射星芒 + 双层冲击环 + 金屑爆发（严格四边夹紧不裁屏）。

## 2026-12-05 — v2.1.39 回流《刷宝大侠》v1.0.11 三项跨项目通用方法论：竖屏 `≥22px` 反信息过载与一句通功能标 / 覆顶头饰收发眉际压实 / 放置刷宝货币隔离与陡峭强化梯度（`minigame-ui-ux` v1.12.0 / `paperdoll-2d-ik-rig` v1.2.0 / `game-balance-economy` v1.4.0）

针对《刷宝大侠》（`code_4`）真机体验反馈并明确要求沉淀通用方法论的三大高频共性痛点——「斗笠等覆顶头饰浮于头顶并露出马尾头发、全游局外殿堂文字过多字号过小且缺乏自然功能认知引导、铜钱产出泛滥致一键强化单次爆升十余级」——抽象三项跨引擎/跨项目通用工艺标准并经 `code_4 v1.0.11` 全套 NUnit 单测 + 92/92 双分辨率实机 TDD 验收后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.12.0）**：新增 [`references/portrait-readability-and-anti-clutter.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/portrait-readability-and-anti-clutter.md) 并更新 `SKILL.md` §2：
  1. 确立 `1080×1920` 全游抽屉/HUD **`≥ 22px` 不可突破字号底线**（清零 `<size=16..21>` 与 `<22px` 微缩字，固化自动化单测正则防回归）；
  2. 确立全屏多页签养成界面的**顶部「一句通功能标」**（`【系统名】核心动作 · 直接爽点`）与**三槽扫描卡片上限**（图标+短标题+1句核心收益+大钮，纯文本特权页改视觉状态卡，放大行高消灭底部空白）；
  3. 确立高频一键加点/一键强化 **1 击直达生效 + 按钮直出步数预览**，杜绝反直觉二段假预览；附裁剪字体子集 `cmap` 零缺字前置扫描门禁。
- **`10-dev/02-engine/paperdoll-2d-ik-rig`（v1.2.0）**：在 `SKILL.md` 新增 §7「头盔/斗笠/帽兜收发遮罩与眉际低扣贴合标准」——明确**所有覆顶头饰**（含斗笠、兜帽、软帽，不限于封闭金属盔）一律强制切换收发基础头模、前檐压实至眉际线并带 `-3°~-5°` 前倾角；强制离线像素叠图预审并将 `CheckNoHairClip` 自动化骨骼门禁扩展至全部覆顶阶位。
- **`10-dev/01-design/game-balance-economy`（v1.4.0）**：在 `references/idle-arpg-loot-balance.md` 新增 §1.6「货币职责隔离、槽位强化梯度标定与受控一键批量强化」及第 10 项自动化回归断言——严守 **1 对 1 货币职责隔离**（分解装备严格只产炼炉材料、禁双发铜钱）、次线性怪钱 `base·(1+0.42(s-1))` × 陡峭二次-指数强化公式 `(120+95·lv+28·lv²)·1.10^max(0,lv-13)`（首解锁自然积攒恰够 `2–4` 次有重量感强化、消灭 D14 百万烂账）、以及受控 `≤ 5` 级一键强化步数预览闭环。

## 2026-12-05 — v2.1.38 回流《奶油捏捏消》v1.5.0「零冗字体验优先 · 渐进解锁与气泡迎新 · 纵轴队列顺序与 3D 道具二元辨识」标准（`minigame-ui-ux` v1.11.0）

针对《奶油捏捏消》（`code_5`）真机体验反馈的「工坊/冒险等页面文字过多增加理解成本、缺少逐步解锁与首次进入气泡欢迎引导、开始按钮带播放三角易误以为看广告且按钮过长并堆叠四排文字、局内后排颜色横排分不清先后顺序、底部洗牌道具按钮丑且分不清是否看广告」五大共性产品体验痛点，完成全栈重构并通过 **14/14 Vitest、11/11 Base Kit 严审、16/16 三分辨率 60fps Playwright 实玩与逐屏截图视觉验收 + 微信官方 AppID `wxea7d98de649f5f58` `v1.5.0` 实传**后回流：

- **`10-dev/02-engine/minigame-ui-ux`（v1.11.0）**：新增 [`references/zero-prose-and-progressive-onboarding.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/zero-prose-and-progressive-onboarding.md) 并更新 `SKILL.md` §2：
  1. **主体界面零冗字铁律**：首页开始按钮饱满居中（`~48%` 屏宽、`开始第 X 关` 零副标题）且**非广告主按钮绝对禁带播放三角图标**；删除开始按钮上下 4 排技术指标与冒险页程序员快捷跳关条；工坊/图鉴主屏清零大段规则长文，详情按需收入 `?` 钮与 2×3 视觉图鉴点卡浮窗（按实测折行高度动态定高防压底钮）。
  2. **渐进式功能解锁 + 吉祥物气泡迎新**：首关聚焦纯净开局（隐藏未解锁侧边挂件、底栏柔化标 `L2/L3/L4`），通关 L1/L2/L3 依次解锁工坊/橱窗、福利、冒险；回主城自动弹出**指向对应底栏 Tab 的吉祥物气泡**与金色呼吸框，首次切入新系统自动弹出 1 句口语迎新气泡（`seenGuides` 持久化），系统流转自然丝滑。
  3. **局内纵轴传送带秩序感 & 3D 道具二元辨识**：用**同列纵轴上推传送带**（`当前位 ▲ ① ▴ ②` 透视梯级缩进）替代横排预告；4× 精雕 `ui_booster_pad_stock/ad/urgent` 3D 道具垫严格分离「有库存（奶油瓷垫 + 右上角翡翠 `×N` 圆章、零视频标）」与「零库存（翡翠绿垫 + 右上角鎏金场记板视频标 + `看视频免费`、零暗扣金币）」。

## 2026-12-05 — v2.1.37 回流《刷宝大侠》v1.0.10 通用 2D 5 层立体体积护盾/结界制作方法论（`game-vfx-pipeline` v1.1.0）

针对《刷宝大侠》（`code_4`）真机体验反馈的「人物护盾像假的一样、根本看不出是个盾」并要求沉淀可跨项目复用的通用方法论而非单项目案例，系统抽象并实机验真（**92/92 双分辨率实机 GPU 100.0/100，0 P0 / 0 P1 + 79/79 EditMode NUnit 单测 100% PASS**）后回流：

- **`10-dev/03-art-audio/game-vfx-pipeline`（v1.1.0）**：新增 [`references/volumetric-shield-aura-methodology.md`](../skills/10-dev/03-art-audio/game-vfx-pipeline/references/volumetric-shield-aura-methodology.md) 并在 `SKILL.md` §1.2 建立跨引擎（Unity/Tuanjie & PixiJS）通用的 **5 层立体体积护盾/结界/状态光环架构**：① L0 脚底透视压扁法阵（`scaleY ≈ 0.34` 地面锚定）；② L1 角色背后凹面内壳（`Order < Hero` 建立真 3D 空间包裹）；③ L2 前球面解析菲涅尔主罩（`z = sqrt(1 - r²)` 保中心通透 `Alpha ≤ 0.12` + 球面经纬投影曲率六角晶格 + 左上曲面玻璃高光新月 + 外缘 3% 暗色轮廓三明治边确保亮底清晰锐利）；④ L3 真 3D 倾斜轨道绕体灵符（按 `zDepth = -sin(θ)` 实时翻转渲染前后层级与近大远小）；⑤ L4 3 态物理生命周期（`EaseOutBack` 展开 → 迎敌侧受击六角冲击涟漪 + 火花 → 破盾 8 向碎片抛飞），同步完善微信 WebGL `EnsureAlwaysIncludedShaders` 防裁剪登记。

## 2026-12-05 — v2.1.36 回流《灵宠消消塔》v2.7.0 零白闪 CDN 异步加载四层标准与战斗/特效音效去沙哑频谱门禁（`minigame-cdn-subpkg` v1.2.0 / `unity-tuanjie` v1.4.4 / `game-sfx-gen` v1.5.0）

针对《灵宠消消塔》（`xiaochu2`）v2.6.0 真机反馈的「秘境剧情弹框后切入场景闪白框/白屏、战斗与特效音效存在沙哑刺耳感、转珠音需保留原版手感」三大实机体验痛点，完成底层异步加载架构重构、全游 23 条战斗/特效音效去沙哑重制与原版 `rolling.mp3` 线性还原，并经 **58/58 双分辨率实机 GPU 100.0/100（含微信游戏圈与 6 钮左侧栏）+ 34/34 NUnit 单测 + 61/61 音频母带 0 告警**验真后回流：

- **`10-dev/04-platform/minigame-cdn-subpkg`（v1.2.0）& `10-dev/02-engine/unity-tuanjie`（v1.4.4）**：新增「业界顶级零白闪 CDN 异步加载四层标准」——① 异步 CDN `Image` 未就绪前严禁留 `sprite == null`（统一用 `1×1` 全透明 `TransparentSprite` 或主题圆角占位，从数学上根除外部 `.color` 赋值触发纯白方块，下载后保留调用方原色值并以 `0.18s` Cubic Ease-Out 柔和淡入）；② `CreateCoverBackground` 内嵌 0ms 主题暗场/渐变托底；③ 并发受限（≤3 路）前瞻静默预热队列 `PrewarmSprites`（在剧情/功能解锁弹框出现瞬间即高优预热目标场景 CDN 大图，实现 0ms 瞬开）；④ 切页合理保活 LRU（`keepMax=64`）。
- **`10-dev/03-art-audio/game-sfx-gen`（v1.5.0）**：在 `references/aaa-hybrid-short-sfx-pipeline.md` 新增 §4「战斗/特效音效去沙哑（Anti-Raspiness）频谱门禁」——定位 AI 批量生成战斗音叠加 `COMPRESS_DEFAULT` 抬升 `1.8–7 kHz` 宽带白噪/喉音颗粒导致手机外放沙哑的根因；固化四层无沙哑声学配方（干净亚低频打击核 + 兵器/古钟/玉磬纯模态层 + `260–2600Hz` 丝绸风声层 + `3.6kHz` 温和去刺母带）及 `1.8–7 kHz` 高能粗糙度清零校验，同时明确真机好评原音若仅因尾部死静音触发 `HIGH_CREST` 只做线性尾裁保真。

## 2026-12-05 — v2.1.35 回流《奶油泡泡屋》v1.3.0「70%掌控感×30%惊喜感」槽位策略主权四支柱与商业级宝石播放/场记板广告图标升级（`game-level-design` v1.1.0 / `minigame-ui-ux` v1.10.0）

针对《奶油泡泡屋》（`code_5`）真机体验反馈的「3合1 合成后效果不清晰、前期通关过快（~5秒）且玩法偏运气不够有掌控感、主界面主按钮播放三角与广告图标质感偏低」三大核心痛点，完成局内策略主权架构重构与 4× 商业图标精修，并通过 **14/14 Vitest、30 关 4 档 Bot 校准 0 P0、11/11 Base Kit 严审、12/12 三分辨率 60fps Playwright 实玩与微信体验版 `v1.3.0` 实传**验真后回流：

- **`10-dev/01-design/game-level-design`（v1.1.0）**：在 `references/sawtooth-and-jam-level-science.md` 新增 §5「槽位发射/消除类 70% 掌控感 × 30% 惊喜感策略主权四支柱」——固化 **免费 1 格战术暂存碟（支持满槽 3合1 急救回场）**、**至少 2 层队列透明预告 + 实时目标匹配计数徽章**、**点击轨道目标集火准星**、**Lv.2 `2×破冰` / Lv.3 全色溅射质变收益与 2.5s 中部进化横幅**及 **L1~L5 实质对局时长下限（Bot `15–22s` / 真人 `25–55s`）**；`code_5 v1.3.0` 实证 Hard/Boss 关胜率分离拉升至 **Random `12.7%` / Greedy `34.5%` / Smart(0道具) `69.1%` / Smart+1道具 `100.0%`**（L5/L8/L9 达随机 `0%–25%` vs 策略 `100%`）。
- **`10-dev/02-engine/minigame-ui-ux`（v1.10.0）**：在 `references/universal-ad-button-and-hierarchy.md` 确立「主 CTA/暂停按钮严禁裸拼 Unicode `▶`（必须使用 4× 超采圆润宝石播放勋章贴图）」铁律；全面升级 `scripts/render_ad_button_kit.py`（`128×128` 4× 光泽斜纹场记板顶条 + 3D 凸起宝石播放三角 + 凹曲线四角钻光星芒，彻底消除粗黑边框与像素十字星）。

## 2026-12-05 — v2.1.34 回流《灵宠消消塔》v2.6.0 顶级混合短音效管线与十连四阶品质色系/大立绘卡框标准（`game-sfx-gen` v1.4.0 / `gameplay-feel-juice` v1.2.0）

针对《灵宠消消塔》（`xiaochu2`）v2.5.0 真机体验反馈的「转珠音好听但点击/升级/十连抽卡音效需达顶级工艺、十连抽卡立绘过小且所有卡共用同框导致品质色系不统一」两大精修诉求，完成声学级重构与四阶专属品质卡框重塑，并通过 **56/56 双分辨率实机 GPU 100.0/100 + 61/61 音频母带 0 告警 + 32/32 单测**验真后回流：

- **`10-dev/03-art-audio/game-sfx-gen`（v1.4.0）**：新增 [`references/aaa-hybrid-short-sfx-pipeline.md`](../skills/10-dev/03-art-audio/game-sfx-gen/references/aaa-hybrid-short-sfx-pipeline.md)，沉淀「ElevenLabs 有机材质瞬态层 + 统一调式物理建模和声层（玉磬模态共振 / Karplus-Strong 古筝拨弦 / 星尘微闪）+ `ffmpeg alimiter=limit=0.78:level=disabled` 防 MP3 削波母带」三层混合短音效工艺；确立真机好评标杆音保留与频谱/起音 DNA 反向校准法则（`ui_click` 起音 `24.1ms → 1.7ms`、`gacha_reveal_ur` 频谱重心 `820Hz → 2655Hz`）。
- **`10-dev/02-engine/gameplay-feel-juice`（v1.2.0）**：在 `references/gacha-summon-ceremony-standard.md` 固化「十连品质色系绝对统一与大立绘满框铁律」——严禁全稀有度共用通用卡框或把重复卡缩进小圆圈，必须为每档品质独立精绘同色光辉舞台底板与阶梯浮雕金属框（R 翠玉绿 / SR 星海蓝 / SSR 紫微紫 / UR 传说橙金），并与仪式光柱、彗星、逆袭变彩阶梯及图鉴角标 100% 同色，开演首帧并行预热全员 `512×640` 高清全身立绘零白闪满框呈现。

## 2026-12-05 — v2.1.33 回流《灵宠消消塔》v2.5.0 业界顶尖五幕抽卡召唤仪式、零卡顿长按连升养成与战斗飘字四边数学夹紧标准（`gameplay-feel-juice` v1.1.0 `battle-tested` / `unity-tuanjie` v1.4.3）

针对《灵宠消消塔》（`xiaochu2`）v2.5.0 真机体验提出的四大核心升级诉求——「战斗伤害数字/徽章偶发飘出屏幕、全游音效需按功能重做并统一补齐、灵宠升级按钮发粘卡顿、抽卡界面演出简陋需对标并超越《重装战姬》」——完成端到端重构并通过 **56/56 双分辨率真机 GPU 审美全绿（100.0/100，0 P0 / 0 P1 / 0 P2，0 报错，含五幕仪式高潮与 UR/SSR 绝世特写实拍）** + 32/32 NUnit 单测 + 11/11 Base Kit 严审 + 61/61 音频母带 0 告警验真后回流：

- **`10-dev/02-engine/gameplay-feel-juice`（v1.1.0，晋升 `validated → battle-tested`）**：
  - 新增 [`references/gacha-summon-ceremony-standard.md`](../skills/10-dev/02-engine/gameplay-feel-juice/references/gacha-summon-ceremony-standard.md)，系统沉淀**超越《重装战姬》标准的五幕抽卡召唤仪式架构**（活态灵台 → Act I 蓄力共鸣与向心聚灵 → Act II 裂纹预告 + 0.065s 顿帧天雷「逆袭变彩」→ Act III 九霄光柱与十星彗星贝塞尔布阵 → Act IV 封印灵符 3D 翻牌与 SSR/UR 绝世全屏大特写 → Act V 品质分层光环/流金扫光/点卡重温结算屏），联动 `game-vfx-pipeline` 纯黑光学 2×2 抽卡四件套与 `game-sfx-gen` 8 轨抽卡分层音效；
  - 固化**高频养成零卡顿四件套**：原位零销毁刷新（`<0.3ms`，仅跨技能里程碑才局部重建）+ `OnPointerDown` 瞬时触发与长按加速连升（`0.13s → 0.068s/级`）+ `0.35s` 防抖存盘（`OnDisable`/`OnDestroy`/`onHide` 强制冲刷零丢档）+ 音阶递增升级音与不销毁特效层；
  - 固化**战斗伤害飘字四边数学夹紧双保险法则**：纯数学 `ClampBattleFloatBounds750` 计入 `PeakScale + Shake + Rise/Drop + TopSafe`（超宽自动收敛缩放，进入 Headless 单测）+ 暴击/克制徽章冠顶排布 + 逐帧实测边界兜底。
- **`10-dev/02-engine/unity-tuanjie`（v1.4.3）**：在 `references/pitfalls.md` 性能篇追加「升级/强化连点整页重建 + 多次同步 `wx.setStorageSync` 导致掉帧与粒子闪断」高频根因与标准解法。

## 2026-12-05 — v2.1.32 确立全工作室 GM 必带「一键清档（本地双槽 + 云端覆写）」红线标准（`minigame-save-liveops` v1.6.0 / `minigame-base-kit-mandatory.mdc` / `audit_base_kit.py`）

将「所有提供 GM 功能的项目必须将一键清档作为强制标配能力」沉淀为全工作室硬性标准与自动化门禁，并在《奶油泡泡屋》（`code_5` v1.2.1）完成 `@gp/publish-sdk` 八件套 11/11 全量实证：

- **常驻红线升级（`rules/dev/minigame-base-kit-mandatory.mdc` §4）**：明确凡含 GM 功能的项目必带「一键清档（本地双槽 + 云端同步覆写）」——须配二次防误触确认、校验 `GmAllowed` / `wipe` 权限、先清空本地主备双槽并重建初始新档、再以强制覆写标记（`forceWipe` / `FlushNow('wipe')`）推送覆盖云端并重载回第 1 关新手态，杜绝清完本地重启又被旧云档拉回。
- **技能与静态门禁升级（`10-dev/04-platform/minigame-save-liveops` v1.6.0）**：扩充 `SKILL.md` 与 `references/cloud-save-and-ads.md` §6.2「GM 面板标配能力标准」；在 `scripts/audit_base_kit.py` 第 4 项新增自动化子检 **`GM标配清档能力(本地+云端)`**，已对 `code_4`（Unity 11/11 PASS）与 `code_5`（PixiJS 11/11 PASS）双向回归验真。
- **`code_5 v1.2.1` 全量接入验真**：经 `@gp/publish-sdk` 零拷贝接齐统一登录（`[Identity]` 实测输出）、双槽本地 + CloudBase 409 云存档、`PublishAnalyticsClient`、`GameManageClient` 远程 GM 与 5 连点 6 位认领码、`defaultWxPrivacyGate`、合规设置/启动页、多广告位 `multiton: true` 与首帧转发，并实装带二次确认一键清档与 30 关难度验收直达器的 GM 控制台（13/13 Vitest、11/11 Base Kit 严审、Playwright 清档重载持久化与 10/10 门禁全绿）。

## 2026-12-05 — v2.1.31 回流《灵宠消消塔》v2.4.0 多部件骨骼零缺口重构、局内 HUD 人体工学厚度红线与测试门禁 `com.studio.test-harness` v2.3.0 升级（`game-tdd-test-agent` v2.3.0 / `paperdoll-2d-ik-rig` v1.1.0 / `minigame-ui-ux` v1.9.0）

针对《灵宠消消塔》（`xiaochu2`）真机体验反馈的「Boss 拿棒槌待机与出招时棒槌下垂且脑袋只剩半边、局内血条过窄、退出按钮过小」三大核心工艺痛点，对全 6 套多部件骨骼分件/多级 FK、局内与全站 UI 尺寸人体工学进行全面改造，并将 4 项确定性新门禁沉淀入工作室测试底座与三项核心技能，经 **52/52 双分辨率实机 GPU 审美全绿（100.0/100，0 P0 / 0 P1 / 0 P2，含 Boss 攻击峰帧实拍）** + 30/30 单测 + 11/11 统一底座严审验真后回流：

- **`10-dev/05-qa/game-tdd-test-agent`（v2.3.0）& `com.studio.test-harness` v2.3.0**：
  - 新增 4 项跨项目确定性硬门禁（总计 46 项）：① **`BUTTON_VISUAL_TOO_SMALL`**（核验透明热区内 `preserveAspect` 实绘图标尺寸，主导航/退出 `<46px` P1 / `<36px` P0，彻底拦截高瘦挂穗图塞进小方格缩成 26px）；② **`THIN_STATUS_BAR`**（拦截外高 `<52px` / 内槽 `<36px` 或数字占槽高 `>85%` 的狭细战斗血条）；③ **`RIG_PART_STRAY_ISLAND`**（连通域自动扫出骨骼分件悬浮杂点/残片/游离圆点）；④ **`RIG_HEAD_CLIPPED_SEAM`**（对照原图同列双目额颅高度，拦截武器硬减裁掉半边脑袋）；
  - 1080p 触控热区下限由 `44px` 抬升至 `56px`（首轮即精准揪出 12 类全站小按钮并一次性清零），并修复旋转骨骼 AABB 导致的 `IMAGE_DISTORTED` 假畸变。
- **`10-dev/02-engine/paperdoll-2d-ik-rig`（v1.1.0，晋升 `validated → battle-tested`）**：新增「整图分件骨骼切割与多级武器 FK 零穿帮铁律」，沉淀头部禁被武器硬减、持械臂→武器多级父子 FK（`torso -> arm_front -> club`）防挥击下垂、遮挡柄段轴线重建、躯干实心承托防腹缝胸洞与连通域杂点物理清零 + 7 态动作网格质检。
- **`10-dev/02-engine/minigame-ui-ux`（v1.9.0）**：固化 1080p 人体工学尺寸红线（交互钮最小边 `≥56px`、局内退出圆徽 `64–89px`、战斗主血条外高 `≥52–66px` / 内槽 `≥36–49px`、宽幅战斗飘字安全水平夹紧防右侧出屏）。

## 2026-12-05 — v2.1.30 新增顶级关卡设计领域技能 `game-level-design`（v1.0.0，`validated`）并升级 `minigame-ui-ux`（v1.8.0）通用激励视频广告按钮套件与主城视觉聚焦金字塔

针对《奶油泡泡屋》（`code_5`）真机体验反馈的「前 9 关空场无怪且数值/难度变化平淡、缺少独立关卡设计方法论沉淀、局内炮台框偏淡且多处视频/商店按钮发灰、局外主城信息密度大但核心重点不够突出」四大跨项目共性痛点，完成系统级重构、`code_5 v1.2.0` 全链路实证并双轨沉淀至工作室技能库：

- **新增独立领域技能 `10-dev/01-design/game-level-design`（v1.0.0，`maturity: validated`）**：
  - 确立好关卡五大硬定律：**首帧反空场铁律（轨道占轨率 ≥45%–62%、13–18 怪即刻呈现 + 3.6× 清怪快进补位）**、**前 10 关阶梯法则（至少 4 类机制与可见数值跃迁，严禁藏至 L16+）**、**5 关一锯齿心跳（Warmup / Flow / Hard / Boss / Fiesta）**、**鸽巢临界点（`offColors >= usableSlots` 形成真实策略分水岭）**与 **4 档 Bot（Random / Greedy / Smart / Smart+道具）胜率分离门禁**。
  - 沉淀业界参考手册 [`references/sawtooth-and-jam-level-science.md`](../skills/10-dev/01-design/game-level-design/references/sawtooth-and-jam-level-science.md) 与零依赖确定性审计工具 [`scripts/audit_level_curve.py`](../skills/10-dev/01-design/game-level-design/scripts/audit_level_curve.py)（同步接入 `studio-router`）。
  - **`code_5 v1.2.0` 30 关实证**：重塑全 30 关锯齿曲线与彩色 Boss 护盾机制，L1→L9 总血量 `28 → 116`（`4.14×`）、装弹 `×6 → ×16`、前 9 关落地全套 14 项核心机制，11/11 Vitest 通过且 `audit_level_curve.py --strict` **0 P0 错误**（Hard/Boss 关 Random `10.9%` / Greedy `27.3%` / Smart `43.6%` / Smart+1道具 `100%` 无死局）。
- **升级 `10-dev/02-engine/minigame-ui-ux`（v1.8.0）**：
  - 新增全工作室跨引擎可复用**激励视频广告按钮套件** `assets/ad_kit/` 与生成器 `scripts/render_ad_button_kit.py`（总计 `53.7 KB`：高饱和翡翠绿/耀金/星光紫 3D 视频按钮 + 4× 立体白金/暖金播放徽章 `icon_ad_video_*.png` + 暖瓷待赚态按钮 `ui_btn_soft_cream.png`），彻底清零灰暗 `🎬` 系统 Emoji 与冷死灰商店/升级按钮。
  - 新增 [`references/universal-ad-button-and-hierarchy.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/universal-ad-button-and-hierarchy.md)，固化局内 9-Slice 实体高对比炮台框规范与局外主城**三层视觉焦点金字塔**（紧凑 3 指标关卡卡 + 超大呼吸主 CTA + 零灰剪影中景 + 极简高信号顶栏）。

## 2026-12-05 — v2.1.29 回流《奶油泡泡屋》v1.1.0 全面屏零上下留白满画幅适配与商业级 4× 9-Slice UI 美术皮肤管线（`portrait-minigame-standard` v1.1.0 / `minigame-ui-ux` v1.7.0）

针对《奶油泡泡屋》（`code_5`）真机体验反馈的「主界面上下两层留白未满屏、代码绘制平面矩形框显得不够精致且有 AI 生成塑料感」两大跨项目高频通病，完成全面屏视口重构、手绘 2D 甜品屋主背景重制与 23 件 4× 超采 9-Slice 商业 UI 皮肤套件升级，经 `19.5:9` / `9:16` / `20:9` 三分辨率实机自动化满屏验收与 60fps 真实通关测试全绿并上线微信体验版 `v1.1.0` 后，回流沉淀至两项核心引擎技能：

- **`10-dev/02-engine/portrait-minigame-standard`（v1.1.0）**：新增 [`references/pixijs-fullbleed-viewport.md`](../skills/10-dev/02-engine/portrait-minigame-standard/references/pixijs-fullbleed-viewport.md)，固化 PixiJS/微信小游戏**锁宽全高（`logicW=1080, logicH=Math.max(1920, round(realH/scale))`）**统一视口引擎算法、主城 `COVER` 满画幅背景与战斗 `1080×2400` 上下出血无缝延展背景规范、Web 桌面媒体查询隔离法则、首尾 12px 边缘像素标准差自动满屏门禁（`topStd/botStd > 4.0`），以及微信 `build-wechat` **原地清空保留目录 inode**防 DevTools `MaxCodeSize` 分包上传报错的实战避坑。
- **`10-dev/02-engine/minigame-ui-ux`（v1.7.0）**：新增 [`references/ui-craft-9slice-kit.md`](../skills/10-dev/02-engine/minigame-ui-ux/references/ui-craft-9slice-kit.md)，确立商业小游戏 UI「禁止代码裸画单色圆角框、拒绝 AI 塑料感背景、统一产出 4× 超采抗锯齿 9-Slice 商业皮肤套件（双层釉面弹窗/折耳丝带横幅/厚底 3D 按钮/全宽材质底栏/雕纹徽章，总计 ≤ 250 KB）」的硬标准，同时固化 PixiJS `PIXI.NineSlicePlane` **短按钮（`h < texH`）等比缩放防挤角**实战公式与深底网格自检流程。

## 2026-12-05 — v2.1.28 回流《刷宝大侠》v1.0.4 竖屏 RPG 顶级 UI 视觉聚焦、单焦点红点克制与下半屏对比四法则（`minigame-ui-ux` v1.6.0）

针对《刷宝大侠》（`code_4`）真机试玩暴露出的「货币图标悬空按钮外 / 雕龙魂晶偏心、手动点击魂晶暗中分解令人困惑、装备对比弹窗挡住上方战斗区、强化页 12 连红点轰炸、多处小按钮/小字重点不聚焦」五大商业体验问题，完成系统级美术与交互重塑并通过 48/48 单测 + **92/92 双分辨率实机 GPU 审美零缺陷（0 P0 / 0 P1 / 0 P2 · 均分与最低分均 100.0）**验真后，将跨项目通用法则沉淀至 `10-dev/02-engine/minigame-ui-ux`（v1.6.0）：

- **下半屏装备对比托盘 + 手动开装透明契约（`references/comic-ui-polish-and-tmp.md` §4.1）**：确立高频对比弹窗停靠下半屏操作区并干净替换底层格/技能带（100% 释放上方实时战场）、手动点开装绝不偷偷分解未见装备、按钮按战力升降自动主次着色（金主/石次 vs 玉主/石次）。
- **单焦点红点克制法则（§4.2）**：终结网格多卡红点轰炸——强化等 12 槽网格改为顶部焦点大卡【一键强化】唯一红点 + 唯一最低阶槽位暖金底色与翠绿 `推荐` 标；跨系统收紧为仅免费福利/高价值可操作项亮红点（严禁屯灵玉/付费捐献常亮），并在全屏子殿堂内隐藏底栏跨系统红点；TDD 新增 `ENHANCE_REDDOT_SPAM (<= 2)` 硬断言。
- **8 阶移动字号梯队与拇指触控热区（§4.3）**：`1080×1920` 严格收敛至 `20/22/24/26/28/34/42/64px` 8 阶字号清零 `<20px` 蚂蚁字（同步消灭 `TYPOGRAPHY_FRAGMENTATION` P2），主行动钮 `78–88px` 高、子页签 `72px` 高、引导条防孤立标点折行。
- **实心胶囊图标内嵌 + 镂空底座 PIL 实测圆心对齐（§4.4）**：货币条图标 100% 稳嵌于暗木描边胶囊内；复杂手绘镂空底座（如雕龙魂晶坛）须以 PIL 实测透孔归一化圆心与孔径配合圆形 `Mask` 精准内嵌。

## 2026-12-05 — v2.1.27 新增业界顶级 2D 战斗与技能特效管线 `game-vfx-pipeline`（v1.0.0，`validated`）并经《灵宠消消塔》v2.0.5 实证

针对 2D 小游戏战斗特效长期停留在程序几何多边形、纯 Additive 在明亮战场地面发白发虚、黑底直接抠图带脏黑边、攻速过快看不清特效等行业痛点，沉淀并实机验证了全工作室通用 2D AAA 特效生产与编排技能 `10-dev/03-art-audio/game-vfx-pipeline`（v1.0.0，`maturity: validated`）：

- **纯黑 `#000000` 底布 2×2 手绘特效母图提示词体系（`references/vfx-prompt-and-shader-bible.md`）**：按「主弹体/剑气、命中星芒、二段光束/冲击波、脚下法阵/地裂」四件套批量生成商业级笔触特效，并附金/木/水/火/土五系实证配方。
- **零黑边光学反预乘提取工具（`scripts/extract_black_vfx.py`）**：零个人路径硬编码 CLI，执行暗部噪底清除（`black_floor = 0.036`）→ `max(R,G,B)` 光学透明通道 → 安全反预乘色彩还原（`clean / max(cmax, 0.16)`），支持硬质晶体/箭矢增强与明亮日光战场地面 QA 拼贴自动验收。
- **亮底双通渲染 & 5 层打击编排与流畅可读攻速**：确立 `Standard AlphaBlend` 高饱和主核 + `Additive` 柔光罩/渐隐残影双通架构；确立「蓄力法阵 (`0.18–0.24s`) → 走廊飞行 (`0.38–0.46s`) → 顿帧星芒 → 体积副爆 → 地面余韵」5 层编排与多宠错峰 `0.55–0.65s`（含协程 `waitGuard` 防截断红线）。
- **《灵宠消消塔》（`xiaochu2` v2.0.5）实战验真**：批量生成并提取五属性 20 张零黑边手绘光学特效 PNG，在明亮青玉/暖金战场地面完成零黑边视觉验收并接入 `FxUberPlayer.cs` 双通 5 层演出，联动更新 `gameplay-feel-juice` 分工与 `studio-router` 路由。

## 2026-12-05 — v2.1.26 回流《刷宝大侠》v1.0.3 体系化数值与防刷屏节奏实战（`game-balance-economy` v1.3.0）

针对《刷宝大侠》（`code_4`）真人体验暴露的「前期不停弹换装/分解框、中后期固定值强化被稀释、小怪与妖王指数后期脱节、外部亮红点但点进强化无内部红点」四大典型放置刷宝通病，完成体系化重构、48/48 确定性仿真 + 92/92 实机 GPU TDD 验真并回流至 `10-dev/01-design/game-balance-economy`（v1.3.0）：

- **防刷屏爆装节奏契约（`references/idle-arpg-loot-balance.md` §1.5）**：确立「打怪产魂晶/铜钱/经验 vs 主动爆装阀门」分离准则，默认开启低战白/绿/蓝智能自动分解（前 3 分钟垃圾装备弹窗 = `0`）、快捷点击魂晶直穿/直拆零弹窗打断、主界面顶部资源组齐备 + 子殿堂底栏双态【返回战斗】防腰斩裁切。
- **五维零稀释战力金字塔 & 平行分段指数三曲线（§1.2 / §1.3）**：将 12 槽位强化升级为「固定底座 + `+2.5%/级` 所穿装备基础属性增幅（封顶 `+100%`，换装 100% 继承）」，经单测验证中阶紫装占比 `≥14%`；采用第 7 关起小怪/妖王同斜率平行分段指数 + 独立攻击曲线 + 诚实推荐战力单一真源，彻底消除第 10 关起 5–11 倍脱节断崖。
- **红点单一真相 1:1 穿透与防隐身铁律**：外层底栏 ↔ 子页签 ↔ 页签内可点按钮共用 Sim 单一红点真源，规避 `MakeRedDot` 默认 `SetActive(false)` 导致的幽灵红点陷阱，新增 3 项确定性回归断言（防刷屏 / 五维零稀释 / 红点穿透）纳入标准清单。

## 2026-12-05 — v2.1.25 沉淀运营域总控技能 `liveops-data-iteration`（v1.0.0，`validated`）并回流《营救宋江》真实经分诊断实证

针对“已有单点运营 Skill 但缺少将真实经分数据转化为分层活服方案与每周版本迭代排期的顶级运营总控闭环”的系统性缺口，基于《营救宋江》（`code_3` / `songjiang`）全量生产 MySQL（`game_analysis`）实测数据与 2025–2026 微信放置/合成塔防前沿运营范式完成沉淀与验真：

- **新增运营域总控编排技能 `20-ops/02-liveops/liveops-data-iteration`（v1.0.0，`maturity: validated`）**：
  - 固化顶级运营五阶段闭环：**经分雷达体检 → 5 维诊断与 6 大实证反模式拦截 → 分层活服处方（新客 72h 占有 / 7 日主轴 / 每日广告里程碑 / 离线 2.5× / 周末 20 人微分组小榜 / 14 天纯 IAA 战令 / 终局动态升压防平推 / 微信 180 天激励与畅玩卡）→ ICE 假设迭代卡片 → D+3/D+7 版本 Cohort Keep/Tune/Revert 闭环**。
  - 新增零三方依赖确定性诊断脚本 `scripts/ops_health_scorecard.py`，并在《营救宋江》真实经分快照上实跑验真（综合健康分 `31.0/100`，自动检出 `AD_DOUBLE_LOAD_WASTE` ICE 90.0、`TELEMETRY_P1_BLIND` ICE 60.0 等 8 张优先级处方卡片）。
  - 配套 [`references/top-liveops-iteration-playbook.md`](../skills/20-ops/02-liveops/liveops-data-iteration/references/top-liveops-iteration-playbook.md) 与 [`references/iaa-td-liveops-benchmarks.md`](../skills/20-ops/02-liveops/liveops-data-iteration/references/iaa-td-liveops-benchmarks.md)。
- **跨技能实证回流与成熟度晋升**：
  - **`20-ops/03-monetization/minigame-monetization-ops`（v1.1.0，晋升 `seed → validated`）**：沉淀《营救宋江》实盘揪出的三大 IAA 商业化反模式——微信 `multiton` 同帧盲调 `Show()` 致双倍请求与曝光率腰斩至 46.3%、62% 零广告 + 2.2% `21+次/天` 超高频集中触发 eCPM 地板衰减（¥70→¥2.77）及畅玩权益双向解法、低渗透死点位复利组合包重构法则。
  - **`20-ops/01-analytics/game-telemetry-analytics`（v1.2.1）**：补入生产经分三大自查隐藏陷阱（先扫 `bi_anomalies` P1、存量首日与 D7 rollup 缺口改由 `analytics_user_daily` 精确复算、客户端埋点与 `wechat_publisher_ad_daily` 曝光率交叉对账）。
  - 同步更新 `studio-router` 与 `skillctl.py` 运营域路由词，经 `skillctl.py doctor`、`sync-readme` 与 `sync --apply` 自动挂载至 Antigravity 与 Cursor 双端。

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
