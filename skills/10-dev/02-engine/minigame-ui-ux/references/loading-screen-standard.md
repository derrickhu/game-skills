# 小游戏启动 Loading 页规范 v2.2

适用于 Unity、团结与 PixiJS 的新游和旧游。跨项目统一信息、真实进度、交接和验收。**每个游戏自行设计视觉风格、标题字和进度表现。** 本文中的主题、布局坐标、字体和尺寸只描述对应的工具示例。

## 0. 开始设计前

1. 从项目的实装角色、场景和核心玩法中取样。说明启动画面用什么动作或物件体现玩法，玩家在手机尺寸下能记住什么。先把题字、进度、状态和真实底部文案一起排进全屏样稿，不能只验一幅空插图。
2. 按项目设计构图、人物比例、配色、描线、题字、数字、字号、字重、字效及文案层级。进度可以由物件移动、逐段点亮、路径或条形表现。动效要服务进度辨识，停等时允许装饰轻动，进度不得虚增。切勿跨项目照搬某个游戏的题字、角色或进度挂件。
3. 可以复用进度事件、布局计算、版本读取、标识和导出工具。已有资源符合项目时再复用。以下 `assets/loading/` 清单中，适龄标识按适用等级用原件，其余均为**可选样例**。正文按项目选用授权字体，检查缺字、错字和对比度。

| 资产分类 | 复用文件（`minigame-ui-ux/assets/loading/`） | 规范说明 |
|---|---|---|
| **官方 T/CADPA 1—2021 适龄提示徽章** | `cadpa_8.png`（**绿色 `8+`**）<br>`cadpa_12.png`（**蓝色 `12+`**）<br>`cadpa_16.png`（**黄色 `16+`**） | 严格遵循中国音像与数字出版协会团体标准配色与结构（白底圆角卡 + 标准色外框 + `CADPA` + 粗体年龄 + 底部纯色「适龄提示」条 + 护圈微阴影）。**切勿把 `8+` 绿与 `12+` 蓝画反**！ |
| **底部自然大气暗场底板** | `plate_bottom_obsidian.png`（墨金暗场）<br>`plate_bottom_jade.png`（青墨暗场） | `1080×700` 平滑三次曲线透明渐入底板（顶部 0%–10% 全透明，零接缝、零生硬黑盒子），实测文字与具体底图的对比度 |
| **雕塑感进度条轨道槽** | `bar_slot_gold.png`（墨金典藏）<br>`bar_slot_jade_gold.png`（仙侠玉金）<br>`bar_slot_modern.png`（现代金属） | `920×96` 高精金属/玉金斜角凹槽 + 菱形卡扣 + 渐细尾线；内窗精确对齐 **`600×18 px`**（`720×1280` 设计空间 `400×12 × 1.5`），总装饰宽 `≤ 770px` 确保 21:9 全面屏零裁切 |
| **运行时进度填充与流光** | `bar_fill_gold.png` / `bar_fill_jade_gold.png`<br>`bar_head_glow.png` | `600×18` 光泽渐变填充条 + `96×96` 前端流光星芒，由合成脚本自动拷贝入游戏 `Assets/Resources/Art/`，供 Unity/Pixi 运行时零手绘直接复用 |
| **《健康游戏忠告》饰线** | `divider_gold.png` / `divider_jade_gold.png` | `760×36` 渐细双菱纹饰线，中央精准预留 `250px` 标题开窗 |

---

## 1. 画面六大组成要素与「有多少加多少」资质规范

### 1.1 跨游戏信息与验收

| 内容 | 统一要求 |
|---|---|
| 主视觉与名称 | 能认出本游戏，名称与平台和登记信息一致，检查题字字形和清晰度。 |
| 适龄标识 | 使用与实际等级一致的官方 CADPA 资源，原色、等比、无遮挡。已有标识时无须重复同义说明。平台另有指定文字或提示框时单独适配。 |
| 进度和状态 | 根据已完成的真实阶段更新，不能倒退或提前报满。等到主场景准备好再完成并交接。弱网、重试、缓存命中及后台恢复都应能正确退出。 |
| 《健康游戏忠告》 | 保留标题及以下两句，逐字逐标点校对。确保正文在实际设备上清晰。 |
| 版权与版本 | 著作权人和当次构建版本必显，其他按下表核实。公告、标语、玩法介绍按项目和平台取舍。避免重复堆叠。 |
| 展示与切场 | 核对屏幕安全区、平台胶囊、系统手势条，主角及交互道具的轮廓不得被遮挡。若有原生和引擎双封面，信息、进度与位置要连续。 |

