#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作室统一可复用 Loading 通用素材套件生成器（矢量 SVG -> 无头 Chrome 高分抗锯齿 PNG）
严禁各项目手写 PIL/uGUI 粗糙矩形框，所有游戏通过 compose_loading_cover.py 直接复用本目录 PNG 套件：
  - cadpa_8.png / cadpa_12.png / cadpa_16.png   官方 T/CADPA 1—2021 适龄提示标准徽章（绿8+ / 蓝12+ / 黄16+）
  - bar_slot_gold.png / bar_slot_jade_gold.png / bar_slot_modern.png  雕塑感进度条轨道槽（内窗精确对齐 600x18 @ 1080w）
  - bar_fill_gold.png / bar_fill_jade_gold.png  光泽渐变进度条填充条（600x18）
  - bar_head_glow.png                           进度条前端流光星芒（96x96，Unity/Pixi 运行时复用）
  - divider_gold.png / divider_jade_gold.png    《健康游戏忠告》两侧渐变菱纹饰线（760x36）
  - plate_bottom_obsidian.png / plate_bottom_jade.png  底部自然大气暗场渐变底板（1080x760，零硬边黑盒）

用法：
  /usr/bin/python3 scripts/render_loading_kit.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    if sys.executable != "/usr/bin/python3" and Path("/usr/bin/python3").exists():
        raise SystemExit(subprocess.call(["/usr/bin/python3", __file__, *sys.argv[1:]]))
    raise

SKILL_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = SKILL_DIR / "assets" / "loading"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def svg_cadpa(age: str, main_top: str, main_bot: str, border_col: str, text_col: str) -> tuple[int, int, str]:
    """官方 T/CADPA 1—2021 标准结构：白底圆角卡 + 标准色外框 + CADPA + 大号适龄数字 + 底部纯色「适龄提示」条。"""
    w, h = 300, 360
    # 卡片主体留 14px 柔和外投影边距，确保在极亮或极暗天空上都清晰浮起
    font_size = 104 if len(age) == 2 else 96
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <filter id="cardShadow" x="-15%" y="-12%" width="130%" height="132%">
      <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#000000" flood-opacity="0.28"/>
    </filter>
    <linearGradient id="bandGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{main_top}"/>
      <stop offset="100%" stop-color="{main_bot}"/>
    </linearGradient>
    <linearGradient id="cardBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="82%" stop-color="#FBFDFC"/>
      <stop offset="100%" stop-color="#EEF3F0"/>
    </linearGradient>
    <clipPath id="innerClip">
      <rect x="24" y="20" width="252" height="312" rx="28" ry="28"/>
    </clipPath>
  </defs>

  <g filter="url(#cardShadow)">
    <!-- 外部纯白描边护圈：保证在深色或彩色主视觉上边界利落 -->
    <rect x="18" y="14" width="264" height="324" rx="34" ry="34" fill="#FFFFFF"/>
    <!-- 标准色主外框 -->
    <rect x="24" y="20" width="252" height="312" rx="28" ry="28" fill="url(#cardBg)" stroke="{border_col}" stroke-width="8"/>

    <!-- 底部标准色「适龄提示」纯色横条（裁切入圆角） -->
    <g clip-path="url(#innerClip)">
      <rect x="24" y="246" width="252" height="88" fill="url(#bandGrad)"/>
      <!-- 顶部微弱玻璃反光 -->
      <rect x="30" y="26" width="240" height="44" rx="18" fill="#FFFFFF" opacity="0.45"/>
      <!-- 横条顶部分界亮线 -->
      <line x1="24" y1="246" x2="276" y2="246" stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="2"/>
    </g>

    <!-- CADPA 顶部英文标识 -->
    <text x="150" y="82" text-anchor="middle"
          font-family="'Helvetica Neue', 'Arial', 'PingFang SC', sans-serif"
          font-size="31" font-weight="800" letter-spacing="3.5" fill="{text_col}">CADPA</text>

    <!-- 核心大号年龄数字（8+ / 12+ / 16+） -->
    <text x="152" y="198" text-anchor="middle"
          font-family="'Helvetica Neue', 'SF Pro Display', 'Arial Black', sans-serif"
          font-size="{font_size}" font-weight="900" letter-spacing="-2" fill="{text_col}">{age}</text>

    <!-- 底部「适龄提示」汉字 -->
    <text x="150" y="303" text-anchor="middle"
          font-family="'PingFang SC', 'Hiragino Sans GB', 'Heiti SC', sans-serif"
          font-size="40" font-weight="700" letter-spacing="4" fill="#FFFFFF">适龄提示</text>

    <!-- 内沿细描边增强精致感 -->
    <rect x="24" y="20" width="252" height="312" rx="28" ry="28" fill="none" stroke="{border_col}" stroke-width="8"/>
  </g>
