---
name: minigame-cdn-subpkg
description: >-
  Manage minigame initial package size, subpackages, Unity ArtCdn AssetBundles,
  incremental CDN uploads, and pre-build CDN dry-run checks without sacrificing
  art quality. Use when configuring subpackages, splitting first-package vs CDN
  assets, auditing retired art after replacements or major visual refactors,
  uploading StreamingAssets, or fixing 80051 size limit errors.
---

# 小游戏首包、分包与 CDN 治理

遵循红线 `rules/dev/art-quality-over-package-size.mdc`：**美术质量优先，包体走分包与 CDN，绝不为压首包降分辨率或删帧**。

## 替换美术后的必查项

每次美术替换按[旧资源检视](references/art-retirement.md)闭环，批量重构要扩展到整个系统的产物和运行请求。用 [check_retired_assets.py](scripts/check_retired_assets.py) 比对已确认退役和仍需交付的资源。检测到旧项残留时检查生成器、显式回退和预取队列。

## 1. 首包 vs 分包 vs CDN

| 资源类型 | 存放位置 | 理由 |
|---|---|---|
| 启动画面、核心 UI、常用图标、短音效 | **首包 / 本地分包** | 短音效必须按下即响 |
| 角色逐帧、战场背景、大立绘、BGM | **CDN / ArtCdn** | 可按关卡按需加载卸载 |

## 2. 团结 / Unity（以 ArtCdn 工程为基准）

- 微信贴图 ASTC 4x4、原尺寸、质量 100。
- 首包图 → `Assets/Resources/Art`；大图帧 → `Assets/ArtCdn` → 导出打进 `StreamingAssets`。
- 每次微信导出后上传 CDN：先 `--dry-run` 再正式传。

```bash
node tools/upload_cdn.mjs --dry-run
node tools/upload_cdn.mjs
```

- 首包 `{md5}.webgl.data...` 与 `game.js` 的 `DATA_CDN` 对齐；md5 每次导出都变。缺文件 → `下载资源包失败 404` / `start game fail`。
- **微信 `readCompressedFile` 100 MB 解压硬悬崖（即使走 CDN 同样受限！）**：微信基础库 `wx.getFileSystemManager().readCompressedFile()` 单次返回 Native Buffer 上限为 **100 MB（`104,857,600` 字节）**。只要 `wx-game-kit/config.json` 中解压后的 `launch.data.fileSize` 超过 100 MB，真机就会直接弹窗报错 `readCompressedFile:fail convert native buffer parameter fail. native buffer exceed size limit`。
  - **头号元凶（零画质损立减 40%+ 体积）**：把 `SpriteAtlas` 的未压缩源 PNG 留在 `Resources/` 目录内，会导致 Unity 同时打包 `SpriteAtlas`（ASTC）与所有 `Uncompressed RGBA32` 散图两份进 `data.bin`。**强制规范**：源 PNG 统一放非 Resources 目录（如 `AtlasSources/`），仅把 `.spriteatlas` 放 `Resources/Atlases/` 由代码通过 `Resources.LoadAll<SpriteAtlas>("Atlases")` + `GetSprite(key)` 缓存加载（无损保留 9-Slice `border`/`pivot`/`PPU`）。
  - **Fail-Closed 导出门禁**：微信导出脚本须在 `DoExport` 后校验 `launch.data.fileSize < 96 MB`（留足 4 MB 安全缓冲），超限直接熔断阻断上传，并优先把超标大背景/逐帧图迁入 `ArtCdn` 按需 AssetBundle。
- `StreamingAssets` 没传：能进游戏但角色帧/战场背景缺失。
- 汇报必须写：包体大小、是否走 CDN、本次新上传的首包文件名。

## 2.5 多发行渠道单一 CDN 铁律（One Game = One CDN Script）

