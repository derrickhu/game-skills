---
name: parallel-worktree-dev
description: >-
  Run multiple concurrent game development tasks safely in parallel using
  same-depth git worktrees with macOS APFS CoW Library/node_modules cloning,
  hot-file partitioning, a fail-closed serial Merge Queue (wt_task.mjs), and
  main-only serialized WeChat release locking. Use when two or more tasks run
  concurrently on the same game repo, when main has uncommitted work from
  another session, when setting up parallel agent branches, or when enforcing
  safe merge-and-release serialization.
---

# 并行任务隔离与串行合入发版（Parallel Worktree Dev）

当同一游戏工程（Unity/团结或 PixiJS/TS）需要**多窗口、多 Agent 或多人并行推进多个需求**时，严禁两路任务混改同一个工作目录。统一执行「**同级 Worktree 物理隔离 → 热点文件模块化拆分 → Fail-Closed 串行合入队列 → 主分支唯一串行发版**」四段标准闭环。

## 1. 什么时候用 `wt_task.mjs` vs `/teamwork`

| 并行形态 | 推荐方案 | 原因 |
|---|---|---|
| **同一需求拆 2–5 个子模块同时做** | 直接用 **`/teamwork`**（主控统筹 + Worker 自动 `share` 工作副本） | 主控天然划分文件边界并统一验收收口，免手工管分支 |
| **多独立对话窗口并行推进不同需求 / 主目录已有未提交改动** | 走本技能 **`wt_task.mjs`**（同级 `git worktree` + `task/<slug>` 分支） | 各自独立编译/测试/提交，谁先过门禁谁先通过 Merge Queue 合入 `main` |

## 2. 标准四步执行流（Zero-Hardcode 通用脚本）

脚本路径：`"$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs"`

```bash
# 1. 开工前体检：主目录是否干净、是否有活跃并行 worktree 或合入/发版锁
node "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs" \
  status --project <工程目录>

# 2. 切出同级隔离 worktree（.wt-<repo>-<slug> + task/<slug> + APFS 秒级克隆 Library 与 node_modules）
node "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs" \
  start <task-slug> --project <工程目录>

# 3. 在隔离 worktree 内独立开发、跑编译/单测/UI 审美审计，并通过 git commit 固化本任务提交

# 4. 串行合入队列（加合并锁 → 拉齐 main → rebase → 变基后二次过门禁 → ff-only 推 main → 清理 worktree；
#    若主工作区正被另一并行任务脏改，自动切换远端快进直推 `origin/main`，零触碰脏主工作区且永不把功能滞留在旁路分支）
node "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs" \
  land --project <worktree目录> [--verify "<门禁命令>"] [--release --desc "<迭代摘要>"]

# 5. 按需清理已合入的残留 worktree
node "$DEV_SKILL_ROOT/skills/00-foundation/01-orchestration/parallel-worktree-dev/scripts/wt_task.mjs" \
  clean --project <工程目录> --all-merged
```

### 为什么强制「同级目录深度」+「APFS 零拷贝」？
1. **相对依赖 0 改写**：默认建在主仓同级 `.wt-<repo>-<slug>`，与主仓目录层级严格一致，Unity `Packages/manifest.json`（如 `file:../../../publish_sdk/packages/sdk-unity`）与 `package.json`（`file:../publish_sdk/packages/sdk-ts`）直接生效，不产生任何脏 diff。
2. **Unity 秒级就绪**：macOS APFS 上用 `cp -c -R` 克隆 `Library/` 与 `node_modules/`（约 1–2 秒、约 0 额外磁盘占用），并自动清除 `UnityLockfile` / `ArtifactDB-lock`，独立隔离 `tmp/unity_verify/` 与 `tmp/ui_audit/`，彻底杜绝并发踩踏。

## 3. 架构防冲突红线（减少 90% Rebase 冲突）

详见 [references/parallel-and-release-architecture.md](references/parallel-and-release-architecture.md)，核心三条：

1. **热点 C# 类按域 `partial` 拆分**：禁止继续向 1000+ 行单文件（如 `PlayerData.cs`、`ModalOverlays.cs`）堆叠无关业务；新功能拆独立 `PlayerData.<Domain>.cs` 与独立弹窗/视图类。
2. **测试一功能一文件**：新增单测新建 `<Feature>Tests.cs`，严禁所有并行任务往 `MetaSystemsTests.cs` 末尾同一处追加。
3. **二进制衍生产物不并行手改**：字体子集 `.ttf`、四端版本号、微信导出产物遵循「分支只改文本源、合入 `main` 后统一重生成」。

## 4. 唯一串行发版通道（Release Serialization）

- **主分支独占发版**：`wechat-minigame-export/scripts/release_wx.mjs` 已内置两道保险丝：
  1. **非主分支/worktree 拦截**：默认拒绝在 `task/*` 或 linked worktree 直接执行微信导出/上传（防半成品覆盖体验版；仅紧急真机联调可显式传 `--allow-branch-release`）。
  2. **跨进程串行排队锁**：以 `~/.config/wechat-devtools-upload/locks/<repo>.lock` 实现自动排队（每 5s 轮询，死 PID / 超时陈旧锁自动回收），并在**获锁后**再递增版本号，彻底杜绝双任务版本号撞车、`/tmp/*_wx_shadow` 互踩与开发者工具 HTTP v2 并发报错。
- 绿灯项目合入时直接执行 `wt_task.mjs land --project <wt> --release --desc "<摘要>"`，实现「先串行合入 `main` → 再串行导出传 CDN 传体验版」无缝衔接。