> 抵制不良游戏，拒绝盗版游戏。注意自我保护，谨防受骗上当。
>
> 适度游戏益脑，沉迷游戏伤身。合理安排时间，享受健康生活。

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
| *(自动读取)* | `vX.Y.Z` | **必显** | 微信封面自动读取 `ProjectSettings.asset` / `package.json` 印刻 `vX.Y.Z`；Unity 运行时底图不印静态版本号，由统一包 `AppVersionInfo.Display` 动态叠印在项目指定的安全区（体验/开发版自动带 `(体验版)` 环境标） |

### 1.3 参考合成器的项目定制方法

`compose_loading_cover.py` 支持 `theme: "custom"`。`jade_gold`、`gold` 和 `modern` 用于匹配相应项目和兼容存量配置。新项目主动选定视觉方案。以下是横向进度条的一个制作示例，其他造型保留信息和进度契约即可。

1. **底部氛围衬（`customAssets.plate: "gradient"` + `bottomGradient`）**：
   - 先根据实际背景判断文字对比度。需要衬底时，可以从主画中取色并逐渐加深，检查色带、边缘接缝与正文可读性。浅底深字、深底浅字或无衬底都可使用。
2. **横向进度条示例（`customAssets.slot` / `fill` / `head`）**：
   - 槽框（`slot`）、填充条（`fill`）与前端萌物/徽章（`head`）均应呼应核心题材（如水果果坊用蜂蜜木纹圆角槽 + 鲜果渐层果昔填充 + 轻晃小草莓，通过 `barLayout.slotOffsetX/Y` 与 `style.headScale` 逐像素对齐内槽，运行时以 `PIXI.Graphics` 圆角胶囊遮罩或 Unity `RectMask2D` 展开，零拉伸变形；前端挂件用柔和上下起伏 + 轻微左右摆动替代呆板星芒闪烁）。
3. **健康游戏忠告与状态文字字体适配（`fonts` + `style` + `customAssets.divider`）**：
   - 字体、标题和状态字按游戏的字形样板设计。授权字体与系统字体均可使用。确认数字、正文、资质及罕用字没有缺字。可通过 customAssets.divider 指定饰线，也可用 none 省略。
4. **主包体积可控（`outputs.jpegQuality` / `outputs.jpegSubsampling`）**：
   - 手绘水彩主视觉在 `quality=92, subsampling=0` 下单图易超 700KB，微信 4MB 主包项目可在 `outputs` 中配置 `"jpegQuality": 86, "jpegSubsampling": 2`（视觉无损、单图降至 ~440KB，比旧底图更省主包空间）。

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

## 2. 多比例与交接验收

实测 9:16、19.5:9、21:9，并覆盖目标设备中的短屏、宽屏。检查 0%、中段、100% 和转场，保存实拍。放大检查人物肩、肘、手腕、左右手和接触物的衔接，再按实际屏幕复核。动效前后和资源降级时都要能读清信息。

**原生下载与引擎首帧分开取证**。平台插件与引擎可能各绘一次进度。冷启动时让下载持续到可观察，记录原生中段、交接和游戏可操作时的画面，并标明真机、模拟器或测试宿主。用缓存命中复查快速切场。定制进度要在下载中看得见，核对默认色条是否遮住造型、进度数字能否读清、提示是否重复。静态底图、引擎截图和下载成功日志都不能单独证明插件阶段显示正确。

