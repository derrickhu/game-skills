# 商业级竖屏小游戏 UI 精修、防变形与 TMP 中文字体规范

沉淀自 `mori-rosa` 竖屏商业化 UI 改造与多轮真机/MCP 截图排错经验，重点解决「字偏移、蚂蚁字、文字重叠、代码框丑、进度条畸形、微信端文字变粉块/缺字」等高频通病。

---

## 1. 画布适配与全局 Design Token（消灭随手填像素）

- **竖屏 `CanvasScaler` 铁律**：以 `750×1334`（或 `720×1280`）为基准时，采用 **`matchWidthOrHeight = 0f`（Width-First）**。设为 `0.5` 在 `9:19.5` 全面屏上会导致横向被挤压、按钮变窄、文字换行重叠。
- **集中式 Design Token 常量**（单类统一维护，禁止业务脚本散写魔法数字）：
  - 全游戏最小字号下限 **`≥ 18px`**（彻底消灭 `11~15px` 蚂蚁字）；正文 `22px`、主按钮 `26px`、弹窗标题 `30px`、主视觉标题 `36px`。
  - 手机拇指最小触控热区 **`≥ 88×88px`**（750 基准），主行动按钮高度 **`≥ 78px`**，屏幕左右安全留白 **`≥ 24px`**，卡片间距 **`≥ 16px`**。
- **下半屏轻抽屉优先于全屏硬弹窗**：建造总览、工坊队列、农牧操作、居民订单优先做成**下半屏滑出轻抽屉**（上半屏保留 45%~55% 营地实时视野），既减压又不打断经营在场感。
- **列表手感**：全仓 `ScrollRect` 统一 `MovementType.Elastic`（`elasticity ≈ 0.12`），弃用生硬撞墙的 `Clamped`。

---

## 2. 视觉质感与常见丑态排查清单

| 高频丑态现象 | 常见根因 | 确定性修法 |
|---|---|---|
| **按钮/面板框发灰发塑料** | 运行时 CPU 拼接简单圆角矩形或纯色渐变 | 用少量手绘 9-Slice UI 套件（主壳、内衬卡、5 色按钮、切角品质卡、石板托盘）统一替换，在 `AssetPostprocessor` 写死精准 `spriteBorder` |
| **进度条变成菱形/两头尖/怪异形状** | 把带大圆角或斜角装饰的 9-Slice 精灵直接按比例缩放 `localScale.x` 或给过窄的 `Sliced` 矩形赋极小宽 | ① 使用规范平直胶囊填充图 + `Image.Type.Filled (Horizontal)` 或父级 `RectMask2D` 裁剪；② 若用 `Sliced`，填充满槽最小宽度不得小于 `border.left + border.right` |
| **文字垂直偏上/偏下不居中** | TMP 字体本身基线偏移，或代码硬编码了 `anchoredPosition.y`、混用了不同 `alignment` | 统一使用 `TextAlignmentOptions.Center`，通过内边距 `padding` 控留白而非硬偏移坐标；检查是否开启了多余 `margin` |
| **标题与副标题/提示条互相遮挡** | 艺术字横幅图片自带大透明留白，或状态条横向未做自适应换行/限宽 | 艺术字/徽章严格裁紧透明边；同区最多 2 层信息，副标题放入独立纵向 `VerticalLayoutGroup` 槽位，绝不和主标题共锚点硬叠 |
| **战斗伤害飘字糊成一团黑** | 同帧多段伤害在同一世界坐标直接生成 | 按屏幕 X 分桶做扇形防重叠偏移 + 暴击弹跳缩放 + 粗描边材质 |
| **弹窗下方误触发营地点击** | 未维护全局模态互斥锁或底层世界监听未检查指针在 UI 上 | 维护单一 `modalBlocked` 状态锁，任意弹窗/战斗态开启时挂起营地世界射线与拖拽 |

---

## 3. Unity / 团结 TextMeshPro（TMP）中文字体子集烘焙避坑

Legacy `UI.Text` + `AddComponent<Outline>()` 在竖屏高清机上极易发虚且 5 倍顶点数拖慢渲染；迁移至 `TextMeshProUGUI` 时必须守住三条红线：

1. **按工程全文案自动抽字烘焙静态/动态混合 SDF**：
   - 使用 `fontTools` 从免费商用开源母版（如 `NotoSansSC[wght].ttf` 实例化 `wght=800` ExtraBold）扫描全工程 C# / JSON / 配置表提取不重复字符 + 常用标点/数字/高频汉字，生成轻量子集 TTF（通常仅 100~300 KB），再烘焙为 `TMP_FontAsset`（如 `1024×1024` SDF 图集）。
   - 预置两套共享材质：**粗描边 + 轻投影材质**（深底白字、按钮、飘字）与 **纯锐利无描边材质**（浅底深字正文），全仓共享材质以保合批。
2. **重切 TTF 后必须先 `UnloadAllFontFaces()`（极隐蔽坑）**：
   - 往工程新增文案后重新生成子集 TTF 并在同一 Editor 会话内重烘 `TMP_FontAsset` 时，Unity 底层 `FontEngine` 会持有旧 TTF 的内存句柄缓存，导致新加的字烘出来全是乱码或方块！
   - 烘焙脚本入口第一行必须先调用：
     ```csharp
     UnityEngine.TextCore.LowLevel.FontEngine.UnloadAllFontFaces();
     AssetDatabase.ImportAsset(ttfAssetPath, ImportAssetOptions.ForceUpdate);
     ```
3. **强制把 TMP Shader 写入 `AlwaysIncludedShaders`（微信防粉块铁律）**：
   - 若场景里没有静态摆放的 TMP 文本（纯代码动态创建 UI 时尤为常见），微信 WebGL 打包会自动裁剪 `TextMeshPro/Mobile/Distance Field`，导致真机所有文字变粉色方块或彻底消失。
   - 必须在烘焙或打包前通过 Editor 脚本将 `TextMeshPro/Mobile/Distance Field` 注册进 `ProjectSettings/GraphicsSettings.asset` 的 `m_AlwaysIncludedShaders` 并做自动核验。
