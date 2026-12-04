---
name: taptap-minigame-adapt
description: >-
  Adapt PixiJS/JS minigames for TapTap Android host (bare JSC + custom WebGL),
  prevent permanent black screens and broken text, and triage WeTest admission
  test logs. Use when building, debugging, or shipping a TapTap minigame or
  investigating TapTap Android black screen / crash / WeTest failures.
---

# TapTap Android 小游戏适配与准入排错

真相源：`/Users/huyi/dk_proj/docs/踩坑记录-TapTap安卓适配.md`（参照实现见 `xiaochu2/src/core/tapTextRaster.ts`、`tapTextureUpload.ts`、`imageDomShim.ts`）。

TapTap Android 宿主是**裸 JSC + 自绘 WebGL**，多项浏览器/微信默认成立的隐式契约在此不成立。所有黑屏的共同放大链路都是：**契约缺失 → 渲染抛异常 → 冒到 `renderer.render()` → ticker 每帧重抛 → 永久黑屏（日志仅剩 `TypeError: Type error`）**。

## 1. 新项目上 Tap 前必做 7 件事（按顺序）

1. **装渲染异常兜底**：`renderer.render(stage)` 必须包在 `try/catch` 内，捕获后去重记录、**绝不重抛**；错误描述取 `String(e)` 与 `name: message` 中信息更全者（JSC 真正根因常藏在 `String(e)`）。
2. **装启动诊断弹窗**：真机无 devtools，入口收集时间戳日志，出错时调用 `tap.showModal` 弹出诊断。
3. **打版本水印**：`pack-taptap.mjs` 自动递增版本号并写入包内 `tap-pack-stamp.js`，诊断首屏打印版本号，避免测错包。
4. **WebGL 最简上下文**：强制 WebGL1，关闭 `antialias` / `preserveDrawingBuffer` / `stencil`；DPR 上限 2；framebuffer 最长边上限 2560。
5. **禁二次 canvas 探测**：把 Pixi `isWebGLSupported()` stub 为固定 `true`（另开 canvas 试探会 `loseContext` 拖死主屏）。
6. **文字光栅走单块真实 canvas**：不要每个 `Text` 各自 `createCanvas()`（Tap 会很快复用同一块布导致文字覆盖乱码）；给假 canvas 改宽高时须显式清空并复位变换矩阵。
7. **像素通道兜底 `texImage2D`**：Tap `gl.texImage2D` 不吃合成 JS canvas（黑屏根因），覆写上传路径，通过 `getImageData()` 走 9 参 TypedArray 重载。

## 2. 宿主 Image 补丁铁律（坑 1 / 坑 1b）

- 补 `complete` / `naturalWidth` / `naturalHeight` 时必须**原地改造原对象**（保持 `instanceof`）。
- **严禁用 `Object.defineProperty` 接管宿主已有的 `onload` / `onerror` setter**——部分华为/荣耀机型在赋值瞬间将回调登记到原生侧，覆盖 setter 会导致回调永不触发、卡死 Loading 0%。
- 加载状态由加载器在自身 `onload` 中调用 `markImageLoaded(img)` 落地，并给每张图加 6 秒超时闸防首屏永久 pending。

## 3. WeTest 准入测试失败判别

- 区分「**小游戏没启动**」vs「**启动后黑屏/闪退**」：
  - 日志反复轮询 `login_register_btn` / `review_content` → 卡在 TapTap 宿主页，小游戏未启动。
  - 出现 `stop com.taptap due to from pid <shell>` → 测试脚本正常收尾 `am force-stop`。
  - 出现 `forcestopPackage ... too many activities in task` + 分享页截图 → 自动化机器人乱点右上角分享菜单触发 EMUI 强杀宿主，并非游戏 JS/Native crash。
