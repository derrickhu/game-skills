---
name: gameplay-feel-juice
description: >-
  Add and tune game feel (juice) across engines: hit-stop, trauma-based screen
  shake, attack/hit anticipation and follow-through, squash-and-stretch, eased
  tweens, floating damage numbers, and audio-visual sync. Use when combat,
  clicking, merging, or matching feels flat, stiff, or unresponsive.
---

# 跨引擎手感与打击感调优（Game Feel & Juice）

适用于 Unity/团结 与 PixiJS/TS 各类动作、塔防、消除、合成小游戏。原则：**反馈必须服务可读性，短促干脆，绝不拖慢核心操作节奏**。

## 1. 反馈五要素与小游戏基准参数

| 维度 | 推荐区间 | 实操要点 |
|---|---|---|
| **输入瞬时响应** | 0–30ms 内出视觉+声音 | UI 按下先缩放到 `0.94` 再回弹；短音效必须先裁首部静音（走 `game-sfx-gen`） |
| **打击顿帧（Hit-Stop）** | 普攻 0–30ms；暴击/处决 45–80ms | 只冻受击/攻击表现或局部时间，避免高频群攻叠加导致画面像卡顿 |
| **震屏（Trauma Shake）** | 轻击 2–4px / 80ms；大招 8–14px / 220ms | 用 Trauma 衰减平方（`trauma^2`）算偏移，加最大幅度上限，绝不叠加发散 |
| **挤压拉伸（Squash & Stretch）** | 保持面积守恒（如 `1.15 × 0.87`） | 合成弹出、起跳落地、受击闪白（60–90ms 纯白或高亮）配合使用 |
| **数字与连击节奏** | 飘字 0.5–0.8s 弧线淡出 | 暴击放大 + 颜色区分；密集弹幕时做合并飘字或对象池限流 |

## 2. 音画协同清单

- 同一动作拆三拍：**前摇（蓄力/起手）→ 命中帧（闪白 + 音效 + 粒子 + 飘字同帧触发）→ 回收（弹性复位）**。
- 连击/连消时对同一短音效做微幅变调（±5%–10% pitch 或阶梯升调），避免高频重复听觉疲劳。
- 失败/受击与胜利/合成的色调和缓动曲线区分明显（弹性 `easeOutBack` 给正向反馈，阻尼衰减给受击）。

## 3. 性能红线

- 飘字、命中粒子、弹壳、拖尾**全部走对象池**，禁止在命中热点路径每帧实例化/销毁节点。
- 屏幕同时触发大量爆炸或连锁消除时，对震屏和同类型 SFX 加 40–60ms 冷却合并，防止爆音和帧率骤降。
