# 2D AAA 特效提示词、着色器与编排参考手册

本手册沉淀经过《灵宠消消塔》（`xiaochu2` v2.0.5，5 大属性 20 张手绘光学特效实机上线）验证的完整制作参数，适用于国风仙侠、二次元、Q 版奇幻等各类 2D/2.5D 回合制、塔防、消除、卡牌战斗场景。

---

## 1. 纯黑底布 2×2 手绘特效母图提示词模板

### 1.1 通用结构公式

```text
2D high-craft anime / hand-painted game VFX sprite sheet arranged cleanly in a 2x2 grid on a PURE PITCH BLACK (#000000) background.
Top-left: <主体弹体/剑气，明确水平向右朝向、弧度与尾焰>.
Top-right: <命中星芒爆裂，明确白金高亮中心+高饱和外焰+飞溅火花/碎片>.
Bottom-left: <副形态攻击/连击光束/地面冲击波>.
Bottom-right: <脚下法阵/蓄力光环/漩涡/地裂残痕，俯视椭圆或正圆>.
Art style: crisp painterly hand-drawn anime combat VFX (Genshin / Onmyoji / Arknights quality), razor-sharp dynamic brushstrokes, blazing white-gold luminous cores with ultra-saturated <主色系> edges.
Strict layout rules: generous pure black #000000 empty margin separating all 4 effects, NO effect touches edges or overlaps neighbors, NO grid lines, NO borders, NO text, NO labels, NO characters.
```

### 1.2 五行/主流属性实证配方

| 属性 | Top-Left（普攻弹体） | Top-Right（命中星芒） | Bottom-Left（强化/大招） | Bottom-Right（法阵/残痕） |
|---|---|---|---|---|
| **金 / 雷（Metal）** | 弧形白金剑气月牙斩 + 鎏金电丝 | 炽白金十字 X 型斩裂星芒 + 金星迸射 | 锯齿状黄金神雷闪电链 | 八卦剑纹金色起手法阵 |
| **木 / 毒（Wood）** | 翡翠灵木羽箭 + 翠绿灵气尾翼 | 碧绿花叶能量爆发 + 灵叶飞舞 | 螺旋翠绿藤蔓风刃弧斩 | 盛放翡翠碧莲灵阵 |
| **水 / 冰（Water）** | 棱面寒冰长矛 + 青白冰雾尾迹 | 六角冰晶星芒炸裂 + 冰屑四溅 | 高压青蓝寒冰水龙吐息射线 | 水纹冰霜太极阵环 |
| **火 / 炎（Fire）** | 凤凰火球彗星 + 炽橙朱红龙卷尾焰 | 八芒烈焰冲击星爆 + 炭火火星 | 烈焰弧形炎斩波 | 旋转朱雀烈焰火涡 |
| **土 / 岩（Earth）** | 破土而出琉璃琥珀晶石柱 | 琥珀金岩爆冲击 + 碎石飞溅 | 翻涌金岩地裂冲击浪 | 发光琥珀符文龟裂地痕 |

---

## 2. 光学去黑反预乘数学原理

为何**绝不能直接用 `Blend One One`（纯加法）或 `rembg` 扣特效图**？
1. **`rembg` 问题**：人物语义分割网络把半透明尾焰、烟雾、细电丝当背景切掉，产生硬切锯齿。
2. **纯 Additive 问题**：在亮度 `L > 0.55` 的日光石板/草地/雪地上，`dst + src` 直接钳位到 `(1, 1, 1)` 纯白，火焰失去朱红色、冰晶失去深蓝轮廓、整体像蒙了一层雾。
3. **黑底普通 Alpha 问题**：只设 `alpha = max(R,G,B)` 却不还原 RGB，像素存的是预乘黑底色 `c_out = c_true * alpha`，叠到亮地板上会在光晕边缘出现一圈脏黑边。

**正确光学反预乘公式**：
```python
clean = np.clip((rgb - black_floor) / (1.0 - black_floor), 0.0, 1.0)  # black_floor = 0.036
cmax  = np.max(clean, axis=2)
alpha = np.where(cmax < 0.012, 0.0, np.clip((cmax ** alpha_gamma) * solid_boost, 0.0, 1.0))
denom = np.maximum(cmax, 0.16)[..., None]
unpremul = np.clip(clean / denom, 0.0, 1.0)
hi = np.clip((cmax - 0.65) / 0.35, 0.0, 1.0)[..., None]
rgb_final = unpremul * (1.0 - hi * 0.5) + clean * (hi * 0.5)
```
- **实心硬质件**（冰矛、石柱、灵箭、莲花）：`alpha_gamma = 0.72`，`solid_boost = 1.32`
- **气态光效件**（火焰、剑气、闪电、光环）：`alpha_gamma = 0.80`，`solid_boost = 1.20`

---

## 2.1 纯白单色运行时染色 VFX 零黑边提取法（跨色系高复用首选）

当一款游戏有数十种棋子颜色、多色服装或多种技能主题色，需要在运行时通过 `Image.color` / `Sprite.tint` 复用同一套光学特效（光柱、八角星芒、彗星拖尾、Q 版云环）时，**不要为每种颜色各生成一套母图**，直接走「纯黑底 `#000000` + 纯白单色光效母图 → 强制纯白 RGB 光学提取」：

```python
# 1. 扣除更高 JPEG 暗底噪底（纯白单色光晕对 0.04~0.055 的 JPEG 暗块极其敏感）
clean = np.clip((rgb - 0.055) / (1.0 - 0.055), 0.0, 1.0)
cmax  = np.max(clean, axis=2)
# 2. 光学通透曲线（光柱/星芒 gamma=0.76, boost=1.26；云环 gamma=0.72, boost=1.32）
alpha = np.where(cmax < 0.015, 0.0, np.clip((cmax ** gamma) * boost, 0.0, 1.0))
# 3. 核心：输出 RGB 强制锁定为纯白 (1.0, 1.0, 1.0)，绝不保留灰暗边像素！
rgb_out = np.ones_like(rgb)
```