- **硬规范**：CDN 资源与**游戏本身**绑定，与发行渠道无关。**一款游戏只允许维护一套统一 CDN 上传脚本（如 `scripts/upload-unity-cdn.mjs` 或 `tools/upload_cdn.mjs`）和一套统一 CDN 根路径**，供微信、抖音、快手、TapTap 等全部渠道共享。
- **严禁反模式**：禁止按渠道复制出 `upload-unity-wx-cdn.mjs` + `upload-unity-dy-cdn.mjs` 多套上传脚本，禁止把同一款游戏的 `ArtCdn` / `StreamingAssets` / 分享图复制到 `unity_wx/`、`unity_dy/` 等多套分离前缀（导致双倍存储、双倍上传耗时与漏传漂移）。
- **统一扫描模式**：单一 CDN 脚本同时扫描各已导出渠道目录（如 `unity/wechat-minigame/webgl`、`unity/douyin-minigame`）中的带内容 MD5 哈希首包文件（`*.webgl.data.unityweb.bin.{txt,br}`、`*.data.unityweb*`）以及唯一的 `StreamingAssets` / `ArtCdn` / 分享图，全部增量上传至**同一个 CDN 前缀**；MD5 命名天然保证多端首包共存零覆盖。
- **存量项目看到即整改**：任何项目在接新渠道或改构建时，如发现已有按渠道拆分的 CDN 上传脚本，**必须当场合并收口为一套**（旧命令名仅保留转发别名），并在全渠道导出配置（`WxMiniGame.cs` / `DyMiniGame.cs`）指向同一个共享 `DATA_CDN` 根路径。

## 3. PixiJS / TS

- 构建时跑分包整理与 CDN 扫描同步脚本。
- 遇 `80051 source size exceed`：把误进主包的大图/音频迁入分包或 CDN，**不压画质凑数**。
- 构建前 CDN dry-run / Hook 模板见 [references/preflight-and-hooks.md](references/preflight-and-hooks.md)。

## 4. 业界顶级零白闪 CDN 异步加载四层标准（Zero-White-Flash Async UI Loading）

大图走 CDN 后，若客户端异步加载工程不严谨，真机弱网或首次切入秘境/副本/商店极易闪现刺眼纯白方块或整屏白闪。所有 Unity / PixiJS 小游戏必须落实以下四层标准：

1. **零裸 `null` 占位铁律（数学杜绝白块）**：
   - Unity uGUI 在 `Image.sprite == null` 且 `enabled == true` 时默认用纯白贴图渲染；**严禁**在异步下载期间保留 `sprite == null`（即使初始 `alpha=0.04`，只要调用方紧接着设 `img.color = ...` 或跑动效就会瞬间炸出不透明纯白方块）。
   - 未命中内存缓存时，统一先赋 **`1×1` 全透明 `TransparentSprite`**（乘任意 `.color` 恒透明）或与主题一致的九宫格/胶囊占位图（按钮与牌匾优先主题占位，立绘/插画用透明占位）；下载完成后**读取并保留调用方目标色值**（不粗暴覆写 `Color.white`），以 `0.18s–0.22s` Cubic Ease-Out 柔和淡入，顺其自然过渡无生硬闪现。
2. **背景 0ms 主题氛围托底**：
   - 全屏 `CreateCoverBackground` 必须在异步底图下方固定放置 0ms 即时渲染的主题暗场/渐变托底（如深墨青玉 + 柔和顶部天光羽化），确保切场景首帧即有完整氛围，彻底告别死黑空洞或白屏跳变。
3. **并发受限的前瞻静默预热（Lookahead Prefetch Queue）**：
   - 提供去重且并发受限（上限 **3 路**，绝不挤占微信 10 并发上限与登录/存档请求）的 `PrewarmSprites(paths, highPriority)` 队列；
   - **关键预热时机**：① 剧情/功能解锁引导弹框出现瞬间，高优先级预热目标玩法场景全部 CDN 大图（玩家读对白 2 秒期间即落入内存，点「前往」0ms 瞬开）；② 主界面就绪后低优先级预热高频子场景底图与通用牌匾；③ 编队/准备页停留期间预热即将开战的战场底图与各波敌人立绘。
4. **切页 LRU 合理保活**：
   - 切场景清理动态纹理时保留足够热缓存窗口（建议 `keepMax = 48~64` 而非过小值），避免刚预热好的高频场景底图在切页瞬间被误淘汰反复重下。
