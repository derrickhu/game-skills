# PixiJS / TS 小游戏开发前防坑 & 交付前自测清单

适用：所有 PixiJS + TypeScript + Vite 多端小游戏（微信 / 抖音 / 鸿蒙 / TapTap）。
分工：**开工设计前**速览对应模块避免踩旧坑；**改动交付前**逐项核对并附本轮新鲜命令输出。

---

## 一、60 FPS 热循环与渲染自检（防卡顿 / GC 尖刺）

- [ ] **Ticker 零重型计算**：检查所有 `Game.ticker.add` / `requestAnimationFrame` 回调中，**严禁**每帧调用存档迁移/深拷贝（如 `ensure*` / `migrate*` / `Object.entries` 重建对象）、每帧 `new Set()` / `[...map.entries()]` 或 `.map().join()` 字符串指纹。
- [ ] **零每帧 `Graphics.clear()` 重建**：静态线框、虚线、警戒线、光环只画一次（底色用 `0xFFFFFF`），运行时仅改 `tint` / `alpha` / `scale` / `position`；批量星点/粒子共享单张小纹理合批为 1 次 Draw Call。
- [ ] **稳态早退**：昼夜/光照/特效系统在无变化稳态（如白天 `nf=0` 或无闪烁光源）首行 `return`，实现零遍历、零分配。
- [ ] **柔和光晕无色带**：大面积月晕、灯火、氛围光使用 `PIXI.Texture.fromBuffer` 逐像素高斯平滑纹理（`ALPHA_MODES.PMA` + `SCALE_MODES.LINEAR`）配合 `SCREEN` / `ADD`，**禁止**用 5~8 层 `Graphics.drawCircle` 叠出同心圆阶梯色带，也慎用不稳定 FBO `RenderTexture + MULTIPLY`。
- [ ] **无重型模板遮罩动画**：过场转场/列表滚动避免每帧重绘上百个 `drawCircle` Stencil Mask，改轻量化淡出/缩放或预烘焙。

## 二、显存预算、纹理缓存与防闪兜底图自检

- [ ] **新场景大图纳入离场回收**：每新增一个独立大场景或重型玩法（如秘境、家园、小游戏），其专属背景/建筑/道具前缀**必须**注册进 `isTransientLargeSceneAsset`（离场后自动释放显存），并在 `onExit` 清理衍生子纹理切片缓存（如 2×1 雪碧图 slice 缓存）。
- [ ] **常驻主场景与高频固定页保活**：主房间底图、当前等级家具以及玩家反复开关的高频固定弹窗底壳（如厨房/背包/制作台等），通过 `keepPaths` 在常规场景切换中保活并在闲时分帧静默预热，杜绝「回房先闪占位方块」「打开常驻页先闪兜底框」；同时确保系统 `onMemoryWarning` 强回收仍不带 `keepPaths` 可正常释放。
- [ ] **按需 `watchTextures` 防重排风暴**：场景与多页签面板只 `watchTextures` 当前立即可见的资源，禁止把未打开页签或未摆放仓库的几十张图塞进主界面 `relayout` 的监听列表。

## 三、过场加载与 CDN 并发自检（防进场慢 / 卡超时）

- [ ] **过场最小阻塞集合与业界标准启动 Loading 屏**：首次冷启动必须具备含**游戏名、主视觉、CADPA 适龄标、动态加载进度条、标准 48 字《健康游戏忠告》与著作权人/版本号**的合规 Loading 界面（零错字、零虚假版号，详见 `minigame-ui-ux/references/loading-screen-standard.md`）；进入任意场景的 `OutingCurtain` / Loading 阻塞清单只放**首屏立即可见**的底图、核心壳体与当前已摆/当前页资产；仓库未摆项、商店次级图、局内小游戏大图一律拆出并在进场后后台静默落盘预热。
- [ ] **全局下载并发信号量（≤ 6）**：底层 `CdnAssetService` 的 `downloadFile` 必须带全局并发上限（建议 `6`，微信硬上限 `10`），严禁 `preloadTextures` / `gameTexture` 一次性并发打穿连接上限触发失败重试风暴与 8 秒超时。
- [ ] **单图超时与 CDN 增量核对**：单图加载必带超时兜底；凡新增/修改 CDN 目录资产，打包前必跑 `node scripts/upload_cdn.js --dry-run`，若 `新增/更新 > 0` 必须先上传再出包。

## 四、生命周期、防崩溃与平台兼容自检

