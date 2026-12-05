---
name: game-softcopyright-pipeline
description: >-
  End-to-end China software copyright (软著) production pipeline for any game
  project (Unity/Tuanjie or PixiJS/Web): autonomously run and control the live
  game to capture clean, visually verified screenshots, generate a 60-page
  pure-code source PDF (52 lines/page, comments stripped), generate an
  integrated design specification PDF (gameplay + paired screenshots + real
  source excerpts), emit exact-word-count CPCC registration info, and run
  automated compliance + PDF visual page audits. Use when the user asks to
  一句话生成软著材料, 出软著, 制作软著源程序和设计说明书, or 跑游戏截软著图并校验软著合规.
---

# 游戏软著全自动生产与质检管线（Game SoftCopyright Pipeline）

面向中国版权保护中心（CPCC）小游戏软著登记，实现「**一句话触发 → 实机自主跑游戏采图 → 源程序 60 页纯代码 PDF → 图文源码一体化设计说明书 PDF → 申请信息表与零错审计 → PDF 逐页视觉复检**」全自动闭环，彻底告别每款游戏复制粘贴上千行脚本与手工截图拼图。

## 1. 适用边界与职责分工

- **本 Skill 负责**：全套软著鉴别材料工业化生产、实机自主控图采集与质量把关、CPCC 硬指标自动化审计、PDF 渲染抽检。
- **不在本 Skill 范围**：商店提审资质/TapTap 敬请期待排查/海内外隐私合规（由 `minigame-release-compliance` 负责）；商店推广图与实机视频（由 `gameplay-promo-pipeline` 负责）。

## 2. 五阶段自动化架构

```text
Stage 1: 项目指纹与基线对齐
  └─ 读 <工程>/docs/00-game-context.md + ProjectSettings/package.json + 源码目录
     确认：软件全称（默认：深圳幸运呱科技有限公司<简称>小游戏软件）、V1.0.0、禁用词/旧代号表

Stage 2: 实机自主控图采集 & 逐张视觉质检（严禁假图/拼图/含 GM 调试图）
  ├─ Unity/Tuanjie：APFS 影子克隆 (/tmp/<proj>_sc_shadow，绝不关 GUI) + 自动化控图脚本跑出 16~20 张实机图
  └─ PixiJS / Web ：无头 Playwright / Chrome 驱动真实运行态遍历界面并截帧
     → 必须用 read_file 逐张肉眼验图（无黑屏/无重叠/无截字/无 GM 按钮/名称统一）→ 归档至 <工程>/softcopyright/pics/

Stage 3: 60 页纯代码源程序 PDF（scripts/build_source_pdf.py）
  └─ 100% JSON Manifest 驱动：词法级剔除全部注释与空行 + 剥离测试/GM/自动截屏方法 + 52 行/页宽自适应折行
     → 输出 <工程>/softcopyright/软著源程序-<简称>-V1.0.0.pdf（前 30 + 后 30 = 60 页，末行清晰闭合）
     → 同步生成精确的 60 页文件/方法页码索引（_build_source_report.json），供说明书自动引用核验

Stage 4: 朴素 Word 风格《设计说明书》PDF（scripts/build_doc_pdf.py）
  └─ 纯黑白普通 Word（.docx 导出）版式：纯黑宋体、首行缩进两字、黑白网格表、黑白线框架构图、黑白细框代码清单，严禁任何彩色字/彩色框/花哨底纹
  └─ 每个核心功能均配「自然工程描述 + 实机截图 + 工程真实关键代码 + 源程序 PDF 精确页码呼应（{ref:file#symbol}）」
     → 输出 <工程>/softcopyright/软著文档-<简称>-V1.0.0.pdf（精控 20~45 页 <=60 页全本提交）

Stage 5: 申请信息表、硬拦截合规审计 & PDF 渲染视觉复检（scripts/build_info_and_audit.py）
  └─ 输出 <工程>/softcopyright/<简称>软著申请信息.txt（Python len() 精确核验字数红线）
     → 扫描禁用词/竞品词/旧代号/个人路径/密钥（必须 0 命中）+ 校验未解析页码占位符与偏 AI 套话词
     → PyMuPDF 渲染源程序关键页 + 说明书全页拼图 → 必须用 read_file 肉眼复检排版后交付！
```

## 3. 一句话执行 SOP（Agent 必须逐项打勾）

