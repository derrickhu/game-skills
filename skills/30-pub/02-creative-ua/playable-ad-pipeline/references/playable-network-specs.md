# 主流广告网络可玩广告（Playable Ads）规范速查表

## 1. 渠道硬性规范对照

| 投放渠道 | 打包形态 | 包体上限 | CTA 跳转接口 | 特殊红线 |
|---|---|---:|---|---|
| **微信广告试玩**（腾讯广告） | ZIP / 微信试玩包 | ≤ 5 MB | 腾讯广告试玩 SDK `playable:click` / 落地跳转回调 | 禁外链请求、禁 `eval` 动态远程脚本、竖屏 9:16 主流 |
| **抖音 / 穿山甲试玩**（巨量引擎） | ZIP（含 `index.html` + `config.json`） | ≤ 5 MB | `window.playableSDK.openAppStore()` | 须声明方向 `playable_orientation`、禁外网下载与诱导误触 |
| **AppLovin / Unity Ads / ironSource** | 单 HTML（所有 JS/CSS/图/音 Base64 内联） | ≤ 5 MB（建议 ≤ 2 MB 提速） | `mraid.open(storeUrl)` | 严禁任何外部 HTTP/HTTPS 资源请求；须监听 `mraid.isViewable()` |
| **Meta (Facebook) / Google Ads** | 单 HTML（Meta ≤ 2MB）或 ZIP（Google ≤ 5MB） | ≤ 2 MB / ≤ 5 MB | `FbPlayableAd.onCTAClick()` / `ExitApi.exit()` | 严禁自动跳转（必须由真实用户点击触发 CTA），Google 禁 `XMLHttpRequest` 外连 |

## 2. 交互设计 5 条黄金法则

1. **零加载黑屏**：首帧渲染目标 `< 1.0s`，禁止复杂 Loading 条，优先内联极简矢量/首屏关键图。
2. **手把手零字引导**：开屏 0.3s 内出现明显手指脉冲动画直指第一个可操作目标；玩家停顿 > 3s 自动重现提示手。
3. **3–5 步高潮 + 顺滑结束卡**：控制在 15–25 秒、3–5 次核心操作内送出最强特效/升级爽感，随后切入清晰 CTA 结束卡（允许再试一次或直接下载/直玩）。
4. **常驻轻量 CTA + 静音开关**：顶部或底部始终保留不遮挡操作的「立即体验」按钮与静音按钮。
5. **合规防误触**：严禁伪造系统关闭按钮（假 `×`）、严禁全屏无提示静默劫持点击跳转。
