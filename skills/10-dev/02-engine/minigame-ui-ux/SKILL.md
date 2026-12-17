---
name: minigame-ui-ux
description: >-
  Design, polish, and implement mobile minigame HUD, menus, and layouts across
  Unity uGUI and PixiJS: portrait safe areas, WeChat/Douyin capsule button
  avoidance, Width-First scaling, touch targets, visual hierarchy, 9-slice
  progress bars, Unity TMP Chinese SDF font baking, UI case analysis method, and
  event-driven HUD updates. Use when building or fixing game UI panels, HUD
  scaling, text alignment/overlap, ugly frames, TMP missing glyphs/pink shaders,
  or learning from reference game UIs.
---

# 小游戏 UI/UX 与安全区规范（uGUI & PixiJS 通用）

面向竖屏（为主）与横屏小游戏，先确认目标工程 UI 框架（团结/Unity 默认 **uGUI Canvas**；TS/Web 工程默认 **PixiJS Container/Layout**），不在未确认时混用 UI Toolkit 或 DOM 叠加。

## 1. 移动端与小游戏安全区

硬规则摘要：

- **顶栏双避让**：刘海/状态栏 + **右上角胶囊**（`getMenuButtonBoundingClientRect()`）。
- **胶囊全 0 不缓存**；`top = max(胶囊下沿, statusBar)`；居中标题贴 `top`；右边用 `menuRect.x`。
- **底部**：Home Indicator 垫高；主操作不贴底。
- **触控热区与局内 HUD 人体工学底线（1080p 基准，v1.9 新增）**：
  - 全站任意可交互按钮最小触控边 **≥ 56px**（高频主行动钮高 `≥ 78–88px`，列表翻页/队长切换/刷新/筛选胶囊高 `≥ 58–68px`）；
  - **严禁将高瘦垂穗贴图（如 `101×240`）以 `preserveAspect` 塞进小方格**：如 `48×48` 槽位会导致实际可见宽坍缩至 `26px` 难以看清与点击；局内退出/返回按钮必须使用饱满圆形/方圆徽章（1080p 可见尺寸 **`64–89px`**）；
  - **战斗主血条厚度红线**：1080p 下敌我核心血条外框高 **≥ 52–66px**、内部填充槽高 **≥ 36–49px**，内嵌血量数字高度须 **≤ 85% 槽高**，保留清晰上下呼吸留白，严禁细线血条致文字压边；
  - **战斗飘字安全夹紧**：状态/破防等宽幅飘字必须按 `preferredWidth × peakScale` 夹紧至视口左右安全边界内，杜绝右侧出屏裁切。

真机细则见 [references/safe-area-capsule.md](references/safe-area-capsule.md)。

## 2. 信息层级、单焦点红点克制与事件驱动

