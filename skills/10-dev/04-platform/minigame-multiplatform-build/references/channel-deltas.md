# 多端渠道差异速查

## 平台检测

- 运行时与构建配置：**先判 `tt`（抖音）再判 `wx`（微信）**。抖音注入了 wx 兼容层，先判 wx 会把抖音包当成微信，登录/存档前缀错乱。
- 存档前缀 `wx:` / `dy:` / `anon:` **不互通**。

## 抖音相对微信的常见差异

| 项 | 微信 | 抖音 |
|---|---|---|
| 激励视频 `multiton` | ≥2 广告位必须 `true` | **不要传**（部分基础库 create 失败） |
| 分享 | `showShareMenu` + `onShareAppMessage` / `onShareTimeline` | 高版本常需审核过的 `templateId` |
| 分享图规格（后台） | 会话分享常用 5:4（如 500×400） | 精确 **612×489**，≤2MB，交付 JPG |
| 开发者工具打开目录 | 常为 `build/wechat/` | `build/douyin/` |
| 登录/云 | wx code2session + 云开发 | tt 登录；集合/前缀独立 |

广告与云存档细节见 `minigame-save-liveops` 的 `cloud-save-and-ads` 参考页。

## 华为 / 鸿蒙（Pixi）

- 开屏与 WebGL 补丁见 `pixijs-ts-minigame/references/wechat-harmony-runtime.md`。
- 构建产物目录按工程 `platform/huawei` 或 `build/huawei` 约定隔离，勿与微信包混用。

## TapTap

- 裸 JSC 适配与 WeTest 见 `taptap-minigame-adapt`。
- 出包用版本水印 zip；真机扫码跑通再上传。
