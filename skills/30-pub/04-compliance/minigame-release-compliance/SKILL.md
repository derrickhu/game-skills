---
name: minigame-release-compliance
description: >-
  Handle minigame registration, qualification submission, store listing state
  transitions, WeChat & Douyin two-stage filing (资质提交 + 小游戏备案 + 小程序/ICP备案)
  with MP Token keepalive monitoring, and China software copyright (软著)
  preparation across WeChat, Douyin, and TapTap. Use when submitting WeChat
  minigame filing (微信小游戏备案 / 小程序备案), registering a game on Douyin Open
  Platform, preparing icons/certs/self-audit reports/deduplicated filing
  screenshots, fixing "敬请期待" not playable on TapTap, or generating
  softcopyright materials.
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

## 2.5 微信小游戏资质提审、两段备案（小游戏备案 + 小程序 ICP 备案）与 MP Token 保活 SOP

无版号企业主体纯 IAA 微信小游戏在微信公众平台（`https://mp.weixin.qq.com`）存在硬性门禁依赖，全流程实证规范、类目词表差异、电子公章签署、跨模块截图零重复与 Token 保活巡检详见 [references/wechat-registration-and-filing-sop.md](references/wechat-registration-and-filing-sop.md)：

1. **硬性前置门禁（Gate 0）**：未补充 **服务类目**（`/wxamp/category/get`，需管理员微信扫码，每月最多添加 5 次）时，**「设置 → 基本设置」与「小程序备案」均会被强制锁定**；须先完成服务类目（如 `游戏 > 角色游戏`）。
2. **三项可并行前置（全部完成后解锁「小程序备案 / ICP 备案」）**：
   - **资质提交**（`game.weixin.qq.com` 嵌页，~1 工作日秒过）：选三级类目（如 `小游戏 → 角色 → ARPG`）、纯 IAA 选 **`不申请支付资质`**（软著/商标/授权书均为选填）、在线完成 **《自查报告》** 确认后免扫码直提；
   - **小游戏备案**（`/wxamp/subApp/game/minigame/new-pre-approval-file`，~10 工作日）：
     - Step 1：选游戏类型与二级类目（注意词表与资质提交不同，如 `角色类` 仅提供 `卡牌 / 回合 / 策略` 无 `ARPG`）、选网络类型（`单机` 仅需小游戏备案；含云存档/排行榜选 `联网`，需补小程序 ICP 备案），并用微信扫码免费完成 **电子公章签署**（`《著作权自我声明》` + `《代备案授权书》`，首次注册需企业营业执照，同主体后续复用，签署后约 5 分钟同步）；
     - Step 2：填报 4 大必填板块（`场景` ≥30 字、`玩法` ≥50 字、`扮演角色` ≥30 字、`系统功能` 每项 ≥30 字且须全量披露货币/商城/兑换码/道具/排行榜/设置并显式声明无人民币充值与提现），上传 `JPG/PNG`、`60KB–5MB` 实机截图（前三项各 ≥3 张、每系统 ≥1 张，启动/设置页含当前小游戏名），**严禁不同模块复用同一张截图**（`submitgameintro` 强制哈希拦截），上传前必跑确定性校验脚本：
       ```bash
       python3 "$DEV_SKILL_ROOT/skills/30-pub/04-compliance/minigame-release-compliance/scripts/prepare_wechat_filing_materials.py" \
         --spec "<工程>/docs/wx-filing-spec.json" --out-dir "<暂存目录>"
       ```
     - Step 3：信息预览无误后直提（返回 `errcode=0, sec_check_fail_list=[]`）。**小程序备案完成前严禁改名或迁移主体**，否则全部备案作废重来。
   - **微信认证**（`/wxamp/webpocnew/wxverifyAudit`）：企业主体需完成认证后方可点亮「小程序备案 → 开始备案」（优先采用 **`电子营业执照`** 方式、联系人与公司公开资质口径统一查阅 `studio-router/references/studio-company-profile.md` 与本机 `studio-vault`，涉及认证费支付环节须交由负责人本人于浏览器完成）。
