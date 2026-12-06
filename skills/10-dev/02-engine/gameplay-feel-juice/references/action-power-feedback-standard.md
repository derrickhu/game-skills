# 全操作强感知战力反馈闭环标准（Universal Actionable Strong-Perception Power Feedback Standard）

沉淀自《刷宝大侠》（`code_4` v1.0.20）对标《无尽宝藏》《寻道大千》《英雄没有闪》的数值与正反馈专项复盘。核心法则：**凡提供给玩家的任何可操作养成入口（装备替换、槽位强化、伙伴/剑灵升级升星、心法天赋、符文、经脉赐福、境界渡劫等），必须在「操作前 → 操作瞬间 → 操作后」形成 100% 诚实、肉眼秒感知的战力增长闭环，绝不允许玩家点了 10 次升级却浑然不知变强了多少。**

---

## 1. 典型反模式（真实线上复盘根因）

1. **战力飙升横幅被系统殿堂遮蔽（最致命隐身坑）**：
   - 主界面挂了 `PowerSurgeBanner`，但 `TickBanners` 里写了 `bool blockedByOverlay = (_router.CurrentDrawer != DrawerKind.None);`，导致玩家在武学殿、剑灵阁、强化页、境界渡劫窗内疯狂点击升级时，**全局战力飙升条被强制隐藏为 `alpha = 0`**，回到主界面才发现战力涨了。
2. **操作前零战力预期**：
   - 升级按钮只写 `攻击 32 → 37` 或 `强化 (120铜)`，不告诉玩家点完这一刀总战力到底涨 `+1,850 (+2.4%)` 还是 `+12`，决策无爽感。
3. **战力数字只瞬切不滚动**：
   - 战力条写死 `_txtBannerPower.text = basePower.ToString()` 从未做里程表滚字动画，缺乏数字跳升的多巴胺张力。
4. **单次点击边际收益被稀释到无感（`< 0.3%`）**：
   - 局外系统只有平直固定值（如后期剑灵每级 `+80 ATK` 对比装备 `+20,000 ATK`），或乘区副属性（暴击/暴伤/套装/技能增伤）没纳入战力公式，玩家点满一个大系统战力纹丝不动。
5. **局部与全局脱节**：
   - 装备对比卡只比 `newItem.Power - curItem.Power`（单件裸分），忽略拆散 4/6 件套装造成的真实总战力下降，绿色向上箭头欺骗玩家越换越弱。

---

## 2. 业界顶级四维强感知反馈铁律（全部游戏通用基座）

### 铁律 1：操作前 0 误差战力预演（Before-Click Exact Preview）
- 在纯逻辑层暴露零副作用的统一快照评估接口 `EvaluateHeroStatsSnapshot(...)` 与各养成预演函数：
  - `PreviewEquipPowerDelta(candidate)`（必须临时替换槽位并完整重算 2/4/6 套装、槽位强化倍率、软溢转化，且与**新鲜基准态**作差防缓存陈旧，杜绝拆散套装伪提升）；
  - `PreviewSpiritLevelUpPowerDelta` / `PreviewSpiritStarUpPowerDelta` / `PreviewSlotEnhancePowerDelta` / `PreviewTalentNodePowerDelta` / `PreviewRealmBreakthroughPowerDelta`。
- UI 规则：
  - **高价值按钮或卡片内直接亮出 `预计战力 +1,850 (+2.4%)`**（或按钮双行 `升级 (25红晶)\n战力 +1,850`），让玩家在按下前就看见确定性回报；
  - 预演值与点击后的实际 `after.TotalPower - before.TotalPower` 必须由 EditMode/Vitest 单元测试强锁 **`0` 整数误差**。

### 铁律 2：全界面最顶层 0ms 全局战力飙升滚字横幅（Top-Most Odometer Surge Banner）
- **Z-Order 严禁被任何殿堂/子弹窗遮挡**：
  - 绝不可因 `CurrentDrawer != None` 隐藏横幅！仅在全屏 Boss 胜利结算或五幕抽卡特写演出时主动避让；
  - 每次触发与 Tick 激活态都执行 `SetAsLastSibling()`，设置 `CanvasGroup.blocksRaycasts = false`（零点击阻挡）；
  - 在全屏殿堂内自动定位至上三分之一净空焦区（避开顶栏标题/资源条/关闭钮与左上/右上铭牌，零重叠），主战场则停靠于血条/Boss 条正下方。
- **里程表滚字 + 连点累加 + 百分比脉冲**：
  - 使用 `EaseOutCubic`（`0.40–0.45s`）从 `_rollStart` 丝滑滚至 `_targetPower`；
  - 短时间连点或长按连升期间**不新建多条飘字堆叠**，而是复用同一横幅持续累加 `+_accDelta` 并叠加轻弹性缩放冲击（`1.16×`）；
  - 当累计涨幅 `≥ 0.5%` 时同步显示百分比徽标（如 `+12,480 (+4.2%)`），大跨度数字配 `BestFit` 防溢出截断。

### 铁律 3：对象原地多感官反馈（Local Subject Multi-Sensory Pop）
- 除了顶部全局战力横幅，被升级的对象本体（如剑灵大舞台、心法节点、强化槽位、角色纸娃娃）同帧触发三重局部反馈：
  1. **原地属性浮标**：在对象上方弹出零 GC 可累加微胶囊（如 `战力 +1,850 · 攻+85 血+620`），上浮 `44px` 缓出；
  2. **体态与光效呼应**：角色/剑灵执行轻跃/演武扫光冲击波；
  3. **阶梯升调音效**：连升走半音/五声阶梯升调 SFX（`PlayCombo`，`1.00 → 1.50`），绝不单调机械重复。

### 铁律 4：真实可感知的边际点击收益底线（Perceptible Marginal ROI Floor）
- 视觉反馈只是放大器，底层数值必须真诚支撑：
  - 核心养成每 1 次有效点击应带来可感知战力增量（前期 `≥ +1.0%`，中后期普通单级 `≥ +0.4%`，星级/境界/大节点突破 `≥ +4% ~ +12%`）；
  - 副属性触顶必须接入**软超溢转化**（如暴击 `> 78%` 转暴伤、吸血 `> 28%` 转气血上限），确保玩家后期每次点下升级永远不会看到 `+0`。

---

## 3. 自动化验收双门禁（必须落入单测与实机 TDD）

1. **静态/逻辑单测（EditMode / Vitest）**：
   - 断言所有 `Preview*PowerDelta` 与实际执行结果 `0` 整数误差；
   - 断言 `PreviewEquipPowerDelta` 能正确识别「单件微涨但拆散 6 件套」返回 `< 0`；
   - 静态守卫 `PowerSurgeBanner` 源码不含 `CurrentDrawer != None` 遮蔽逻辑，且具备 `SetAsLastSibling()` 与里程表滚字插值。
2. **实机双分辨率 TDD 门禁（`game-tdd-test-agent`）**：
   - 在殿堂培养页场景中真实执行一次升级动作，通过 `VerifyFlowContract` 强校验 `PowerSurgeBanner.activeInHierarchy && CanvasGroup.alpha >= 0.5f`，同时核验零文字重叠、零出框（特别针对高星级 5★ 传说/神话木纹牌匾与品阶龙纹画框做极限压力截图目检）。
