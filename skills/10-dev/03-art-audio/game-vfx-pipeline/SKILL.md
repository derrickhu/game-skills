---
name: game-vfx-pipeline
description: >-
  Industry-top 2D game VFX production, shader compositing, and battle choreography
  pipeline for Unity/Tuanjie and PixiJS minigames. Covers pure #000000 black-canvas
  2x2 painterly VFX sheet generation, zero-halo optical luminance-alpha un-premultiply
  extraction, bright-arena dual-pass AlphaBlend + AdditiveGlow rendering, 5-layer
  attack/skill choreography, readable combat pacing, and WebGL shader retention.
  Use when designing or upgrading normal attack VFX, skill ultimates, slashes,
  projectiles, starburst impacts, ground seals, or fixing washed-out/plastic/muddy
  procedural VFX on bright battle arenas.
---

# 业界顶级 2D 战斗与技能特效管线（Game VFX Pipeline）

用于彻底告别「程序画简陋几何多边形」「纯 Additive 在亮底发白发虚」「黑底直接扣图带脏黑边」「攻速过快一闪而过看不清」四大 2D 小游戏特效通病，建立对标头部二次元/国风商业手游的 **2D 手绘光学特效资产 → 双通渲染 → 5 层打击编排 → 流畅可读攻速** 全链路标准。

> 分工边界：本 Skill 负责**视觉特效资产制作、去黑抠透、着色器/双通渲染与 5 层技能编排**；顿帧/震屏/受击闪白/缓动曲线配合 [`gameplay-feel-juice`](../../02-engine/gameplay-feel-juice/SKILL.md) 协同使用；短音效走 [`game-sfx-gen`](../game-sfx-gen/SKILL.md)。

---

## 1. 铁律：严禁用程序几何拼凑核心战斗特效

| 错误旧做法（禁止） | 商业顶级做法（强制） |
|---|---|
| 代码生成纯色椭圆/三角形/折线充当火球、剑气、冰矛 | **纯黑 `#000000` 底布 2×2 手绘/AI 特效表**（含笔触火焰、晶体棱面、水墨能量丝、星芒碎片）→ 光学反预乘提取零黑边透明 PNG |
| 全场景盲目套 `Blend One One`（纯叠加） | **亮底双通渲染（Dual-Pass）**：主层用反预乘 `AlphaBlend` 保 100% 色彩饱和度与暗色轮廓，辅层用 `Additive`（`0.28–0.55`）做核心流光与残影 |
| 普攻只飞 1 个小点 + 0.18s 瞬移 | **5 层打击结构 + 流畅可读节奏**：蓄力法阵起手 → `0.38–0.46s` 清晰飞行轨（主弹体 + 柔光罩 + 残影 + 火星）→ 顿帧闪白 → 手绘星芒爆裂 + 16 帧翻页/流动噪点着色器 → 地面余韵 |
| 只看黑底预览图验收 | **亮日光地面实底抽检**：必须把提取后的透明 PNG 直接贴到项目最亮的战斗地板截图上，人工目检 0% 黑边、0% 发灰、锐利高饱和 |

### 1.1 全技能 / 全模块制作水平一致性红线（Production Parity Floor）

> 教训回流（实证自《刷宝大侠》真机体验评审）：前 2–3 个技能投入手绘 4 帧 Flipbook 与 5 层编排，后续技能却偷懒退化为单圈 `ShockWave` 或拉伸 `CircleSoft` 白点，会被玩家一眼识破并直接拉低整款游戏的商业品质观感。

1. **100% 技能覆盖，零敷衍尾项**：项目中全部主动技能、大招与首领核心技必须采用**同一制作等级**——每一项都须配备独立手绘光学 VFX 套组（起手法阵/聚气 + 主弹体/结界 + 命中爆裂 + 地面余韵）与 5 层双通编排，**严禁前几个精致、后几个退化为程序圆点或纯色几何**。
2. **自动化全覆盖验帧**：技能动作/特效验片脚本（如 `RunSkillStudy`）必须遍历 `0 .. Skills.Count - 1` 全部技能，禁止硬编码只验前 2–3 个技能。
3. **单元测试常驻资产门禁**：必须写入自动化单测断言每个主动技能所需的独立 `Fx/*.png` 资产存在且非占位空图，同时断言技能演出函数不含 `CircleSoft` / `WhiteRect` 等程序替代品。

### 1.2 护盾 / 结界 / 状态光环：5 层立体体积方法论（告别「假贴纸圆圈」）

> 通用方法论沉淀（详见 [`references/volumetric-shield-aura-methodology.md`](references/volumetric-shield-aura-methodology.md)）：严禁仅在角色前方叠 1 张半透 `Additive` 圆圈或单张静态图充当护盾——那在亮底战场上会瞬间发白发虚、毫无体积感。