- **实证效果**：由于外沿半透明像素的 RGB 是绝对纯白而非暗灰，在法式正蓝、浅紫蓝或暖奶油等任意中/高明度底板上叠加 `Image.color` 染色，都能达到 **0.00% 外围灰黑杂边**，同时大幅节省图集与包体。

---

## 3. Unity uGUI / PixiJS 亮底双通渲染配方

### 3.1 Unity uGUI 双通节点（零额外 Shader 依赖即可出大片感）
- **Core Image**：使用默认 `UI/Default`（Standard AlphaBlend），挂反预乘 `fx_aaa_*.png`，`color = Color.white`，100% 还原手绘高饱和色与清晰笔触；
- **Glow Overlay Image**：子节点缩放 `1.18–1.28`，挂共享 `Additive` 材质（`Blend SrcAlpha One`），`color = new Color(r, g, b, 0.34f)`，提供亮芯呼吸溢出；
- **Afterimage Ghosts**：沿飞行路径每 `0.06s` 生成 1 枚衰减残影（`Additive`, `alpha 0.45 → 0`, `scale 0.88 → 0.45`, 寿命 `0.18s`），视觉流畅度立提一档。

### 3.2 自定义流光 Uber 着色器（`FxUber.shader`）核心特性
- 叠加 `fx_noise_tile.png`（`WrapMode.Repeat`），按 `_FlowSpeed` 流动 UV，对主贴图做溶解侵蚀（`_Dissolve`）与色相提亮（`_GlowIntensity`）；
- 支持 `_FlipbookGrid`（如 `4x4 = 16` 帧）时间步进播翻页爆裂序列帧；
- **WebGL 保活铁律**：在构建脚本中把所有运行时 `Shader.Find(...)` 引用的 Shader 写入 `ProjectSettings/GraphicsSettings.asset` 的 `m_AlwaysIncludedShaders`！

### 3.3 PixiJS 对应实现
- 主弹体：`Sprite` + `blendMode = 'normal'`（读取反预乘透明 PNG）；
- 发光罩与残影：`Sprite` + `blendMode = 'add'` + `alpha = 0.35–0.50`；
- 禁止大量动态 `BlurFilter`（移动端 WebGL 掉帧元凶），统一用预先烘焙在手绘 PNG 内的软光边缘代替实时模糊滤镜。

### 3.4 Unity WebGL / 微信小游戏 UI Additive 着色器永不裁剪标准
- **高频坑点**：在 Editor 里用 `Shader.Find("Custom/UiAdditive")` 能跑通，导出微信小游戏 / WebGL 后 Shader 被 Unity 自动裁剪，导致所有高光特效退化为纯白方块或粉红块。
- **零失败落地标准**：
  1. 编写独立轻量 uGUI 叠加着色器（`Blend SrcAlpha One`、`ZWrite Off`、`Cull Off`，支持 `_Intensity` 亮度系数与 `UNITY_UI_CLIP_RECT` 遮罩裁切），放入 `Assets/<Game>/Resources/Shaders/UiAdditiveGlow.shader`；
  2. 在 `Assets/<Game>/Resources/Materials/UiAdditiveGlow.mat` 创建引用该着色器的 `.mat` 资产；
  3. 运行时统一通过 `Resources.Load<Material>("Materials/UiAdditiveGlow")` 单例缓存加载——只要 `.mat` 位于 `Resources/` 下，Unity 构建管线会自动将其与依赖 Shader 打进所有 WebGL / 微信小游戏包，零配置遗漏风险；
  4. **亮/中明度棋盘双通组合**：底层用 `UI/Default`（`AlphaBlend`）渲染 `alpha 0.85–0.90` 锁定纯正饱和主题色，顶层叠 1 层缩放 `1.14–1.25×`、挂 `UiAdditiveGlow.mat`、染色为 `Color.Lerp(themeColor, Color.white, 0.50f)` 的白热高光芯（对深黑/象牙白等低饱和主体自动映射香槟暖金 `#FFD852`）。

---

## 4. 流畅可读攻速参数矩阵（以 750×1334 逻辑画布、敌我走廊 ≥ 220px 为基准）

| 参数 | 过快（反面教材） | 流畅可读推荐值 | 说明 |
|---|---|---|---|
| 角色前摇蓄力 (`Windup`) | `0.06–0.10s` | **`0.18–0.24s`** | 搭配起手法阵旋缩与身体后仰蓄势 |
| 普攻弹道飞行 (`Flight`) | `0.15–0.22s` | **`0.38–0.44s`** | 略带弧线 + 2–3 枚残影 + 沿途火星 |
| 命中星芒展开 (`Impact`) | `0.18–0.24s` | **`0.36–0.48s`** | 0.06s 瞬膨爆发 + 0.36s 舒展消散 |
| 大招特写/多段演出 (`Ultimate`) | `0.35–0.50s` | **`0.65–0.95s`** | 前摇法阵 + 专属大件（如 0.68s 冰龙射线 / 7 箭雨 / 5 地刺拔起） |
| 多角色连击错峰 (`Stagger`) | `0.25–0.38s` | **`0.55–0.65s`** | 错峰形成节奏交响，互不遮挡 |
| 整轮等待保护 (`waitGuard`) | `2.0s`（会截断！） | **`≥ (N-1)*Stagger + 2.5s`** | 5 宠连击至少设 `6.0s` |
