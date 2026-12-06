# 并行研发架构与串行发版工程指南

本文沉淀多 Agent / 多窗口并行开发游戏工程（Unity/团结 + PixiJS/TS）的架构防冲突策略、Merge Queue 故障处置与串行发版规范。

---

## 1. 热点文件物理拆分规范（File-Ownership Partitioning）

Worktree 解决的是「工作区、编译缓存与构建产物互踩」；要进一步消除 `rebase` 阶段的人工解冲突，必须将高频碰撞的 God File 按业务域物理拆分：

| 易冲突热点 | 推荐拆分范式 | 收益 |
|---|---|---|
| `PlayerData.cs`（1500+ 行大类） | C# `partial class PlayerData`：`PlayerData.Core.cs` / `PlayerData.Team.cs` / `PlayerData.Shop.cs` / `PlayerData.Gm.cs` / `PlayerData.Rank.cs` | 编队、商店、GM 三路并行改动 0 行交集 |
| `ModalOverlays.cs`（多弹窗聚合） | 按弹窗拆独立文件：`GmOverlayView.cs` / `ProfileHubModal.cs` / `CheckinModal.cs` | 改 GM 与改个人中心互不碰同一文件 |
| `MetaSystemsTests.cs`（单一大测试类） | 按功能建独立测试文件：`TeamDragTests.cs` / `GmWipeTests.cs` / `ShopLiveOpsTests.cs` | 消灭「都在文件末尾追加 `[Test]`」导致的 100% 末尾冲突 |
| `balance.json` / 活服 JSON | 大型活动独立落盘 `docs/liveops/<event>.json` 或分域配置表，避免双任务同改一块 JSON | 降低配置文件合并冲突 |
| 子集字体 `.ttf`（二进制不可 merge） | 分支只增补文本字表（如 `tools/font_subset_chars.txt` 或源码文案），合入 `main` 后再执行一次字库构建脚本 | 彻底消除 `.ttf` 二进制冲突与漏字 |

---

## 2. 串行合入队列（Merge Queue）状态机

`wt_task.mjs land` 严格按以下 Fail-Closed 状态机运行，任何一步失败均保证 `main` 零污染、worktree 零半成品变基残留：

```mermaid
flowchart LR
    A["校验 worktree 干净且已 commit"] --> B["获取原子 merge.lock"]
    B --> C["校验主工作区在 main 且 0 脏改动"]
    C --> D["git fetch + main ff-only 对齐 origin/main"]
    D --> E["worktree git rebase main"]
    E -->|有冲突| E1["自动 rebase --abort 释放锁并列冲突文件"]
    E -->|无冲突| F["变基后在 worktree 复跑编译/单测门禁"]
    F -->|失败| F1["释放锁并阻断合并（main 不受影响）"]
    F -->|通过| G["main ff-only 合并 + git push origin main"]
    G --> H["清理 worktree 与本地分支 + 释放锁"]
    H -->|"可选 --release"| I["在 main 触发 release_wx.mjs（排入 release.lock 队列）"]
```

### 异常场景处置表

| 场景 | 工具行为 | 处理方式 |
|---|---|---|
| 主目录已有未隔离的脏改动 | `land` 立即熔断拒绝，打印脏文件清单 | 等主目录任务收口或将其改动暂存/迁出后再 `land` |
| `rebase` 冲突 | 自动 `git rebase --abort` 恢复原状，列出冲突文件 | 进入该 worktree 手动 `git rebase main` 解冲突并复测后重新 `land` |
| 变基后 `unity:verify` / 单测失败 | 阻断合并与 push，保留 worktree | 在 worktree 内修复合并引起的语义回归、提交后再 `land` |
| 另一进程崩溃留下死锁 | 自动检测 `pid` 存活（`ESRCH`）与锁龄（`> 30min`），自动回收 | 无需手工删锁，自动恢复 |

---

## 3. 串行发版闸门（Release Serialization SOP）

为什么必须强制串行发版且仅限 `main`？

1. **版本号单一真相源防撞车**：微信上传版本号、Unity `ProjectSettings.bundleVersion`、启动页水印与运行期显示必须四端一致。两路并发读取同一旧版本会算出相同 `Z+1`，导致后传包覆盖先传包或版本倒挂。
2. **影子目录互斥**：团结导出共享 `/tmp/<slug>_wx_shadow`，并发 `rsync` 会直接破坏 WASM 导出。
3. **体验版代码完整性**：只有 `main` 包含全部已合入特性；在分支直接发版会把其他已合入特性回退掉。

### `release_wx.mjs` 内置保护机制
- **主分支/主工作区守卫**：自动检查当前目录是否为 linked worktree 或非默认主分支（`main`/`master`）；违规直接拒绝（紧急真机联调需显式传 `--allow-branch-release`）。
- **项目级跨进程排队锁**：锁路径 `~/.config/wechat-devtools-upload/locks/<repo-slug>.lock`；并发触发时按每 5 秒轮询排队（默认等待 `--lock-wait 600` 秒，`--no-wait-lock` 可改为立即失败），死 PID 或超过 45 分钟陈旧锁自动回收。
- **获锁后定版本号**：`resolveNextVersion` 严格在拿到发版锁之后执行，确保排队的第 2 次发版读取到第 1 次发版写入的最新版本并正确递增至 `Z+2`。
- **发版后版本号回写同步**：绿灯发版在 `main` 写入新版本号后，须在 `main` 补一笔轻量提交（如 `chore(release): sync version vX.Y.Z`）并推送远端，避免后续并行任务 `land` 时因主工作区有未提交的版本号改动被拦截。
