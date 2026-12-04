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
