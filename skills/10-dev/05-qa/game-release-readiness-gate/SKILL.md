---
name: game-release-readiness-gate
description: >-
  Industry-top 8-pillar full-game release readiness and completeness gate before
  uploading a WeChat MiniGame Trial build (Base Kit & Compliance, Audio BGM/SFX
  acoustics & WeChat lifecycle, Art/Font/Animation craft, 4-layer UI & Aesthetic
  TDD audit, Gameplay/FTUE/Juice, Engineering/GC/Tests, Telemetry/LiveOps, and
  WeChat package/CDN HTTP 200). Runs deterministic audits via
  audit_release_readiness.py, blocks upload on any P0 defect, and when all P0
  gates are GREEN automatically triggers wechat-minigame-export/scripts/upload_wx.mjs
  and generates a 1-page Owner Trial Handoff Card so the producer only validates
  subjective fun and polish on the live WeChat Trial build. Use when asked for a
  comprehensive game completeness checklist, pre-release experience audit, audio/BGM/art/base-kit
  full check, or gated auto-publish to WeChat Trial.
---

# 全维度游戏上线体验完整性门禁与微信自动发布闭环（Release Readiness Gate）

将工作室分散的专项检查（基础底座、音频声学、美术画质、4 层 UI 审美、单测性能、微信导出与 CDN）收敛为**一道发版总闸门**：**8 大维度 42 项业界顶级完整性体检 → 任一 P0 未过严格拦停并出根因修复单 → 全绿（0 P0）一键自动上传微信版本并生成《负责人体验版验收单》**，让负责人只需在微信体验版上专注验证“好不好玩、爽不爽、够不够高级”。

## 适用边界

- **做什么**：
  - 对任意 Unity/团结 或 PixiJS/TS 小游戏执行发版前全量 8 维完整性审计（支持 `--strict-p1` 从严门禁）；
  - 集成并自动串联：
    1. `minigame-save-liveops/scripts/audit_base_kit.py`（基础能力底座 11 项统一包审计）；
    2. 内置确定性 **Audio 声学与微信生命周期审计**（`ffprobe` + `ffmpeg` 16kHz PCM 实测每一条 BGM/SFX 的时长、静音废条、削顶、首部死静音延迟 `<=35ms`、RMS/峰均比平衡、未压缩大 WAV 拦截、核心动词音效覆盖、以及 `WX.OnAudioInterruptionBegin/End` / `OnApplicationPause` / 广告静音 / 开关持久化）；
    3. 内置 **美术画质（ASTC 4×4）、字体、动画帧与渠道素材（Icon/5:4 分享图/启动封面）审计**；
    4. 读取并核验 `game-tdd-test-agent`（`com.studio.test-harness` v2.1）的 44/50 屏实机 `issue_ledger.json`、`audit_report.json`（帧耗时/内存）与 `ux_review.json`（6 维 30 分评审）；
    5. 工程健康快扫（`Missing Script == 0`、`Update()` 高频 GC 反模式、无版号禁 IAP、硬编码 `"v1.0"` 版本号拦截）；
    6. 调用 `wechat-minigame-export/scripts/upload_wx.mjs --check` 校验包体、首包 CDN HTTP 200 与开发者工具登录态；
  - 全部 **P0 == 0** 时支持三档自动化动作：
    - `--stamp-greenlight`：签发项目品质绿灯标识 **`<工程>/docs/release-greenlight.json`**（`"greenlight": true`），表明音乐/音效/美术/玩法机制/数值/UI/工程 8 维品质全部达标；**点亮绿灯后，该工程后续每一次 Feature/版本迭代将由全局规则 `build-after-change.mdc` 自动触发微信导出 + CDN + 体验版上传工作流**；
    - `--ship`：自动执行跨项目通用 `wechat-minigame-export/scripts/release_wx.mjs`（四端版本号递增 → 影子导出 → CDN 上传 → 微信上传 + 预览码）；
    - `--auto-upload`：对已有最新导出直接调用 `upload_wx.mjs` 上传微信开发版，并输出一页 `TRIAL_HANDOFF_CARD.md`。
- **不做什么**：
  - 不替代 `game-tdd-test-agent` 执行多轮 UI 截屏自修（先跑完 4 层审美闭环，再进本总闸门）；
  - 不在 P0 未清零时绕过拦截强行上传微信版本，也严禁在无版号游戏放行任何 IAP 支付逻辑。

## 一、8 大维度 42 项业界顶级标准速览

逐项完整验收细则、声学阈值与《负责人体验版 5 分钟终验清单》详见：
- [`references/industry-experience-checklist.md`](references/industry-experience-checklist.md)

