---
name: minigame-release-compliance
description: >-
  Handle minigame submission, store listing state transitions, pre-filing
  qualifications, and China software copyright (软著) preparation across WeChat,
  Douyin, and TapTap. Use when preparing store submission, fixing "敬请期待"
  not playable on TapTap, or generating softcopyright materials.
---

# 小游戏提审、上架合规与软著准备

覆盖微信、抖音、TapTap 小游戏从包体过审到玩家真正可玩、以及软著材料准备的高频卡点。

## 1. TapTap 小游戏「包体过审仍显示敬请期待」排查铁律

- **包体过审 ≠ 玩家能玩**：TapTap 把「包体审核」与「商店资料/发布状态审核」拆成两条线。新建游戏默认状态是「敬请期待」（只能关注），「预约」也只能预约，只有改为 **正式上线（试玩版）** 且资料过审才开放游玩。
- **已上线版本是只读的**：不要在「当前版本（已上线）」页里改，要点左侧 **未发布版本**（没有则在包体管理点一次「提审」自动创建），把 Android 与 iOS 游戏状态都改为 **正式上线**，选已过审包体，发布设置选 **立即上线** 再提交审核。
- **资质门禁**：无内购小游戏上线前必须完成 **商店 → 小游戏管理 → 小游戏资质** 里的小游戏前置备案并通过审核；有内购则必须有版号。
- **定时上线陷阱**：若设了定时上线，过审后也要到设定时间才对外开放。

## 2. 微信 / 抖音提审前核对清单

- **无版号严禁内购计费**；仅广告变现（IAA）确认广告位 ID 已替换为线上正式位且非测试占位。
- **真机可玩底线**：打开即玩无白屏/卡死；完成「开始 → 玩法 → 结算 → 再来一局」至少 3 局闭环；GM 面板在真机环境已自动禁用（仅 `devtools` 可见）。
- **包体与 CDN**：首包符合平台规范或已走 CDN 整包下载；线上 CDN 增量资源已提前上传并校验 200 可达。
- **合规文案与隐私**：无未授权 IP 素材、无违禁/敏感词、隐私协议与适龄提示/防沉迷按平台规范接入；**审核高频驳回秒修对策、前置备案时间轴与出海 GDPR/COPPA/ATT 合规清单**详见 [references/privacy-and-rejection-guide.md](references/privacy-and-rejection-guide.md)。

## 3. 软著（`softcopyright/`）材料准备

- 各工程软著文档与源码抽提统一放在 `<工程>/softcopyright/`（不要放仓库根目录）。
- **一句话自动化出全套软著材料（实机控图 + 60 页纯代码源程序 PDF + 一体化设计说明书 PDF + 申请信息表 + 合规审计）**请直接调用专项管线 **`game-softcopyright-pipeline`**。
- 准备鉴别材料时：只抽取项目自研核心源码（排除 `Packages/`、第三方 SDK、自动生成代码、构建产物），保证前后各 30 页（或总计不足 60 页则全量）、每页 ≥50 行有效代码、无空白页与注释堆砌，版本名与申请表完全一致。
- **一体化设计说明书写法、竖屏多图并排排版、去竞品/去密钥自动审计与登记表字数硬限**详见 [references/softcopyright-guide.md](references/softcopyright-guide.md)。
