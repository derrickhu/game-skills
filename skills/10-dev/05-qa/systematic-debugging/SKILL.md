---
name: systematic-debugging
description: >-
  Diagnose stubborn game bugs, black screens, crashes, desyncs, or flaky
  failures using a four-phase root-cause workflow: reproduce and collect
  evidence, trace root cause, test one minimal hypothesis at a time, and add
  defense-in-depth regression checks. Use whenever a bug is unclear or a first
  fix attempt fails.
---

# 系统化根因排错法（Systematic Debugging）

铁律：**在定位到确凿根因之前，严禁盲改代码碰运气**。一次猜测未中，立刻停手回到取证阶段。

## 四阶段排错流程

```
- [ ] Phase 1: 取证与稳定复现（不猜，先拿一手日志/截图/报错原文）
- [ ] Phase 2: 根因追踪（沿调用链往回追，区分「表象放大器」与「真正源头」）
- [ ] Phase 3: 单变量假设验证（一次只验证一个假设，改最小代码看证据变化）
- [ ] Phase 4: 修复 + 纵深防御 + 回归防线（修根因、补兜底、写单测或沉淀进 Skill）
```

## Phase 1：取证清单（按游戏场景）

- **微信小游戏**：先跑 `wechat-devtools-logs` 读工具日志与 `boot_diag`，核对诊断时间戳是否晚于本次构建。
- **TapTap Android**：先区分「未启动/WeTest 宿主页卡死」vs「启动后黑屏」，取 `String(e)` 完整报错而非只看 `e.message`（见 `taptap-minigame-adapt`）。
- **Unity / 团结引擎**：查 `/tmp/*.log` 中第一条 `error CS` 或第一条运行时异常栈，不盯后面的连锁报错。
- **数值/状态异常**：记录最小复现种子、输入序列和首帧偏离预期的位置。

## Phase 2：根因追踪要点

- 追到**第一次状态变脏的地方**，不要在下游打补丁掩盖（例如渲染黑屏往往是纹理上传/对象销毁的连锁结果，在下游判空只是遮丑）。
- 若有“正常版本/正常端（如微信正常、TapTap 挂）”做对照，列出两端唯一差异清单逐项二分排除。

## Phase 3 & 4：单变量验证与踩坑回流

- 每次改动后必须清理临时调试文件，并拿**本轮新鲜命令/日志输出**证明修复生效。
- 凡是耗时 ≥2 轮才定位出的平台/引擎深坑，修复后顺手跑 `skillctl.py capture` 记录到 `evolution/backlog.json` 或补进对应 Skill，防止同类坑再踩第二次。