| 维度 | 核心覆盖内容 | 自动审计来源 | P0 阻断红线 |
| :--- | :--- | :--- | :--- |
| **D1 基础能力底座与合规** | 统一包 `com.gp.publish-sdk`/`@gp/publish-sdk`、登录、双槽云档、隐私门、合规设置页、四端动态版本号、无版号禁 IAP、Loading 页 | `audit_base_kit.py` + 静态合规扫描 | 统一包缺项/手写重复协议、伪造版号/硬编码 `v1.0`、无版号含 IAP |
| **D2 音频完整度（BGM+SFX+声学）** | BGM 循环时长、5 大核心动词 SFX 覆盖、PCM 首部死静音、哑音废条、爆音削顶、响度峰均比、微信切后台/来电断音恢复 | `ffprobe` + `ffmpeg` PCM + 源码生命周期扫描 | 缺 BGM 或核心动词音效、哑音废条、SFX 前导静音 >35ms、首包巨型 WAV、缺微信音频中断恢复 |
| **D3 美术、字体与动效生命力** | ASTC 4×4 原尺寸质量 100、字体资产与 `cmap`、角色/怪物动画、正式 Icon / 5:4 分享图 / 启动封面 | 导入配置 + 资产/尺寸/体积校验 | 贴图降质（6x6/8x8）、缺分享图或启动封面、实机缺字/白块 |
| **D4 4 层 UI 审美与双分辨率实机** | 9:16 + 19.5:9 微信胶囊实机巡检、主视觉遮挡、实拍 WCAG 对比度、孤儿换行、6 维 30 分玩家体验评审 | `issue_ledger.json` + `ux_review.json` | 缺失实机账本、`P0 > 0`、`consoleErr > 0`、6 维评分 < 24 |
| **D5 核心玩法、FTUE、手感与内容跑道** | F1–F6 闭环、3 秒瞬时上手、打击感反馈、红点节制、弱网容错；**对齐 `game-design-doc` 制作人标准件**：30 天内容跑道（D7/D14 无提前触顶）、每日活跃粘合、战败破壁诊断、零死货币与阶段动态缩放 | 实机遥测 + 30 天三画像仿真单测 + 源码核验 | FTUE 阻塞、红点轰炸、存在只产不消死货币、D7 触顶毕业或战力倒退 |
| **D6 工程健康、单测与性能** | 0 编译错、0 `Missing Script`、全量 NUnit/Vitest（含 30 天仿真）通过、`Update()` 零高频 GC、帧耗时预算 | 资产扫描 + 单测报告 + 帧耗时遥测 | `Missing Script > 0`、单测未通过、int32 数值溢出 |
| **D7 GameOS 埋点、活服与商业化闭环** | `SetUserId → TrackSessionStart`、5 漏斗埋点、活服热更容错、激励广告互斥/完播/`multiton`、启动转发；纯 IAA 零永久漏水（当日阶梯封顶 + 观影里程碑 + 100% 真实特权兑现） | `audit_base_kit.py` + 商业化单测 + 源码核验 | 广告无互斥/未验 `isEnded`、缺启动转发、特权假文案未实装或核心广告位永久放水 |
| **D8 微信出包、CDN 与自动发版** | 代码包体、首包/分包 CDN **HTTP 200**、DevTools 服务端口已登录、四端版本号一致 | `upload_wx.mjs --check` → 自动 `upload_wx.mjs` | 导出缺失、CDN 非 200、通道未登录 |

## 二、一键执行命令（体检 → 门禁 → 自动上传微信）

```bash
# 1. 仅执行全量 8 维体检，生成 READINESS_REPORT.md + readiness_report.json + TRIAL_HANDOFF_CARD.md（不上传）
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-release-readiness-gate/scripts/audit_release_readiness.py" \
  --project "<游戏工程根目录>" \
  --ux-review "<可选: docs/ux_review.json>" \
  --test-xml "<可选: EditMode测试结果.xml>"

# 2. 8 维全绿（0 P0）后签发品质绿灯 + 一键导出微信 + 上传 CDN + 上传体验版（推荐首次提测/达标立标）
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-release-readiness-gate/scripts/audit_release_readiness.py" \
  --project "<游戏工程根目录>" \
  --ux-review "<可选: docs/ux_review.json>" \
  --strict-p1 --ship --stamp-greenlight --preview \
  --desc "品质绿灯首版：8维全绿闭环"

# 3. 快速检测某工程是否已点亮正式提审品质绿灯（返回 0=已达 8 维正式提审准出标准，1=未签发正式提审绿灯；开发迭代推体验版不受此限制）
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-release-readiness-gate/scripts/audit_release_readiness.py" \
  --project "<游戏工程根目录>" --check-greenlight

# 4. 仅对已有最新导出做门禁并上传微信开发版（跳过重导）
python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-release-readiness-gate/scripts/audit_release_readiness.py" \
  --project "<游戏工程根目录>" \
  --auto-upload --preview \
  --desc "体验版提测：8维全绿闭环"
```

## 三、标准交付闭环（Agent 执行 SOP）

```
- [ ] Step 1: 先完成开发迭代、单元测试与 game-tdd-test-agent（4 层双分辨率审美闭环，0 P0 / 0 P1）
- [ ] Step 2: 跑 audit_release_readiness.py（不加 --auto-upload），通读 8 维体检报告与 P0/P1 清单
- [ ] Step 3: 若存在 P0（如缺音频中断恢复、SFX 前导静音超标、缺统一包或 CDN 未同步），按根因逐项修完并重导微信包 + 传 CDN
- [ ] Step 4: 复跑 audit_release_readiness.py --auto-upload，确认 8 维全绿（0 P0）并自动上传微信版本成功
- [ ] Step 5: 将《负责人体验版验收单》（TRIAL_HANDOFF_CARD.md）连同版本号、预览码/公众平台体验版指引一次交付负责人，负责人只需扫码体验主观玩法与品质
```

## 四、铁律

1. **宁拦不放**：任何 P0 未清零时严禁跳过门禁或使用 `--skip-*` 强行触发微信上传；若用户明确指示“豁免某项先传内部联调包”，必须在《验收单》顶部以醒目红字标注豁免项与风险。
2. **零编造数据**：所有音频响度/前导静音、UI 屏数、包体大小与 CDN 状态必须来自本轮真实工具实测输出；缺失某项产物（如未跑 `com.studio.test-harness`）直接判 `FAIL/MISSING`，禁止脑补。
3. **保护 GUI 与安全边界**：导出永远走影子目录不杀 GUI；上传走开发者工具官方 HTTP v2 服务端口，不私改工具配置绕过安全开关。
