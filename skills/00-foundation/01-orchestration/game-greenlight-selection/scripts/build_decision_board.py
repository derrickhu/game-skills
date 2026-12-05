#!/usr/bin/env python3
"""
零依赖老板级选品可视化决策看板生成器（Python 3.9+）
输入：包含 Plan A / Plan B / Plan C（图片、视频、评分、双平台财务、优缺点）的 JSON 清单
输出：
  1. decision_board.html — 交互式三列并排可视化决策网页（直接同屏播放三方案 MP4 + 对比雷达/财务/风险）
  2. decision_poster_ABC.jpg — 一图看懂三方案的 2160x1320 高清横向视觉对比板（方便直接聊天窗口预览与汇报）
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


def build_html(cfg: dict[str, Any], base_dir: Path) -> str:
    title = html.escape(cfg.get("title", "Stage 0 立项选品可视化决策看板"))
    subtitle = html.escape(cfg.get("subtitle", "Plan A / Plan B / Plan C 横向决策对照 · 纯 IAA"))
    core_note = html.escape(cfg.get("core_mechanic", ""))
    plans: list[dict[str, Any]] = cfg["plans"]

    cards_html: list[str] = []
    for p in plans:
        badge_col = p.get("accent", "#38bdf8")
        tag = html.escape(p.get("tag", ""))
        name = html.escape(p["name"])
        hook = html.escape(p.get("hook", ""))
        audience = html.escape(p.get("audience", ""))
        benchmark = html.escape(p.get("benchmark", ""))
        meta_hook = html.escape(p.get("meta_hook", ""))
        score = p.get("score", 0)
        wx_roas = html.escape(str(p.get("wx_d30_roas", "-")))
        wx_pb = html.escape(str(p.get("wx_payback", "-")))
        dy_roas = html.escape(str(p.get("dy_d30_roas", "-")))
        cpi = html.escape(str(p.get("cpi_range", "-")))
        rec = html.escape(p.get("recommendation", ""))

        video_rel = p.get("video", "")
        poster_rel = p.get("poster", "")
        media_block = ""
        if video_rel:
            media_block = f"""
            <div class="media-wrap">
              <video controls playsinline loop preload="metadata" poster="{html.escape(poster_rel)}">
                <source src="{html.escape(video_rel)}" type="video/mp4">
              </video>
            </div>"""
        elif poster_rel:
            media_block = f'<div class="media-wrap"><img src="{html.escape(poster_rel)}" alt="{name}"></div>'

        pros = "".join(f"<li>✅ {html.escape(x)}</li>" for x in p.get("pros", []))
        cons = "".join(f"<li>⚠️ {html.escape(x)}</li>" for x in p.get("cons", []))
        dims = p.get("dims", {})
        dim_bars = ""
        for label, val, mx in [
            ("吸量 & CTR", dims.get("marketability", 0), 25),
            ("原生 IAA", dims.get("native_iaa", 0), 20),
            ("180天长留存", dims.get("retention_meta", 0), 20),
            ("活题材代差", dims.get("window_edge", 0), 15),
            ("团队产能", dims.get("studio_fit", 0), 10),
            ("双端/出海", dims.get("risk_upside", 0), 10),
        ]:
            pct = min(100, max(0, val / mx * 100))
            dim_bars += f"""
            <div class="dim-row">
              <span>{label}</span>
              <div class="bar-bg"><div class="bar-fill" style="width:{pct:.0f}%;background:{badge_col}"></div></div>
              <b>{val}/{mx}</b>
            </div>"""

        cards_html.append(f"""
        <section class="plan-card" style="--accent:{badge_col}">
          <div class="card-head">
            <span class="plan-tag">{tag}</span>
            <span class="score-pill">{score} 分</span>
          </div>
          <h2>{name}</h2>
          <p class="hook">{hook}</p>
          {media_block}
          <div class="kpi-grid">
            <div class="kpi"><span>微信直玩CPI基准</span><b>{cpi}</b></div>
            <div class="kpi"><span>微信D30含激励ROAS</span><b>{wx_roas}</b></div>
            <div class="kpi"><span>纯买/含K回本</span><b>{wx_pb}</b></div>
            <div class="kpi"><span>抖音投广D30 ROAS</span><b>{dy_roas}</b></div>
          </div>
          <div class="meta-box">
            <div><b>🎯 核心人群：</b>{audience}</div>
            <div><b>🏆 业界锚点：</b>{benchmark}</div>
            <div><b>♻️ 180天长留存：</b>{meta_hook}</div>
          </div>
          <div class="dims">{dim_bars}</div>
          <ul class="pros-cons">{pros}{cons}</ul>
          <div class="rec-foot">{rec}</div>
        </section>""")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<style>
  :root {{ --bg:#090d16; --card:#111827; --border:#1f2937; --text:#f8fafc; --muted:#94a3b8; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:radial-gradient(circle at top, #172554 0%, var(--bg) 52%); color:var(--text); font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif; padding:28px 24px 48px; }}
  header {{ max-width:1760px; margin:0 auto 24px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:14px; border-bottom:1px solid #1e293b; padding-bottom:18px; }}
  header h1 {{ font-size:28px; font-weight:900; letter-spacing:0.5px; }}
  header p {{ color:var(--muted); font-size:14px; margin-top:6px; }}
  .core-chip {{ background:rgba(56,189,248,0.14); border:1px solid rgba(56,189,248,0.45); color:#bae6fd; padding:8px 14px; border-radius:999px; font-size:13px; font-weight:700; }}
  .grid {{ max-width:1760px; margin:0 auto; display:grid; grid-template-columns:repeat(auto-fit, minmax(350px, 1fr)); gap:20px; }}
  .plan-card {{ background:linear-gradient(180deg, #162033 0%, var(--card) 100%); border:2px solid color-mix(in srgb, var(--accent) 45%, #1f2937); border-radius:22px; padding:20px; display:flex; flex-direction:column; gap:14px; box-shadow:0 20px 50px rgba(0,0,0,0.45); }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; }}
  .plan-tag {{ background:color-mix(in srgb, var(--accent) 22%, transparent); color:var(--accent); border:1px solid var(--accent); padding:4px 12px; border-radius:999px; font-size:13px; font-weight:800; }}
  .score-pill {{ background:var(--accent); color:#090d16; padding:5px 14px; border-radius:999px; font-size:16px; font-weight:900; }}
  .plan-card h2 {{ font-size:22px; font-weight:900; }}
  .hook {{ color:#cbd5e1; font-size:14px; line-height:1.5; min-height:42px; }}
  .media-wrap {{ width:100%; aspect-ratio:9/16; max-height:520px; background:#020617; border-radius:16px; overflow:hidden; border:1px solid #334155; display:flex; justify-content:center; align-items:center; }}
  .media-wrap video, .media-wrap img {{ height:100%; width:auto; max-width:100%; object-fit:contain; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(2,1fr); gap:8px; }}
  .kpi {{ background:rgba(15,23,42,0.75); border:1px solid #1e293b; border-radius:12px; padding:10px 12px; }}
  .kpi span {{ display:block; font-size:11px; color:var(--muted); }}
  .kpi b {{ display:block; font-size:16px; color:#fde047; margin-top:2px; }}
  .meta-box {{ background:rgba(15,23,42,0.55); border-radius:12px; padding:12px; font-size:13px; line-height:1.65; color:#e2e8f0; }}
  .dims {{ display:flex; flex-direction:column; gap:6px; }}
  .dim-row {{ display:grid; grid-template-columns:86px 1fr 44px; align-items:center; gap:8px; font-size:12px; color:#cbd5e1; }}
  .bar-bg {{ height:8px; background:#1e293b; border-radius:999px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:999px; }}
  .pros-cons {{ list-style:none; display:flex; flex-direction:column; gap:6px; font-size:13px; line-height:1.45; color:#e2e8f0; }}
  .rec-foot {{ margin-top:auto; background:color-mix(in srgb, var(--accent) 16%, #0f172a); border-left:4px solid var(--accent); padding:10px 12px; border-radius:10px; font-size:13px; font-weight:700; color:#f8fafc; }}
  footer {{ max-width:1540px; margin:24px auto 0; color:#64748b; font-size:12px; text-align:center; }}
</style>
</head>
<body>
  <header>
    <div>
      <h1>{title}</h1>
      <p>{subtitle}</p>
    </div>
    <div class="core-chip">🔒 锁定玩法内核：{core_note}</div>
  </header>
  <main class="grid">
    {''.join(cards_html)}
  </main>
  <footer>口径声明：表中财务指标基于 2026 微信/抖音公开 [行业基准] 经 iaa_greenlight_scorer.py [模型推演] 生成，非线上实测数据。点击各卡片播放器可直接同屏对比 15 秒实机概念演示。</footer>
</body>
</html>"""