```
- [ ] 1. 对齐项目元数据：确定软件简称/全称、版本号(V1.0.0)、著作权人、禁用词清单（竞品名、旧代号、GM/后门）
- [ ] 2. 跑真实游戏自主采图（详见 references/live-capture-adapters.md）：
         - Unity 必须用影子工程构建实机包，绝不关闭用户打开的 GUI 编辑器；
         - **00 号首图强制包含业界标准启动 Loading 界面（游戏名 + 主视觉 + CADPA 适龄标 + 动态进度条 + 标准 48 字《健康游戏忠告》 + 著作权人/版本号）**；如项目尚未实现，须先按 `minigame-ui-ux` 启动 Loading 规范补齐后再采图；
         - 其余采图须覆盖：主战斗/换装成长/核心养成/副本玩法/社交或商店/Boss激战/胜利结算/系统设置（共 16~24 张）；
         - 必须用 read_file 逐张质检实机图，不合格立即调参数或代码重跑，绝不将就！
- [ ] 3. 规划源程序前 30 页（front_priority）与后 30 页（tail_priority）文件顺序，使绝大多数核心业务与云端/存档模块落入 60 页提交区间内，便于与说明书逐项呼应
- [ ] 4. 在 <工程>/softcopyright/ 编写 manifest.json 与 doc_spec.json（详见 references/manifest-schema.md）：
         - 正文必须用朴素自然的中文工程描述（首行缩进两字，杜绝 AI 营销套话与花哨修饰）；
         - 每个功能模块描述后必须附带对应真实关键代码（type: "code", file + symbol），并在正文/代码标题中通过 {ref:file#symbol} 精确呼应源程序文档页码
- [ ] 5. 一键生成与硬审计：
         python3 "$SKILL_SCRIPTS/run_pipeline.py" <工程>/softcopyright/manifest.json --render-pages /tmp/<proj>_sc_audit
- [ ] 6. 视觉复检 PDF 渲染拼图：用 read_file 检查 audit_source_4pages.png、audit_doc_p01.png 与全部 audit_doc_sheet_*.png，
         确认通篇纯黑白 Word 观感、无溢框、无 1-2 行孤立代码尾巴、无错页错行；如有瑕疵立即迭代重跑
- [ ] 7. 清理 /tmp 临时目录与中间 _build_*_report.json（保留 <工程>/softcopyright/ 下干净可提交成果），向用户汇报交付清单
```

## 4. 通用命令行接口

```bash
SKILL_SCRIPTS="$DEV_SKILL_ROOT/skills/30-pub/04-compliance/game-softcopyright-pipeline/scripts"

# 一键全流程（源程序 PDF + 设计说明书 PDF + 申请信息 TXT + 硬合规审计 + PDF 视觉抽检图）
python3 "$SKILL_SCRIPTS/run_pipeline.py" <project>/softcopyright/manifest.json --render-pages /tmp/sc_audit

# 也可分步重跑（例如改说明书后先确保有源程序索引，再重出说明书与审计）
python3 "$SKILL_SCRIPTS/build_source_pdf.py" <project>/softcopyright/manifest.json
python3 "$SKILL_SCRIPTS/build_doc_pdf.py" <project>/softcopyright/manifest.json
python3 "$SKILL_SCRIPTS/build_info_and_audit.py" <project>/softcopyright/manifest.json --render-pages /tmp/sc_audit
```

> 注：脚本内置自动 Python 解释器探测（`sc_common.ensure_runtime_python`），若当前 `python3` 缺少 `fpdf2/PIL/pypdf/fitz`，会自动切至具备完整依赖的本机 Python 无需手动激活虚拟环境。

## 5. CPCC 硬红线与避坑铁律

1. **纯黑白普通 Word 观感（去 AI 痕迹第一铁律）**：说明书不得使用彩色标题文字、彩色竖条、彩色底纹框、渐变卡片或花哨装饰；正文统一纯黑宋体、首行缩进两字、黑白实线网格表与黑白细框代码清单，还原真实工程师 Word `.docx` 转 PDF 质感。
2. **自然朴素工程文风**：严禁出现 AI 营销套话（如「打造」「赋能」「深度融合」「全链路」「无缝衔接」「丝滑」「沉浸式」「独具匠心」「一站式」「强反馈」「心跳循环」「防非酋」等）；平实写清楚触发条件、操作流程、字段变化与所属类名方法名。
3. **功能与代码实证前后呼应**：每个核心功能说明后须紧跟对应真实关键代码（由 `build_doc_pdf.py` 按 `file + symbol` 直接从工程源码词法抽提并防孤立折页），并通过 `{ref:file#symbol}` 自动回填 `软著源程序 PDF` 的精确页码（如 `对应源程序文档第11-12页`）；未落入前 30/后 30 页的代码须如实注明「完整源码中部」，严禁编造页码。
4. **实机截图必须真实且干净（首图必含合规 Loading 界面）**：严禁 AI 伪造游戏截图；**首张截图必须为真实运行的启动 Loading 界面（含正确游戏名、动态加载进度条、适龄提示标与逐字无误的 48 字《健康游戏忠告》）**；全套截图严禁出现 `GM`、`调试工坊`、竞品名、旧游戏名、残留遮挡弹窗或黑屏；竖屏游戏成对使用 `image_pair` 并排以控总页数 ≤ 60 页。
5. **源程序必须纯自研、纯代码**：排除 `Editor/`、`Tests/`、`Packages/`、`node_modules/`、第三方 SDK 及纯 GM 调试文件；词法级剔除注释、空行及自动化截屏/测试方法；严格 ≥50 行/页（默认 52 行/页），第 60 页末行落在完整块闭合处。
6. **三处命名与行数 100% 一致**：源程序页眉、说明书页眉、申请信息 TXT 的软件全称、版本号、著作权人、纯代码总行数必须由同一份 `manifest.json` 驱动，禁止手工抄写导致不一致。
7. **登记表字数硬限与零泄密（脚本自动阻断）**：开发目的 `≤50` 字；面向领域 `≤50` 字；主要功能 `500~1300` 字；技术特点 `≤100` 字；自动阻断 AppSecret/Token/API Key 及 `/Users/<name>/` 个人绝对路径进入任何提交产物。

## 6. 参考文档

- 分引擎实机控图采集与视觉质检指南：[references/live-capture-adapters.md](references/live-capture-adapters.md)
- `manifest.json` 与 `doc_spec.json` 完整 Schema 模板：[references/manifest-schema.md](references/manifest-schema.md)
