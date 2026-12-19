---
name: gameplay-feel-juice
description: >-
  Add and tune game feel (juice) across engines: diegetic object-first
  micro-interactions, material-matched feedback & foley, bidirectional target
  anticipation, 3-beat lane-safe serve transitions, currency-to-HUD flight with
  top +N popups, hit-stop, trauma-based screen shake, squash-and-stretch, eased
  tweens, all-4-edges clamped floating damage numbers, zero-hitch rapid-tap
  upgrade loops, industry-top 5-act gacha summon ceremonies, and audio-visual
  sync. Use when combat, clicking, scooping, sorting, cafe/tray serving,
  upgrading, gacha reveals, merging, or matching feels flat, stiff, laggy,
  cluttered, cheap, or visually mismatched.
---

# 跨引擎手感、抽卡演出与打击感调优（Game Feel & Juice）

适用于 Unity/团结 与 PixiJS/TS 各类动作、塔防、消除、卡牌与合成小游戏。原则：**反馈必须服务可读性与情绪峰值，高频操作零卡顿、高价值瞬间有仪式感**。

> 分工联动：
> - 2D 战斗/抽卡手绘纯黑底光学 VFX 提取与亮底双通渲染，见 [`game-vfx-pipeline`](../../03-art-audio/game-vfx-pipeline/SKILL.md)；
> - 批量短音效生成与 EBU R128 母带校准，见 [`game-sfx-gen`](../../03-art-audio/game-sfx-gen/SKILL.md)；
> - **抽卡五幕召唤仪式、高速养成零卡顿连升与战斗飘字四边数学夹紧完整规范**，必读 [`references/gacha-summon-ceremony-standard.md`](references/gacha-summon-ceremony-standard.md)；
> - **全操作强感知战力反馈闭环标准**（操作前 0 误差 `预计战力 +Δ` 预演 → 全殿堂最顶层 0ms 里程表滚字战力飙升横幅 → 对象原地属性浮标与升调连击 SFX → 可感知边际收益底线），必读 [`references/action-power-feedback-standard.md`](references/action-power-feedback-standard.md)；
> - **秘境/副本全链路四态仪式、差异化实景与防吞点/防秒退标准**（`DungeonIntro ≥ 1.15s` + 0 帧瞬切实景 + 多段锁血防高战秒退 + `DungeonResult` 大结算与一键连冲 + 零周期重建大厅），必读 [`references/dungeon-ceremony-and-anti-instant-exit.md`](references/dungeon-ceremony-and-anti-instant-exit.md)；
> - **场景原生微交互、克制留白与货币飞入 HUD 标准**（物体本体优先禁万能爆炸/爆汁贴图跨玩法乱糊、材质-反馈强映射、起手 0ms 双向目标呼应、三拍同列零穿插退入场、去大团静态彩带挡盘、局内货币飞入顶栏 + 原地 `+N` 闭环），必读 [`references/diegetic-micro-interaction-standard.md`](references/diegetic-micro-interaction-standard.md)。

## 1. 反馈五要素与小游戏基准参数

| 维度 | 推荐区间 | 实操要点 |
|---|---|---|
| **输入瞬时响应** | 0–30ms 内出视觉+声音 | UI 按下先缩放到 `0.94` 再回弹；高频升级钮在 `OnPointerDown` 响应首级 + 长按加速连升；短音效先裁首部静音（走 `game-sfx-gen`）并关闭语义主钮默认 `ui_click` 防叠音 |
| **打击顿帧（Hit-Stop）** | 普攻 0–30ms；暴击/处决/抽卡逆袭 45–80ms | 只冻受击/演出表现，避免高频群攻叠加像卡顿；抽卡「逆袭变彩」用 `65ms` 凝固顿帧接天雷爆发 |
| **震屏（Trauma Shake）** | 轻击 2–4px / 80ms；大招/逆袭 8–24px / 220ms | 用衰减曲线算偏移并设上限，绝不叠加发散 |
| **挤压拉伸（Squash & Stretch）** | 保持面积守恒（如 `1.15 × 0.87`） | 升级跃动、合成弹出、起跳落地、受击闪白（60–90ms）配合使用 |
| **数字与连击节奏** | 飘字 0.5–0.8s 弧线淡出 | 雕刻数字/暴击徽章须优先采用超粗 Q 萌圆润重体（如 `LilitaOne` + 思源柔黑 Bold/Heavy，靠原生粗圆骨架 + 清晰外描边 `4–5px` + 3D 立体投影保锐利可读，**严禁叠加过厚形态学膨胀 `plump` 或内圈亮边把 `0/6/8/9` 孔洞与中文「总伤害」笔画糊死**）；高连击/回合总伤害在上板区叠放放射星芒 + 双层冲击环 + 金屑爆发并随连击阶梯放大，同时计入 `PeakScale + Shake + Rise` 做**四边屏幕数学夹紧**，绝不甩出屏边 |