def build_poster(cfg: dict[str, Any], base_dir: Path, out_jpg: Path):
    """生成 3 栏 (2160x1460) 或 4 栏 (2640x1480) 一图看懂横向视觉对比板（零外部浏览器依赖，PIL 渲染）。"""
    from PIL import Image, ImageDraw, ImageFont

    plans = cfg["plans"][:4]
    n = len(plans)
    W = 2640 if n >= 4 else 2160
    H = 1480 if n >= 4 else 1460
    img = Image.new("RGB", (W, H), (11, 17, 32))
    draw = ImageDraw.Draw(img)

    # Load macOS Chinese font cleanly
    font_candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ]
    font_path = next((f for f in font_candidates if Path(f).exists()), None)

    def ft(sz: int):
        if font_path:
            try:
                return ImageFont.truetype(font_path, sz)
            except Exception:
                pass
        return ImageFont.load_default()

    # Header
    draw.rectangle([0, 0, W, 136], fill=(15, 23, 42))
    draw.line([0, 136, W, 136], fill=(56, 189, 248), width=3)
    draw.text((48, 28), cfg.get("title", "Stage 0 选品视觉对比板"), fill=(248, 250, 252), font=ft(42))
    draw.text((48, 86), f"锁定核心玩法：{cfg.get('core_mechanic', '')}  ｜  {cfg.get('subtitle', '')}", fill=(148, 163, 184), font=ft(23))

    gap = 28 if n >= 4 else 36
    col_w = 620 if n >= 4 else 670
    start_x = (W - (col_w * n + gap * (n - 1))) // 2

    def hex_rgb(hx: str) -> tuple[int, int, int]:
        hx = hx.lstrip("#")
        return tuple(int(hx[i : i + 2], 16) for i in (0, 2, 4))

    for i, p in enumerate(plans):
        x0 = start_x + i * (col_w + gap)
        y0 = 166
        card_h = H - 204
        accent = hex_rgb(p.get("accent", "#38bdf8"))

        draw.rounded_rectangle([x0, y0, x0 + col_w, y0 + card_h], radius=26, fill=(20, 30, 48), outline=accent, width=4)
        # Dynamic-width Tag pill + Score (zero clipping!)
        tag_txt = p.get("tag", f"Plan {i+1}")
        tag_font = ft(23)
        tb = draw.textbbox((0, 0), tag_txt, font=tag_font)
        pill_w = max(210, (tb[2] - tb[0]) + 40)
        draw.rounded_rectangle([x0 + 24, y0 + 22, x0 + 24 + pill_w, y0 + 64], radius=18, fill=accent)
        draw.text((x0 + 44, y0 + 29), tag_txt, fill=(10, 15, 28), font=tag_font)
        draw.text((x0 + col_w - 135, y0 + 24), f"{p.get('score', 0)} 分", fill=(253, 224, 71), font=ft(34))
        draw.text((x0 + 24, y0 + 80), p["name"], fill=(255, 255, 255), font=ft(34))

        # Visual preview image (9:16 nicely fitted into top visual bay)
        poster_rel = p.get("poster", "")
        if poster_rel:
            p_path = (base_dir / poster_rel).resolve()
            if p_path.exists():
                im = Image.open(p_path).convert("RGB")
                bay_w, bay_h = col_w - 48, 728
                scale = min(bay_w / im.width, bay_h / im.height)
                nw, nh = int(im.width * scale), int(im.height * scale)
                im = im.resize((nw, nh), Image.LANCZOS)
                px = x0 + 24 + (bay_w - nw) // 2
                py = y0 + 134 + (bay_h - nh) // 2
                draw.rounded_rectangle([x0 + 22, y0 + 132, x0 + col_w - 22, y0 + 132 + bay_h + 4], radius=16, fill=(8, 12, 22), outline=(51, 65, 85), width=2)
                img.paste(im, (px, py))

        # Helper to trim neatly by pixel width
        def fit_text(s: str, fnt, max_px: int) -> str:
            if draw.textbbox((0, 0), s, font=fnt)[2] <= max_px:
                return s
            while len(s) > 2 and draw.textbbox((0, 0), s + "…", font=fnt)[2] > max_px:
                s = s[:-1]
            return s + "…"

        # KPIs & Summary lines (zero overlap!)
        ty = y0 + 882
        f21 = ft(21)
        f20 = ft(20)
        max_line_px = col_w - 52
        draw.text((x0 + 24, ty), fit_text(f"人群：{p.get('audience', '')}", f21, max_line_px), fill=(226, 232, 240), font=f21)
        ty += 35
        draw.text((x0 + 24, ty), fit_text(f"锚点：{p.get('benchmark', '')}", f20, max_line_px), fill=(148, 163, 184), font=f20)
        ty += 40
        # 2x2 Metrics box with guaranteed column boundaries
        draw.rounded_rectangle([x0 + 24, ty, x0 + col_w - 24, ty + 148], radius=16, fill=(13, 20, 35), outline=(30, 41, 59), width=2)
        mid_x = x0 + col_w // 2 + 8
        draw.text((x0 + 40, ty + 14), fit_text(f"微信CPI：{p.get('cpi_range', '-')}", f20, 285), fill=(253, 224, 71), font=f20)
        draw.text((mid_x, ty + 14), fit_text(f"微信D30 ROAS：{p.get('wx_d30_roas', '-')}", f20, 290), fill=(74, 222, 128), font=f20)
        draw.text((x0 + 40, ty + 58), fit_text(f"抖音D30 ROAS：{p.get('dy_d30_roas', '-')}", f20, 285), fill=(251, 191, 36), font=f20)
        draw.text((mid_x, ty + 58), fit_text(f"综合评估：{p.get('score', 0)}/100", f20, 290), fill=(186, 230, 253), font=f20)
        draw.text((x0 + 40, ty + 104), fit_text(f"微信回本(纯买/含K)：{p.get('wx_payback', '-')}", f20, col_w - 84), fill=(196, 181, 253), font=f20)
        ty += 164
        draw.text((x0 + 24, ty), fit_text(f"[优势] {(p.get('pros') or [''])[0]}", f20, max_line_px), fill=(134, 239, 172), font=f20)
        ty += 34
        draw.text((x0 + 24, ty), fit_text(f"[风险] {(p.get('cons') or [''])[0]}", f20, max_line_px), fill=(252, 165, 165), font=f20)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_jpg, quality=92)


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 Plan A/B/C 老板级可视化选品决策看板与对比图")
    ap.add_argument("config_json", help="决策看板配置 JSON")
    ap.add_argument("--html-out", required=True, help="输出交互式 HTML 路径")
    ap.add_argument("--poster-out", default=None, help="可选：输出横向对比大图 JPG 路径")
    args = ap.parse_args()

    cfg_path = Path(args.config_json).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    html_out = Path(args.html_out).resolve()
    html_out.parent.mkdir(parents=True, exist_ok=True)
    html_out.write_text(build_html(cfg, html_out.parent), encoding="utf-8")
    print(f"[OK] Interactive Decision Board HTML -> {html_out}")

    if args.poster_out:
        poster_out = Path(args.poster_out).resolve()
        build_poster(cfg, html_out.parent, poster_out)
        print(f"[OK] Side-by-Side Visual Poster JPG  -> {poster_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