- **一屏信息上限、黄金 5 级大字阶（26px 硬底线）与 34–40px 动词巨钮标准（v1.22 升级）**：对标一线竖屏爆款（《无尽宝藏》《英雄没有闪》），`1080×1920` 全游正片 HUD、换装对比与局外殿堂统一采用 **T0–T4 黄金 5 级字阶**（标题 `42–48px` / 核心大钮 `34–40px` / 次钮与底栏 `28–32px` / 正文 `27–30px` / 辅标硬底线 **`26px`**，全游中位 `≥28px`、按钮中位 `≥32px`，仅启动页合规脚标豁免 `20px`），受 EditMode `C06` 静态单测与 `ArtStyleProfile.minReadableFontDesignPx = 26f` 运行时双锁护航；高频 CTA 严守「**2–4 字纯动词大钮（高 `92–104px`）+ 消耗收益外置微章**」法（如 `分解`/`替换`/`立即提升`/`全部开启`），居中弹窗宽 `956px`（`88.5%` 屏宽），主屏技能带去底部小字仅留大图标与 `36px` CD 数字，每个养成页签顶部置 1 条「一句通功能标」，一键操作一步直达，**非广告主按钮严禁携带播放三角图标**。完整规范见 [**`references/portrait-readability-and-anti-clutter.md`**](references/portrait-readability-and-anti-clutter.md)。
- **渐进功能解锁、首次入场气泡迎新与局内秩序感（v1.11 新增）**：首关聚焦单一开局主链路，随通关节奏分阶段解锁工坊/福利/地图（锁定 Tab 柔化并标 `L2/L3/L4`），解锁回主城用**吉祥物指向气泡**导流，首次进入各系统自动弹出 1 句口语迎新气泡（`seenGuides` 持久化）；局内多候补预告采用**同列纵轴上推传送带**（`当前位 ▲ ① ▴ ②` 梯级缩放，禁横排分不清先后），底部道具钮采用 4× 立体 3D 托座并严守**有库存（`×N` 圆章、零视频标）vs 零库存（翡翠绿垫+场记板视频标+`看视频免费`、禁暗扣金币）**绝对二元分离；完整规范见 [**`references/zero-prose-and-progressive-onboarding.md`**](references/zero-prose-and-progressive-onboarding.md)。
- **下区对比与单焦点红点克制**：高频装备对比卡停靠下半屏操作区（隐藏底层格、100% 保留上方实时战场）；网格强化页禁用 12 连红点轰炸，改为顶部【一键强化】唯一焦点红点 + 单格 `推荐` 高亮；货币图标 100% 稳嵌实心胶囊，复合镂空底座须 PIL 实测孔洞圆心对齐。细则见 [references/comic-ui-polish-and-tmp.md](references/comic-ui-polish-and-tmp.md) §4。
- **章节/阶段奖励必走宝箱总览弹窗 & 地图气泡全节点避让（v1.14 新增）**：主界面章节/阶段奖励入口应以清晰**宝箱锚点**（鎏金宝箱徽章 + 进度条 + 奖励预览 + `查看宝箱 ›`）呈现，点击必须弹出**「章节通关宝箱」总览弹窗**（一屏陈列宝箱内全部真实配置奖励：镇箱角色全身立绘 + 全章累计资源卡 + 关卡里程碑珠串 + 逐项明确 **`✓ 已获得` / `已领 X/Y`** 状态印章 + 下一关直达 CTA），角色图鉴详情降级为大奖卡内可选副按钮（热区 `≥56px`），**严禁点击奖励直接把玩家突兀甩进角色详情页**；主线路径上的队长/新手引导气泡须基于全部相邻关卡标签包围盒自动选择空侧落位，杜绝与相邻「未解锁」标签撞压。
- **去 AI 说教文案、图形化优先与文字-框体协调标准（v1.15 新增）**：全游严守「能图形化/数值对比表达的，绝不用文字说教」——删净 `全免充零氪`/`纯IAA`/`防非酋`/`配置 v20`/`循环：A→B→C`/`点古殿牌匾` 等研发黑话与保姆提示，改用题材本色短句 + 视觉对比卡/卡池方阵；顶栏资源胶囊（红晶/铜钱/魂晶等）点击一律弹出图形化「用途 + 2–3 条获取途径 + 一键前往」引导卡（禁突兀甩进消费页）；新功能解锁卡停留 `≥ 18s` 且暂缓掉落弹窗抢断，让玩家看清再点前往体验；同步严控单行横条零折行与框内四边留白协调，受 `game-tdd-test-agent` v2.4 硬门禁护航。完整规范见 [**`references/anti-ai-copy-and-visual-clarity.md`**](references/anti-ai-copy-and-visual-clarity.md)。
- **一体化低噪面板与「严禁程序椭圆文字框 / 裸排优先」设计铁律（v1.28 升级，全游弹窗通用）**：**全游禁止出现程序绘制的「细描边全圆角椭圆文字框（Web Pill Chip）」与层层嵌套碎框**（一看即 AI 网页后台感，且造成假交互误导），同时禁止堆砌大段文字说明书。必须严守「**五级信息表达漏斗**」：① 能用真实道具/物件图或数字角标替代的绝不写字；② 绝大多数纯信息文字在主题面板纸面上**直接裸排**，用**字号对比 + 字色高亮 + 字重 + 前置图标 + 极轻菱星细线**建立层次，不强行套框；③ 确需容器托底时**首选专属生成美术图**（手绘卷条/陶瓷卡/丝带/石质按钮），次选贴合题材的个性造型（折角便签/燕尾丝带/无描边水彩晕染），禁程序椭圆框；④ 立体按键形状严格留给真实可点击按钮；⑤ 多系统双书签页签分流 + 亮奶色外缘 Flood-Fill 防穿孔抠图 + `0 KB` 主包进分包 + `9:16` 暗罩外延。完整标准与 7 项一票否决自检清单见 [**`references/integrated-panel-design-standard.md`**](references/integrated-panel-design-standard.md)。
- **业界顶级「头像个人中心一体枢纽」与极简玩家纯净标准（v1.18 升级）**：主城**不单设独立「设置/音效」按钮，且外层头像不叠挂齿轮小标**，点击左上角「头像 + 昵称一体化区」即展开玩家纯净四区「个人中心」弹窗（① 深色玩家名片 + 微信原生头像授权按钮防穿透 + 玩家 ID 复制 + 3 项实时战绩卡；② 音乐/音效滑条 + 持久化触感震动开关；③ 隐私授权 + 好友分享；④ 底部整行纯净动态版本号，静默绑定 5 连点账号诊断窗）。**严禁在个人中心/设置页内出现「同步云存档」按钮（云档后台默认自动静默同步）与任何「调试/Debug/GM」入口**。完整规范见 [**`references/avatar-profile-hub-standard.md`**](references/avatar-profile-hub-standard.md)。
- **事件驱动刷新**：数值变化通过事件/脏标记更新，**严禁每帧重建 Text 或全量刷新布局**（倒计时弹窗须原地更新文本，禁 0.75s 整窗销毁重建导致丢点击）。
- **统一视觉组件**：星级、属性图标、通用弹窗底板、按钮按下缩放 `0.94` + 置灰态全工程复用。