按目标插件版本核对真实事件和参数，以下载字节和就绪信号驱动进度。自绘首帧成功再隐藏默认层，失败时保留可用的加载提示。接管后原绘制方停止刷新，重复回调也应安全。用慢网、切后台再恢复、资源缺失检验进度不倒退、交接不覆盖游戏和错误提示可见。只在确认可操作后显示完成。已有插件能满足要求时直接复用，额外绘制要核算包体、纹理与逐帧成本。

下面仅计算微信与 Unity 同用 `1080×1920` 居中 `noBorder` 底图时的安全区。分层布局和不同设计分辨率按各自可见区域计算。

- **9:16 标准屏（`1080×1920`）**：可见 `X ∈ [0, 1080]`（全宽 `1080px`）。
- **19.5:9 iPhone Pro（`1179×2556`）**：可见 `X ∈ [97, 983]`（安全宽 `886px`）。
- **21:9 极长 Android 屏（`1080×2520`）**：可见 `X ∈ [129, 951]`（安全宽 `822px`）。

**上述示例的尺寸和双封面设置**
1. 居中 Logo、进度条槽外饰、忠告与全部合规文字总宽度示例 **`≤ 792px`**（21:9 双侧各留 `≥ 15px` 余量）。
2. 左上角 CADPA 徽章左边界示例 **`≥ 144px`**、顶边界 **`≥ 92px`**。
3. 微信 `game.js` 必须设置 **`hideAfterCallmain: false`** + **8 秒 `prepareGame` 防卡死 `hideLoadingPage()` 兜底**；Unity `LoadingScreenView` 首帧落屏后立刻调用 `WxLoadingPage.Hide()` 接管对应位置的动态进度，主界面就绪后 `0.28s` 淡出（开始淡出瞬间立刻设 `blocksRaycasts = false` 防止吞点击），实现从点击小程序图标 → 微信封面 → Unity 启动 → 主界面全程 **0 闪烁、0 跳变、0 穿帮**。

---

## 3. 配置与导出示例

保留完整资源配置、真实资质、版本来源与交接校验。样例使用玉金主题，仅演示参数，项目可按 §1.3 指定独立资源。引擎内分层合成时，按同样的信息规则验证运行时画面。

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
   - 项目美术归项目管理。多个游戏都适用的资产可以通过 `scripts/render_loading_kit.py` 增加可选主题。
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

- 基础包默认行为示例（展示资源按游戏定制）包含`1080×1920 noBorder` 铺满、套件 `Art/loading_bar_fill` + `RectMask2D` 圆角零变形、脉冲前端星芒 `Art/loading_bar_head`、底部正中 `y=40px` 实时动态版本号 `AppVersionInfo.Display`、微信端首帧落屏后自动 `WxLoadingPage.Hide()` 从 86% 平滑推进至 100%、淡出瞬间释放 `blocksRaycasts`、以及 `SetProgressForInspect` / `HideImmediate` 软著与审计定帧契约。
- 同步内置 **`Gp.PublishSdk.PublishDiagnosticDialog`**（搭配 `FiveTapTrigger` 一行唤起标准「账号诊断信息 + 6 位一次性认领码」弹窗）。

---

## 4. 自动化验收与软著截屏定帧契约

每个工程的 `LoadingScreenView`（或 `LoadingScene`）必须预留干净的定帧检视接口，供自动化 UI 审美审计与 `game-softcopyright-pipeline` 捕获 `00_loading_screen.png`：

- `SetProgressForInspect(float progress, string phaseLabel, string fixedTip = null)`：暂停自动淡出并将进度条定格在 `0.68–0.85`（展示流光进度条与阶段文案），待截帧完成后调用 `HideImmediate()` 切入主界面。
- Unity 运行时代码仍须显式引用统一包 `ComplianceConstants.HealthGameNotice`、`ComplianceConstants.CadpaAge*`、`AppVersionInfo` 与 `WxLoadingPage.Hide()`（作为兜底展示与底座审计契约，以实际 `audit_base_kit.py --strict` 结果为准）。
- 软著出件时将 `SetProgressForInspect` 加入 `exclude_method_names`，保留真实 `LoadingScreenView` 业务代码进入源程序 PDF 并与设计说明书首章截图前后呼应。
