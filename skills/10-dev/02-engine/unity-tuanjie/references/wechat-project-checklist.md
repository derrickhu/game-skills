# 团结工程接入微信小游戏前置清单

新工程或新机器首次导出前核对。参考踩坑来自 3D/2D 微信导出实战。

## 工程设置

1. **`ProjectSettings.activeSubplatform: 1`**（微信子平台 Active）。为 0 时 SDK / `WXConvertCore` 可能不编译。
2. 安装 **`com.unity.ugui`**（缺则触摸/EventSystems 相关脚本报错）。
3. 运行时代码调用 **`WX.InitSDK`**，防止团结裁掉微信 Runtime。
4. 批处理命令必须带 **`-buildTarget WeixinMiniGame`**（本机 macOS 预览可用 `OSXUniversal`）。漏写空 buildTarget 会污染 Hub 缓存，下次从 Hub 打开工程报 `Buildtarget platform name '' is not valid`。
5. 开发者工具打开 **`wechat-minigame/minigame/`**，不是仓库根。
6. **symbols 进 `packOptions.ignore`**，主包上传目标常压到 `< 4MB`（视项目而定）。
7. 真机 HUD 文案用中文：微信默认字体经常没有空格字形。

## 批处理共存

- **绝对禁止 kill 用户正在打开的团结 GUI**。
- 同工程第二实例会报 `another Tuanjie instance is running with this project open` → 导出走 `wechat-minigame-export` 影子目录流程。
- 纯编检：GUI 未占用时可直接 `-batchmode -nographics -quit`；GUI 占用时用影子目录或 Unity MCP 刷新。

## 资源与着色器（摘要）

- 微信贴图 ASTC 4x4 原尺寸质量优先（见 `art-quality-over-package-size`）。
- 自写着色器避免 `Fallback` 与无必要的 `multi_compile_fwdbase`（变体爆炸）。
- Q 版角色慎用实时 Lambert 阴影（圆身脏斑）；小人体量验收用游戏机位而非脸部特写。