## 3. 双引擎避坑与商业质感精修

- **全游零程序手画 UI 控件铁律（v1.31 新增，全局规则 `rules/dev/no-procedural-ui-drawing.mdc` 的渐进式加载实施手册）**：**严禁代码/程序手画血条、属性进度条、英雄名牌、顶栏横幅、按钮、星级底托或任何玩家可见装饰框**（禁 `UiSprites.Pill` / `RoundedPanel` / `drawRoundedRect` 纯色条冒充美术控件），一律用真实美术贴图驱动；同时强制遵守 **9-Slice 卷轴/外框净留白分层公式**（`innerPad >= railPx + 24px` 净底纹留白 + 投影分层，严禁内卡压住外框边幅）与 **圆形石台/莲台脚底居中站位法则**（脚底落于盘心、脚前留出完整台面前沿）。完整对照表与 5 项一票否决自检单见 [**`references/zero-procedural-ui-art-standard.md`**](references/zero-procedural-ui-art-standard.md)。
- **业界顶级手绘主界面 UI 美术、双字重零重影 12 向圆周字效与海外休闲三段式局内排版（v1.30 升级，对标 Royal Match / Tail Team / Gossip Harbor）**：主界面核心焦点件（3D 品牌 Logo、主开始按钮、关卡铭牌、顶栏资源胶囊、活动徽章框、雕花吧台底栏）**必须采用纯手绘定制 2D 游戏美术图**（亮色陶瓷/奶油资产用外缘 Flood-Fill + 边缘反预乘去白边防伤内芯），严禁程序矩形冒充主按钮；**全游告别生硬系统黑体 `PingFang SC` 与 Unity `Outline + Shadow` 10 倍错位重影**——采用开源双字重圆体（Heavy 主标题/CTA/HUD 数字 × Medium 副标题/引导正文，零缺字自动裁剪），彩色按钮用单组件零 GC **12 向圆周同色系深描边 + 立体底沿 + 纵向高光渐变**（`CrispCandyText` 范式）配 `[3D图标 + 文案]` 整体光学居中，浅底深字零描边，全屏结算遮罩 `alpha = 1.0` 零透底；海外头部休闲局内遵循「**顶部 20%–24% 情感活景视窗（复用角色常驻保活不卡帧） × 中段真实材质 9-Slice 实体装裱棋盘 × 底部与底面冷暖/明暗对撞的 3D 立体控件底座 + 高对比深色白字标签（`≥7:1–9:1`）**」。完整规范见 [**`references/handcrafted-ui-and-display-typography.md`**](references/handcrafted-ui-and-display-typography.md)。
- **商业质感 4× 超采 9-Slice UI 皮肤套件（去 AI 塑料感 & 禁裸画矩形框）**：所有商业成品/体验版严禁靠代码 `drawRoundedRect` 裸画平面单色框或套用默认 AI 塑料高光图，必须生产统一色彩体系的 **4× 超采抗锯齿 9-Slice 美术皮肤套件**（双层描边弹窗板、立体折耳丝带横幅、浮雕卡片、内凹槽井、厚底 3D 釉面按钮、全宽材质底栏 Dock、独立装饰徽章/关闭钮），在 PixiJS 中统一用 `PIXI.NineSlicePlane` 驱动并遵守短按钮等比缩放防挤角法则；完整管线与验收细则见 [**`references/ui-craft-9slice-kit.md`**](references/ui-craft-9slice-kit.md)（已于 `code_2` 与 `code_5` 实证，23 件套总计仅 `228 KB`）。
- **工作室高定 9-Slice 雕金珐琅胶囊/铭牌标准（v1.24 新增，全面禁绝程序裸画平面胶囊）**：全游所有高度 `>= 24px` 的胶囊/铭牌/状态标签/波次条/词条标（如 `波次`、`Buff`、`稀有新词条`、`狂暴`、`满仓`）**严禁使用程序单色圆角矩形**（如 Unity `Art.Pill = RoundRect` 或 PixiJS `drawRoundedRect`），更严禁用平面椭圆冒充可点击行动钮（行动钮一律走立体 3D 釉面按钮）。直接复用本技能通用 6+1 语义套件 `assets/pill_kit/`（`pill_{obsidian,gold,crimson,jade,azure,ivory,neutral}.png`，`256×64`、9-slice `(48,0,48,0)` 按高度等比缩放防变形）或通过 `scripts/bake_pill_9slice.py` 对题材原画图集执行 BiRefNet 无白边抠图 + 100% 左右对称 + 中段均质无接缝烘焙；完整规范与双引擎接入见 [**`references/luxury-9slice-pill-standard.md`**](references/luxury-9slice-pill-standard.md)。
- **全工作室通用激励视频广告按钮套件 & 反冷灰/主城视觉聚焦红线**：**严禁使用灰暗发黑的 `🎬` 系统 Emoji 充当视频图标，严禁用冷死灰按钮铺满待赚商店/升级页，严禁用半透明浅白框画局内炮台位**！直接复用本技能通用套件 `assets/ad_kit/`（由 `scripts/render_ad_button_kit.py` 4× 生成：高饱和翡翠绿/耀金/星光紫视频按钮 + 立体白金/暖金视频播放徽章 `icon_ad_video_*.png` + 暖瓷待赚态按钮 `ui_btn_soft_cream.png`）；主城遵守「L1 紧凑高对比关卡焦点卡+超大呼吸 CTA → L2 活态留白中景（零灰剪影堆砌）→ L3 极简高信号边栏」三层聚焦金字塔，细则见 [**`references/universal-ad-button-and-hierarchy.md`**](references/universal-ad-button-and-hierarchy.md)。
- **Unity uGUI**：非交互装饰关 `Raycast Target`；动静分离 Canvas；商业漫画 UI 精修、**同心 `Sliced Mask + 4×4 SolidWhite Filled` 进度条防变形铁律**、**「去厚重」纯平面哑光手绘 2D UI 与清透异形顶饰 / 2× Retina (`PPU=200`) 半调品质卡体系（§5）**、字号底线与 **TMP `2048×2048` 高清 SDF 烘焙（禁粗体 TTF 叠 `FontStyles.Bold` 双重加粗） / `UnloadAllFontFaces` / `AlwaysIncludedShaders` 防粉块** 见 [references/comic-ui-polish-and-tmp.md](references/comic-ui-polish-and-tmp.md)。
- **PixiJS**：TapTap 文字光栅遵守 `taptap-minigame-adapt`；弹窗打开时拦截底层指针穿透；可点对象显式 `hitArea`。点击/层级更多见 `pixijs-ts-minigame` 的 `wechat-harmony-runtime` 参考页。

