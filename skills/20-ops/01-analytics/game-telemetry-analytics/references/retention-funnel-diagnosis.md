# 次留 / 7 留 / 关卡漏斗异常诊断决策树

> 下表参考线为 2025–2026 国内小游戏通用 `[行业基准]`，实际项目请优先对照 `<工程>/docs/00-game-context.md` 中的项目 Gate。

## 1. 首日流失五大断崖排查

| 漏斗环节 | 异常信号（`[行业基准]`） | 优先排查根因 | 联动处理 Skill |
|---|---|---|---|
| **加载到达率** (`boot_ready / boot_start`) | `< 85%` 或中位加载 `> 8s` | 首包/CDN 404、微信并发 > 10 阻塞、低端机 WASM OOM、TapTap 裸 JSC 黑屏 | `game-perf-memory`、`minigame-cdn-subpkg`、`taptap-minigame-adapt` |
| **首局进入率** (`level_start(1) / boot_ready`) | `< 80%` | 登录/云存档阻塞超时、首页弹窗过多、按钮触控区偏移或被胶囊遮挡 | `minigame-save-liveops`、`minigame-ui-ux` |
| **前 3 分钟新手完播** | 某一步步进跌落 `> 15%` | 引导遮罩卡死、操作反馈迟钝、文案过长、买量钩子与首局玩法脱节 | `pixijs-ts-minigame`、`gameplay-feel-juice`、`game-product-context` |
| **前 10 关通过率** | 某关单次通过率骤降 `< 45%` 且重试放弃率 `> 40%` | 难度尖刺、局外成长断档、提示缺失或卡死 Bug | `game-balance-economy`、`systematic-debugging` |
| **广告劝退点** | 首次强制插屏后 60 秒内退出率 `> 30%` | 插屏触发过早（未建立心流前弹广告）或激励点位过密 | `minigame-monetization-ops` |

## 2. 留存结构诊断（D1 / D3 / D7）

- **D1 低（< 25% IAA / < 30% 混变）**：核心循环爽感不足、首日引导/加载折损过大、或买量素材严重货不对板 → 先修「加载 + 前 10 分钟 + 买量一致性」，暂不盲目加长线活动。
- **D1 高但 D7/D1 衰减陡（D7/D1 < 25%）**：核心玩法好玩但缺乏中长期目标、养成深度不够、或第 3–5 天数值卡死/内容耗尽 → 联动 `game-balance-economy` + `liveops-event-and-config`（七日目标/阶段解锁/社交排行）。
- **自然量留存高、买量留存低**：买量素材跑偏或受众定向过泛 → 联动 `ua-creative-factory` + `ua-campaign-ops` 按素材 ID 拆 D1 留存与 ROAS。

## 3. 对接 GameOS（`game-analysis`）看板复盘输出模板

1. **口径声明**：时间窗、渠道、版本、样本量 `N`、是否已过滤 `devtools`。
2. **核心指标表**：区分 `[实测数据]` 与 `[目标 Gate]`，标明红/黄/绿状态。
3. **Top 3 断崖点**：给出具体步骤/关卡、跌幅、对应用户量与归因证据。
4. **下一迭代动作单**：每条动作绑定「目标 Skill + 预期提升指标 + 验证周期」。

## 4. GameOS（`game-analysis`）生产实盘自查隐藏陷阱（必检）

1. **先查 `bi_anomalies` 再下结论**：若存在 `dummy_app_version`（占位版本号）、`missing_attribution`（0 归因触点）或 `missing_duration`（`session_end` 无时长），必须将它们列为第一波 P0 盲区，严禁在假版本号下宣称版本迭代 A/B 有效。
2. **存量并入首日与预聚合缺口校验**：GameOS 接入首日会把既有老客全部记成 `first_seen_date = 首日`，测算干净新客留存必须从次日起算；若 `analytics_cohort_retention_daily` 出现 `age_day=7/14` 全为 `is_complete_day=0` 或设备切分异常（如 80%+ 手机被标为 Pad），直接基于 `analytics_user_daily` 按 `first_seen_date` 确定性复算 D1/D2/D3/D7/D14。
3. **客户端埋点 × 流量主财务表交叉对账**：切勿只看 `analytics_events` 里的 `ad_show / ad_request`——必须同步核查 `wechat_publisher_ad_daily` 的 `exposure_count / req_succ_count`，这是揪出 SDK 静默双倍请求浪费的唯一硬证据。
