---
name: wechat-minigame-export
description: >-
  Export Tuanjie/Unity WeChat minigames via a shadow project without closing the
  open GUI editor. Use when the user says 导出微信, 打微信包, 微信小游戏导出, or asks
  to run WxMiniGame.Export for code_2/code_3/other Tuanjie projects. Never kill
  or quit the GUI editor.
---

# 微信小游戏导出（编辑器不用关）

团结 GUI 编辑器开着目标工程时照样导出。不要 `kill`、不要 SIGTERM、不要让编辑器退出。

同一工程不能再开第二个团结进程。正确做法：同步到影子目录 → 影子里 batchmode 导出 → 拷回 `wechat-minigame/`。

## 任意工程（推荐）

参数化步骤、变量表、`-buildTarget` 要求见：

- [references/parameterized-export.md](references/parameterized-export.md)
- 新工程前置：`unity-tuanjie` 的 `wechat-project-checklist` 参考页

## 参考实现（code_2）

以下为 `code_2` 对照命令；其它工程替换路径与 `-executeMethod`。

1. 确认 GUI 仍开着原工程，不要动它。
2. 同步影子（不覆盖影子 `Library`）：

```bash
rsync -a --delete \
  --exclude='Library' --exclude='Temp' --exclude='Build' \
  --exclude='wechat-minigame' --exclude='Logs' --exclude='.git' \
  <PROJECT_ROOT>/ /tmp/c2_shots/
rm -f /tmp/c2_shots/Library/*-lock /tmp/c2_shots/Temp/UnityLockfile
```

3. 影子导出（首次编 WASM 可能十几分钟）：

```bash
/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
  -batchmode -nographics -quit \
  -buildTarget WeixinMiniGame \
  -projectPath /tmp/c2_shots \
  -executeMethod Liangshan.EditorTools.WxMiniGame.Export \
  -logFile /tmp/c2_wx.log
```

4. 成功后拷回 `<PROJECT_ROOT>/wechat-minigame/`。

5. 导出后必须上传 CDN（有脚本时）：

```bash
node tools/upload_cdn.mjs --dry-run
node tools/upload_cdn.mjs
```

同传两类：首包 `{md5}.webgl.data.unityweb.bin.txt`（缺则 404 起不来）与 `StreamingAssets`（缺则角色/场景缺失）。详见 `minigame-cdn-subpkg`。

## 不要做的事

- 不要对 GUI 编辑器发 `kill`。
- 不要因为编辑器开着就回复「导出未跑」。
- 包体超限只汇报，不当导出失败，也不降贴图。
- 开发者工具报错用 `wechat-devtools-logs`。
