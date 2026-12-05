---
name: game-prototype-floors
description: >-
  Guide rapid single-question playable prototypes and enforce layered game
  craft floors (loop, feel, audio, shell, live ops, done gate) from greybox to
  shippable quality. Use when starting a new game prototype, validating a core
  mechanic, or judging whether a playable build meets quality floors.
---

# 快速原型与游戏品质底线（Prototype & Craft Floors）

融合 Unity 官方 `craft-game-floors` 与 `prototype-fast` 思路，用于**新立项快速验玩法**与**里程碑品质验收**，避免“美术铺了一堆，核心循环却不好玩”或“能跑但远没到可试玩标准”。

## 1. 单问题白盒原型（先验证，再铺量）

开工前只回答**一个最关键的玩法假设**（如“把人按色塞进车位 + 底部挪车组合是否 30 秒就上头？”）：

- **只用几何体/色块 + 极简数字**，先不做精美美术、登录、商城、多章节。
- **必须带最小调试面板（Debug HUD）**：能跳关、重置、改核心参数（速度/生成率/血量），方便半小时内调出爽点。
- **白盒判定**：连玩 3 局——不好玩立刻调机制或砍掉（Kill / Retune），不拿美术去掩盖无聊的核心循环。

## 2. 六层品质底线（Craft Floors，按顺序往上叠）

| 层级 | 底线标准（不过本层不急着堆下层） |
|---|---|
| **F1 最小可玩循环** | 一屏看懂该干嘛；具备「**1 个核心动词 + 1 个可见目标 + 1 种压力/限制 + 明确胜负 + 一键重开**」 |
| **F2 画面可读性与构图** | 主体与背景明暗/色相分离，重要信息（血量、剩余步数、可交互项）一眼可读，不靠长文字教学 |
| **F3 操作手感与反馈** | 点击/拖动零延迟响应，命中/合成/消除具备音画同步反馈（联动 `gameplay-feel-juice`） |
| **F4 音频完整度** | 核心交互与胜负具备去静音短音效（`game-sfx-gen`）+ 循环 BGM（`vertex-media`），无爆音无静音漏配 |
| **F5 外壳与留存闭环** | **业界标准启动 Loading 屏（全屏主视觉 + 游戏名 + CADPA 适龄标 + 动态进度条 + 标准 48 字《健康游戏忠告》 + 著作权人/版本号，严禁伪造版号，详见 `minigame-ui-ux` 启动 Loading 规范）** → 主界面 → 局内 → 结算 → 局外升级/下一关完整贯通，存档不丢、不卡死 |
| **F6 运行包 Done Gate** | 在**真实构建包/真机**上连续跑通 3 局完整流程：无白屏、无卡死、无致命日志报错、GM 真机关闭 |

## 3. 验收口径

汇报“原型/版本可玩”前，必须逐项对照 F1–F6 写明当前达标到哪一层、哪些还处于占位态。