## 2. 音画协同与精准锁敌连贯受击清单

- 同一动作拆三拍：**前摇（蓄力/起手）→ 命中帧（闪白 + 音效 + 粒子 + 飘字同帧触发）→ 回收（弹性复位）**。
- **精准锁敌 + 逐弹连贯受击铁律**：所有普攻/大招弹道必须从释放者武器/躯干位平滑起飞，收敛聚焦于怪物实时胸腹中心（`CenterWorld`，离散 ≤ `±14–26px`，严禁大招箭雨飘散 ±70px 打空地或岩浪停在脚前）；多段攻击（三连箭/双冰矛/双火球/五柱地刺）**每一段命中**都必须同步触发怪物微型白闪、方向性击退与贴身受击十字光环/火花，主命中叠加 `22–45ms` 单体受击顿帧 + 高白热转元素闪光 + 实感击退（注意：1024px 源空间的骨骼位移经 ~0.27× 缩放后需给足 `~110px` 才能呈现 ~30px 肉眼可见后仰，不可误填 18px 导致纹丝不动）。
- 连击/连消/连续升级时对同一短音效做阶梯升调（如五声/半音阶 `1.00 → 1.50`），避免高频重复听觉疲劳。
- 失败/受击与胜利/抽卡/升级的色调和缓动曲线区分明显；高价值结算与抽卡高潮主动 `DuckBgm(0.12–0.24)` 托起主体音。

## 3. 性能与防卡顿红线

- 飘字、命中粒子、拖尾全部走对象池或上限限流，禁止热点路径每帧重建层级。
- 高频养成按钮（升级/强化）**严禁每次点击 `ClearChildren` 重建整页或同步连写多次 `Save()`**：必须采用**缓存引用原位刷新 + 防抖存盘（`0.35s` 合并 + 离场/`onHide` 强制冲刷）+ 独立不销毁的特效浮层**。
- 屏幕同时触发大量爆炸或长按连升时，对震屏、微信短震动与同类型 SFX 做节流合并，防止爆音和跨桥掉帧。

## 4. 全操作强感知正反馈底线（任意可操作养成必配）

- **操作前可见预期**：升级/升星/强化/渡劫/换装前，通过纯逻辑零副作用预演精准亮出 `预计战力 +Δ (+X%)`（换装必计入套装羁绊，杜绝单件微涨拆散 6 件套误导玩家），单测锁死 `0` 整数误差。
- **全殿堂置顶滚字战力条**：`PowerSurgeBanner` 严禁被系统殿堂/弹窗隐藏（仅避让全屏胜利结算与抽卡五幕特写），`SetAsLastSibling()` + `blocksRaycasts = false` 置顶浮现，`EaseOutCubic` 里程表滚字 + 连点累加 `+_accDelta (+X%)`。
- **局部原地响应**：升级瞬间同步触发对象本体原地 `+战力/+攻/+血` 浮标、微跃/扫光与升调连击音效（详情见 [`references/action-power-feedback-standard.md`](references/action-power-feedback-standard.md)）。

## 5. 秘境/副本全链路仪式与防吞点/防秒退底线

