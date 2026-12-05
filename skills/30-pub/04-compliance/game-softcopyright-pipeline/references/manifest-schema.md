# SoftCopyright Manifest & Doc Spec Schema

项目专属配置建议存放于 `<工程>/softcopyright/manifest.json` 与 `<工程>/softcopyright/doc_spec.json`（均为纯数据，后续版本迭代改配置即可 3 秒重出全套材料）。

## 1. `manifest.json` 完整字段

```json
{
  "project_root": "..",
  "output_dir": ".",
  "pics_dir": "./pics",
  "software_full_name": "深圳幸运呱科技有限公司<软件简称>小游戏软件",
  "software_short_name": "<软件简称>",
  "software_version": "V1.0.0",
  "applicant_name": "深圳幸运呱科技有限公司",
  "source": {
    "include_roots": ["Assets/Scripts", "cloudfunctions"],
    "extensions": [".cs", ".js"],
    "front_priority": [
      "Assets/Scripts/Game/GameApp.cs",
      "Assets/Scripts/Sim/GameSession.cs",
      "Assets/Scripts/Sim/BattleSim.cs"
    ],
    "tail_priority": [
      "Assets/Scripts/Platform/CloudSync.cs",
      "cloudfunctions/<game>-api/index.js"
    ],
    "exclude_files": ["GameManage.cs", "DemoBuildCheck.cs"],
    "exclude_globs": ["**/Editor/**", "**/Tests/**", "**/PublishSdk/**"],
    "exclude_method_names": ["RunAutoShots", "OpenGmWorkshopModal", "DebugEquipFullSet"],
    "drop_line_substrings": ["OpenGmWorkshopModal", "GmWorkshopBtn"],
    "term_replacements": [],
    "strip_comments": true,
    "lines_per_page": 52,
    "front_pages": 30,
    "back_pages": 30,
    "header_suffix": " 源程序"
  },
  "doc": {
    "doc_type": "设计说明书",
    "doc_spec_path": "./doc_spec.json"
  },
  "registration": {
    "category": "游戏软件 / 小游戏软件",
    "platform": "微信小游戏（团结引擎导出）",
    "languages": "C#、JavaScript",
    "engine": "团结引擎（Unity 2022.3 LTS）",
    "screen_spec": "竖屏 9:16（逻辑分辨率 1080x1920，自适应全面屏安全区）",
    "backend": "腾讯云 CloudBase 云函数",
    "storage": "本地双槽原子存档 + CloudBase 云端数据库双向同步",
    "tech_tags": "游戏软件、小程序",
    "purpose": "（严格 <=50 字）",
    "domain": "数字娱乐、休闲游戏、移动互联网",
    "main_functions": "（严格 500~1300 字）",
    "tech_features": "（严格 <=100 字）",
    "summary": "（250~400 字软著说明摘要）",
    "content_scale": ["核心模块规模条目 1", "核心模块规模条目 2"]
  },
  "audit": {
    "min_screenshots": 14,
    "min_code_blocks": 6,
    "forbidden_terms": ["旧代号", "竞品名", "调试工坊", "后门"]
  }
}
```

## 2. `doc_spec.json` 块类型与源程序页码呼应规范

`build_doc_pdf.py` 采用**纯黑白普通 Word 文档版式**（无彩色字/框/底纹，正文默认中文首行缩进两字），并在构建时自动读取 `build_source_pdf.py` 生成的 `_build_source_report.json` 精确页码索引：

- **正文/表格内联页码引用**：写 `{ref:Assets/Scripts/Sim/GameSession.cs}` 或 `{ref:Assets/Scripts/Sim/GameSession.cs#SummonFromSoulCrystal}`，生成 PDF 时自动替换为真实的 `第6-25页` 或 `第11-12页`；若目标不在 60 页提交源程序中则直接报错阻断，杜绝编造或过期页码。
- **真实关键代码抽提（`type: "code"`）**：支持传入 `file` + `symbol`（大括号配对自动抽取方法/函数，默认剥离注释、上限 `max_lines` 行，避免 1-3 行孤立尾部折页），若该代码位于 60 页源程序 PDF 中，标题自动补齐 `（文件名，对应源程序文档第X-Y页）`；若位于完整源码中部可设 `"cross_ref": false` 并在标题中诚实注明「完整源码中部」。

```json
{
  "subtitle": "版本：V1.0.0",
  "meta_rows": [
    ["软件全称", "深圳幸运呱科技有限公司<软件简称>小游戏软件"],
    ["版本号", "V1.0.0"],
    ["著作权人", "深圳幸运呱科技有限公司"]
  ],
  "blocks": [
    {"type": "h1", "text": "1 引言"},
    {"type": "h2", "text": "1.1 软件概述与编写目的"},
    {"type": "p", "text": "正文段落默认首行缩进两字，支持引用源程序页码（见源程序文档{ref:Assets/Scripts/Sim/GameSession.cs#SummonFromSoulCrystal}）。"},
    {"type": "bullets", "items": ["第一条说明", "第二条说明"]},
    {"type": "table", "caption": "表 1-1 运行环境说明", "headers": ["列1", "列2"], "rows": [["a", "b"]], "col_ratios": [0.3, 0.7]},
    {"type": "arch_layers", "caption": "图 2-1 软件四层架构图", "layers": [
      {"title": "表现交互层", "detail": "HUD / 弹窗 / 骨骼渲染", "arrow": "读取状态快照与事件队列"},
      {"title": "核心仿真层", "detail": "战斗推进 / 数值表 / 存档模型"}
    ]},
    {"type": "image_pair", "max_h": 88, "items": [
      {"file": "01_battle.jpg", "caption": "图 3-1 主界面自动推进战斗"},
      {"file": "02_loot.jpg", "caption": "图 3-2 装备左右对比界面"}
    ]},
    {
      "type": "code",
      "file": "Assets/Scripts/Sim/GameSession.cs",
      "symbol": "SummonFromSoulCrystal",
      "max_lines": 22,
      "title": "代码清单 3-1：魂晶抽取与保底判断（GameSession.cs）"
    }
  ]
}
```
