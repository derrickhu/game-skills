# 业界顶尖小游戏启动 Loading 界面制作与复用标准 v2.0（Unity uGUI & PixiJS 通用）

> 所有立项进入 **F5 外壳阶段 / Sprint 1 地基阶段 / 线上重构替换** 的小游戏，必须默认按照本标准（对标《宋江别慌张》《灵宠消消塔》及头部商业小游戏）落地启动 Loading 页。**严禁**各项目手写代码绘制粗糙的绿/蓝纯色适龄框、生硬半透明黑底矩形盒或纯色平涂进度条，所有通用组件一律直接复用工作室统一素材套件与合成管线。

---

## 0. 团队可复用套件资产（严禁手绘重造轮子）

套件源文件统一沉淀于本技能目录 `assets/loading/`（由 `scripts/render_loading_kit.py` 通过矢量 SVG + 无头 Chrome 高分抗锯齿生成）：

| 资产分类 | 复用文件（`minigame-ui-ux/assets/loading/`） | 规范说明 |
|---|---|---|
| **官方 T/CADPA 1—2021 适龄提示徽章** | `cadpa_8.png`（**绿色 `8+`**）<br>`cadpa_12.png`（**蓝色 `12+`**）<br>`cadpa_16.png`（**黄色 `16+`**） | 严格遵循中国音像与数字出版协会团体标准配色与结构（白底圆角卡 + 标准色外框 + `CADPA` + 粗体年龄 + 底部纯色「适龄提示」条 + 护圈微阴影）。**切勿把 `8+` 绿与 `12+` 蓝画反**！ |
| **底部自然大气暗场底板** | `plate_bottom_obsidian.png`（墨金暗场）<br>`plate_bottom_jade.png`（青墨暗场） | `1080×700` 平滑三次曲线透明渐入底板（顶部 0%–10% 全透明，零接缝、零生硬黑盒子），保障任意亮色主视觉底部文字达到 WCAG AAA 高对比可读性 |
| **雕塑感进度条轨道槽** | `bar_slot_gold.png`（墨金典藏）<br>`bar_slot_jade_gold.png`（仙侠玉金）<br>`bar_slot_modern.png`（现代金属） | `920×96` 高精金属/玉金斜角凹槽 + 菱形卡扣 + 渐细尾线；内窗精确对齐 **`600×18 px`**（`720×1280` 设计空间 `400×12 × 1.5`），总装饰宽 `≤ 770px` 确保 21:9 全面屏零裁切 |
| **运行时进度填充与流光** | `bar_fill_gold.png` / `bar_fill_jade_gold.png`<br>`bar_head_glow.png` | `600×18` 光泽渐变填充条 + `96×96` 前端流光星芒，由合成脚本自动拷贝入游戏 `Assets/Resources/Art/`，供 Unity/Pixi 运行时零手绘直接复用 |
| **《健康游戏忠告》饰线** | `divider_gold.png` / `divider_jade_gold.png` | `760×36` 渐细双菱纹饰线，中央精准预留 `250px` 标题开窗 |

---

## 1. 画面六大组成要素与「有多少加多少」资质规范

### 1.1 视觉与结构要素（基准画幅 `1080×1920` = `720×1280 × 1.5`）

| 序号 | 要素 | 位置与品质底线（`1080×1920` 坐标） | 硬性红线 |
|---|---|---|---|
| 1 | **高清全屏主视觉 KV** | 9:16 原生构图铺满；若 AI 生图源分辨率 `< 1080w`，必须经 Real-ESRGAN（`realesrgan-x4plus-anime`）超分后裁切至 `1080×1920`（ASTC 4×4 质量 100）。顶部 ~26% 留空给 Logo，中部 ~46% 展示核心世界观/主角，底部 ~28% 承接暗场底板 | 严禁主视觉带 AI 乱码字或未授权第三方 IP |
| 2 | **主标题 Logo** | 顶部居中（宽度 `≤ 740px`），必须彻底清除透明边缘毛渣/杂尘并超分至 `≥ 900px` 宽；叠加柔光背衬与立体轻投影，与下方主体轮廓保持 `≥ 16px` 天空呼吸间距 | 游戏名必须与微信公众平台、软著登记简称及设置页 100% 一致 |
| 3 | **官方 CADPA 适龄提示徽章** | 直接贴入套件 `cadpa_{8,12,16}.png`；置于左上安全区 **`left ≥ 144px, top ≥ 92px, width = 96~112px`**（避开 iOS 状态栏时间、灵动岛与 21:9 左右裁切，与右上微信胶囊水平对称） | 严禁代码绘制纯色方块；严禁拉伸变形或颜色错配 |
| 4 | **统一进度槽 + 动态流光进度条** | 槽框（`bar_slot_*.png`）直接烘入统一底图；微信 `game.js` `barConfig` 与 Unity/Pixi 运行时共用同一套 `720×1280 × 1.5` 精确槽窗坐标，运行时只叠放 `bar_fill.png`（`RectMask2D` 裁切展开防圆角变形）、呼吸脉冲 `bar_head_glow.png` 与槽上方一行状态字 | 严禁双封面位置错位跳变；严禁进度条死锁卡屏 |
| 5 | **国家新闻出版署标准《健康游戏忠告》** | 贴入套件 `divider_*.png` + 居中金字 `健康游戏忠告`，下方 2 行平衡居中排布（字号 `≥ 22px`，宋体/楷体高对比浅米色 + 轻投影，行宽 `≤ 792px`） | **48 字零错字、零改标点**：<br>`抵制不良游戏，拒绝盗版游戏。注意自我保护，谨防受骗上当。`<br>`适度游戏益脑，沉迷游戏伤身。合理安排时间，享受健康生活。` |
| 6 | **可扩展资质与动态版本号区** | 位于《健康游戏忠告》下方、`y = 1880px` 版本号水印上方；由合成脚本自底向上自动排版并按最大行宽 `792px` 智能折行 | **真实资质「有多少加多少」，缺项留空自动隐藏，严禁伪造任何版号/备案/IP** |

