# 业界顶级 2D 全身融合状态特效与全阵护壁标准（Whole-Body Status Shader & Full-Squad Sanctuary Standard）

> 实证回流自《灵宠消消塔》（`xiaochu2` v2.12.0）真机体验深度复盘（对标 *原神 / 第七史诗 Epic Seven / 阴阳师* 商业顶级 2D/2.5D 状态表现）：
> 彻底废止「在未变色的国风/厚涂角色原图上生硬贴 3 团卡通 🔥 贴纸、漫画冷汗 💧、青筋 💢 或黑边大箭头」的廉价做法；彻底根治「封闭椭圆护盾从左上/左下角把后排灵宠一刀割裂」的穿模硬伤。

---

## 一、核心审美铁律：为什么「贴纸式 Debuff」一定显得假？

| 维度 | 廉价贴纸做法（**强制拦截 P0**） | 商业顶级做法（**强制标准**） |
|---|---|---|
| **角色本体变化** | 角色本体像素 **0% 变化**，仿佛「贴了几张不干胶」在身旁 | **全身材质级 Shader 融合**：灼烧通体熔岩炽烤 + 炽橙轮廓焰边；破防躯干/盔甲蚀出脉动猩红 Voronoi 裂纹网；中毒紫绿毒雾浸染；眩晕失神压灰；增益通体流转金/属性战意轮廓光 |
| **外围火焰/光环材质** | 代码画 2D 扁平黑边矢量火苗或单色多边形 | **手绘光学体积层（前后夹层）**：背后叠热晕 + `FxUber` 流动手绘火环（`AlphaBlend` 亮底高饱和）+ 前景下身环卷火舌（不遮脸）+ 12 枚升腾炽热火星 + 4 缕暗灰热烟 |
| **物理姿态联动** | 眩晕/灼烧时角色仍精神抖擞做常态战斗呼吸 | **骨骼物理联动**：眩晕时躯干慢速醉酒摇晃（`±8°`）+ 垂首（`-10°`）+ 半闭眼；灼烧时高频细微热颤；狂暴时胸廓鼓胀前倾 |
| **群体护盾几何** | 居中封闭椭圆罩，左上/左下弧边直接切穿后排角色头脚 | **左锚定全阵天穹护壁（`_SanctuaryMode=1`）**：左端锚定在左屏外，纵向 `0.74` 系数 + `pow 2.8` 超椭圆弧面，数学保证全部前/后排角色 4 角 `r < 0.84`（**0% 割裂**） |

---

## 二、全身材质融合 4 层架构（WebGL GLSL ES 1.0 安全，零额外贴图绑定）

所有多部件骨骼（多部件共享同一 `_actorMat` 实例）与单图角色统一挂载升级版角色着色器（如 `PetTower/SpriteBend`），常态 `anyStatus <= 0.005` 零额外纹理采样开销，激活状态时严格分 **两阶段（Phase A 基底浸染 → Phase B 高亮自发光）** 渲染，确保 `灼烧 + 破防 + 眩晕` 多重叠加时每种状态仍清晰可辨：

### 2.1 着色器 8 向内轮廓检测（顺滑发光轮廓核心）

```glsl
float anyStatus = _BurnAmt + _DefBreakAmt + _PoisonAmt + _StunAmt + _RageAmt + _BuffAmt;
if (anyStatus > 0.005)
{
    float2 stepUv = max(_MainTex_TexelSize.xy * 6.0, float2(0.013, 0.013));
    // 4 正向 + 4 斜向采样最小 Alpha，消除四角锯齿，产出紧贴角色描边内侧的高亮轮廓掩码
    float minNbr = min(
        min(min(tex2D(_MainTex, saturate(uv + float2(-stepUv.x, 0))).a,
                tex2D(_MainTex, saturate(uv + float2( stepUv.x, 0))).a),
            min(tex2D(_MainTex, saturate(uv + float2(0,  stepUv.y))).a,
                tex2D(_MainTex, saturate(uv + float2(0, -stepUv.y))).a)),
        min(min(tex2D(_MainTex, saturate(uv + float2(-stepUv.x*0.72,  stepUv.y*0.72))).a,
                tex2D(_MainTex, saturate(uv + float2( stepUv.x*0.72,  stepUv.y*0.72))).a),
            min(tex2D(_MainTex, saturate(uv + float2(-stepUv.x*0.72, -stepUv.y*0.72))).a,
                tex2D(_MainTex, saturate(uv + float2( stepUv.x*0.72, -stepUv.y*0.72))).a)));
    float innerRim = smoothstep(0.90, 0.10, minNbr) * smoothstep(0.16, 0.55, tex.a);
    ...
}
```

### 2.2 六大全身状态配方表

