# 五平台 AI 全自动发行执行与冷启破池实战防坑手册（2026 实证）

本参考由工作室五平台（微信视频号 / 抖音 / 快手 / 小红书 / B站）真实发布、保活、数据回流与冷启播放实证沉淀而成，适用于 `ai-publishing-os` 与本机受托执行器（`release-runner`）全链路排障与策略调优。

---

## 一、底层会话与零绕过合规铁律

1. **一账号一独立持久化 Chrome Profile（禁止设备指纹分裂）**：
   - 发片、扫码绑定、10 分钟静默保活必须共用同一持久化 Profile 目录（`social-profiles/<platform>__<accountKey>`），杜绝「保活用临时设备、发片用持久设备」导致的 `s_v_web_id` / `buvid3` / `did` 指纹横跳与平台服务端踢下线。
   - 仅在 `bind_login` 时清空旧 Cookie；`sync_account` 与 `publish_video` 严禁以旧 JSON 快照覆盖 Profile 内活态 Cookie。
2. **零绕过真人确认异步队列**：
   - 凡遇登录二维码、短信验证码、滑块/图形风控（如 B 站 `gaia-vgate`、抖音原设备扫码），严禁尝试自动化破解或静默跳过；立即截取紧凑聚焦高清图推送 `awaiting_scan` 队列等待负责人确认，确认后无缝续传。
   - 超时仍停留在验证弹窗时必须 **Fail-Closed 抛错**，严禁误标发布成功。
3. **跨平台去重防限流铁律**：
   - 严禁向同一平台的同一账号连续上传标题完全相同或高度雷同的视频（抖音/B 站会直接判重压入 `< 10` 播放低权池）。
   - 同一条 1080p 竖屏母片「一鱼五吃」时，必须按 5 平台原生语境重写标题、正文、话题与首评（并通过 `publishing-copy-lint` 100 分校验）。

---

## 二、五大平台真机实证防坑清单

### 1. 微信视频号（`wx_channels` · 当前冷启自然曝光第一大池）
- **实证特征**：新号自然冷启最慷慨（单条保底 `250–380` 播放），是零成本曝光第一主力；但若**未挂出小游戏扩展链接**且**初始互动为 0**，曝光极难穿透到游戏内与二阶流量池（`500 -> 3,000 -> 10,000`）。
- **核心防坑**：
  - `mount=unavailable_not_bo` 表示当前视频号后台尚未与目标小游戏建立「小游戏推广/CPS 挂链或同主体关联」，视频虽能发出但无左下角直达卡；必须优先在视频号助手/微信小游戏推广后台打通挂载关联，同时在视频结尾口播 + 置顶首评补足「微信搜一搜《游戏名》」双保险。
  - 短标题严格 `6–16` 字且过滤平台禁用标点；严禁为未做游戏内口令兑换 UI 的游戏编造假口令码。

### 2. 抖音创作者（`douyin`）
- **假在线顽疾**：`creator.douyin.com/creator-micro/content/upload` 在掉线时会原地渲染「我是创作者 / 扫码登录」且服务端返回 `status_code=8`，绝不能仅凭 URL + `ttwid` 匿名 Cookie 判在线；必须以同源鉴权 API + 登录 DOM 互斥真值双校验。
- **发布后验真**：严禁把左侧导航栏常驻文字「内容管理」或页底常驻免责文案「如作品还在上传中」误判为上传/发布成功；必须回查 `/janus/douyin/creator/pc/work_list` 确认新 `aweme_id` 真实入库。
- **冷启避坑**：切忌在单日对同一款游戏用重复标题连发测试片，优先间隔错峰发布差异化 3 秒老梗钩子，并靠 0 分钟自动首评引导互动与搜索。

### 3. 快手创作者（`kuaishou`）
- **鉴权接口必须 `POST {}`**（致命实证坑）：
  - `GET https://cp.kuaishou.com/rest/pc/authority/account/current` 恒返回 `{"result":10001,"message":"网络不畅，稍等一下刷新试试"}`；
  - `GET/POST /rest/cp/creator/pc/authority/account/current` 返回 `502`；
  - 只有 **`POST https://cp.kuaishou.com/rest/pc/authority/account/current`**（`Content-Type: application/json`, body `{}`）才返回真实登录态 `{"result":1,"data":{"userName":...,"userId":...,"logined":true}}`。
