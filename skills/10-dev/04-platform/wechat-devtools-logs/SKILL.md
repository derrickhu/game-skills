---
name: wechat-devtools-logs
description: >-
  Read WeChat DevTools (微信开发者工具) logs on this Mac to self-check minigame
  failures: upload errors (80051), compile errors, boot diagnostics, and
  MiniProgramError. Use when a WeChat minigame fails to upload, preview, or
  boot, when the user pastes a 开发者工具 console/启动诊断, or after changing
  xiaochu2 / any wx minigame and you need to verify the simulator yourself.
---

# 微信开发者工具日志自查

改完微信小游戏、或用户贴了工具报错之后，先读本机工具日志，再判断要不要改代码。调试器面板本身不会落成一份完整 console 文件。

## 先跑脚本

```bash
python3 ~/.cursor/skills/wechat-devtools-logs/scripts/read_logs.py
```

只看某个存档键（灵宠消消塔 2 的启动诊断）：

```bash
python3 ~/.cursor/skills/wechat-devtools-logs/scripts/read_logs.py --key xiaochu2_boot_diag
```

脚本会打印：当前用户数据目录、服务端口是否打开、最近的工具报错、模拟器存储里匹配的键。不要自己重新猜路径。

## 两类日志，不要混

| 来源 | 位置 | 能看到 | 不能看到 |
|---|---|---|---|
| 工具日志 | `<用户数据>/WeappLog/logs/*.log` | 上传失败、编译、工具自身 ERROR。例如 `80051 source size exceed max limit` | 游戏 `console.log`、爆栈堆栈 |
| 模拟器存储 | `<用户数据>/WeappSimulator/WeappStorage/storage_*.json` | 游戏主动 `setStorageSync` 的键 | 调试器里每一条 console |

用户数据目录在 `~/Library/Application Support/微信开发者工具/<hash>/`。hash 不固定，以脚本选中的「最近写过 WeappLog」的目录为准。

灵宠消消塔 2 把启动过程写在键 `xiaochu2_boot_diag`。成功时末尾有 `boot-ok`。`host.onError:` 后面才是运行期错误。这是游戏写进去的，不是工具自动抓的 console。

## 自查顺序

1. 跑上面的脚本。
2. 工具日志里有上传/编译错误：按那个错误改（体积、分包、appid），不要当成游戏逻辑异常。
3. 存储里的启动诊断：
   - 有 `boot-ok`：游戏已经进主流程。后面的 `could not be cloned`、`ide:///extensions/appservice` 是开发者工具克隆日志失败，不是玩家侧崩溃。
   - 停在 `boot-ok` 之前，或有 `main.catch` / `game-bundle 失败`：才是启动失败，按最后一行往下查。
   - 诊断文件的修改时间早于你这次构建：模拟器还没加载新包，先让用户在工具里重新编译，不要把旧诊断当成这次结果。
4. 脚本若写明「服务端口关着」：不能替用户点编译，也拉不到调试器全量 console。需要用户在开发者工具打开「设置 → 安全设置 → 服务端口」。不要自己改 `WeappLocalData` 里的设置。

## 不要做的事

- 不要用系统 `node` 跑 `wechatwebdevtools.app/Contents/MacOS/cli.js`。官方 `cli` 脚本找的 `Contents/MacOS/node` 不存在，系统 node 跑这个入口没有可用输出。
- 不要把 `lsof` 里的 Node inspector（`/json/list` 返回 `node.js instance`）当成游戏控制台。
- 模拟器 HTTP（日志里的 `SimulatorHttpService Create server success <端口>`）没有授权时返回 403，不是 console API。
- 存储 JSON 里有玩家存档。只摘脚本打出的诊断键，不要把存档内容写进回复。