</svg>"""
    return w, h, svg


def svg_bar_slot(theme: str) -> tuple[int, int, str]:
    """
    雕塑感进度条槽 PNG（920x96，内窗严格对齐 600x18 @ 中心 (460, 48)，即 x∈[160,760], y∈[39,57]）。
    所有装饰菱结与渐细尾线收敛在 x∈[75,845]（总宽 770px），确保 21:9 全面屏 noBorder 裁切下 100% 完整可见。
    """
    w, h = 920, 96
    presets = {
        "gold": {
            "outer_hi": "#FFF0BF",
            "outer_mid": "#D8A447",
            "outer_lo": "#855A1E",
            "trough_top": "#070504",
            "trough_bot": "#18100A",
            "rim_inner": "#FFE8AE",
            "gem_fill": "#140D09",
            "gem_core": "#F5D076",
            "line_col": "#CFA04E",
        },
        "jade_gold": {
            "outer_hi": "#FFF2C8",
            "outer_mid": "#DEB059",
            "outer_lo": "#8B6224",
            "trough_top": "#061515",
            "trough_bot": "#102826",
            "rim_inner": "#BCEFE2",
            "gem_fill": "#1F8A70",
            "gem_core": "#8CF2D7",
            "line_col": "#DFB664",
        },
        "modern": {
            "outer_hi": "#F4F7FA",
            "outer_mid": "#AEB9C7",
            "outer_lo": "#5C6878",
            "trough_top": "#0A0F18",
            "trough_bot": "#182230",
            "rim_inner": "#E4EEF8",
            "gem_fill": "#1A2535",
            "gem_core": "#DDE9F6",
            "line_col": "#B8C6D6",
        },
    }
    p = presets[theme]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <filter id="slotShadow" x="-10%" y="-40%" width="120%" height="190%">
      <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#000000" flood-opacity="0.52"/>
    </filter>
    <linearGradient id="metalRim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['outer_hi']}"/>
      <stop offset="38%" stop-color="{p['outer_mid']}"/>
      <stop offset="72%" stop-color="{p['outer_lo']}"/>
      <stop offset="100%" stop-color="{p['outer_mid']}"/>
    </linearGradient>
    <linearGradient id="troughFill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['trough_top']}"/>
      <stop offset="65%" stop-color="{p['trough_bot']}"/>
      <stop offset="100%" stop-color="{p['trough_top']}"/>
    </linearGradient>
    <linearGradient id="fadeLeft" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p['line_col']}" stop-opacity="0"/>
      <stop offset="100%" stop-color="{p['line_col']}" stop-opacity="0.88"/>
    </linearGradient>
    <linearGradient id="fadeRight" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p['line_col']}" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="{p['line_col']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="gemGlow" cx="40%" cy="35%" r="65%">
      <stop offset="0%" stop-color="{p['gem_core']}"/>
      <stop offset="100%" stop-color="{p['gem_fill']}"/>
    </radialGradient>
  </defs>

  <!-- 两侧渐细金属/玉金延展线（收敛在 x∈[75,845] 确保 21:9 零裁切） -->
  <rect x="75" y="46.8" width="52" height="2.4" rx="1.2" fill="url(#fadeLeft)"/>
  <rect x="793" y="46.8" width="52" height="2.4" rx="1.2" fill="url(#fadeRight)"/>

  <g filter="url(#slotShadow)">
    <!-- 槽体外部雕塑金属描边胶囊：宽 624 高 34（居中 460,48 -> x=148..772, y=31..65） -->
    <rect x="148" y="31" width="624" height="34" rx="17" ry="17" fill="url(#metalRim)"/>
    <!-- 凹陷暗色内槽底（宽 616 高 26 -> x=152..768, y=35..61，为 600x18 填充留出 4px 精致暗沟） -->
    <rect x="152" y="35" width="616" height="26" rx="13" ry="13" fill="url(#troughFill)"/>
    <!-- 内槽顶部微弱反光高光环 -->
    <rect x="153.5" y="36.5" width="613" height="23" rx="11.5" ry="11.5"
          fill="none" stroke="{p['rim_inner']}" stroke-opacity="0.28" stroke-width="1.4"/>
    <!-- 胶囊外沿顶部丝细高光 -->
    <path d="M 170 32.3 L 750 32.3" stroke="#FFFFFF" stroke-opacity="0.52" stroke-width="1.2" stroke-linecap="round"/>

    <!-- 左端雕花菱形玉金卡扣（中心 x=136, y=48） -->
    <g transform="translate(136,48)">
      <polygon points="0,-13 13,0 0,13 -13,0" fill="url(#metalRim)"/>
      <polygon points="0,-8.5 8.5,0 0,8.5 -8.5,0" fill="url(#gemGlow)"/>
      <circle cx="-1.5" cy="-1.5" r="2.2" fill="#FFFFFF" opacity="0.72"/>
    </g>
    <!-- 右端雕花菱形玉金卡扣（中心 x=784, y=48） -->
    <g transform="translate(784,48)">
      <polygon points="0,-13 13,0 0,13 -13,0" fill="url(#metalRim)"/>
      <polygon points="0,-8.5 8.5,0 0,8.5 -8.5,0" fill="url(#gemGlow)"/>
      <circle cx="-1.5" cy="-1.5" r="2.2" fill="#FFFFFF" opacity="0.72"/>
    </g>

    <!-- 槽体两端微细金点 -->
    <circle cx="116" cy="48" r="2.6" fill="{p['outer_hi']}" opacity="0.9"/>
    <circle cx="804" cy="48" r="2.6" fill="{p['outer_hi']}" opacity="0.9"/>
  </g>
</svg>"""
    return w, h, svg