### 1.2 合规资质字段矩阵（`loading-cover.json` → `compliance`）

| JSON 字段 | 显示标签 | 必填/条件 | 说明与样例 |
|---|---|---|---|
| `copyrightOwner` | `著作权人：` | **必显** | 如 `深圳幸运呱科技有限公司` |
| `softcopyrightNo` | `软著登记号：` | 有则必加 | 如 `2026SR0617816`（须与软著证书逐字一致） |
| `softcopyrightVersion` | `软著版本：` | 有则必加 | 如 `V1.0.0`（对应软著证书登记的软件版本号；与客户端热更动态版本号 `v2.0.1` 区分） |
| `softcopyrightCertNo` | `证书号：` | 有则加 | 如 `软著登字第17832097号` |
| `icpFilingNo` | `备案号：` | 有则必加 | 小程序/ICP 备案通过后填入（如 `粤ICP备xxxxxxxx号-xX`），未获前留空自动隐藏 |
| `publisher` | `出版服务单位：` | 仅版号游戏 | 无版号纯 IAA 小游戏**严禁填写或伪造** |
| `isbn` | `出版物号：` | 仅版号游戏 | 同上，无版号留空 |
| `approvalNo` | `审批文号：` | 仅版号游戏 | 同上，无版号留空 |
| `ipNotice` | *(整行透传)* | 仅 IP 授权 | 未来联动/正版 IP 作品填写（如 `正版授权：xxx 版权所有`），无外部 IP 留空自动隐藏 |
| *(自动读取)* | `vX.Y.Z` | **必显** | 微信封面自动读取 `ProjectSettings.asset` / `package.json` 印刻 `vX.Y.Z`；Unity 运行时底图不印静态版本号，由统一包 `AppVersionInfo.Display` 动态叠印在同一居中底部坐标（体验/开发版自动带 `(体验版)` 环境标） |

### 1.3 拒绝「千游一面」：按游戏画风定制进度条、底部氛围衬与忠告字体（`theme: "custom"`，v2.1）

固定套件（`jade_gold` / `gold` / `modern`）与宋体仅作为**合规下限与冷启动默认**，严禁把暗青墨底板 + 仙侠玉金金属条 + 古板宋体硬套在治愈绘本、卡通休闲、甜品/水果/萌宠等轻快画风游戏上导致视觉割裂。`compose_loading_cover.py` 已全面支持 **`theme: "custom"`** 按游戏气质深度定制，同时仍保证三屏安全区、CADPA 国标徽章（`≥ 110px`）与 48 字忠告 100% 合规：

1. **底部氛围衬（`customAssets.plate: "gradient"` + `bottomGradient`）**：
   - 严禁给阳光明亮的休闲游戏底部盖一块死黑/深青墨块；改用从场景自然取色的**暖透柔雾渐变**（如海滨木桌取暖焦糖可可 `rgb: [72, 42, 22], maxAlpha: 0.78, power: 1.48`，搭配轻暗角 `style.vignetteOpacity: 0.06`），保留木板/沙滩/草地纹理透出，同时确保底部浅奶油白忠告字达到高对比可读。