| 状态 | Phase A 本体材质基底 | Phase B 高亮自发光与轮廓 | 外围光学体积层（前/后/地） | 物理骨骼联动 |
|---|---|---|---|---|
| **灼烧 (`_BurnAmt`)** | 2 阶向上流动 `fbm2` 噪点 + 自脚向肩递增高温梯度，将原画按明度重映射至焦红-炽橙（保留墨线与体积） | 炽橙→明黄烈焰内轮廓（`innerRim * (1.05 + 0.55*flameN)`）+ 闪烁滚烫火星热点 | **背**：热晕 + `FxUber` 流动手绘火环（`AlphaBlend`）<br>**前**：下身环卷小火环（不糊脸）+ 12 枚升腾炽热火星 + 4 缕暗灰热烟 | 根骨骼高频热颤（`sin(t*42)*1.5px`） |
| **破防 (`_DefBreakAmt`)** | 躯干轻度泛暗红脆弱色调（`rgb * (1.14, 0.74, 0.70)`） | 锐利 Voronoi 脊纹裂痕网 `crackField` 直接蚀刻于盔甲/武器 + 脉动猩红脆弱轮廓 | **地**：手绘 2.5D 透视裂阵（`fx_aaa_earth_crack` `preserveAspect=true` 染猩红）<br>**前**：6 枚下坠赤红碎甲光屑 | — |
| **眩晕 (`_StunAmt`)** | 本体 34% 褪色失神压灰 | —（保持克制，突出头顶星环） | **前（头顶）**：细金透视椭圆轨（`ThinRingSprite`）+ 3 枚 `Additive` 四芒星芒 3D 景深公转 | 躯干慢速醉晃（`±8.5°`）+ 垂首（`-10°`）+ 半闭眼 |
| **中毒 (`_PoisonAmt`)** | 向上翻涌紫绿毒雾浸染 | 荧光毒绿腐蚀轮廓脉动 | **前**：6 缕柔和上升紫/绿毒雾微粒 | — |
| **狂暴/蓄力 (`_RageAmt`)** | 躯干暗红过载充血 | 血红沸腾脉络 + 高亮猩红轮廓焰 | **地**：脉动猩红怒域<br>**前**：6 枚上升赤红过载斗气火星 | 胸廓高频鼓胀呼吸（`+3.2%`） |
| **增益战意 (`_BuffAmt`)** | 保持角色原画鲜艳纯净 | 向上扫掠的流动战意高光幕 + 锐亮暖金（全队）或精准属性色（单属性匹配宠）轮廓光 | **地**：柔和暖金光池<br>**前**：10 缕纤细 `Additive` 升腾战意光丝 + 武器侧四芒星微闪 | — |

> **关键防坑**：给角色加了 `_Flash` / `_BurnAmt` 等属性后，务必核对 C# `Shader.PropertyToID(...)` 与 Shader `Properties` 块中属性名 **100% 逐字符一致**（如 `_Flash` 切勿误写为 `_FlashAmt` 导致静默失效！）。

---

## 三、全阵左锚定天穹护壁结界（0% 割裂前/后排全员标准）

当左方阵型为多排站位（如「前 2 后 3」5 宠）且后排紧贴左屏沿时，**严禁使用居中封闭椭圆护盾**（椭圆左上与左下收角必定把后排角色拦腰或削耳割裂）。

### 3.1 数学零割裂公式（`_SanctuaryMode = 1`）

1. **布局锚定**：
   - Rect 左边线 `leftX = -8px`（锚定于左屏外），`pivot = (0f, 0.5f)`（释放展开动画与呼吸脉动时左边缘锁死屏沿、弧壁自左向右雄浑撑开）；
   - 右侧迎敌弧壁 `rightWallX = Clamp(maxFrontUnitRightX + 86px, 368, 396)`（给前排先锋留足 `≥80px` 净空，同时与右侧敌人保留 `>110px` 决斗走廊）；
   - 上下对齐战区安全边界 `[SpriteZoneTop - 2, ArenaBottom + 2]`（绝不压顶栏血条与底部英雄血条）。
2. **超椭圆饱满曲率**：
   ```glsl
   // 纵向乘 0.74 + 超椭圆指数 2.8：确保左上/左下后排角色头脚 100% 落在 r < 0.82 极净内部，
   // 右侧迎敌弧壁自顶部优雅下弯、中段饱满迎敌、底部柔锚入地坪，上下边缘 6% 柔渐隐无硬切边！
   p = float2(IN.uv.x, (IN.uv.y * 2.0 - 1.0) * 0.74);
   float pxPos = max(0.0, p.x);
   r = pow(pow(pxPos, 2.8) + pow(abs(p.y), 2.8) + 0.00001, 1.0 / 2.8);
   float vFade = smoothstep(0.0, 0.06, IN.uv.y) * smoothstep(1.0, 0.94, IN.uv.y);
   ```
3. **L3 环绕晶体巡游纪律**：
   - 3 枚玄冰灵晶改沿**右侧迎敌弧面光壁**上下 3D 深度巡游（`wallCurveX = rightWallX - 10 - |ny|^2.4 * 52 + zDepth * 14`），绝不横穿遮挡后排/前排灵宠面孔！
4. **物理命中闭环**：
   - 怪物攻击直接瞄准 `TeamShieldImpactPos = (rightWallX - 10, centerY + 6)`，命中爆发定向六角冲击波涟漪与「盾挡 -N」，全额吸收时罩内 5 宠 0 受击红闪，击破时 8 枚碎晶沿弧面迎敌壁向右炸飞。
