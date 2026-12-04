# JSON Manifest 字段规范与极简配置模板

三个脚本全部采用**纯数据驱动（JSON Manifest）**，不依赖任何具体游戏代码或目录命名。建议在项目的临时工作目录（或 `store/<platform>_promo/manifests/`）按项目生成以下三份配置。

---

## 1. Stage 2 静态图清单：`promo_manifest.json`

供 `scripts/render_promo_assets.py` 使用。相对路径默认相对 `--base-dir`（或 manifest 所在目录）解析。

```json
{
  "base_dir": ".",
  "out_dir": "./out",
  "fonts": {
    "display": "",
    "sans_black": "",
    "sans_bold": ""
  },
  "theme": {
    "bg_top": "#4c130a",
    "bg_mid": "#8c2612",
    "bg_bot": "#1f0806",
    "accent_glow": "rgba(255, 196, 92, 0.42)",
    "pill_bg": "rgba(130, 24, 10, 0.90)",
    "pill_border": "#ffd875",
    "stroke_color": "#3a1406"
  },
  "items": [
    {
      "id": "common_cover",
      "type": "clean_cover",
      "output": "01_通用素材封面_650x250.jpg",
      "width": 650,
      "height": 250,
      "max_kb": 78,
      "bg_image": "art/key_bg.jpg",
      "subjects": [
        { "image": "art/hero_main.png", "left": 310, "bottom": -8, "width": 190, "z": 12 },
        { "image": "art/hero_side.png", "left": 465, "bottom": -12, "width": 175, "z": 10, "flip_x": true }
      ]
    },
    {
      "id": "v_01",
      "type": "vertical_poster",
      "output": "vertical/竖版_01_核心卖点_720x1280.jpg",
      "width": 720,
      "height": 1280,
      "max_kb": 195,
      "show_logo": true,
      "logo": "art/logo.png",
      "bg_image": "art/key_bg.jpg",
      "pill": "核心品类 · 卖点标签",
      "headline": ["满屏技能", "爽快割草"],
      "subtitle": "真实实机画面 · 单手即点即玩",
      "main_shot": "shots/battle_peak.png",
      "corner_badge": "实机录制",
      "hero_left": "art/hero_a.png",
      "hero_right": "art/hero_b.png",
      "hero_right_flip": true
    },
    {
      "id": "h_01",
      "type": "horizontal_poster",
      "layout": "dual_phone",
      "output": "horizontal/横版_01_核心卖点_1280x720.jpg",
      "width": 1280,
      "height": 720,
      "max_kb": 195,
      "show_logo": true,
      "logo": "art/logo.png",
      "bg_image": "art/key_bg.jpg",
      "pill": "核心品类 · 卖点标签",
      "headline": ["满屏技能", "爽快割草"],
      "subtitle": "真实实机画面 · 无需下载秒开玩",
      "chips": ["爽快反馈", "策略构筑", "单手畅玩"],
      "primary_shot": "shots/battle_peak.png",
      "secondary_shot": "shots/upgrade_pop.png",
      "hero_a": "art/hero_a.png",
      "hero_b": "art/hero_b.png",
      "hero_b_flip": true
    },
    {
      "id": "share_01",
      "type": "share_card",
      "variant": "bottom_left",
      "output": "share/分享图_01_求助救场_500x400.jpg",
      "width": 500,
      "height": 400,
      "max_kb": 76,
      "bg_shot": "shots/boss_pressure.png",
      "tag": "⚔ 战况告急",
      "headline": ["顶不住了！", "速来支援"],
      "cta": "点击即玩 · 帮我过关 ▶",
      "hero_right": "art/hero_main.png"
    },
    {
      "id": "vid_intro",
      "type": "video_intro",
      "output": "_vid_assets/v_intro.png",
      "width": 720,
      "height": 1280,
      "bg_image": "art/key_bg.jpg",
      "logo": "art/logo.png",
      "headline": ["高燃开局", "实机演示"],
      "subtitle": "核心玩法一览",
      "characters": [
        { "image": "art/hero_main.png", "bottom": 130, "width": 290, "z": 10 }
      ]
    },
    {
      "id": "vid_cap_1",
      "type": "video_caption",
      "output": "_vid_assets/v_cap_1.png",
      "width": 720,
      "height": 1280,
      "badge": "● 实机演示",
      "title": "核心操作 · 一键爆屏",
      "subtitle": "爽快节奏 无缝连击"
    },
    {
      "id": "vid_stage_h",
      "type": "video_stage_h",
      "output": "_vid_assets/h_stage_bg.png",
      "width": 1280,
      "height": 720,
      "bg_image": "art/key_bg.jpg",
      "logo": "art/logo.png",
      "pill": "◆ 全程实机演示 ◆",
      "headline": ["核心卖点 爽快体验"],
      "subtitle": "核心玩法 · 即点即玩",
      "hero_a": "art/hero_a.png",
      "hero_b": "art/hero_b.png",
      "hero_b_flip": true,
      "slot": { "x": 782, "y": 34, "w": 368, "h": 652, "bezel_pad": 14 }
    }
  ]
}
```