任何游戏制作**角色护盾、Boss 霸体结界、能量力场或防御光环**，必须统一按 **5 层立体包裹栈** 落地（Unity 与 PixiJS 通用）：
1. **L0 脚底透视法阵**（角色脚下，`scaleY ≈ 0.34` 压扁自旋）：把护盾物理锚定在地面，拒绝浮空；
2. **L1 背后凹面内壳**（角色 `SortingGroup` 之前/背后）：超轻薄低亮内壁（Alpha ≤ `0.26`），建立前后包裹感而不发闷；
3. **L2 前球面菲涅尔主罩**（角色前方，`AlphaBlend` 替代纯叠加）：紧贴角色身形（`~1.35×` 身宽，严禁 `2.3×` 臃肿厚塑料大球），陡峭菲涅尔（`pow ≥ 3.2`）保中心极净通透（Alpha ≤ `0.02` 不糊脸）+ 外弧边缘若隐若现球面晶格 + 左上锐细玻璃高光新月 + 极细外轮廓边（亮日光战场清晰轻盈）；
4. **L3 真 3D 深度翻转绕体符/晶体**：2~3 枚饰物沿倾斜椭圆绕体公转，按 `zDepth = -sin(θ)` 实时翻转前后渲染层级与近大远小缩放；
5. **L4 3 态物理生命周期**：起手 `EaseOutBack` 从地面撑开 → 受击吸收时从迎敌侧向全罩扩散六角冲击涟漪 + 触点火花 → 破盾瞬间 8 向抛飞结界碎片与冲击波。

### 1.3 战场直觉化表现：血条加血涌升、全阵天穹护壁（0% 割裂）与全身材质融合 Debuff/Buff 标准

> **核心审美红线（v1.3.0 强制升级，详见 [`references/whole-body-status-vfx-standard.md`](references/whole-body-status-vfx-standard.md)）**：在国风/二次元/厚涂角色原画上，**严禁**使用扁平卡通矢量贴纸（如往未变色怪物身上硬贴 3 团 emoji 火苗 🔥、黑边漫画冷汗 💧、青筋 💢 或笨重黑边双箭头）充当 Debuff/Buff！必须达到《原神 / 第七史诗 / 阴阳师》级 **「全身像素级 Shader 材质融合 + 手绘光学体积层 + 物理骨骼姿态联动」** 商业水准。

当游戏拥有独立战场区（角色阵型 vs 怪物实体）时，治疗、护盾、增益与减益必须按「玩家视线落点 + 商业级材质融合」三项落地：

1. **加血必须落在血条上（HP-Bar-Centric Heal）**：
   - 心珠/回血技能的能量导流直飞**血条当前填充末端**（严禁在角色身上堆放巨型回血莲花或散乱光效遮挡角色）；
   - 血条内增设**亮翠涨血预告带**（回血瞬间先跳至新目标位，主绿血条在 `~0.36s` 内平滑追涨）+ **自左向右翡翠流光横扫** + 沿涨血段向上升腾的 4× 精雕翡翠 **`+` 圣光十字**与跳动绿字，让玩家肉眼直接看见血量在真实上涨。
2. **全阵护盾必须 0% 割裂全部前后排单位 + 怪物攻击打在迎敌弧壁**：
   - 多排阵型（如前 2 后 3）贴近左屏沿时，**严禁用居中封闭椭圆护盾**（左上/左下弧角会直接把后排角色割裂）；必须采用**左锚定全阵天穹护壁（`_SanctuaryMode=1`）**——左端 `pivot=(0,0.5)` 锚定左屏外，纵向 `0.74` 系数 + `pow 2.8` 超椭圆饱满弧面，数学保证全部前后排角色 4 角均落于 `r < 0.84` 极净内部（**0% 割裂、中心 `Alpha ≤ 0.015`**），L3 灵晶沿右侧迎敌弧壁上下巡游不挡脸；
   - 怪物攻击弹道物理击中护盾右侧迎敌外壁，爆出定向六角冲击波涟漪、格挡火花与「盾挡 -N」，全额吸收时罩内角色不红闪不受击，击破时 8 枚晶体沿弧面炸飞。