def svg_bar_fill(theme: str) -> tuple[int, int, str]:
    """光泽渐变进度条填充条（600x18，Unity/Pixi 运行时切片/拉伸填充，绝非平涂色块）。"""
    w, h = 600, 18
    if theme == "jade_gold":
        c0, c1, c2 = "#FFF2B2", "#E8B84E", "#C98924"
    else:
        c0, c1, c2 = "#FFEFA6", "#E6B54A", "#C48322"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="fillV" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{c0}"/>
      <stop offset="45%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <linearGradient id="fillH" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.06"/>
      <stop offset="85%" stop-color="#FFFFFF" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#FFFBE0" stop-opacity="0.45"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="{w}" height="{h}" rx="9" ry="9" fill="url(#fillV)"/>
  <rect x="0" y="0" width="{w}" height="{h}" rx="9" ry="9" fill="url(#fillH)"/>
  <rect x="6" y="2.2" width="{w - 12}" height="5.2" rx="2.6" fill="#FFFFFF" opacity="0.42"/>
</svg>"""
    return w, h, svg


def svg_bar_head_glow() -> tuple[int, int, str]:
    """进度条前端流光星芒（96x96），Unity/Pixi 运行时跟随进度前端呼吸闪烁。"""
    w = h = 96
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <radialGradient id="halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="1"/>
      <stop offset="22%" stop-color="#FFF0B8" stop-opacity="0.92"/>
      <stop offset="52%" stop-color="#F0B848" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#E6A532" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <circle cx="48" cy="48" r="46" fill="url(#halo)"/>
  <path d="M48 16 Q50 45 76 48 Q50 51 48 80 Q46 51 20 48 Q46 45 48 16 Z" fill="#FFFDF0" opacity="0.92"/>
  <circle cx="48" cy="48" r="7" fill="#FFFFFF"/>
</svg>"""
    return w, h, svg


def svg_divider(theme: str) -> tuple[int, int, str]:
    """《健康游戏忠告》两侧渐变菱纹饰线（760x36），中间预留 250px 给标题文字。"""
    w, h = 760, 36
    if theme == "jade_gold":
        line_c, hi_c, gem_c = "#DFB868", "#FFF1C4", "#5CE2BE"
    else:
        line_c, hi_c, gem_c = "#D2A14E", "#FFEEC0", "#F3C86A"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="divL" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{line_c}" stop-opacity="0"/>
      <stop offset="70%" stop-color="{line_c}" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="{hi_c}" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="divR" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{hi_c}" stop-opacity="0.95"/>
      <stop offset="30%" stop-color="{line_c}" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="{line_c}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <!-- 左侧饰线 + 双菱结（空出中心 255..505） -->
  <rect x="64" y="17" width="166" height="2" rx="1" fill="url(#divL)"/>
  <g transform="translate(238,18)">
    <polygon points="0,-6.5 6.5,0 0,6.5 -6.5,0" fill="{hi_c}"/>
    <polygon points="0,-3.2 3.2,0 0,3.2 -3.2,0" fill="{gem_c}"/>
  </g>
  <polygon points="222,15 225,18 222,21 219,18" fill="{line_c}" opacity="0.85"/>

  <!-- 右侧饰线 + 双菱结 -->
  <rect x="530" y="17" width="166" height="2" rx="1" fill="url(#divR)"/>
  <g transform="translate(522,18)">
    <polygon points="0,-6.5 6.5,0 0,6.5 -6.5,0" fill="{hi_c}"/>
    <polygon points="0,-3.2 3.2,0 0,3.2 -3.2,0" fill="{gem_c}"/>
  </g>
  <polygon points="538,15 541,18 538,21 535,18" fill="{line_c}" opacity="0.85"/>