- **大厅零吞点**：秘境/副本大厅严禁走 `0.5~1.0s` 周期 `ClearChildren` 全量重建，须原地轻量刷新票数与倒计时；备战窗支持自由选层、3 词缀胶囊与图标化掉落预览。
- **四态防秒退闭环**：`DungeonIntro (≥1.15s 锁倒计时 + 0 帧瞬切专属实景 + 清理主线残余飘字)` → `Fighting (每条副本独立实景与差异化机制，矿洞/木桩类必设多段锁血爆裂阀防满战 0.15s 蒸发)` → `DungeonResult (战后结算大弹窗 + 战利品图标 + 一键挑战下一层，通过 HoldDungeonResultForUi 与无头仿真解耦)`。
- **战中双栏零重影**：进副本隐藏主线关卡牌，切专属 2 行顶栏，为首领/决斗副本完整保留 10 管 Boss 血条与专属护盾条（详见 [`references/dungeon-ceremony-and-anti-instant-exit.md`](references/dungeon-ceremony-and-anti-instant-exit.md)）。

## 6. 连续整理与待机提示

消除、归类或收集玩法出现特效抢输入、连续完成互相覆盖、进度跟不上连点、遮罩穿透时，按[连续操作与可中断提示](references/collection-feedback.md)做中断与连点回归。

## 7. 场景原生微交互、克制留白与货币飞入 HUD 原则

休闲、益智、合成、经营及多玩法融合项目打磨操作细节时，**严禁偷懒用同一套爆炸星芒/染色溅射/大团静态彩带贴图跨场景硬糊**，必须遵循以下 5 条跨项目顶层原则（完整对照表与 6 问自检见 [`references/diegetic-micro-interaction-standard.md`](references/diegetic-micro-interaction-standard.md)）：

1. **材质决定反馈，物体本体优先**：液面操作给纯白清透涟漪与无色水珠（绝不让捞整果爆彩汁）；瓷盘落位给承重微沉、斜向釉面扫光与水果 Q 弹（绝不在白瓷上炸火药星芒）；干木桌/木槽/卡牌给下沉回弹、翻牌弹醒、叠压传力与摇头拒绝（绝不放水波纹）；仅真实切割/破碎才给分半切飞、碎冰与木屑。
2. **起手 0ms 双向目标呼应**：点选或起飞目标物瞬间，远端对应订单盘/目标槽内的图标立即同步放大闪亮呼应，并用 `WeakMap` 管好单节点微动画重置，防连点缩放漂移。
3. **需要换入新目标的节点完成三拍演出与同列零穿插**：按「原地轻晃喜悦（`0.24–0.32s`）→ 同列纵向安全退场（绝不横滑压盖相邻盘）→ 新目标落座并闪亮引视」三拍编排，严禁只靠生硬黄圈「完成」瞬切。
4. **克制留白去廉价贴纸团**：中小节点完成禁止贴一大坨静态彩带贴纸挡住主体或数字，改用边角手绘小印章（如翡翠对勾）+ 稀松独立外飘微光星点；亮/暖底水花贴图一律去色相做高透珍珠白泡沫。
5. **局内货币飞入 HUD + 顶栏原地 `+N`**：局内实时获得金币等资源时，**用「实体图标弧线飞入顶部货币栏 → 到达瞬间音效+弹动+紧贴货币栏弹出 `+N` 浮雕加数」取代长段文字横幅与 Toast**。
6. **按完成后的状态选反馈**。整理后原物件仍在场，先按[完成留场检查](references/collection-feedback.md)验证原位动作、标记与可读性。仅对真消除且有进度目标的场景，可在消除瞬间按主体纯正主题色（深黑/象牙白映射香槟金）触发双通能量柱与微幅震屏，同时迸发 `2–4` 枚实体 3D 星/勋章沿贝塞尔弧线飞入顶栏进度点，落地瞬间驱动顶栏弹跳与角色/萌宠欢呼。
7. **场景化状态告警与活体主场景互动**：低步数/危急态用容器 9-Slice 内沿柔和红光呼吸 + 胶囊轻红取代挡屏文字弹窗，开局提示条首击即消；主场景角色/萌宠铺设按钮下方的隐形点击热区，轻点触发专属动作、漂浮爱心与星芒。
8. **切屏转场「气质同源」原则**：严禁把高饱和冷色街机几何波浪格硬套进暖调治愈/精品屋题材（瞬间显廉价且割裂氛围）；暖调休闲/换装/经营类优先用**单层柔光暖香槟/奶油丝绒幕（`CanvasGroup` 总时长 `≤ 0.45s`）+ 柔和丝缎扫光 + 1 枚轻摆主题 3D 徽章**，同物理空间子页切换优先走零幕布平滑推镜。