- [ ] **复用容器退场先摘除**：若场景持有跨次复用的子组件（如常驻托盘、工具栏、共享弹窗），`onExit` 中**必须**先从父容器 `removeChild` 再对父容器执行 `destroyDisplayChildren`，彻底避免再次进入报 `Cannot set properties of null (setting '_parentID')`。
- [ ] **监听器成对注销**：`onExit` / `close` 必须清理 `Game.ticker`、`EventBus`、`setInterval`/`setTimeout`、`TweenManager.cancelTarget`、`attachCanvasMoveUp` 及后台预热 epoch 令牌。
- [ ] **云存档四层防回档与重启竞态自检（防老玩家回档至 1 级）**：确认 `cacheOnly` 空档不写盘标脏不补 `tutorialStep=99`；凡调用 `restartMiniProgram()` 的云档恢复路径必须先置 `cloudReloading` 冻结锁、重载内存档并冻结写盘/上行再重启，且 `onHide`/`onMemoryWarning`/`beforeunload` 首行拦截；客户端与服务端 `/save/push` 均校验单调进度防回退（服务端拒写复用 `409 STALE_UPDATE` 兼容线上旧端），服务端维护 `*_playerData_history` 历史快照表（详见 `minigame-save-liveops` §3.1）。
- [ ] **统一包 `@gp/publish-sdk` 唯一接入与合规门禁**：通用登录、双槽存档、GameOS 埋点、旁路远程 GM/认领码与微信隐私门/剪贴板一律通过 `@gp/publish-sdk` 接入（禁止手写/拷贝），交付前运行 `python3 "$DEV_SKILL_ROOT/skills/10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py" <工程路径> --strict`。
- [ ] **核心 Feature 视觉前后对比验收（`feature-visual-qa-gate.mdc`）**：凡改动核心 UI / HUD / 引导 / 商业化决策弹窗，须在改动前固化 BEFORE 截图、改动后在标准屏 `9:16` 与全面屏安全区 `19.5:9` 实拍 AFTER 截图，调用 `compose_qa_diff.py` 生成并排对比图并逐图肉眼复核零重叠、零红点误算与零文字过载，最终交付单页 QA 验收报告。
- [ ] **平台、合法域名与商业化红线**：平台判定先 `tt` 后 `wx`；CloudBase 主域名首选工作室已加微信 `request 合法域名` 白名单的 `*.service.tcloudbase.com`（`*.ap-shanghai.app.tcloudbase.com` 仅作 `status===0` 兜底），体验版必在**关闭「开发调试」**状态实测登录/云存档/远程 GM；微信多激励广告位配 `multiton: true`；GM 入口只认 `devtools`（或 GameOS 远程授权）；无跨模块未授权硬编码 `??`（视目标工程构建要求）。

### 底图自带棋格时的触控回归

- 在原图标记格心或四角，独立按渲染时的等比缩放和居中裁切换算可见位置。设计分辨率与长屏各核对一次。透视棋盘按纵深插值，边缘延展、遮罩和安全区偏移按实际画面处理。
- **正例** 从底图格心取样，断言反算的行列与取样行列相同。再用真实指针选中棋子并点空位，核对最终格与步数。覆盖四角和边列，记录正确、错格和越界的数量。
- **反例** 只用业务层的格心函数发起点击，再用同一变换的逆函数验证。两个函数可以一起偏离底图，往返测试仍能通过。
- **验证边界** 一次本机 WebGL 回归中，标准屏为 81/81，长屏仅 45/81，修复后两屏均为 81/81。独立标定需要随底图更换复核。若棋格由运行时动态生成，改从最终渲染帧取样。模拟结果不能证明微信真机触控正常。

### 胜负结算的前置状态与重试

- 在过关即推进进度的项目里，结算截图与交互验证分开做。胜利后直接叠失败弹窗可检查排版，但当前关可能已切到下一关，重试断言会误报。
- 测交互时在隔离存档中重新进入目标关，记录关卡、分数与复活次数。构造符合玩法的失败条件，走结算入口，分别验证取消、模拟奖励成功、再次失败和重试。按项目规则核对局内状态与按钮去向。模拟回调不证明真机视频成功。
- 实测一个浏览器项目从直接叠弹窗改成重进目标关再触发失败后，三个视口均通过复活保分、次数耗尽与重试同关的断言。额外开局会增加用时。仅验静态布局可保留单屏注入，并标明范围，避免写入共享玩家存档。

## 五、交付前必跑命令与快速静态扫雷

```bash
# 1. 类型与构建（必跑，exit code 0）
npx tsc --noEmit
npm run build

# 2. 逻辑/性能单测（按工程配置）
npm test

# 3. CDN 增量核对（凡动资源或出发布包必跑）
node scripts/upload_cdn.js --dry-run

# 4. 快速静态扫雷（重点查本次改动的 Scene / Overlay / System）
rg -n "Game\.ticker\.add|setInterval|Graphics\(\)|\.clear\(\)" src/scenes/ src/systems/ src/gameobjects/
rg -n "destroyDisplayChildren" src/scenes/
rg -n "ap-shanghai\.app\.tcloudbase\.com" src/   # 仅允许作 fallback，严禁作首选主域名
rg -n "restartMiniProgram" src/                  # 若命中，必核查调用前是否已冻结 onHide / 写盘 / 上行并重载内存档
```