2. **游戏专属手绘进度条三件套（`customAssets.slot` / `fill` / `head`）**：
   - 槽框（`slot`）、填充条（`fill`）与前端萌物/徽章（`head`）均应呼应核心题材（如水果果坊用蜂蜜木纹圆角槽 + 鲜果渐层果昔填充 + 轻晃小草莓，通过 `barLayout.slotOffsetX/Y` 与 `style.headScale` 逐像素对齐内槽，运行时以 `PIXI.Graphics` 圆角胶囊遮罩或 Unity `RectMask2D` 展开，零拉伸变形；前端挂件用柔和上下起伏 + 轻微左右摆动替代呆板星芒闪烁）。
3. **健康游戏忠告与状态文字字体适配（`fonts` + `style` + `customAssets.divider`）**：
   - 按游戏世界观选用开源商用字体（SIL OFL）替代千篇一律的宋体：治愈绘本/萌宠休闲推荐 `ZCOOLKuaiLe.ttf`（站酷快乐体）作《健康游戏忠告》标题与状态字 + `LXGWWenKai-Medium.ttf`（霞鹜文楷中黑）作 48 字正文与资质行，并以 `customAssets.divider: "dots"` 暖金圆点替代武侠/仙侠菱形金属饰线（所有自定义字体落盘前必须校验 48 字忠告 + 著作权人字符 0 缺字）。
4. **主包体积可控（`outputs.jpegQuality` / `outputs.jpegSubsampling`）**：
   - 手绘水彩主视觉在 `quality=92, subsampling=0` 下单图易超 700KB，微信 4MB 主包项目可在 `outputs` 中配置 `"jpegQuality": 86, "jpegSubsampling": 2`（视觉无损、单图降至 ~440KB，比旧底图更省主包空间）。

---

## 2. 多比例全面屏 `noBorder` 零裁切与双封面无缝对齐规范

微信小游戏 `loadingPageConfig` 与 Unity 运行时 `LoadingScreenView` 统一采用 **`720×1280 × 1.5 = 1080×1920` 等比铺满（`scaleMode.noBorder` / `Mathf.Max(w/1080, h/1920)`）**：

- **9:16 标准屏（`1080×1920`）**：可见 `X ∈ [0, 1080]`（全宽 `1080px`）。
- **19.5:9 iPhone Pro（`1179×2556`）**：可见 `X ∈ [97, 983]`（安全宽 `886px`）。
- **21:9 极长 Android 屏（`1080×2520`）**：可见 `X ∈ [129, 951]`（安全宽 `822px`）。

**硬性安全区纪律**：
1. 居中 Logo、进度条槽外饰、忠告与全部合规文字总宽度必须严格 **`≤ 792px`**（21:9 双侧各留 `≥ 15px` 余量）。
2. 左上角 CADPA 徽章左边界必须 **`≥ 144px`**、顶边界 **`≥ 92px`**。
3. 微信 `game.js` 必须设置 **`hideAfterCallmain: false`** + **8 秒 `prepareGame` 防卡死 `hideLoadingPage()` 兜底**；Unity `LoadingScreenView` 首帧落屏后立刻调用 `WxLoadingPage.Hide()` 接管同一坐标的动态进度条与流光星芒，主界面就绪后 `0.28s` 淡出（开始淡出瞬间立刻设 `blocksRaycasts = false` 防止吞点击），实现从点击小程序图标 → 微信封面 → Unity 启动 → 主界面全程 **0 闪烁、0 跳变、0 穿帮**。

---

## 3. 一键工业化制作流水线（所有新老项目标准接入步骤）

1. **在游戏工程根目录（Unity 为 `unity/`，PixiJS 为仓库根）创建 `loading-cover.json`**：
   ```json
   {
     "gameName": "你的游戏简称",
     "theme": "jade_gold",
     "ageRating": "8+",
     "kvPath": "Assets/Resources/Art/images/ui/loading/loading_splash.jpg",
     "logoPath": "Assets/Resources/Art/images/ui/logo/title.png",
     "logoLayout": { "maxWidth": 700, "maxHeight": 250, "centerY": 300 },
     "badgeLayout": { "left": 146, "top": 94, "width": 96 },
     "barLayout": { "barW": 400, "barH": 12, "barBottom": 246, "completeText": "进入游戏" },
     "compliance": {
       "copyrightOwner": "深圳幸运呱科技有限公司",
       "softcopyrightNo": "2026SRxxxxxxx",
       "softcopyrightVersion": "V1.0.0",
       "softcopyrightCertNo": "",
       "icpFilingNo": "",
       "publisher": "",
       "isbn": "",
       "approvalNo": "",
       "ipNotice": ""
     },
     "outputs": {
       "unityCover": "Assets/Resources/Art/images/ui/loading/loading_cover.jpg",
       "unityBarFill": "Assets/Resources/Art/images/ui/loading/bar_fill.png",
       "unityBarHead": "Assets/Resources/Art/images/ui/loading/bar_head_glow.png",
       "wechatCover": "wechat-minigame/minigame/images/background.jpg",
       "gameJs": "wechat-minigame/minigame/game.js"
     },
     "versionSource": "ProjectSettings/ProjectSettings.asset"
   }
   ```
