---
name: game-research-ref
description: >-
  Conduct overseas and domestic game market research, collect high-resolution
  reference gameplay videos via asset_manager (short side >= 1080, 16-way
  parallel download, grouped by game name), and break down core loops and
  meta-game systems. Use when researching hit games, grabbing gameplay/meta
  reference videos, or dissecting competitor mechanics.
---

# 竞品调研与参考视频采集

面向立项前期与系统设计阶段：用最新榜单数据做竞品筛选，通过本机 `asset_manager` 批量收集高清实机视频，再抽关键帧拆解核心循环与局外系统。

## 1. 榜单与竞品调研原则

- 区分**重度畅销榜**（SLG/MMO/长期数值）与**轻量人气/免费下载榜**（超休闲、三消、二合、轻塔防、解压小游戏），先对齐目标体量再挑标杆。
- 海外市场交叉验证 Google Play / App Store 免费与畅销榜、AppMagic / Sensor Tower 月报、Steam 实时在线与好评率；国内小游戏对照微信畅销榜、人气榜与 TapTap 真实玩家长评（过滤买量软文）。
- 调研结论落地到对应工程的 `docs/00-立项调研.md` 或专题对标文档，禁止放仓库根目录 `docs/`。

## 2. 高清参考视频采集（`asset_manager`）

服务地址：`http://127.0.0.1:5050`（launchd 常驻 `com.dk.asset-manager`，源码 `/Users/huyi/dk_proj/asset_manager`）。

### 画质与存储标准（强约束）

- **短边 ≥ 1080**（竖屏 ≥ 1080×1920，横屏 ≥ 1920×1080），不降分辨率、不自动拆帧，保留原片封装（最多前 8 分钟）。低于标准的片源直接拒收。
- **按游戏名归拢**：落盘路径 `asset_manager/.ref_games/<游戏名>/<job_id>/clip.mp4`。
- **并发加速**：`ref_grab.py` 已采用 16 路 HTTP Range 并发（YouTube 走 Clash `http://127.0.0.1:7897`，B 站直连）。

### 采集步骤

1. 先用 `yt-dlp` 检索并探查候选片源的实际最高分辨率（筛掉 720p / 480p 假高清和二创解说）：
   - YouTube：`yt-dlp --proxy http://127.0.0.1:7897 --flat-playlist -J "ytsearch12:<关键词>"`
   - B 站：`yt-dlp --impersonate chrome -J --playlist-end 8 "bilisearch8:<关键词>"`（遇 412 限流时转 YouTube，不阻塞任务）
2. 逐条调用 `POST http://127.0.0.1:5050/api/ref/grab` 入队（一次只跑一个任务，轮询 `/api/ref/jobs` 至 `done`）：
   - 传参：`{"url": "...", "title": "中文简明标题", "source": "youtube|bilibili", "game": "<游戏名>"}`
3. 抽检画面：用 `ffmpeg` 取中段 1 帧写 `/tmp/`，读图确认是干净实机画面（留意是否被剪辑加速或带大面积贴纸/边框），验收完删除临时抽帧图。

## 3. 竞品拆解维度

- **核心局内循环**：单局时长、操作门槛、随机性来源（三选一/合成/抽牌）、爽点与失败判定。
- **局外养成与商业化**：养成线数量、每日资源闭环、广告位与内购锚点、卡关点与付费转化节奏。
- **美术与包装**：画面占比、信息层级、受击与合成反馈。
