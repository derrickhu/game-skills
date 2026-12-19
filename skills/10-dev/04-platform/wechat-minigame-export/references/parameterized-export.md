# 参数化影子导出（任意团结工程）

把硬编码的 `code_2` 换成工程变量。默认值仍以 `code_2` 为参考实现。

## 变量

| 变量 | 含义 | 示例 |
|---|---|---|
| `PROJECT_ROOT` | 团结工程绝对路径 | `$DK_PROJ/code_2` 或 `$DK_PROJ/code_3` |
| `SHADOW_DIR` | 影子工程目录 | `/tmp/$(basename "$PROJECT_ROOT")_wx_shadow/` |
| `EXPORT_METHOD` | `-executeMethod` 入口 | 工程内微信导出静态方法 |
| `LOG_FILE` | batchmode 日志 | `/tmp/$(basename "$PROJECT_ROOT")_wx.log` |
| `CDN_UPLOAD` | 导出后上传脚本 | `$PROJECT_ROOT/tools/upload_cdn.mjs`（若有） |

环境变量约定：`DK_PROJ` 指向工作室项目根（各人机器不同，不要把个人 home 路径写进 skill）。

## 步骤模板

1. 确认 GUI 编辑器进程带着 `-projectpath $PROJECT_ROOT` 且无 `-batchmode` → **不要动它**。
2. 同步到影子目录（保留影子 `Library`）：

```bash
rsync -a --delete \
  --exclude='Library' --exclude='Temp' --exclude='Build' \
  --exclude='wechat-minigame' --exclude='Logs' --exclude='.git' \
  "$PROJECT_ROOT/" "$SHADOW_DIR"
rm -f "$SHADOW_DIR"/Library/*-lock "$SHADOW_DIR"/Temp/UnityLockfile
```

3. 影子工程 batchmode 导出（**必须** `-buildTarget WeixinMiniGame`）：

```bash
/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
  -batchmode -nographics -quit \
  -buildTarget WeixinMiniGame \
  -projectPath "$SHADOW_DIR" \
  -executeMethod "$EXPORT_METHOD" \
  -logFile "$LOG_FILE"
```

4. 成功（exit 0，日志含转换成功字样）后拷回：

```bash
rsync -a --delete "$SHADOW_DIR/wechat-minigame/" "$PROJECT_ROOT/wechat-minigame/"
```

5. 若工程有 CDN 脚本：先 `--dry-run` 再正式上传。团结微信线通常要同时传：
   - 首包 `{md5}.webgl.data.unityweb.bin.txt`
   - `StreamingAssets` 图包/音频

缺首包 → 开发者工具 404 / `start game fail`；缺 StreamingAssets → 能进但角色/场景缺失。

## 工程差异

- 导出方法名、CDN 桶路径、ArtCdn 布局因工程而异；先读该工程 Editor 脚本与 `tools/`，不要假设都叫 `Liangshan.EditorTools.WxMiniGame.Export`。
- 新工程先过 `unity-tuanjie/references/wechat-project-checklist.md`。

## WXGameKit

当微信 game.js 引入 wx-game-kit 和 ./framework 时，按入口使用 framework.js。检查 wx-game-kit/config.json 的应用 ID、首包大小、代码与首包哈希字段。非拆分包按配置选择同名 WASM。模拟微信宿主后必须捕获框架提交的实际导入表，逐项匹配解压编译后的 WASM。共享 CDN 同步完成后，用 verify_minigame_export.mjs 验证远程首包 HTTP 200 与非空响应大小。分包加载不请求远程首包。旧入口沿用原来的校验流程。

实证覆盖一套 Unity WXGameKit 的压缩远程首包与未拆分代码。旧文件名查找失败时，按入口验证得到 768/768，两个下载名均返回 200。隔离副本去掉一个导入或改错代码哈希时都必须失败。若模板改变了命名、前缀、分包或请求方式，先核对真实加载路径并补对应样本。沙盒不能证明手机首帧和插件运行成功。

## 微信版本中心回执

经用户授权同步版本资料的项目，可在工程根目录放置 `wechat-release.json`，格式为 `{"gameKey":"<GameOS 游戏标识>","appId":"<微信小游戏 AppID>"}`。只填标识，凭据由工作室原有配置提供。该文件用于选择回读校验，不能授予对外操作权限。未配置的工程沿用原有上报逻辑。显式跳过上报、预览和单纯打开工程不访问版本中心。

微信上传有回执后，按游戏和微信平台读取管理端列表，校验 AppID。若版本高于已登记的最新版本，最多登记一次，再读列表核对版本、说明、首包地址、包体和提交号。已有同版且信息一致时只读确认。列表滞后、存在更新版本或同号资料冲突时保留微信回执，排查管理端，避免再次提交同一个包。发生超时先查写入结果，确认缺失后才补报。检查验收和审核状态时按日志来源与时间区分后续操作。移除项目配置可恢复默认上报方式。

实测一套团结 WXGameKit 项目，管理列表落后于微信体验版。单次补报后查到唯一记录，后续只读复核时保留已提审状态。用 `node --test scripts/wx_release_receipt.test.mjs` 模拟重复、冲突、超时及列表滞后。其他版本中心接口结构与跨项目可用性待验证。
