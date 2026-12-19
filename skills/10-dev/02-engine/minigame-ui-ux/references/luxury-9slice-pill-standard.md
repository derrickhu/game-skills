# 工作室高定 9-Slice 雕金珐琅胶囊/铭牌标准（Luxury 9-Slice Ornamental Pill Standard）

> **案例边界**　雕金适合相应题材。素色或无框方案可用层级和留白来区分状态。 下文的绝对措辞只描述该案例的做法。采用前用 `game-art-direction` 核对项目样板和同状态整屏，不能当作跨项目门禁。

> **适用范围**：本案例采用的项目（Unity uGUI & PixiJS `NineSlicePlane` 通用），覆盖全部 HUD 胶囊、波次/增益铭牌、词条/品质/状态徽章、技能角标、活动角标与弹窗小标题铭牌。
> **生效日期**：2026-12-09（`minigame-ui-ux` v1.23，于 `code_2`《宋江别慌张》v1.2.0 实证沉淀）。

---

## 1. 审美铁律：全面禁绝「程序裸画平面胶囊」

**反模式红线（直接判定 P1 审美缺陷）**：
1. **严禁使用程序单色圆角矩形绘制可见胶囊/标签/徽章**：
   - Unity 中严禁再用 `Art.Pill`（`RoundRect(256, 126, 0)`）+ 单色填充来拼「波次条」「增益条」「词条标签」「稀有标签」「倒计时标签」「活动角标」或「弹窗按钮」；
   - PixiJS 中严禁再用裸 `Graphics.drawRoundedRect(...)` 充当可见胶囊或状态牌。
2. **严禁用平面胶囊冒充可点击行动钮（CTA）**：
   - 任何可交互的行动按钮（如奇遇三选一的「立即施计」、弹窗内「采用/前往/领取」按钮）必须使用**立体 3D 釉面按钮套件**（`Ui.Btn(...)` / `btn_*`），严禁套一层纯色扁平椭圆冒充按钮。
3. **精细分割细线与进度槽豁免**：
   - 仅高度 `<= 14px` 的极细分隔线、纯色进度填充条（如连击倒计时细条、血条内芯）允许使用 `Art.White` / `Art.HpBarRect`，避免把雕花端帽强压进极窄细线。

---

## 2. 工作室通用 6+1 语义雕金珐琅胶囊套件（`assets/pill_kit/`）

本技能直接内置一套可跨项目即拿即用的 **手绘雕金双倒角珐琅 9-Slice 胶囊套件**（经 `gemini-3.1-flash-image` 统一画风生成 + `birefnet-general` 无白边抠图 + `scripts/bake_pill_9slice.py` 数学对称与中段均质化烘焙）：

| 资产名 | 语义风格 | 推荐视觉用途 | 推荐文字配色 |
| :--- | :--- | :--- | :--- |
| **`pill_obsidian.png`** | 玄墨深靛珐琅 + 古铜鎏金双框 | 战斗顶栏波次/关卡信息、战力/数量底铭牌、深色信息提示条 | 暖白 `#F8FAFC` / 亮金 `#FFE066` + 深墨描边 |
| **`pill_gold.png`** | 琥珀鎏金珐琅 + 香槟金雕花端帽 | 满星/稀有/VIP/保底吉运满/精选高亮标签、重要称号牌 | 深琥珀 `#4A2604` 或白字配深棕描边 `#5A2E06` |
| **`pill_crimson.png`** | 朱砂赤红珐琅 + 古金如意云纹帽 | 狂暴警示、限时特惠、大招/奥义/红品角标、`满仓`/`高危`提示 | 纯白 `#FFFFFF` + 深赤描边 `#561012` |
| **`pill_jade.png`** | 青瓷翡翠珐琅 + 古金雕花端帽 | 关卡增益 Buff（如`射手伤害+35%`）、免费福利、新功能标、正向状态 | 纯白 `#FFFFFF` + 深翠描边 `#0E3C24` |
| **`pill_azure.png`** | 霁蓝官窑珐琅 + 古金雕花端帽 | 职业/策略分类标、普通/原词条对比、系统说明标签 | 纯白 `#FFFFFF` + 深蓝描边 `#0F2D4A` |
| **`pill_ivory.png`** | 温润象牙瓷珐琅 + 暖铜细金边 | 亮色/米白弹窗内次级标题条、轻量数值栏、说明底条 | 深靛墨 `#243B53` / 深褐 `#4A3420` |
| **`pill_neutral.png`** | 雕塑银白浮雕底（可安全染色） | 仅作存量遗留染色接口的兜底贴图，确保历史代码绝不回退为平面死色块 | 视染色面明暗自适应 |

