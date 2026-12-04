# 新手指引架构（Tutorial 三件套）

参考实现：`jiancai-rosa`（账号级完成最完整）、`srpg-rosa`（云档 hydrate 变体）、`game2D_huahua` / `hot-pot`。

## 1. 三件套职责

| 模块 | 职责 |
|---|---|
| Manager | 步骤机。过程进度写存档 `tutorialStep`；**完成态另写账号后台** |
| Overlay | 镂空暗区、手指、气泡。挂 `Game.stage`，zIndex=20000，高于 OverlayManager(10000) |
| Guard | 当前步白名单。非法操作 toast + 埋点，不要静默吞 |

场景/面板用 `register(id, () => target)` 提供镂空和手指坐标。弹窗 `bringToFront` 后 Overlay 必须 `ensureTop()`。

## 2. 账号级完成（硬规则）

走过一次之后：清本地缓存、换机、同一平台账号登录 → **都不得重走**。只写本地 `tutorialStep=99` 不够。

正确做法：

1. 存档字段 `tutorialStep`（过程可断点续）
2. 玩家文档顶栏 `tutorialCompleted`，**只增不减**（除非 GM `resetTutorial`）
3. 完成当下调 `POST /tutorial/complete`，再 `flushNow('tutorial-complete')`
4. pull 时若标记为真或 step≥99，进场景前把 step 提成完成
5. 服务端 push：已完成则拒绝用 step=0 盖掉标记
6. 缺 `tutorialStep` 的老档按「已完成」处理

`cacheOnly`（启动超时/拉云失败）时：仍可调 `/tutorial/complete` 只置位；**禁止**把刚 `defaultSave()` 的空档推上去盖云端。权威未确认时先 hold，不要立刻当新号开教程。

GM「清档」：重置后台标记 + 默认档 + `flushNow`，并 `TutorialManager.start()`。玩家清缓存没有这条路径。

## 3. Overlay 点击避坑

- 镂空：四块矩形拼暗区，洞不画 = 点到下层。
- **「点空白继续」禁止画不镂空全屏 static dim**：指引 z=20000 会把面板点击吃光。该步从 `usesMask()` 排除，再加 `alpha=0.001` 全屏捕获层，回调面板自己的关闭/下一步。
- 气泡、角色、手指：`eventMode='none'`。
- 打开的面板若自己能教，先不要出手指引，关了再 `refresh()`。
- 自由步（自己逛）不要全屏遮罩。
- 详情/Modal 开着时不要按底下格子挖洞挡点击。

## 4. 变体提示

- **huahua**：analytics 监听要早于 `TutorialManager.start()`。
- **srpg-rosa**：可用云同步 `meta.tutorialStep` + `hasLeftTutorial` hydrate 防换机带着名册重走；新项目仍优先独立 `tutorialCompleted`。
- 关卡内机制引导可用本地 flag，但**账号主新手**仍按账号级完成。

## 5. 检查清单

- [ ] 完成会打后台标记，且 pull 能读回来
- [ ] 清缓存 + 换机不重走（同平台账号）
- [ ] 「点空白」步没有全屏 static dim
- [ ] Overlay 在所有弹窗之上
- [ ] Guard 白名单覆盖当前步允许的操作
- [ ] GM 清档能重置；普通清缓存不能