3. **全身 Shader 材质融合 + 手绘光学体积 Debuff/Buff（零卡通贴纸）**：
   - **灼烧**：怪物本体着色器（8 向内轮廓 + 2 阶向上流动 `fbm2` 熔岩噪点）**通体焦红炽烤 + 炽橙轮廓焰边 + 滚烫火星热点** + 物理高频热颤；外围前后双层手绘流动火环（`FxUber` `AlphaBlend` 亮底饱满、前景压低至腰腹不糊脸）+ 12 枚持续上升灼热火星 + 4 缕暗灰热烟。
   - **破防**：怪物本体着色器在盔甲与武器表面直接蚀出**脉动猩红 Voronoi 断裂裂纹网** + 脆弱猩红轮廓；脚底手绘 2.5D 猩红碎甲裂阵（`preserveAspect=true` 零拉伸）+ 6 枚剥落赤红碎甲光屑。
   - **眩晕**：怪物本体轻度失神压灰 + **物理骨骼醉酒摇晃（`±8.5°`）、垂首与半闭眼** + 头顶优雅 **3D 透视鎏金星光晕环**（`ThinRing` + 3 枚 `Additive` 四芒星芒景深公转）。
   - **狂暴/蓄力**：本体血红过载轮廓焰 + 胸廓鼓胀呼吸 + 脚底猩红怒域 + 6 枚升腾赤红斗气火星。
   - **我方增益/减益**：受增益灵宠本体直接浮现**流动暖金（全队）或精准匹配属性色（单属性强化）战意轮廓光与上扫高光幕** + 10 缕纤细 `Additive` 升腾光丝与武器侧四芒星闪；中毒直接驱动灵宠本体紫绿浸染 + 细腻毒雾微粒；封技落于单宠脚底紫环与紧凑符锁；禁疗落于血条碎心标。

---

## 2. 四步端到端生产流水线

### Step 1：纯黑底布 2×2 特效资产表生成（`vertex-media` / 手绘）

每个元素/职业按 **1 张 2×2 方格母图 = 4 件高复用核心件** 批量产出（详见 [`references/vfx-prompt-and-shader-bible.md`](references/vfx-prompt-and-shader-bible.md)）：
1. **左上（Projectile / Slash）**：主弹体或弧形剑气（水平/右倾朝向，尾焰完整不碰边界）
2. **右上（Impact Starburst）**：命中爆裂星芒（高对比白金芯 + 饱和色冲击波 + 飞溅火花/碎片）
3. **左下（Secondary / Beam / Wave）**：连击副弹、贯穿光束或滚动地面冲击波
4. **右下（Ground Seal / Vortex / Crack）**：蓄力起手法阵、大招漩涡或地裂残痕

**提示词四条红线**：
- 必须锁定 `pure pitch black #000000 background`（绝不用灰/白/棋盘格底）；
- 显式要求 `NO text, NO labels, NO grid lines, NO borders, NO characters, generous black margin around each of the 4 effects`；
- 强光核心（白金/炽白）+ 高饱和主色（朱砂/翠玉/靛蓝/琥珀）+ 清晰动漫笔触边缘，禁止雾蒙蒙全糊成一团。

### Step 2：光学去黑 + 安全反预乘提取（零黑边 PNG）

禁止使用 `rembg` 人物抠图模型抠火焰/光效（会把半透尾焰一刀切硬边）；必须走物理光学提取脚本：

```bash
/usr/bin/python3 "$DEV_SKILL_ROOT/skills/10-dev/03-art-audio/game-vfx-pipeline/scripts/extract_black_vfx.py" \
  --input raw_vfx_sheet.jpg \
  --output Assets/Resources/Art/images/fx \
  --names fx_fire_orb,fx_fire_burst,fx_fire_slash,fx_fire_vortex \
  --grid 2x2 \
  --solid-names fx_fire_orb \
  --max-dim 384 \
  --qa-bg Assets/ArtCdn/subpackages/pkg-scene/images/bg/battle_wood.jpg \
  --qa-out scratch/vfx_qa_sunlit.jpg
```

核心算法三步（详见脚本）：
1. **暗部噪底清除**：`clean = clip((rgb - 0.036) / (1 - 0.036), 0, 1)`，彻底消除 JPEG 暗部 1–9 灰斑；
2. **光学通道透明**：`cmax = max(R, G, B)`，`alpha = clip(cmax^gamma * solid_boost, 0, 1)`（实体冰晶/箭矢/石柱用 `gamma=0.72, boost=1.32`；纯火焰/电光用 `gamma=0.80, boost=1.20`）；
3. **边缘安全反预乘（消灭黑边灵魂）**：`unpremul = clip(clean / max(cmax, 0.16), 0, 1)`，高光区（`cmax > 0.65`）与原色混合保留炽白核，避免亮底叠出黑灰色脏圈；
4. **纯白单色运行时染色 VFX 零灰边变体**：若一套光学特效（光柱/星芒/拖尾/云环）需按棋子/服装主题色在运行时通过 `Image.color` 复用染色，母图画纯黑底纯白单色光效，扣除 `0.055` JPEG 噪底后**将所有有效像素输出 RGB 强制锁定为纯白 `(1, 1, 1)`**，在任意中/高明度底板上实测 **0.00% 灰黑杂边**。