### 技术规格（双引擎通用）

- **贴图尺寸**：`256 × 64 px` RGBA（上下留 `1px` 抗锯齿保护边，零白边、零毛刺，全套 7 张仅约 `~70 KB`）。
- **9-Slice 切边**：
  - Unity：`border = new Vector4(48, 0, 48, 0)`（左 `48px` / 右 `48px` 完整保护圆角金属倒角与如意云纹雕花端帽；中段 `160px` 为数学均质纵向渐变，任意拉伸至 `900px` 零接缝）；
  - PixiJS：`new PIXI.NineSlicePlane(tex, 48, 0, 48, 0)`。
- **关键防变形法则（高度等比缩放）**：
  - 渲染任意高度 `h`（如 `32px` 小角标、`48px` HUD 铭牌、`64px` 弹窗标题牌）时，必须按 **`scale = h / 64f`** 同步缩放端帽（Unity 设置 `img.pixelsPerUnitMultiplier = 64f / h`；PixiJS 设置 `plane.width = w / scale; plane.height = 64; plane.scale.set(scale)`）。
  - **最窄宽度约束**：当宽 `w < h * 2.1f` 时端帽将贴合为紧凑雕花圆章，视觉仍保持 100% 饱满无挤尖。

---

## 3. 工程接入标准（Unity uGUI & PixiJS）

### Unity uGUI 标准封装示例（推荐全项目统一提供 `Ui.Pill`）

```csharp
public enum PillStyle { Obsidian, Gold, Crimson, Jade, Azure, Ivory }

// 统一语义入口：自动按高度等比缩放 9-Slice 端帽，严禁手拼两层 RoundRect！
public static Image Pill(Transform parent, Vector2 size, Vector2 pos, PillStyle style, string name = "pill")
{
    string skin = style switch
    {
        PillStyle.Gold    => "pill_gold",
        PillStyle.Crimson => "pill_crimson",
        PillStyle.Jade    => "pill_jade",
        PillStyle.Azure   => "pill_azure",
        PillStyle.Ivory   => "pill_ivory",
        _                 => "pill_obsidian",
    };
    return Skin(parent, skin, size, pos, -1f, Color.white, name); // scale <= 0 自动按 size.y / 64f 适配
}
```

### 题材定制重烘焙流程（如科幻/二次元/甜品主题）

若某项目题材偏科幻霓虹、纯甜品奶油或暗黑哥特，可按题材用 `vertex-media`（`gemini-3.1-flash-image`）生成 6 行纯白底主题胶囊图集，再运行本技能确定性烘焙脚本一键输出无白边、100% 左右对称、中段零接缝拉伸的 7 件套 + 深色底板三宽度自检图：

```bash
/usr/bin/python3 "$DEV_SKILL_ROOT/skills/10-dev/02-engine/minigame-ui-ux/scripts/bake_pill_9slice.py" \
  --sheet /tmp/raw_theme_pill_sheet.png \
  --out <project>/Assets/Resources/Art/ui/ \
  --proof /tmp/pill_proof.png
```

---

## 4. 验收自检清单（QA Gate）

1. **零裸画胶囊**：全工程主界面、战斗 HUD、养成/洗炼/结算弹窗中，可见高度 `>= 24px` 的胶囊/铭牌/标签均已切换为高定 9-Slice 雕花珐琅贴图；行动按钮一律走 3D 釉面按钮而非平面椭圆。
2. **三宽度无接缝实测**：在深色底板检查 `140×36`、`290×48`、`560×64` 三种尺寸，确认零白边、端帽雕花无压扁、中段无竖向条纹接缝。
3. **文字高对比可读**：铭牌内文字上下左右均有呼吸边距，对比度清晰无裁切（`VerticalWrapMode.Overflow` 或高度留余量 `>= fontSize + 14px`）。