3. **MP Token 保活与零扫码备案巡检**：
   - 对接工作室 `game-analysis/scripts/release-runner/wx-mp-session.mjs`（一游一独立持久化 Cookie + URL `token`，由 LaunchAgent 每 3–4 分钟自动续活）：
     - 首次合法扫码绑定：`node scripts/release-runner/runner.mjs --wx-login <gameKey>`；
     - 零扫码巡检四门禁进度（资质 / 小游戏备案 / 小程序备案 / 版本提审）并同步续期 Cookie：`node scripts/release-runner/runner.mjs --wx-filing <gameKey>`。
4. **工程归档**：将 `AppID`、类目、提交文案、20+ 去重截图映射与四门禁进度归档至 `<工程>/docs/30-微信小游戏资质与备案提交记录.md`（严禁入库身份证/营业执照/Cookie/Token）。

## 3. 抖音小游戏注册、资质提审与无版号两段备案 SOP

无版号 IAA 小游戏在抖音开放平台（`https://developer.open-douyin.com`）遵循严格 5 阶段串行门禁，全流程字段、字数口径、避坑项与人机协同协议详见 [references/douyin-registration-and-filing-sop.md](references/douyin-registration-and-filing-sop.md)：

1. **备料预处理与脚本自检**：先盘点本地软著证书 PDF、公司证件与主视觉素材，执行确定性脚本一键渲染电子软著 PNG（≤ 5 MB，国家版权局电子原件自带登记专用章无需另盖公章）、裁切 `600×600` 无圆角无水印图标（≤ 6 MB）并校验全部文案字数与禁词：
   ```bash
   python3 "$DEV_SKILL_ROOT/skills/30-pub/04-compliance/minigame-release-compliance/scripts/prepare_douyin_materials.py" \
     --softcopyright-pdf "<软著.pdf>" --icon "<源图标.png>" --resize-icon \
     --out-dir "<工程>/docs/douyin-assets" --check-json "<提审文案.json>"
   ```
2. **创建前单次确认 + 登录态协同**：在浏览器打开抖音开放平台（未登录则暂停请用户授权），向负责人一次性确认「联系人姓名/手机/邮箱」「分类与标签（每月限改 1 次）」「600×600 图标」后，执行创建并记录新 `AppID`。
3. **基础信息与软著一次提审**：填报名称（4–30 字节）、简介（**实测 1 汉字=2 字符，≤ 30 汉字**）、详细介绍（120–300 字符，严禁「微信」字样，130–148 汉字双口径安全）、600×600 图标、软著 PNG + 登记号，并在线勾选完成 **游戏自审自查报告（9 项全部确认）**；提交审核（1–2 工作日）。
4. **人工接力与隐藏门禁**：
   - `用户隐私保护指引` 因跨站 `summon.bytedance.com` 弹窗需用户在已登录浏览器手动点击完善；
   - `适龄提示`（`/setting/rightAge`）在首次提交「版本提审」前按钮置灰不可提交，提交时 `背景/剧情/玩法/主题` 四项**禁止写 `/` `|` 空格与句末标点（去掉结尾 `。`）**；
   - **无版号两段串联备案**：`基础信息 + 版本提审` 均通过才解锁 **小游戏备案**（~20 工作日，需 3 张含健康游戏忠告/防沉迷截图 + 3 张玩法截图）；`小游戏备案` 通过才解锁 **ICP 备案**（~20 工作日，含负责人人证核验）。
5. **工程归档**：将新 `AppID`、软著号、提审文案与后续待办写入 `<工程>/docs/30-抖音小游戏注册与资质提审记录.md`（严禁记录个人身份证号或密钥）。

## 4. 软著（`softcopyright/`）材料准备

- 各工程软著文档与源码抽提统一放在 `<工程>/softcopyright/`（不要放仓库根目录）。
- **一句话自动化出全套软著材料（实机控图 + 60 页纯代码源程序 PDF + 一体化设计说明书 PDF + 申请信息表 + 合规审计）**请直接调用专项管线 **`game-softcopyright-pipeline`**。
- 准备鉴别材料时：只抽取项目自研核心源码（排除 `Packages/`、第三方 SDK、自动生成代码、构建产物），保证前后各 30 页（或总计不足 60 页则全量）、每页 ≥50 行有效代码、无空白页与注释堆砌，版本名与申请表完全一致。
- **一体化设计说明书写法、竖屏多图并排排版、去竞品/去密钥自动审计与登记表字数硬限**详见 [references/softcopyright-guide.md](references/softcopyright-guide.md)。