> 若某张物料有高度定制美术排布，可设 `"type": "custom_html", "html_file": "custom_poster.html", "width": 720, "height": 1280, "max_kb": 195`，直接复用无头 Chrome + Lanczos + 最优霍夫曼控体积引擎。

---

## 2. Stage 3 视频合成清单：`video_manifest.json`

供 `scripts/compose_promo_video.py` 使用。每个 clip 支持 `frame_pattern`（30fps 序列）或 `video_file`（现有 MP4/MOV）。

```json
{
  "base_dir": ".",
  "out_dir": "./out/video",
  "targets": [
    {
      "id": "vertical_general",
      "mode": "portrait",
      "output": "推广视频_竖版实机_720x1280.mp4",
      "width": 720,
      "height": 1280,
      "fps": 30,
      "min_duration_sec": 10.0,
      "max_duration_sec": 20.0,
      "xfade_sec": 0.22,
      "transitions": ["wipeleft", "fadewhite", "slideright", "fade"],
      "intro": { "image": "out/_vid_assets/v_intro.png", "duration_sec": 1.2, "zoom_start": 1.07, "zoom_end": 1.00 },
      "clips": [
        { "frame_pattern": "clips/c1_core_%04d.jpg", "source_fps": 30, "max_frames": 135, "overlay": "out/_vid_assets/v_cap_1.png", "overlay_fade_out_at": 2.0 },
        { "video_file": "clips/c2_boss.mp4", "start_sec": 1.0, "duration_sec": 4.5, "top_zoom": 1.0 }
      ],
      "outro": { "image": "out/_vid_assets/v_outro.png", "duration_sec": 1.8, "zoom_start": 1.00, "zoom_end": 1.05 },
      "audio": {
        "bgm": { "file": "audio/bgm_battle.mp3", "volume": 0.60, "fade_in": 0.25, "fade_out": 1.0 },
        "sfx": [
          { "file": "audio/sfx_hit.mp3", "delay_ms": 1800, "volume": 0.90 },
          { "file": "audio/sfx_win.mp3", "delay_ms": -1800, "volume": 0.75 }
        ]
      }
    },
    {
      "id": "horizontal_general",
      "mode": "landscape_stage",
      "source_target": "vertical_general",
      "stage_bg": "out/_vid_assets/h_stage_bg.png",
      "slot": { "x": 782, "y": 34, "w": 368, "h": 652, "radius": 18 },
      "output": "推广视频_横版实机_1280x720.mp4",
      "width": 1280,
      "height": 720,
      "fps": 30,
      "min_duration_sec": 10.0,
      "max_duration_sec": 20.0
    },
    {
      "id": "vertical_pure",
      "mode": "pure_gameplay",
      "output": "推广视频_纯实机画面_竖版_720x1280.mp4",
      "width": 720,
      "height": 1280,
      "fps": 30,
      "min_duration_sec": 10.0,
      "max_duration_sec": 20.0,
      "xfade_sec": 0.20,
      "clips": [
        { "frame_pattern": "clips/c1_core_%04d.jpg", "source_fps": 30, "max_frames": 150 },
        { "video_file": "clips/c2_boss.mp4", "start_sec": 0.5, "duration_sec": 5.5 }
      ],
      "audio": {
        "bgm": { "file": "audio/bgm_battle.mp3", "volume": 0.60 }
      }
    }
  ]
}
```

---

## 3. Stage 4 合规校验清单：`audit_manifest.json`

供 `scripts/audit_promo_pack.py --profile wechat_mp --manifest audit_manifest.json` 使用：

```json
{
  "images": {
    "common_cover": "01_通用素材封面_650x250.jpg",
    "vertical_posters": [
      "vertical/竖版_01_720x1280.jpg",
      "vertical/竖版_02_720x1280.jpg",
      "vertical/竖版_03_720x1280.jpg"
    ],
    "horizontal_posters": [
      "horizontal/横版_01_1280x720.jpg",
      "horizontal/横版_02_1280x720.jpg",
      "horizontal/横版_03_1280x720.jpg"
    ],
    "video_cover_horizontal": "horizontal/横版_01_1280x720.jpg",
    "video_cover_vertical": "vertical/竖版_01_720x1280.jpg",
    "share_cards": [
      "share/分享图_01_500x400.jpg",
      "share/分享图_02_500x400.jpg",
      "share/分享图_03_500x400.jpg"
    ]
  },
  "videos": {
    "promo_video_horizontal": "video/推广视频_横版实机_1280x720.mp4",
    "promo_video_vertical": "video/推广视频_竖版实机_720x1280.mp4",
    "pure_gameplay_video": "video/推广视频_纯实机画面_竖版_720x1280.mp4"
  },
  "copy": {
    "short_intro": "一句话说清核心玩法与爽点的搜索简介",
    "promo_tagline": "八字核心卖点文案",
    "video_captions": [
      "横版推广视频独立二十字内文案示例！",
      "竖版推广视频独立二十字内文案示例！",
      "实机画面视频独立二十字内文案示例！"
    ]
  }
}
```
