---
name: playable-ad-pipeline
description: >-
  Design, slice from PixiJS/TS minigame codebases, bundle, and audit
  interactive Playable Ads (single-file HTML / zip, MRAID 2.0, WeChat/Douyin
  playable specs, <= 2-5 MB budget, zero external requests, 3-second instant
  micro-loop). Use when building interactive playable ads, extracting a game
  demo slice for UA, or auditing playable bundle compliance.
---

# 可玩广告工业化生产与质检管线（Playable Ad Pipeline）

「产品即广告」：可玩广告（Playable Ads）能把买量转化率与后端 D1 留存双双拉升。团队主力小游戏本身基于 `pixijs-ts-minigame`（TS + Vite），具备**直接复用真实玩法代码切片产出可玩广告**的天然技术优势。

## 1. 适用边界

- **做什么**：设计 15–30 秒极简试玩微循环（3 秒即玩、3–5 次交互必给高潮 + 转化 CTA）、从 PixiJS/TS 工程抽取轻量化单 HTML/ZIP 包、对接 MRAID / 微信试玩 / 抖音试玩 SDK 回调、跑确定性合规与体积审计。
- **不做什么**：不替代完整小游戏多端构建（交由 `minigame-multiplatform-build`），不写非交互视频脚本（交由 `ua-creative-factory`）。

## 2. 核心工作流

```
- [ ] Step 1: 读取 `<工程>/docs/00-game-context.md`，截取最具代表性的 **15 秒微循环**（0 教程文案、开屏即跳动手指引导、第 1 下点击 0.5 秒内出爽感反馈）
- [ ] Step 2: 参照 `references/playable-network-specs.md` 锁定目标投放渠道的包体上限（单 HTML ≤ 2MB 或 ZIP ≤ 5MB）、横竖屏自适应与 CTA 接口
- [ ] Step 3: 轻量化构建：裁除登录/云存档/非必要场景，贴图转 WebP/压缩图集并内联 Base64，禁用一切外网 fetch/CDN/字体外链；音频严格在**首次用户交互后**解锁播放
- [ ] Step 4: 运行 `scripts/audit_playable.py` 自动扫描体积超标、外链请求泄漏、CTA 跳转接口缺失与超大未压缩资源
- [ ] Step 5: 真机弱网/断网实测：0 外部网络下 2 秒内可交互，点 CTA（及通关/失败结束卡）准确触发平台跳转
```

## 3. 确定性审计脚本

```bash
# 审计可玩广告单 HTML 或目录：查体积上限、外网 URL 泄漏、CTA/MRAID 钩子与 Base64 大块
python3 "$DEV_SKILL_ROOT/skills/30-pub/02-creative-ua/playable-ad-pipeline/scripts/audit_playable.py" \
  <playable.html> --max-mb 2.0
```

## 4. 关键参考

- 微信试玩 / 抖音试玩 / AppLovin / Unity Ads / Meta / Google 规范对照表：[references/playable-network-specs.md](references/playable-network-specs.md)