## 4. 业界顶尖启动 Loading 界面与团队可复用套件（立项研发期必做）

- 所有进入外壳/Sprint 1/线上重构阶段的小游戏必须按 [references/loading-screen-standard.md](references/loading-screen-standard.md)（v2.0 标杆标准）落地启动 Loading 屏，**严禁手写代码绘制粗糙适龄方块或生硬半透黑底盒**。
- **直接复用本技能套件 `assets/loading/` 并按游戏气质适配（拒绝千游一面）**：固定复用中国音数协 **T/CADPA 1—2021 官方原版矢量 `cadpa_{8,12,16}.svg`** 光栅化生成的标准徽章（脚本强制 CADPA 宽度 `≥ 110px`，严格满足国标 `≥ 屏幕短边 1/10`，**严禁自绘反色/非标标识**）；进度条槽、填充、前端挂件、底部柔雾渐变及忠告字体则须按游戏画风适配——深色/仙侠/写实类可直接用 `jade_gold` / `gold` / `modern` 套件，治愈绘本/卡通休闲类须走 `theme: "custom"` 搭配专属手绘进度条（`customAssets`）、场景取色暖透柔雾（`bottomGradient`）与匹配气质的开源字体（`fonts`，如站酷快乐体 + 霞鹜文楷，并支持 `outputs.jpegQuality/jpegSubsampling` 控主包体积），经 `scripts/compose_loading_cover.py` 一键合成 `1080×1920` 底图、对齐 `game.js` 槽位并输出 `9:16 / 19.5:9 / 21:9` 三屏安全区验收图。
- **合规资质「有多少加多少，无则自动隐藏，严禁伪造」**：必含 48 字《健康游戏忠告》、著作权人与动态版本号 `vX.Y.Z`；按真实持证情况完整呈现软著登记号、软著版本、证书号、小程序/ICP 备案号、版号信息与 IP 正版授权声明；并预留 `SetProgressForInspect` 自动化定帧验收口。
- 如需新增主题套件（如科幻/暗黑），统一在 `scripts/render_loading_kit.py` 扩展矢量模板并重新生成入库，供全工作室项目复用。