- **二维码抓取防误判**：快手已登录首页含有一张 `112×112` 无 `alt`/无 `class` 的 `data:image/png` 粉色空态插图；截取二维码时必须校验 `alt`/`class` 包含 `qr|scan`（官方登录二维码位于 `passport.kuaishou.com`，带 `alt="qrcode"`），严禁误抓主页插图。
- **新号首传新手引导蒙层**：首次上传视频进入编辑页时，快手会弹出 `<div id="react-joyride-portal">`（`.react-joyride__overlay` / `.react-joyride__spotlight`）拦截全部鼠标点击；填写文案前与点击发布前必须自动关闭或清理 `#react-joyride-portal`。
- **真实数据采集接口**：昵称/头像/粉丝取 `/rest/cp/creator/pc/home/userInfo`（`data.coreUserInfo`）与 `/rest/cp/creator/pc/home/infoV2`；作品列表取 `/rest/cp/works/v2/video/pc/photo/list`（含 `workId`、`title`、`publishCoverUrl`）。

### 4. 小红书创作号（`xiaohongshu`）
- **发布按钮穿透**：底部红色发布胶囊位于闭合 Shadow DOM（`<xhs-publish-btn>`）内，按几何锚点精准点击；标题严格硬截断 `<= 20` 字。
- **自动首评强约束**：访问笔记详情必须从笔记管理接口回查官方 `xsec_token` + `xsec_source` 拼装完整详情 URL，禁止裸拼 `/explore/<noteId>`。
- **冷启实证**：小红书用户对「睡前刷两把 / 通勤摸鱼 / 强迫症解压」生活方式切口（`55–111` 播放）与「**热游/经典玩法平替借势**」（如「爱玩智龙迷城的看过来」`349` 播放、经典 IP 实测对比 `2,631` 播放，**较纯产品硬广放大 5–30 倍**）天然买账；优先采用 `3:4`（`1080×1440`）4 图编辑感图文卡，封面与首行文案必须说人话、讲手感对比且绝不拉踩竞品。

### 5. B 站 UP 主（`bilibili`）
- **风控与 Cookie**：持久化 Profile 必须按 `(name, domain, path)` 去重 `SESSDATA`，杜绝多份过期 Cookie 串扰；遇 `api.bilibili.com/x/gaia-vgate` 短信/人机风控时，定位最小面积叶子按钮（禁点外层 `.base-verify-body` 容器）并推送聚焦截图给负责人输入验证码。
- **内容调性实证**：15 秒快节奏买量片在 B 站冷启播放极低（`< 5`），B 站破池需要 **45–90 秒「独立开发实录 / 听劝改版前后对比 / 机制拆解」** 中视频 + 评论区真实答疑互动。

---

## 三、零假口令与搜索入口一致红线

1. **严禁为未接入游戏内口令兑换 UI 的游戏编造假福利码**：口令码是域外反向归因利器，但玩家进游找不到兑换口会立刻流失并给差评。未接兑换 UI 的游戏 `gift_code` 必须为空，统一走「结尾口播正式游戏名 + 微信搜一搜主动检索（`scene 1005/1006/1042/1053/1106`）」归因。
2. **三端一致**：视频结尾 3 秒配音、尾帧原生 CTA 胶囊、首评置顶文案中的游戏正式名称必须 100% 一致（例如修正历史别名漂移，确保搜索直达首位）。

---

## 四、一键智能错峰放量与 4 层零重复防线标准架构（GameOS 实证）

批量放量若在 10 分钟内向同一平台连续灌入多条同游戏视频，抖音/B 站/小红书会直接判重压权。GameOS 发行中台固化 5 层确定性调度架构，并配套只读预演弹窗（`POST /api/publishing/channels/jobs/preview-stagger`）让负责人发射前透明可见：

