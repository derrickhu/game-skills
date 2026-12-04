---
name: portrait-minigame-standard
description: Enforce the studio portrait mobile minigame viewport, camera, and UI adaptation standard (9:16 / 1080x1920) across Unity/Tuanjie and PixiJS projects. Use when creating a new portrait game, fixing hidden characters or clipped battlefields in widescreen editors (16:9 / 4K / iPad), configuring Camera.rect pillarboxing, building the centered Phone UI container, handling tall phone safe areas (20:9 / 21:9), or auditing multi-resolution portrait layout compliance.
---

# 手机竖屏小游戏标准（9:16 视口、相机与 UI 适配规范）

> 本规范沉淀自工作室线上实战项目（`code_3`、`code_2`、`code_4`），作为所有**竖屏手机小游戏**的强制工程底座。未来新增横屏项目时，将另建对称的 `landscape-minigame-standard`，两者严格分离、不混用。

## 核心设计契约（硬规则）

1. **统一逻辑基准**：竖屏设计画布固定为 **`1080 × 1920`（9:16，`DesignAspect = 0.5625`）**。
2. **禁止裸铺全屏 UI**：严禁直接把 HUD / 底部面板挂在全屏 `Canvas` 下并用 `matchWidthOrHeight = 0.5` 裸跑——在 Unity/团结默认 16:9 / 4K 编辑器或 iPad 宽屏下，底部固定高度面板会向上挤压超过 70% 屏幕，直接遮死战斗人物与舞台。
3. **相机与 UI 必须 1:1 联锁**：无论窗口是 4K 横屏、iPad 4:3、标准 9:16，还是 20:9 全面屏，**主相机视口与 UI `Phone` 容器必须严格重合**，世界坐标到屏幕飘字零偏移。
4. **水平视野永不裁切**：竖屏 2D/2.5D 战斗必须以**水平世界半宽**为锚点算正交尺寸（`orthographicSize = DesignWorldHalfWidth / actualAspect`），超长屏只能向上下延展天空与地面，绝不能把左右战场或主角裁出画面。

---

## 一、双形态适配矩阵

判定阈值：`TallScreen = (Screen.height / Mathf.Max(1f, Screen.width)) > (1920f / 1080f) + 0.02f`

| 屏幕形态 | 典型设备 / 窗口 | 主相机 `Camera.rect` | 正交相机 `orthographicSize` | `CanvasScaler` 与 `Phone` 容器 |
| :--- | :--- | :--- | :--- | :--- |
| **宽屏 / 桌面 / 编辑器 / 平板** (`!TallScreen`) | 团结编辑器 4K UHD (16:9)、Free Aspect、PC 测试窗、iPad (4:3) | **居中 Pillarbox 9:16**：`w = 0.5625 / winAspect`, `Rect((1-w)*0.5, 0, w, 1)` | 固定为 `DesignWorldHalfWidth / 0.5625`（与 9:16 真机完全一致） | `Phone` 锚定居中 `sizeDelta=(1080,1920)`，`localScale = min(canvasW/1080, canvasH/1920)`，外加 `RectMask2D` 裁切溢出，两侧露出深炭清屏底边 |
| **标准竖屏** (`≈ 9:16`) | 540×960 / 1080×1920 / iPhone SE | `Rect(0, 0, 1, 1)` | `DesignWorldHalfWidth / 0.5625` | `Phone` 1:1 铺满 |
| **超长全面屏** (`TallScreen`) | iPhone 15/16 (19.5:9)、安卓 20:9 / 21:9 | `Rect(0, 0, 1, 1)` | `DesignWorldHalfWidth / actualAspect`（锁宽增高，上下自然延展） | `matchWidthOrHeight = 0`（锁宽 1080），`Phone` 全屏拉伸并按安全区缩进 `offsetMin/offsetMax`（避让刘海、Home 条、微信/抖音胶囊） |

---

## 二、Unity / 团结引擎落地清单

完整可直接复用的参考脚本见 [`references/unity-portrait-viewport.cs`](references/unity-portrait-viewport.cs)（已在 `code_4` 实机三分辨率验证通过）。

### 1. 双层相机结构（防桌面黑边花屏）
- **底层清屏相机 `DesktopClearCamera`**：`depth = -100`、`cullingMask = 0`、`rect = (0,0,1,1)`、`clearFlags = SolidColor`（深炭色如 `#0F1214`）。缺这一层时，宽屏编辑器 Pillarbox 左右两侧在移动/特效帧会出现残影花屏。
- **主业务相机 `MainCamera`**：`depth = 10`、`orthographic = true`，`rect` 实时取 `CameraViewport()`，并在进入运行时关闭场景残留的默认 Camera。