2. **运行统一合成器并生成三屏安全区验收图**（必看目检！）：
   ```bash
   /usr/bin/python3 "$DEV_SKILL_ROOT/skills/10-dev/02-engine/minigame-ui-ux/scripts/compose_loading_cover.py" \
     --config <工程>/loading-cover.json \
     --preview /tmp/loading_preview_audit.png
   ```
   - 必须通过多模态读图目检 `/tmp/loading_preview_audit.png` 确认 9:16 / 19.5:9 / 21:9 三联图无任何裁切、无顶部暗场接缝、无 Logo 压主体、文字清晰无乱码。
3. **接入自动化发版与导出后补丁**：
   - Unity `WxMiniGame.Export()` 构建前同步运行 `compose_loading_cover.py --skip-game-js`（确保 `loading_cover.jpg`、`bar_fill.png`、`bar_head_glow.png` 打入包内）；
   - 导出后补丁脚本（如 `scripts/patch-unity-wx-export.py`）调用 `compose_loading_cover.py --config <shadow>/loading-cover.json --base-dir <shadow>` 一步生成带当次 `vX.Y.Z` 版本号的 `images/background.jpg` 并像素级对齐 `game.js`。
4. **如需新增美术风格主题**（如科幻霓虹/暗黑地牢）：
   - 严禁在单项目里用 PIL 画框，直接扩展 `scripts/render_loading_kit.py` 生成新的可复用套件 PNG 后回流本技能库，让全工作室共享。

---

## 3.5 Unity 统一基础包零重复接入（`com.gp.publish-sdk` ≥ 0.5.0）

自 `com.gp.publish-sdk` **v0.5.0** 起，工作室已将 v2.0 标准启动屏收口为基础包内置组件 **`Gp.PublishSdk.PublishLoadingView`**（源码位于 `publish_sdk/packages/sdk-unity/Runtime/UI/PublishLoadingView.cs`），**严禁后续新游或改版工程再向业务目录复制 300+ 行重复的 `LoadingScreen` UI 代码**：

```csharp
// 任意 Unity/团结 游戏仅需极薄包装（~15 行配置）即可一次接齐全部 v2.0 规范：
PublishLoadingView.SuppressAutoHide();
var loading = PublishLoadingView.Open(new PublishLoadingOptions {
    ParentRoot = Ui.Root,            // 默认自动上寻根 Canvas，全面屏 19.5:9 / 21:9 零黑边 noBorder 铺满
    CopyrightOwner = "深圳幸运呱科技有限公司",
    AgeRatingLabel = ComplianceConstants.CadpaAge12,
    StatusFont = Fonts.Kai,
    CompleteText = "开始游戏",
}, transform);
```

- 自动完成：`1080×1920 noBorder` 铺满、套件 `Art/loading_bar_fill` + `RectMask2D` 圆角零变形、脉冲前端星芒 `Art/loading_bar_head`、底部正中 `y=40px` 实时动态版本号 `AppVersionInfo.Display`、微信端首帧落屏后自动 `WxLoadingPage.Hide()` 从 86% 平滑推进至 100%、淡出瞬间释放 `blocksRaycasts`、以及 `SetProgressForInspect` / `HideImmediate` 软著与审计定帧契约。
- 同步内置 **`Gp.PublishSdk.PublishDiagnosticDialog`**（搭配 `FiveTapTrigger` 一行唤起标准「账号诊断信息 + 6 位一次性认领码」弹窗）。

---

## 4. 自动化验收与软著截屏定帧契约

每个工程的 `LoadingScreenView`（或 `LoadingScene`）必须预留干净的定帧检视接口，供自动化 UI 审美审计与 `game-softcopyright-pipeline` 捕获 `00_loading_screen.png`：

- `SetProgressForInspect(float progress, string phaseLabel, string fixedTip = null)`：暂停自动淡出并将进度条定格在 `0.68–0.85`（展示流光进度条与阶段文案），待截帧完成后调用 `HideImmediate()` 切入主界面。
- 运行时代码仍须显式引用统一包 `ComplianceConstants.HealthGameNotice`、`ComplianceConstants.CadpaAge*`、`AppVersionInfo` 与 `WxLoadingPage.Hide()`（作为兜底展示与底座审计契约，确保 `audit_base_kit.py --strict` 11/11 全绿）。
- 软著出件时将 `SetProgressForInspect` 加入 `exclude_method_names`，保留真实 `LoadingScreenView` 业务代码进入源程序 PDF 并与设计说明书首章截图前后呼应。
