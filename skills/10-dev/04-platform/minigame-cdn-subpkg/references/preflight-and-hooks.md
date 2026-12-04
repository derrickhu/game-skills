# CDN 构建前预检与打包 Hook

## 构建 / 发布前强制预检

改动功能或增改美术/音频后，只要要打出微信/抖音包（`npm run build` / `build:wechat` / `build:douyin`），必须：

1. **核对 CDN 目录**：本次新增/修改资源是否落在工程 CDN 配置的目录列表（如 `CdnConfig.cdnDirs`：角色图、面板图、装修图、音频分包等）。
2. **增量预检**：`node scripts/upload_cdn.js --dry-run`（或工程等价脚本）。
3. **有新增/更新就立刻上传**：确认「上传成功」与最新 manifest 版本号后再交付发布包。
4. **严禁只打包不传 CDN**，否则真机/线上拉取 404。

团结微信线额外注意：导出后要同时上传**首包 data** 与 **StreamingAssets**（见本 skill 正文）。

## Cursor stop Hook 模板（可选）

工程可在 `.cursor/hooks.json` 挂 stop 钩子，改完自动双端整理/打包（示例来自双端 Pixi 工程）：

```json
{
  "version": 1,
  "hooks": {
    "stop": [
      {
        "command": "bash .cursor/hooks/pack-wechat-douyin.sh",
        "timeout": 600
      }
    ]
  }
}
```

钩子脚本应：识别是否有需要出包的改动 → 跑对应 build → （若配置了 CDN）dry-run/上传 → 把结果写日志。失败时不要假装成功。

## 短音效 vs CDN

短 SFX **留在包内**，不要走 CDN（按下即响；漏登记会整局静音）。BGM / 大图 / 逐帧才优先 CDN。
