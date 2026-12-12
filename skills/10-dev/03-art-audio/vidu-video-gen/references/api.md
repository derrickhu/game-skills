# Vidu API 速查

官方：[平台介绍](https://platform.vidu.cn/docs/introduction) · [模型地图](https://platform.vidu.cn/docs/model-map) · [定价](https://platform.vidu.cn/docs/pricing) · [错误码](https://platform.vidu.cn/docs/error-code)

下列能力、时限与费率来自本机历史记录，并非实时报价。提交前核对平台当前模型与定价，实扣以服务返回为准。

基址 `https://api.vidu.cn`，头：`Authorization: Token {key}`，`Content-Type: application/json`。

## 端点

| 能力 | 方法 | 路径 |
|------|------|------|
| 文生视频 | POST | `/ent/v2/text2video` |
| 图生视频 | POST | `/ent/v2/img2video` |
| 参考生视频 | POST | `/ent/v2/reference2video` |
| 首尾帧 | POST | `/ent/v2/start-end2video` |
| 指定音色配音 | POST | `/ent/v2/audio-tts` |
| 文生音效 / 短配乐 | POST | `/ent/v2/text2audio` |
| 对口型 | POST | `/ent/v2/lip-sync` |
| 查询生成物 | GET | `/ent/v2/tasks/{id}/creations` |
| 取消任务 | POST | `/ent/v2/tasks/{id}/cancel` |
| 查询积分 | GET | `/ent/v2/credits?show_detail=true` |

任务状态：`created` → `queueing` → `processing` → `success` / `failed`。

生成物 `url` / `cover_url` / `watermarked_url` **24 小时过期**，脚本会立刻落盘。

图片：URL 或 `data:image/png;base64,...`；png/jpeg/jpg/webp；单张 ≤50MB；POST body ≤20MB；长宽比不能极端到 1:4 / 4:1 之外。

## 模型 × 能力

| 模型 | 文生 | 图生 | 参考 | 首尾帧 | 时长 | 备注 |
|------|:----:|:----:|:----:|:------:|------|------|
| **viduq3-turbo** | ✓ | ✓ | ✓ | ✓ | 文/图/首尾 1–16s；参考 3–16s | **默认**。音画同出、切镜、快 |
| viduq3-pro | ✓ | ✓ | | ✓ | 1–16s | 画质更好、更贵 |
| viduq3-pro-fast | | ✓ | | | 1–16s | 图生性价比 |
| viduq3 / viduq3-mix | | | ✓ | | 3–16s | mix 质感均衡，不支持错峰 |
| viduq2 | ✓ | | ✓ | | 1–10s | |
| viduq2-turbo / pro / pro-fast | | ✓ | pro 可参考+视频 | ✓ | 图/首尾约 1–10s（首尾部分 1–8s） | |
| viduq1 | ✓ | ✓ | ✓ | ✓ | 5s | 仅 1080p |
| viduq1-classic | | ✓ | | ✓ | 5s | |
| vidu2.0 | | ✓ | ✓ | ✓ | 4 / 8s | 快、老 |

`style`（`general`/`anime`）和 `movement_amplitude` 仅 **Q1** 生效；Q2/Q3 忽略。

`audio`：Q3 文/图/首尾/参考默认开。`bgm` 在 Q3 不生效。

`off_peak`：更便宜，**48 小时内**出片；超时自动取消并退积分。Q3 需 `audio=true` 才支持错峰。

## 积分（常用）

1 积分 = 0.03125 元。失败（含安审）不扣。

**Q3 文生 / 图生 / 首尾帧（每秒）**

| 模型 | 540p | 720p | 1080p |
|------|------|------|-------|
| turbo | 7（错峰 4） | 12（6） | 13（7） |
| pro | 9（5） | 20（10） | 24（12） |

**Q3 参考生（每秒）**：turbo 720p=10、1080p=13；`viduq3` 720p=12。

日常默认 5s turbo 720p 文/图 ≈ **60 积分**。

音频历史估算（2026-10）：TTS 10 积分 / 500 字，文生音频 ≤5 秒 10 积分、>5 至 10 秒 20 积分，对口型每 5 秒 20 积分。

## 错误码（脚本会原样打印）

| reason | 含义 |
|--------|------|
| Unauthorized / Forbidden | 密钥错或无权限 |
| CreditInsufficient | 积分不足 |
| QuotaExceeded | 并发满（套餐通常 ≤5） |
| TooManyRequests / SystemThrottling | 限流，查询会退避重试；创建请求不自动重发 |
| TaskPromptPolicyViolation / AuditSubmitIllegal / CreationPolicyViolation | 安审 |
| ImageDownloadFailure / ImageFormatInvalid / ImageSizeInvalid / PageSizeOutOfRange | 图无效 |
| TaskNotFound | task_id 错 |
| ModelUnavailable | 该模式不支持此模型 |
| InternalServiceFailure | 服务端，可重试 |

完整表：https://platform.vidu.cn/docs/error-code
