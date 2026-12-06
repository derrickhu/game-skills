# PixiJS / 微信小游戏全屏满画幅零留白适配规范（根治全面屏上下留白）

> 适用工程：所有竖屏 PixiJS + TypeScript + Vite / 微信 / 抖音小游戏（`code_1`、`code_5`、`xiaochu2` 等）。
> 实证案例：`code_5`（《奶油泡泡屋》v1.1.0），在 `9:16 (540×960)`、`19.5:9 (390×844)`、`20:9 (432×960)` 三分辨率实测全部 100% 满屏零上下留白。

---

## 1. 上下留白通病的根因与铁律

**反模式（严禁再犯）**：
- 在 `19.5:9` / `20:9` 全面屏手机上仍用 `scale = Math.min(realW / 1080, availH / 1920)` 把 `1080×1920` 舞台等比居中缩放，或在 CSS 里写死 `#phone-stage { aspect-ratio: 9 / 16 }`；结果手机上下永远露出一大截纯色 Letterbox 留白带，观感极度廉价。

**唯一正确做法（Width-Locked Full-Height + Full-Bleed Background）**：
1. **手机竖屏（`screenH / screenW >= 16 / 9 - 0.02`）**：
   - **锁宽满高**：`logicW = 1080`，`scale = realW / 1080`，**`logicH = Math.max(1920, Math.round(realH / scale))`**（iPhone `390×844` 下 `logicH = 2337`，安卓 `20:9` 下 `logicH = 2400`），`offsetX = 0, offsetY = 0`；
   - **Web CSS 同步放开**：手机竖屏下 `#phone-stage { width: 100vw; height: 100dvh; }`；仅在桌面宽屏（`@media (min-width: 640px) and (min-aspect-ratio: 3/4)`）启用居中 `9:16` Pillarbox。
2. **两类背景全屏无留白方案**：
   - **主城 / 场景插画背景**：使用 **`COVER` 铺底** `bgScale = Math.max(logicW / tex.width, logicH / tex.height)`，居中 `(logicW/2, logicH/2)`，确保顶部檐篷/天空与底部木台/地面直抵物理屏幕边缘；且可通过 `mapBgFracToY(fracY) = logicH * 0.5 + (fracY - 0.5) * texH * bgScale` 把台面可交互道具精准锚定在画中台面上。
   - **固定坐标核心战场背景（轨道/网格不可裁剪）**：制作 **`1080 × 2400` 上下无缝延展底图**（原 `1080×1920` 精准居中在 `y = 240..2160`，上下各延展 `240px` 同材质桌台/环境纹理），核心棋盘容器置于 `y = (logicH - 1920) * 0.5`，背景贴图挂在棋盘容器 `y = -240`，做到 **100% 满屏无黑边、零拉伸、且轨道/槽位坐标零偏移**。
3. **UI 安全区动态锚定**：
   - **顶栏 HUD**：锚定于 `safeTop`（在 `logicH >= 2080` 的全面屏直接落于胶囊下方，享受全 `1080px` 宽幅；在 `9:16` 紧贴顶部并横向避让 `capsuleAvoidRightX`）；
   - **底栏导航 / 战斗道具栏**：锚定于 `logicH - safeBottom - dockH`，且**底栏背板向下延伸至 `logicH`** 覆盖 Home Indicator 区域，绝不允许底栏悬空露出缝隙；
   - **弹窗与遮罩**：半透明暗幕必须覆盖 `0..logicW × 0..logicH`，弹窗卡片居于 `(logicW/2, logicH/2)`。
4. **自动化满屏像素门禁（接入测试 Agent）**：
   - 在 `9:16 / 19.5:9 / 20:9` 三分辨率实拍截图上检测顶 4% 与底 4% 区域像素标准差（`topStd > 4.0 && botStd > 1.5`），凡出现纯色 Letterbox 留白带直接拦截失败。