### 2. UI 层级结构（`UiCanvas -> Phone`）
```text
UiCanvas (ScreenSpaceOverlay, ReferenceResolution 1080x1920)
 └─ Phone (RectTransform + RectMask2D，唯一允许业务 UI 挂载的根节点)
     ├─ FullBleedBg (可选：超长屏时向安全区外探出铺满物理边缘)
     ├─ FloatLayer (世界坐标转 UI 飘字/伤害数字层)
     └─ Hud / Panels (所有业务面板，按 1080×1920 竖屏坐标排布)
```
- **热切换监听与防首帧双重缩放（高频踩坑！）**：
  - `FitCamera()` 监听 `(Screen.width, Screen.height)` 变化即可；
  - **`FitPhone()` 必须追踪 `canvasRt.rect.size` 和 `Screen.safeArea` 的变化，绝不可仅用 `Screen.width/height` 早退！** 原因：在 `Awake()` 创建 `CanvasScaler` 当帧，`Canvas.scaleFactor` 尚未生效，`canvasRt.rect.size` 仍是物理像素（如 `540×960`），`Phone` 被缩为 `0.5`；下一帧 `CanvasScaler` 生效把 `Canvas.scaleFactor` 也设为 `0.5`（`rect.size` 变为 `1080×1920`），若 `FitPhone()` 因屏幕尺寸没变而早退，就会发生 **0.5 × 0.5 双重缩小**，整套 UI 缩在画面正中！在 `Update()` + `LateUpdate()` 持续比对 `canvasRt.rect.size` 可彻底根治。
- **微信 / 抖音安全区优先级**：优先读取宿主 `getWindowInfo().safeArea` 与 `getMenuButtonBoundingClientRect()`（详见 `minigame-ui-ux`）；非小游戏环境回退 `Screen.safeArea` 并做合理上限钳制（防部分模拟器上报异常值）。

### 3. 世界坐标转飘字 / 血条公式
因为 `FloatLayer` 在 `Phone` 下且 `Canvas` 为 `ScreenSpaceOverlay`，转换必须使用主相机（已含 `cam.rect`）并传 `null` UI 相机：
```csharp
Vector3 sp = mainCam.WorldToScreenPoint(worldPos);
RectTransformUtility.ScreenPointToLocalPointInRectangle(floatLayer, sp, null, out Vector2 lp);
```
严禁手工乘 `Screen.width / 1080f` 换算，否则在 16:9 宽屏 Pillarbox 模式下飘字会整体漂移出手机框！

### 4. 工程锁屏配置
- **Unity / 团结 `ProjectSettings/ProjectSettings.asset`**：
  - `defaultScreenWidth: 540`, `defaultScreenHeight: 960`（桌面调试默认竖屏）
  - `defaultScreenWidthWeb: 720`, `defaultScreenHeightWeb: 1280`
  - `defaultInterfaceOrientation: 1`（Portrait），`allowedAutorotateToLandscapeLeft: 0`，`allowedAutorotateToLandscapeRight: 0`
- **微信 / 抖音小游戏 `game.json`**：`"deviceOrientation": "portrait"`

---

## 三、PixiJS / H5 竖屏小游戏等价实现

若项目为 PixiJS + TypeScript（如 `xiaochu2`、`code_1` 等）：
1. 逻辑世界固定 `DESIGN_W = 1080, DESIGN_H = 1920`。
2. 宽屏桌面浏览器（`innerWidth / innerHeight > 9/16`）：将 `<canvas>` 或主舞台 `stageRoot` 按 `scale = Math.min(viewW / 1080, viewH / 1920)` 等比居中，外层页面背景设深炭色并加 `overflow: hidden` 裁切（等价 Pillarbox）。
3. 全面屏手机（`innerHeight / innerWidth > 16/9`）：锁宽 `scale = viewW / 1080`，舞台高度扩至 `viewH / scale`，顶部 HUD 让出 `env(safe-area-inset-top)` / 小游戏胶囊高度，底部按钮让出 `safe-area-inset-bottom`。

---

## 四、三分辨率截图验收门禁（必做）

任何竖屏新工程首版可玩 Demo，或修改相机 / HUD / Canvas 适配逻辑后，必须按 `game-qa-verification` 至少在以下**三种窗口比例**下跑实机/编辑器截图并肉眼检查：

1. **16:9 横屏桌面/编辑器**（如 `1280×720` 或 `4K UHD`）：
   - 画面严格居中呈 9:16 手机框，左右为干净深色桌面边无花屏；
   - 主角、敌人、地面与全部 UI 按钮完整可见，**绝不被底部面板遮挡**；
   - 飘字/弹窗不溢出手机框外。
2. **9:16 标准竖屏**（如 `540×960`）：
   - 全屏 1:1 铺满无黑边，战斗区与操作区黄金比例清晰。
3. **20:9 超长全面屏**（如 `432×960`）：
   - 左右战场不被裁切，顶部天空/底部背景无露白穿帮，顶栏与底栏安全区留白舒适。

## 与其他 Skill 的分工

- **`portrait-minigame-standard`（本 Skill）**：管**竖屏 9:16 工程骨架**（相机视口 Pillarbox、正交尺寸锁宽公式、`Phone` 容器缩放与三分辨率门禁）。
- **`minigame-ui-ux`**：管**界面设计细节**（微信/抖音胶囊避让具体数值、触控热区 44pt+、HUD 视觉层级与事件驱动刷新）。
- **`unity-tuanjie` / `pixijs-ts-minigame`**：管引擎自身代码结构、编译与打包流程。
