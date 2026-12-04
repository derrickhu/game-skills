---
name: minigame-cdn-subpkg
description: >-
  Manage minigame initial package size, subpackages, Unity ArtCdn AssetBundles,
  incremental CDN uploads, and pre-build CDN dry-run checks without sacrificing
  art quality. Use when configuring subpackages, splitting first-package vs CDN
  assets, uploading StreamingAssets, or fixing 80051 size limit errors.
---

# 小游戏首包、分包与 CDN 治理

遵循红线 `rules/art-quality-over-package-size.mdc`：**美术质量优先，包体走分包与 CDN，绝不为压首包降分辨率或删帧**。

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
- `StreamingAssets` 没传：能进游戏但角色帧/战场背景缺失。
- 汇报必须写：包体大小、是否走 CDN、本次新上传的首包文件名。

## 3. PixiJS / TS

- 构建时跑分包整理与 CDN 扫描同步脚本。
- 遇 `80051 source size exceed`：把误进主包的大图/音频迁入分包或 CDN，**不压画质凑数**。
- 构建前 CDN dry-run / Hook 模板见 [references/preflight-and-hooks.md](references/preflight-and-hooks.md)。
