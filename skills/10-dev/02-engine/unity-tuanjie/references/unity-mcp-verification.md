# 团结 / Unity MCP 自动化运行验收与微信认证标识规范

沉淀自 `mori-rosa`、`game2D_cat` 等团结引擎项目的实机验收实践（对应演化项 `EV-003`）。凡完成功能开发、交互修改或 UI/美术调整后，严禁仅靠静态改代码或离线盲改交付，必须通过 Unity MCP 进入 Play Mode 完成闭环验收与关键截图交付。

---

## 1. 接入前提、一键安装与多实例切换

- **Unity / 团结工程端**：目标工程 `Packages/manifest.json` 需安装 `com.coplaydev.unity-mcp`（推荐 **`v10.3.0`**，修复 Console 过滤器吞日志、冗余重发与启动扫描性能问题）。可直接用本技能自带脚本一键安装或升级：
  ```bash
  python3 "$DEV_SKILL_ROOT/skills/10-dev/02-engine/unity-tuanjie/scripts/setup_unity_mcp.py" \
    --project <工程绝对路径> --apply --check-server
  ```
- **IDE 客户端接入**：
  - **Antigravity IDE**：已由 `game-skills` 插件的 `mcp_config.json` 统一托管（`skillctl.py sync --target antigravity --apply` 自动写入 `unityMCP` -> `http://127.0.0.1:8080/mcp` 与 `cloudbase` MCP，并自动避让全局 `~/.gemini/config/mcp_config.json` 防止重名冲突）。
  - **Cursor IDE**：在 `~/.cursor/mcp.json` 中配置 `unityMCP`（`http://127.0.0.1:8080/mcp`，`type: "http"`）。
- **启动本地服务**：在对应版本 Unity / 团结编辑器中打开工程后，点击 `Window > MCP for Unity > Start Server`（默认监听 `http://127.0.0.1:8080/mcp`）。
- **多实例切换**：若本机同时打开多个 Unity/团结编辑器实例，**第一步必须调用 `set_active_instance` 明确切换到当前目标工程**，避免误操作其它工程。
- **先编译查错再进 Play Mode**：改完脚本后先调用 `refresh_unity` 触发重编译，再用 `read_console` 确认 **0 Errors** 后再进 Play Mode。
- **与 Unity 官方插件（`using-unity`）的互补分工**：官方 `using-unity` 侧重 Unity 6 通用能力（SpriteAtlas / TMP / Audio / uGUI / Shader Graph 等）且其 `unity-pipeline` 面向 Unity 6+；针对团结 2022.3 LTS、微信小游戏红线与编辑器实时操控，一律以本技能 + `CoplayDev unity-mcp` 为准。

---

## 2. 标准 Play Mode 实机验收流程

```text
1. refresh_unity → read_console 确认编译 0 Error
2. manage_editor 进入 Play Mode，等待首帧与初始化完成
3. read_console 检查运行期报错与高频异常 Warning
4. 执行核心业务链路验证（状态切换、弹窗开关、存档读写/清空本地拉云回归、音频诊断等）
5. 双分辨率实机截图（全面屏 + 标准 16:9）
6. 逐张读图视觉质检 → 发现问题立即修复并复测截图 → 退出 Play Mode
7. 交付时直接向用户展示关键页面实机截图
```

### 2.1 双分辨率截图基准

单靠一种分辨率极易漏掉全面屏胶囊遮挡或 16:9 纵向溢出，核心页面建议至少验证两档：

- **全面屏竖屏**：`1170×2532`（`9:19.5`，重点检刘海/胶囊安全区、底部 Home Indicator 避让、Width-First 两侧留白）
- **标准竖屏**：`720×1280`（`9:16`，重点检纵向高度紧凑时是否上下挤压、弹窗按钮是否被裁切）

### 2.2 逐图必查 6 项视觉与工程红线

1. **文字可读性**：无缺字方块（`□`）、无文字溢出框体、无垂直/水平偏移不居中、无标题与副标题重叠。
2. **安全区与遮挡**：顶部 HUD 避让微信右上角胶囊，底部操作区避让底部指示条，悬浮图标无互相压盖。
3. **框体与进度条**：9-Slice 边框无锯齿拉伸变形，进度条在 0%/30%/100% 均呈规范形态而非菱形/尖角畸形。
4. **场景纯净度**：建筑/角色周围无异常发光圈或一闪而过的未贴图纯色调试框；正式态无残留 GM 按钮。
5. **Prefab 与脚本完整性**：核心 UI Prefab 与场景对象中 `m_Script: {fileID: 0}`（Missing Script）计数为 `0`。
6. **控制台洁净度**：全程 `read_console` 无红色 `Error` / `NullReferenceException` / Shader 缺失告警。

---

## 3. 微信小游戏认证标识符修改规范

- **核心机制**：微信小游戏（`WeixinMiniGame`）与 WebGL 在 Unity / 团结引擎中没有独立的平台包名输入框，团结 Hub 与小游戏转换插件直接按 **`com.{companyName}.{productName}`** 拼接默认主标识符。
- **修改 `ProjectSettings/ProjectSettings.asset` 认证配置时，必须同步核查并修改四处**：
  1. `companyName` 与 `productName` 对齐目标 `<Company>` 与 `<Product>`（修改前先全仓 grep 核查业务代码是否依赖 `Application.companyName` / `Application.productName` 做存档路径或日志前缀）。
  2. `expectedBundleIdentifier` 改为 `com.<Company>.<Product>`。
  3. `applicationIdentifier` 下 `Android`、`Standalone`、`iPhone` 等平台覆盖项同步统一。
  4. 修改后在编辑器刷新并验证微信导出配置中的包名一致。
