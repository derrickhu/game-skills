# 零程序手画 UI 与 T0 美术贴图实体化标准（Zero Procedural UI Craft Standard）

> 本文档为全局硬规则 `rules/dev/no-procedural-ui-drawing.mdc` 的**渐进式加载（Progressive Disclosure）实施手册**。凡涉及游戏内血条、进度条、牌匾、按钮、卷轴弹窗与角色展台 UI 的设计与重构，开工前必读并逐项验收。

---

## 1. 严禁程序绘制对照表（Ban vs Mandatory Replacement）

| UI 组件类型 | ❌ 严禁做法（一票否决） | ✅ 强制 T0 做法（真实美术贴图驱动） |
|---|---|---|
| **血条 / 属性条 / 进度条** | `UiKit.CreatePill` / `RoundedPanel` / `Graphics.drawRoundedRect` 纯色条叠纯色条 | 真实 sculpted 凹槽底框贴图（如 `t0_stat_bar_trough.png`、`bar_charge_frame.png`）+ 晶透光泽渐变填充贴图（`t0_stat_bar_{hp,atk,rcv}.png`、`bar_fill_crystal.png`），配合 `Image.Type.Sliced` 或同心遮罩裁剪防拉变形 |
| **顶部场景横幅 / 牌匾** | 细长纯色暗条、拉伸过细的旧牌匾、程序圆角条 | 专属手绘雕花横幅牌匾（如 `t0_header_plaque_jade.png`，含云纹金边/祥云翼耳），居中饱满呈现 |
| **角色 / 灵宠英雄名牌** | 普通方框直接充当名牌 + 背后塞丑陋黑底椭圆胶囊托星星 | 专属尖角六边/雕花鎏金名牌贴图（如 `t0_hero_name_plaque.png`），5 枚立体金星**无底托直接轻悬于名牌上金边**，大字清晰高对比 |
| **卡内次级按钮 / 状态钮** | `CreatePill` 扁平胶囊充当「升级详情」「完整档案」「上阵/下阵」 | 专属立体浮雕 9-Slice 微型雕金/翡翠钮贴图（如 `t0_mini_btn_gold.png`、`t0_mini_btn_jade.png`） |
| **技能圆框与分隔线** | 代码画细白圆圈 + 代码画 1px 纯色横线 | 真实手绘雕花圆环框（如 `t0_skin_ring_active.png`）+ 菱形金饰分隔线贴图（如 `tooltip_divider_gold.png`） |
| **品级大徽章（UR/SSR/SR/R）** | 廉价小盾牌 / 纯色字标 | 专属 3D 浮雕翼纹珠宝大徽章（如 `t0_rarity_crest_{ur,ssr,sr,r}.png`），经 `birefnet-general` 零白边精抠，主角页宽 `≥ 152px` |

> **唯一允许程序几何的白名单**：① `alpha = 0` 透明点击热区；② 全屏弹窗半透暗场遮罩；③ 柔和径向背光晕与脚底高斯阴影。

---

## 2. 9-Slice 卷轴 / 雕花外框「净留白分层」数学公式

很多界面显得「廉价、粘连、没层次」，根因是内层卡片的 padding 小于外框可见边框宽，导致内卡直接骑在外层边框上。

1. **先实测原图外框像素厚度**：在入库时用 Python 扫描 9-Slice PNG 中心十字线，测出外框雕刻木轴/玉边结束、内部宣纸/底板开始的真实像素偏移 `railPx`（例如 `t0_scroll_jade_frame.png` 实测左右玉边宽 `61px`，上下玉轴厚 `55px / 48px`）。
2. **强制内边距公式**：
   - `innerPadX >= railPx_rendered + 28px`（保证左右可见 **28–36px 净宣纸留白**，完整露出卷轴四角云纹，彻底分离外框与内卡）；
   - `innerPadTop >= topRoller_rendered + 24px`、`innerPadBottom >= botRoller_rendered + 24px`；
   - 外框总宽优先占屏宽 `96%–99%`（如 `1080px` 屏下卷轴宽 `1056–1068px`），确保留出充裕净纸边距后内卡依然宽敞大气。
3. **强制 Z 轴投影分层**：每张浮于宣纸底面上的属性牌、技能卡、底部主钮必须挂柔和暖色调投影（`offset (0, -5~-6)`，透明度 `0.30–0.42`），一眼立现三层纵深。

---

## 3. 圆形石台 / 莲台「脚底居中站位」法则

1. **绝不把脚底贴在名牌上沿**：圆盘/莲台透视视角下，台面正中心位于台面前沿上方约 `65–95px`（视背景图而定）。
2. **按实测不透明脚底对齐盘心**：通过 `LivingRigCatalog` 读取每只角色的 `vMin / vMax`，把**真实不透明脚底**精准落于圆形法阵/莲台内环正中央（如 `petFootBaseY ≈ 225–240f`），使脚前清晰露出整圈发光符文与石台前沿，并配贴地柔影，彻底消灭「要掉下台子」的失衡感。

---

## 4. 交付前 5 项一票否决自检清单

1. [ ] 检索本轮修改页面源码，确认**零** `CreatePill` / `CreateRoundedPanel` / `drawRoundedRect` 用于血条、进度条、按钮、牌匾或星级底托。
2. [ ] 确认卷轴/外框与最外侧内卡之间存在肉眼清晰可见的 `≥ 24px` 净留白，零边缘粘连重叠。
3. [ ] 确认主角脚底稳站石台/莲台视觉中心，脚前留出完整台面透视前沿。
4. [ ] 确认全部新美术贴图均经 `birefnet-general` 抠图并在**深灰 + 浅宣纸双底板**目检零白边。
5. [ ] 实机双分辨率（`9:16` + `19.5:9`）截图与 T0 概念稿并排复核，肉眼观感达到同级水准后方准发版。