### Step 3：亮底双通渲染与 Uber 着色器架构

在明亮日光地面（如青玉广场、金瓦殿堂、雪原）上，特效必须按 **双通道叠加**：
- **核心可读层（Core Layer）**：`Standard AlphaBlend`（UI Default）渲染反预乘 PNG，保证火焰朱红、翡翠绿、冰晶青在亮地上 100% 浓烈鲜明；
- **光晕流光层（Glow/Wake Layer）**：在同位置叠 1 层缩放 `1.18–1.28×`、Alpha `0.28–0.50` 的 `Additive`（或流光噪点 `FxUber.shader`），赋予商业大作的呼吸发光感与运动拖尾残影；**Unity WebGL / 微信小游戏 UI Additive 着色器与 `.mat` 必须置于 `Resources/Shaders/` 与 `Resources/Materials/` 下通过 `Resources.Load<Material>(...)` 加载，杜绝打包裁剪丢失 Shader 变白块/粉块**；
- **体积动态补强**：配合 `fx_noise_tile.png`（必须设为 `TextureWrapMode.Repeat`）UV 流动溶解 Shader（`PetTowerFxUber` / PixiJS 对应 Filter）及 4×4 翻页爆裂序列帧，让静态手绘星芒产生真实翻涌流动感。

### Step 4：5 层打击编排与流畅可读攻速参数

普攻与大招严禁「直来直去一帧瞬移」，必须拉开敌我中间决斗走廊并按 **5 层时序** 展开：

| 阶段 | 推荐时长 | 视觉层次 | 玩家感知 |
|---|---|---|---|
| **1. 起手蓄力（Cast Charge）** | `0.18–0.24s` | 角色后仰蓄势 + 脚下/胸前手绘法阵/光环旋缩 + 聚气火星 | 提前预告「谁要出手、什么属性」 |
| **2. 走廊飞行（Readable Flight）** | `0.38–0.46s`（横跨 ≥220px 决斗区） | 略微弧线缓出（`easeOutCubic`/`quad`）+ 核心弹体自旋/朝向切线 + 2–3 枚渐隐残影 + 沿途火星颗粒 | 肉眼清晰看全剑气/箭雨/火球破空轨迹 |
| **3. 命中顿帧（Impact Core）** | `0.04–0.07s` 闪白 + `0.34–0.46s` 展开 | 炽白十字闪星 + 手绘星芒爆裂（先快膨后缓散）+ 敌人受击后仰/闪白 + 精准同帧音效 | 拳拳到肉的爆发瞬间 |
| **4. 体积副爆（Volumetric Burst）** | `0.38–0.55s` | 16 帧翻页爆裂 / Shader 流动冲击环 / 专属二段效果（雷电链、毒藤旋风、地刺拔起） | 区分普攻与大招的规格落差 |
| **5. 地面余韵（Ground Residue）** | `0.45–0.65s` | 地裂纹/莲华阵/焦痕渐隐 + 上升余烬/花瓣/冰屑漂浮 | 收尾自然，不生硬截断 |

**多角色连击节奏基准**：
- 多宠/多单位依次出手间隔 `Stagger = 0.55–0.65s`（切忌 `< 0.35s` 糊成一团）；
- 同步核对主战斗协程的 `waitGuard` 超时上限，确保 `waitGuard >= (N - 1) * Stagger + SingleAttackDuration + 1.5s`，防止后排角色大招/连击未播完被强行截断！

---

## 3. 微信小游戏 / WebGL 必检红线

1. **Shader 防裁剪**：所有自定义特效 Shader（Additive、Flow-Noise Uber、SpriteBend）必须自动登记到 `GraphicsSettings.m_AlwaysIncludedShaders`（见导出脚本 `EnsureAlwaysIncludedShaders`），防止真机 WebGL 报粉块或隐形。
2. **平铺噪点图设置**：流动噪点纹理（`fx_noise_tile`）在 `ArtImporter` 中强制 `TextureWrapMode.Repeat` + 禁止降分辨率；手绘特效 PNG 保持 `ASTC 4×4 / quality 100`（遵循「美术质量优先」规则）。
3. **对象池零 GC**：残影、火星、爆裂节点复用轻量对象池或协程节点上限，连击齐射不爆 DrawCall、不触发微信小游戏 GC 卡顿。
4. **亮底验收必过**：新产出的每张特效 PNG 必须通过脚本生成「亮日光战斗地面拼贴 QA 图」并人工视觉检查，确认零黑边、零裁边切角、高饱和对比后再合入工程。