## 5. 商业成品级局外主城 vs 局内纯策略战场架构（必守）

- 禁止把工坊、展柜、地图、签到等局外系统塞进战斗顶栏，也禁止用弹窗冒充主界面。
- 完整职责边界（5-Tab 商业导航主城 + 关前策略情报卡 vs 极简战斗顶栏 + 底部 3 大战术道具栏）、立体奶油/3D 图标质感底线与 PixiJS 中文 `breakWords: true` 避坑详见 [references/meta-vs-core-architecture.md](references/meta-vs-core-architecture.md)。

## 6. 参考 UI 拆解与旗舰多榜大厅

- 从截图/竞品提炼可复用布局与配色时，按 [references/ui-case-method.md](references/ui-case-method.md) 执行（大面积 vs 点缀色、可模仿 vs 不能抄）。
- 涉及全服排行榜系统升级与多榜规划时，严格按 [references/flagship-leaderboard-hall-standard.md](references/flagship-leaderboard-hall-standard.md) 落地（全屏 2-1-3 高台殿堂 + 四榜全民覆盖 + 5 宠/主力阵容名片 + 每日点赞领奖 + 冲榜进度奖励宝箱 + 云端高水位回填）。
- 涉及角色/灵宠展示、图鉴卡片、换装舞台与活动展台时，严格按 [references/ringless-character-showcase-standard.md](references/ringless-character-showcase-standard.md) 执行（全游零圆框/零同心靶环：纯高斯体积漫射背光 + 地台光池与接地接触影 + 建筑光柱无圆环舞台原画 + 四阶宝石全画幅收集卡 + 全身透明立绘统一）。
- 涉及竖屏游戏首页主屏重塑、核心焦点层级与侧栏大图标升级时，严格按 [references/flagship-home-lobby-standard.md](references/flagship-home-lobby-standard.md) 执行（底部黄金拇指区归属呼吸主行动 CTA + 章节通关宝箱收轻为顶匾 46px 进度丝带且全通后静音收敛 + 左右双翼 104px 无框 3D 精雕大图标严格图文零碰撞 + 地图中景去「未解锁」文字降噪）。