1. **Layer 1 · 4 层零重复防线（`evaluatePublishDuplicateGuard`）**：入队前逐条核验 ① 活跃任务池（`running`/`awaiting_scan`/`queued`）、② 近 30 天正式已发记录（非草稿 `succeeded`）、③ 平台线上实时作品库（`account.recent_posts`）与 ④ 同批内实时去重及精确标题判重；任一层命中即拦截跳过并输出具体原因。
2. **Layer 2 · 同平台跨游戏轮询穿插（Round-Robin Interleaving）**：按平台分桶后按 `game_key` 轮询排布（`A → B → C → A`），支持「单游戏待审」与「全工作室跨游戏待审」双作用域，确保同平台绝不连续发布同一款游戏。
3. **Layer 3 · 黄金时段间隔与跨批次防撞车顺接（`computeGoldenHourSlotMs` + `existingPlatformLatestSlotMs`）**：各平台先读取近期正式已发与当前排队中/运行中的最新槽位时间；若平台仍在冷却窗内或已有未来错峰队列（如游戏 A 已排至 `20:20` / `00:20`），新批次自动无缝顺接在最新槽位 `+4h` 之后绝不撞车连发；仅在平台已冷却完毕时第 1 条才立即发射；凡落入 **`[00:30, 08:30)` CST** 凌晨低效窗口自动顺延至当日 **`09:00` CST**。
4. **Layer 4 · 服务端时间门禁 + 防饥饿优先队列 + 5 平台并发车道（`isQueuedJobReadyToClaim`）**：队列拉取严格按「立即单优先 → `scheduled_at ASC` 最早到期优先（`LIMIT 300`）」杜绝上百条远期错峰单饿死新立即单；未到点任务安坐 `queued`，到点由 Mac 执行器 5 平台并发车道自动释出，扫码/同步指令永远优先放行。
5. **Layer 5 · 人工覆盖卫生红线（`resolveEffectiveScheduledAt`）**：负责人手动点击「立即发布 / 重试」时强制传入 `allow_staggered_schedule=false` 清空任何抽屉预填或历史残留的 `scheduled_at`，杜绝人工立即发布被错峰门禁误锁 2 小时。

---

## 五、五平台会话真实生命周期、假 Cookie 陷阱与主动提前续期架构（2026-12-13 Phase 9 实证）

1. **绝不盲信微信视频号浏览器 Cookie 标称 TTL（9600h / 400 天假值坑）**：
   - 实机日志证实：`wx_channels` 的 `sessionid` / `wxuin` Cookie 虽写着 `9597.8h`（约 400 天），但微信服务端真实踢出窗口仅约 **2–14 小时**（且在别处登录视频号助手会立刻互踢）。
   - 其余 4 平台实测 Cookie TTL 真实可用：B 站 `SESSDATA` 约 **6–7 天**（逐小时递减）、快手 `kuaishou.web.cp.api_st` 约 **15 天**、抖音 `sessionid` 约 **60 天**、小红书 `web_session` 约 **364 天**。
2. **三态会话健康与发片前阻塞预警（`channel-session-health.ts`）**：
   - 服务端从最近一次成功的 `bind_login` 任务提取 `last_login_at`，并结合各平台 `queued` 排期任务的 `next_scheduled_job_at` 计算三态健康度（`healthy` / `expiring_soon` / `expired`）：
     - `wx_channels` 忽略 400 天假 Cookie，按 `last_login_at` 后 `3.0h` 保守安全窗评估（在线 `> 2.0h` 或下条定时任务落在安全窗外即标黄 `expiring_soon`）；
     - B 站（`< 24h`）、快手（`< 48h`）、抖音/小红书（`< 72h`）或早于下条排期任务时提前标黄。
   - 前端**全站顶部常驻状态雷达条** + **5 平台账号管理卡片表面**直接明文展示倒计时、预计到期时刻与下条排期冲突提示，提供全天候「**主动续期 / 提前续期**」按钮（在线也可提前扫，绝不等发片失败才发现）。
3. **外部达人百倍放量四步真闭环（防“工具台空转”自欺欺人）**：
   - **公开总站与商务直联**：`/creator-kit` 根页必须是全矩阵选品总站（而非跳转单游），与单游领料页同步植入「3 步零押金开赚流程 + 可配置商务直联卡（微信号/邮箱/2h 响应 SLA）」，彻底回答外部达人「找到谁、怎么挂、怎么结算」三大核心问题；
   - **真实分成差距雷达**：在达人运营台实时对照微信 MP 线上 `live_shortvideo_reg_pct`（常停在默认 30%）与目标高佣（50%–60%），杜绝「私信写 50% 而广场挂 30%」的信任落差；
   - **真人与占位模板强制分栏统计**：CRM 明确区分「实名入库外部达人」与「初始画像模板位」，防止用模板数量掩盖外部达人真实为 0 的冷启动缺口。
