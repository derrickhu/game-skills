---
name: unity-tuanjie
description: >-
  Develop, structure, compile-check, MCP-verify, and manage assets for
  Tuanjie/Unity 2022.3 LTS minigame projects (such as code_2, code_3,
  game2D_cat, black-rosa, mori-rosa, srpg-rosa). Use when writing Unity C#
  scripts, uGUI/Sprite code, ArtImporter rules, ArtCdn AssetBundles, Editor
  tools, WeChat project setup/bundle identifier changes, running Tuanjie
  batchmode checks, or running Unity MCP Play Mode screenshot verification.
---

# 团结 / Unity 2022.3 LTS 小游戏开发规范

适用于 `code_2`、`code_3`、`game2D_cat`、`black-rosa`、`mori-rosa`、`srpg-rosa` 等团结引擎工程（`ProjectSettings/ProjectVersion.txt` 为 `2022.3.62t*`）。

## 1. 工程与资源分层约定

- **首包资源**放 `Assets/Resources/Art`：UI、图标、特效、角色立绘、局外背景。
- **大图与逐帧动画**放 `Assets/ArtCdn`：角色走路/飞行逐帧、战场背景，导出时按角色打成 AssetBundle 进 `StreamingAssets/art`，运行时按局装卸，**严禁为压首包降低贴图分辨率或改 6x6/8x8 压缩**（微信端一律 ASTC 4x4 原尺寸质量 100）。
- **C# 与 `.meta` 纪律**：移动/重命名文件必须连带 `.meta` 一起操作，绝不手写重复 GUID。
- **代码分层与长线可扩展架构**：战斗核心逻辑放入 `noEngineReferences: true` 纯 C# 仿真程序集与 MonoBehaviour/uGUI 视图解耦；多系统长线项目必须采用「声明式 `FeatureRegistry` / `QuestGoalRegistry` + 零 GC 可插拔 `IStatContributor` 战力管线 + 集中式 `CommitMutation` 原子联动与 `SessionEventBus` + 版本化 `SaveMigrator` 与 `JsonUtility` 扩展包 + 热点大类领域 `partial` 拆分 + `ArchitectureFrameworkTests` 守门」，详见 [references/modular-live-service-architecture.md](references/modular-live-service-architecture.md)。

## 2. 微信接入、避坑速查、Unity MCP 验收与批处理

- **通用基础能力底座八件套（仅限统一包 `com.gp.publish-sdk` 接入）**：凡非一次性白盒原型的工程，必须通过 `Packages/manifest.json` 安装统一 UPM 包 `com.gp.publish-sdk`（引用 `"Gp.PublishSdk"`），严禁在 `Assets/Scripts/` 拷贝或手写登录/双槽存档/GameOS 埋点/旁路 GM/隐私门/剪贴板/健康忠告常量；交付前必跑 `python3 "$DEV_SKILL_ROOT/skills/10-dev/04-platform/minigame-save-liveops/scripts/audit_base_kit.py" <工程路径> --strict` 过 11/11 门禁。
- 新工程 / 首次导出前读 [references/wechat-project-checklist.md](references/wechat-project-checklist.md)：`activeSubplatform: 1`、ugui、`WX.InitSDK`、symbols ignore、批处理必带 `-buildTarget WeixinMiniGame`、GUI 开着时导出走 `wechat-minigame-export` 影子目录（**绝不 kill GUI**）。
- 开发前防坑与高频排错速查见 [references/pitfalls.md](references/pitfalls.md)（按编译导出 / GC 显存 / UI 与 TMP / 视觉音频活服分主题对照）。
- 改功能/UI/美术后跑 **Unity MCP Play Mode 实机验收、双分辨率截图检查与微信包名认证标识修改**，见 [references/unity-mcp-verification.md](references/unity-mcp-verification.md)（新工程一键安装/升级 `com.coplaydev.unity-mcp#v10.3.0` 可直接运行 `scripts/setup_unity_mcp.py`）。

```bash
/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
  -batchmode -nographics -quit \
  -buildTarget WeixinMiniGame \
  -projectPath <工程绝对路径> \
  -logFile /tmp/tuanjie_check.log
rg "error CS|Compilation failed" /tmp/tuanjie_check.log
```

## 3. 性能与 WebGL/WASM 红线

- 战斗 `Update` 中禁止高频 `new`、LINQ、字符串拼接和 `GameObject.Find`，高频特效走对象池。
- CDN 图包和音频按需异步加载，换局及时卸载无用 AssetBundle。
- 改完 C# / Editor 脚本后确认编检无 `error CS`，按需导出/测试再汇报完成。