</svg>"""
    return w, h, svg


def svg_bottom_plate(theme: str) -> tuple[int, int, str]:
    """
    底部自然大气暗场渐变底板（1080x700，零硬边方框/零突兀黑盒/零顶部接缝）。
    顶部 0%~10% 完全透明，平滑三次曲线渐入深沉暗场，让健康游戏忠告、著作权/软著/备案与版本号具备 WCAG AAA 可读性。
    """
    w, h = 1080, 700
    if theme == "jade":
        # 仙侠/清雅青玉底调：深玄青墨色，与灵宠消消塔荷塘云海无缝融合
        c_mid, c_deep, c_floor = "#0A1B1A", "#071414", "#050E0E"
    else:
        # 经典墨金底调（对齐 code_2 宋江别慌张）
        c_mid, c_deep, c_floor = "#140D09", "#100A07", "#0B0705"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="scrim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{c_mid}" stop-opacity="0"/>
      <stop offset="10%" stop-color="{c_mid}" stop-opacity="0"/>
      <stop offset="24%" stop-color="{c_mid}" stop-opacity="0.18"/>
      <stop offset="40%" stop-color="{c_mid}" stop-opacity="0.52"/>
      <stop offset="58%" stop-color="{c_deep}" stop-opacity="0.80"/>
      <stop offset="78%" stop-color="{c_floor}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="{c_floor}" stop-opacity="0.96"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#scrim)"/>
</svg>"""
    return w, h, svg


def render_all() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items: list[tuple[str, tuple[int, int, str]]] = [
        ("cadpa_8.png", svg_cadpa("8+", "#26B248", "#189436", "#1F9F3E", "#199437")),
        ("cadpa_12.png", svg_cadpa("12+", "#0B95EA", "#006EC7", "#0082D6", "#0078C8")),
        ("cadpa_16.png", svg_cadpa("16+", "#F7A60A", "#DC7F00", "#EA9100", "#DF8400")),
        ("bar_slot_gold.png", svg_bar_slot("gold")),
        ("bar_slot_jade_gold.png", svg_bar_slot("jade_gold")),
        ("bar_slot_modern.png", svg_bar_slot("modern")),
        ("bar_fill_gold.png", svg_bar_fill("gold")),
        ("bar_fill_jade_gold.png", svg_bar_fill("jade_gold")),
        ("bar_head_glow.png", svg_bar_head_glow()),
        ("divider_gold.png", svg_divider("gold")),
        ("divider_jade_gold.png", svg_divider("jade_gold")),
        ("plate_bottom_obsidian.png", svg_bottom_plate("obsidian")),
        ("plate_bottom_jade.png", svg_bottom_plate("jade")),
    ]

    # 使用 Playwright + 系统 Chrome（软件光栅化 + 固定大视口元素截屏，彻底规避 macOS GPU 切视口花屏与超时）
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_BIN,
            headless=True,
            args=["--disable-gpu", "--disable-dev-shm-usage", "--font-render-hinting=none"],
        )
        context = browser.new_context(viewport={"width": 1200, "height": 900}, device_scale_factor=1)
        page = context.new_page()
        for fname, (w, h, svg) in items:
            html = (
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                "html,body{margin:0;padding:0;background:transparent;overflow:hidden;}"
                f"#art{{width:{w}px;height:{h}px;display:block;}}"
                "#art svg{display:block;}"
                "</style>"
                f"</head><body><div id='art'>{svg}</div></body></html>"
            )
            page.set_content(html, wait_until="load")
            page.evaluate("async () => { await document.fonts.ready; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }")
            out_path = OUT_DIR / fname
            page.locator("#art").screenshot(path=str(out_path), omit_background=True)
            im = Image.open(out_path).convert("RGBA")
            if im.size != (w, h):
                raise RuntimeError(f"{fname} 尺寸异常: got {im.size}, expect {(w, h)}")
            bbox = im.getbbox()
            if not bbox:
                raise RuntimeError(f"{fname} 渲染为空图（全透明）")
            print(f"  [OK] {fname:28s} {im.size[0]}x{im.size[1]} bbox={bbox} ({out_path.stat().st_size // 1024}KB)")
        browser.close()
    print(f"\n✅ 已生成 {len(items)} 件可复用 Loading 通用素材套件 -> {OUT_DIR}")


if __name__ == "__main__":
    render_all()
