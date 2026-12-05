#!/usr/bin/env python3
"""
Cross-project Studio Test Harness v2.1 — 4-Layer Mechanical + Aesthetic + Experience + L4 UX Audit Renderer.
Reads one or more audit_report.json files (e.g. std_9x16 + tall_195_wx):
  1. Binary TTF/OTF cmap verification (catches subset tofu boxes masked by macOS fallback fonts)
  2. Real-pixel perceptual & aesthetic audit on rendered GPU screenshots:
       - TEXT_LOW_CONTRAST (container-clamped local backdrop WCAG 2.1 contrast + outline rescue)
       - DEAD_VOID_BAND (unintentional pure-black edge strips)
       - STAGE_FLAT_CONTRAST (gameplay stage luminance span & figure-ground separation)
       - PALETTE_STYLE_DRIFT (art-bible glare / pure-white / neon ceiling check)
  3. Per-screen composite Aesthetic Telemetry Score (0-100)
  4. Annotated screenshots with red/orange/blue callouts + WeChat capsule/safe-area guides + contact sheets
  5. Generic + semantic deduplicated root-cause issue_ledger.json
  6. Optional --baseline <before_dir> + --ux-review <ux.json> Before/After FINAL_CLOSURE_REPORT.md
  7. Strict TDD exit-code gate (--gate none|p0|p1|aesthetic|all + --min-ux-score)
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
import os
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


COLOR_P0 = (229, 45, 45, 255)       # Bright Red
COLOR_P1 = (245, 145, 0, 255)       # Bright Orange
COLOR_P2 = (30, 136, 229, 255)      # Blue
COLOR_OTHER = (186, 56, 232, 255)   # Purple for colliding/blocking partner
COLOR_CAPSULE = (0, 200, 255, 220)  # Cyan guide for WeChat capsule
COLOR_SAFE = (76, 175, 80, 200)     # Green guide for bottom Home indicator


def load_cjk_font(size: int):
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def severity_color(sev: str):
    if sev == "P0":
        return COLOR_P0
    if sev == "P1":
        return COLOR_P1
    return COLOR_P2


def draw_dashed_rect(draw: ImageDraw.ImageDraw, x0, y0, x1, y1, color, width=3, dash=10):
    for x in range(int(x0), int(x1), dash * 2):
        draw.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        draw.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
    for y in range(int(y0), int(y1), dash * 2):
        draw.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        draw.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)


def norm_to_px(box: dict, w: int, h: int):
    x0 = max(0, min(w - 1, int(round(box.get("x", 0.0) * w))))
    y0 = max(0, min(h - 1, int(round(box.get("y", 0.0) * h))))
    x1 = max(x0 + 2, min(w - 1, int(round((box.get("x", 0.0) + box.get("w", 0.0)) * w))))
    y1 = max(y0 + 2, min(h - 1, int(round((box.get("y", 0.0) + box.get("h", 0.0)) * h))))
    return x0, y0, x1, y1


def _srgb_luminance(rgb: tuple[float, float, float]) -> float:
    def lin(c: float) -> float:
        c = max(0.0, min(1.0, c))
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _wcag_contrast(rgb1: tuple[float, float, float], rgb2: tuple[float, float, float]) -> float:
    l1 = _srgb_luminance(rgb1)
    l2 = _srgb_luminance(rgb2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _rgb_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        int(round(max(0.0, min(1.0, rgb[0])) * 255)),
        int(round(max(0.0, min(1.0, rgb[1])) * 255)),
        int(round(max(0.0, min(1.0, rgb[2])) * 255)),
    )


def _parse_rgba_hex_norm(hex_str: str):
    if not hex_str:
        return None
    s = hex_str.strip().lstrip("#")
    if len(s) == 6:
        s += "FF"
    if len(s) != 8:
        return None
    try:
        return (
            int(s[0:2], 16) / 255.0,
            int(s[2:4], 16) / 255.0,
            int(s[4:6], 16) / 255.0,
            int(s[6:8], 16) / 255.0,
        )
    except ValueError:
        return None


def append_issue(rep: dict, sc: dict, sev: str, code: str, category: str, msg: str, node: str, box: dict, detail: str = ""):
    idx = len(sc["issues"]) + 1
    sc["issues"].append({
        "id": f"{sc['screenId']}#{idx}",
        "severity": sev,
        "code": code,
        "category": category,
        "screenId": sc["screenId"],
        "message": msg,
        "nodePath": node,
        "otherNodePath": "",
        "detail": detail,
        "box": box,
        "hasOtherBox": False,
        "otherBox": {},
    })
    if sev == "P0":
        sc["p0Count"] = sc.get("p0Count", 0) + 1
        rep["totalP0"] = rep.get("totalP0", 0) + 1
    elif sev == "P1":
        sc["p1Count"] = sc.get("p1Count", 0) + 1
        rep["totalP1"] = rep.get("totalP1", 0) + 1
    else:
        sc["p2Count"] = sc.get("p2Count", 0) + 1
        rep["totalP2"] = rep.get("totalP2", 0) + 1


def _sample_local_bg_rgb(
    im: Image.Image,
    rendered_box: dict,
    container_box: dict,
    fg_rgb: tuple[float, float, float],
) -> tuple[float, float, float] | None:
    """Sample true local backdrop RGB strictly inside the text's container box (never escaping tiny badges/pills)."""
    w, h = im.size
    rx0, ry0, rx1, ry1 = norm_to_px(rendered_box, w, h)
    cx0, cy0, cx1, cy1 = norm_to_px(container_box, w, h)
    if rx1 - rx0 < 6 or ry1 - ry0 < 6:
        return None

    sx0 = max(cx0 + 1, rx0 - 2) if (cx1 - cx0) > 4 else rx0
    sy0 = max(cy0 + 1, ry0 - 2) if (cy1 - cy0) > 4 else ry0
    sx1 = min(cx1 - 1, rx1 + 2) if (cx1 - cx0) > 4 else rx1
    sy1 = min(cy1 - 1, ry1 + 2) if (cy1 - cy0) > 4 else ry1
    if sx1 <= sx0 or sy1 <= sy0:
        sx0, sy0, sx1, sy1 = rx0, ry0, rx1, ry1

    fg_r, fg_g, fg_b = fg_rgb[0] * 255.0, fg_rgb[1] * 255.0, fg_rgb[2] * 255.0
    step_x = max(1, (sx1 - sx0) // 16)
    step_y = max(1, (sy1 - sy0) // 10)
    scored = []
    for y in range(sy0, sy1 + 1, step_y):
        for x in range(sx0, sx1 + 1, step_x):
            pr, pg, pb = im.getpixel((x, y))
            dist2 = (pr - fg_r) ** 2 + (pg - fg_g) ** 2 + (pb - fg_b) ** 2
            scored.append((dist2, pr, pg, pb))
    if len(scored) < 8:
        return None

    scored.sort(key=lambda t: t[0], reverse=True)
    bg_slice = scored[: max(4, int(len(scored) * 0.45))]
    rs = sorted(t[1] for t in bg_slice)
    gs = sorted(t[2] for t in bg_slice)
    bs = sorted(t[3] for t in bg_slice)
    mid = len(bg_slice) // 2
    return (rs[mid] / 255.0, gs[mid] / 255.0, bs[mid] / 255.0)


def augment_with_pixel_aesthetic_audit(prof_dir: Path, rep: dict):
    """L2 Real-Screenshot Pixel WCAG Contrast + Dead Void + Art Bible Palette + Stage Contrast Auditor."""
    art_style = rep.get("artStyle") or {}
    enforce_contrast = art_style.get("enforceTextContrast", True)
    max_white_ratio = float(art_style.get("maxPureWhiteRatio", 0.22))
    max_neon_ratio = float(art_style.get("maxNeonGlareRatio", 0.12))
    min_lum_span = float(art_style.get("minStageLuminanceSpan", 0.35))
    min_fg_sep = float(art_style.get("minStageFigureGroundSep", 0.05))
    min_bare_cr = float(art_style.get("minBareTextContrast", 3.2))
    min_large_cr = float(art_style.get("minLargeTextContrast", 2.65))

    for sc in rep.get("screens", []):
        shot_rel = sc.get("screenshotFile", "")
        shot_path = prof_dir / shot_rel
        if not shot_rel or not shot_path.exists():
            continue

        im = Image.open(shot_path).convert("RGB")
        w, h = im.size
        pix = im.load()

        px0 = max(0, int(round(sc.get("phoneRectNormX", 0.0) * w)))
        py0 = max(0, int(round(sc.get("phoneRectNormY", 0.0) * h)))
        px1 = min(w, int(round((sc.get("phoneRectNormX", 0.0) + sc.get("phoneRectNormW", 1.0)) * w)))
        py1 = min(h, int(round((sc.get("phoneRectNormY", 0.0) + sc.get("phoneRectNormH", 1.0)) * h)))
        if px1 - px0 < 20 or py1 - py0 < 20:
            px0, py0, px1, py1 = 0, 0, w, h

        # A1. Real-pixel WCAG Text Contrast Audit (container-clamped sampling + outline rescue)
        if enforce_contrast:
            existing_contrast = {
                iss.get("nodePath") for iss in sc.get("issues", []) if iss.get("code") == "TEXT_LOW_CONTRAST"
            }
            skip_nodes = {
                iss.get("nodePath")
                for iss in sc.get("issues", [])
                if iss.get("code") in ("MISSING_GLYPH", "TEXT_CLIPPED_EMPTY")
            }
            for sample in sc.get("renderedTexts", []):
                node = sample.get("nodePath", "")
                if not node or node in existing_contrast or node in skip_nodes:
                    continue

                if "colorA" in sample:
                    alpha = float(sample.get("colorA", 1.0))
                    fg_rgb = (
                        float(sample.get("colorR", 1.0)),
                        float(sample.get("colorG", 1.0)),
                        float(sample.get("colorB", 1.0)),
                    )
                else:
                    rgba = _parse_rgba_hex_norm(sample.get("colorHex", ""))
                    if not rgba:
                        continue
                    fg_rgb = (rgba[0], rgba[1], rgba[2])
                    alpha = rgba[3]

                if alpha < 0.72 or sample.get("hasRichColor", False):
                    continue
                plain = sample.get("plainText", "")
                if len(plain) < 2:
                    continue
                if all(ch in "—-·•◆◇×✕+<>‹›|/()（）[]{}:：" for ch in plain):
                    continue

                rbox = sample.get("renderedBox") or sample.get("box") or {}
                cbox = sample.get("box") or rbox
                box_h_px = float(rbox.get("h", 0.0)) * h
                box_w_px = float(rbox.get("w", 0.0)) * w
                if box_h_px < 10.0 or box_w_px < 12.0:
                    continue

                bg_rgb = _sample_local_bg_rgb(im, rbox, cbox, fg_rgb)
                if bg_rgb is None:
                    continue

                cr_direct = _wcag_contrast(fg_rgb, bg_rgb)
                eff_cr = cr_direct
                out_desc = "无描边"
                has_outline_comp = bool(sample.get("hasOutline", False))
                has_any_shadow = bool(sample.get("hasOutlineOrShadow", False))

                if has_outline_comp:
                    out_a = float(sample.get("outlineA", 0.0))
                    out_thick = float(sample.get("outlineThickness", 0.0))
                    if out_a >= 0.55 and out_thick >= 1.1:
                        out_rgb = (
                            float(sample.get("outlineR", 0.0)),
                            float(sample.get("outlineG", 0.0)),
                            float(sample.get("outlineB", 0.0)),
                        )
                        cr_fg_out = _wcag_contrast(fg_rgb, out_rgb)
                        cr_out_bg = _wcag_contrast(out_rgb, bg_rgb)
                        thick_factor = min(1.0, out_thick / 2.0) * min(1.0, out_a / 0.85)
                        cr_outline_rescue = min(cr_fg_out, max(cr_out_bg * 1.12, cr_direct)) * thick_factor
                        eff_cr = max(cr_direct, cr_outline_rescue)
                        out_desc = f"描边 {_rgb_hex(out_rgb)} ({out_thick:.1f}px)"
                elif has_any_shadow:
                    # Shadow-only fallback (e.g. legacy v2.0 baseline JSON without outline RGBA): dark-on-dark still fails
                    fg_lum = _srgb_luminance(fg_rgb)
                    bg_lum = _srgb_luminance(bg_rgb)
                    if not (fg_lum < 0.16 and bg_lum < 0.16):
                        eff_cr = max(cr_direct, 2.7)
                    out_desc = "投影保护"

                font_px = float(sample.get("designFontSize", sample.get("fontSize", 20.0)))
                if has_outline_comp or has_any_shadow:
                    threshold = 2.35 if (box_h_px >= 25.0 or font_px >= 24.0) else 2.65
                else:
                    threshold = min_large_cr if (box_h_px >= 25.0 or font_px >= 24.0) else min_bare_cr

                if eff_cr < threshold:
                    append_issue(
                        rep, sc, "P1", "TEXT_LOW_CONTRAST", "aesthetic",
                        f"文字可读对比度偏低（CR={eff_cr:.2f} < {threshold:.2f}，\"{plain[:16]}\"）",
                        node, rbox,
                        detail=f"字色 {_rgb_hex(fg_rgb)} / 实拍局部底色 {_rgb_hex(bg_rgb)} / {out_desc}（WCAG 实拍像素核验）",
                    )
                    existing_contrast.add(node)

        # A2. Dead Pure-Black Void Band Detection (top / bottom strips inside screen)
        band_h = max(8, int(round(h * 0.055)))
        for edge_name, y_start, y_end, norm_y in (
            ("顶部", 0, band_h, 0.0),
            ("底部", h - band_h, h, 1.0 - band_h / float(h)),
        ):
            vals = []
            step_x = max(1, (px1 - px0) // 48)
            step_y = max(1, (y_end - y_start) // 10)
            for y in range(y_start, y_end, step_y):
                for x in range(px0, px1, step_x):
                    r, g, b = pix[x, y]
                    vals.append((r + g + b) / 3.0)
            if vals:
                mean_v = sum(vals) / len(vals)
                var_v = sum((v - mean_v) ** 2 for v in vals) / len(vals)
                std_v = math.sqrt(var_v)
                already_top = edge_name == "顶部" and any(iss.get("code") == "TALL_SCREEN_TOP_VOID" for iss in sc.get("issues", []))
                if mean_v < 11.0 and std_v < 3.5 and not already_top:
                    append_issue(
                        rep, sc, "P1", "DEAD_VOID_BAND", "aesthetic",
                        f"画面{edge_name}存在纯黑空带（均亮 {mean_v:.1f}，背景/底栏未通边铺满）",
                        f"Viewport/{edge_name}",
                        {"x": px0 / float(w), "y": norm_y, "w": (px1 - px0) / float(w), "h": band_h / float(h)},
                        detail="商业级全面屏应通顶通底出血铺满，避免黑条割裂沉浸感",
                    )

        # A3. Palette Glare / Style Drift Check (downsampled grid over phone viewport)
        total_samp = 0
        pure_white_cnt = 0
        neon_cnt = 0
        gx = max(1, (px1 - px0) // 90)
        gy = max(1, (py1 - py0) // 160)
        for y in range(py0, py1, gy):
            for x in range(px0, px1, gx):
                r, g, b = pix[x, y]
                total_samp += 1
                if r >= 246 and g >= 246 and b >= 246:
                    pure_white_cnt += 1
                _, s_val, v_val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if s_val >= 0.92 and v_val >= 0.92:
                    neon_cnt += 1

        white_ratio = pure_white_cnt / max(1, total_samp)
        neon_ratio = neon_cnt / max(1, total_samp)
        sc["pureWhiteRatio"] = round(white_ratio, 4)
        sc["neonGlareRatio"] = round(neon_ratio, 4)
        if white_ratio > max_white_ratio:
            append_issue(
                rep, sc, "P2", "PALETTE_STYLE_DRIFT", "aesthetic",
                f"画面纯白过曝区域占比偏高（{white_ratio * 100:.1f}% > 风格上限 {max_white_ratio * 100:.0f}%）",
                "ArtStyle/Palette",
                {"x": 0.02, "y": 0.02, "w": 0.96, "h": 0.96},
                detail=f"声明画风: {art_style.get('styleName', 'default')}",
            )
        if neon_ratio > max_neon_ratio:
            append_issue(
                rep, sc, "P2", "PALETTE_STYLE_DRIFT", "aesthetic",
                f"画面高饱和刺眼色占比偏高（{neon_ratio * 100:.1f}% > 风格上限 {max_neon_ratio * 100:.0f}%）",
                "ArtStyle/Palette",
                {"x": 0.02, "y": 0.02, "w": 0.96, "h": 0.96},
                detail=f"声明画风: {art_style.get('styleName', 'default')}",
            )

        # A4. Gameplay Stage Figure-Ground & Luminance Dynamic Range Check
        if sc.get("isGameplayStage"):
            sbox = sc.get("stageViewportBox") or {"x": 0.04, "y": 0.15, "w": 0.92, "h": 0.40}
            sx0, sy0, sx1, sy1 = norm_to_px(sbox, w, h)
            split_y = sy0 + int((sy1 - sy0) * 0.45)
            all_lums = []
            sky_sats, act_sats = [], []
            sky_lums, act_lums = [], []
            stx = max(1, (sx1 - sx0) // 64)
            sty = max(1, (sy1 - sy0) // 48)
            for y in range(sy0, sy1, sty):
                for x in range(sx0, sx1, stx):
                    r, g, b = pix[x, y]
                    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                    _, sat, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                    all_lums.append(lum)
                    if y < split_y:
                        sky_sats.append(sat)
                        sky_lums.append(lum)
                    else:
                        act_sats.append(sat)
                        act_lums.append(lum)
            if len(all_lums) >= 20:
                all_lums.sort()
                lum_span = all_lums[int(len(all_lums) * 0.95)] - all_lums[int(len(all_lums) * 0.05)]
                sat_sep = (sum(act_sats) / max(1, len(act_sats))) - (sum(sky_sats) / max(1, len(sky_sats)))
                lum_sep = abs((sum(sky_lums) / max(1, len(sky_lums))) - (sum(act_lums) / max(1, len(act_lums))))
                fg_sep = max(sat_sep, lum_sep)
                sc["stageLuminanceSpan"] = round(lum_span, 3)
                sc["stageFigureGroundSep"] = round(fg_sep, 3)
                if lum_span < min_lum_span:
                    append_issue(
                        rep, sc, "P1", "STAGE_FLAT_CONTRAST", "aesthetic",
                        f"主舞台明暗动态跨度不足（{lum_span:.2f} < {min_lum_span:.2f}），画面发灰发平缺乏焦点冲击力",
                        "BattleStage", sbox,
                        detail="商业级主舞台需明确拉开远景雾气与前景角色/刀光/描边的明暗对比",
                    )
                elif fg_sep < min_fg_sep:
                    append_issue(
                        rep, sc, "P2", "STAGE_FLAT_CONTRAST", "aesthetic",
                        f"主舞台前景战斗带与背景层次分离度偏低（{fg_sep:.2f} < {min_fg_sep:.2f}）",
                        "BattleStage", sbox,
                        detail="建议降低背景饱和度、强化角色与特效冷暖撞色分离",
                    )


def compute_aesthetic_scores(rep: dict):
    """Compute 0-100 composite quality & aesthetic telemetry score per screen and per profile."""
    scores = []
    for sc in rep.get("screens", []):
        p0 = sc.get("p0Count", 0)
        p1 = sc.get("p1Count", 0)
        p2 = sc.get("p2Count", 0)
        score = 100.0 - 22.0 * p0 - 8.0 * p1 - 2.0 * min(p2, 6)
        score = max(0.0, min(100.0, score))
        sc["aestheticScore"] = round(score, 1)
        scores.append(score)
    rep["avgAestheticScore"] = round(sum(scores) / max(1, len(scores)), 1)
    rep["minAestheticScore"] = round(min(scores), 1) if scores else 0.0


def annotate_screen(profile_dir: Path, screen: dict, out_path: Path):
    shot_rel = screen.get("screenshotFile", "")
    shot_path = profile_dir / shot_rel
    if not shot_rel or not shot_path.exists():
        return None

    base = Image.open(shot_path).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_small = load_cjk_font(max(13, int(w * 0.022)))
    if screen.get("hasCapsuleSim") and screen.get("capsuleBox"):
        cx0, cy0, cx1, cy1 = norm_to_px(screen["capsuleBox"], w, h)
        draw.rectangle([cx0, cy0, cx1, cy1], fill=(0, 180, 255, 45))
        draw_dashed_rect(draw, cx0, cy0, cx1, cy1, COLOR_CAPSULE, width=3, dash=8)
        draw.text((cx0 + 4, max(2, cy0 - 18)), "WX胶囊区", fill=COLOR_CAPSULE, font=font_small)

    if screen.get("hasBottomSafeSim") and screen.get("bottomSafeBox"):
        bx0, by0, bx1, by1 = norm_to_px(screen["bottomSafeBox"], w, h)
        draw.rectangle([bx0, by0, bx1, by1], fill=(76, 175, 80, 45))
        draw_dashed_rect(draw, bx0, by0, bx1, by1, COLOR_SAFE, width=2, dash=8)

    issues = screen.get("issues", [])
    badge_font = load_cjk_font(max(14, int(w * 0.024)))
    stroke_w = max(3, int(w * 0.0055))

    for idx, issue in enumerate(issues, 1):
        sev = issue.get("severity", "P1")
        col = severity_color(sev)
        if issue.get("hasOtherBox") and issue.get("otherBox"):
            ox0, oy0, ox1, oy1 = norm_to_px(issue["otherBox"], w, h)
            draw_dashed_rect(draw, ox0, oy0, ox1, oy1, COLOR_OTHER, width=max(2, stroke_w - 1), dash=6)

        x0, y0, x1, y1 = norm_to_px(issue.get("box", {}), w, h)
        fill_col = (col[0], col[1], col[2], 36)
        draw.rectangle([x0, y0, x1, y1], fill=fill_col, outline=col, width=stroke_w)

        tag = f"#{idx}"
        tb = draw.textbbox((0, 0), tag, font=badge_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        bx = min(max(2, x0), w - tw - 12)
        by = y0 - th - 8 if y0 >= th + 10 else min(h - th - 10, y0 + 2)
        draw.rectangle([bx, by, bx + tw + 10, by + th + 6], fill=col)
        draw.text((bx + 5, by + 2), tag, fill=(255, 255, 255, 255), font=badge_font)

    composited = Image.alpha_composite(base, overlay).convert("RGB")

    header_h = max(44, int(w * 0.068))
    legend_line_h = max(24, int(w * 0.036))
    max_legend_lines = min(len(issues), 12)
    extra_overflow_line = 1 if len(issues) > max_legend_lines else 0
    legend_h = (max_legend_lines + extra_overflow_line) * legend_line_h + (16 if issues else 0)

    canvas = Image.new("RGB", (w, header_h + h + legend_h), (24, 24, 28))
    cdraw = ImageDraw.Draw(canvas)

    p0 = screen.get("p0Count", 0)
    p1 = screen.get("p1Count", 0)
    ascore = screen.get("aestheticScore", 100.0)
    hdr_bg = (145, 28, 28) if p0 > 0 else ((155, 92, 10) if p1 > 0 else (34, 108, 52))
    cdraw.rectangle([0, 0, w, header_h], fill=hdr_bg)
    hdr_font = load_cjk_font(max(15, int(w * 0.026)))
    status_txt = f"{screen['screenId']} ({screen.get('label', '')}) | P0:{p0} P1:{p1} | 审美:{ascore:.0f}"
    cdraw.text((12, max(6, (header_h - int(w * 0.030)) // 2)), status_txt, fill=(255, 255, 255), font=hdr_font)

    canvas.paste(composited, (0, header_h))

    if issues:
        leg_font = load_cjk_font(max(13, int(w * 0.021)))
        y = header_h + h + 8
        for idx, issue in enumerate(issues[:max_legend_lines], 1):
            sev = issue.get("severity", "P1")
            col = severity_color(sev)[:3]
            line = f"#{idx} [{sev}][{issue.get('code')}] {issue.get('message', '')}"
            if len(line) > 56:
                line = line[:55] + "…"
            cdraw.text((10, y), line, fill=col, font=leg_font)
            y += legend_line_h
        if extra_overflow_line:
            cdraw.text((10, y), f"... 其余 {len(issues) - max_legend_lines} 项见 AUDIT_REPORT.md", fill=(200, 200, 200), font=leg_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path


def build_contact_sheets(image_paths: list[Path], out_dir: Path, prefix: str, cols: int = 4, thumb_w: int = 380):
    sheets = []
    if not image_paths:
        return sheets

    per_sheet = cols * 2
    num_sheets = math.ceil(len(image_paths) / per_sheet)
    pad = 16

    for s_idx in range(num_sheets):
        chunk = image_paths[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        thumbs = []
        max_h = 0
        for p in chunk:
            im = Image.open(p).convert("RGB")
            ratio = thumb_w / float(im.width)
            th = int(round(im.height * ratio))
            im = im.resize((thumb_w, th), Image.Resampling.LANCZOS)
            thumbs.append(im)
            max_h = max(max_h, th)

        rows = math.ceil(len(thumbs) / cols)
        sheet_w = cols * thumb_w + (cols + 1) * pad
        sheet_h = rows * max_h + (rows + 1) * pad
        sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 18, 22))
        for idx, im in enumerate(thumbs):
            r = idx // cols
            c = idx % cols
            x = pad + c * (thumb_w + pad)
            y = pad + r * (max_h + pad)
            sheet.paste(im, (x, y))

        out_p = out_dir / f"{prefix}_sheet_{s_idx + 1:02d}.png"
        sheet.save(out_p, quality=92)
        sheets.append(out_p)
    return sheets


def generate_markdown(reports: list[tuple[str, Path, dict]], out_md: Path):
    lines = []
    lines.append("# UI + 审美 + 体验四层自动化体检报告（Studio Test Harness v2.1）")
    lines.append("")

    total_p0 = sum(r.get("totalP0", 0) for _, _, r in reports)
    total_p1 = sum(r.get("totalP1", 0) for _, _, r in reports)
    total_p2 = sum(r.get("totalP2", 0) for _, _, r in reports)
    total_err = sum(r.get("consoleErrorCount", 0) for _, _, r in reports)
    avg_aes = sum(r.get("avgAestheticScore", 0.0) for _, _, r in reports) / max(1, len(reports))
    min_aes = min((r.get("minAestheticScore", 0.0) for _, _, r in reports), default=0.0)

    lines.append("## 1. 总览（功能红线 + 审美遥测）")
    lines.append("")
    lines.append("| 档位 Profile | 物理分辨率 | 微信胶囊 | 巡检屏数 | P0 阻断 | P1 警告 | P2 审美建议 | 均/最低审美分 | Console 报错 |")
    lines.append("| :--- | :--- | :---: | ---: | ---: | ---: | ---: | :---: | ---: |")
    for name, _, rep in reports:
        lines.append(
            f"| `{name}` | `{rep.get('screenWidth')}×{rep.get('screenHeight')}` | "
            f"{'是' if rep.get('simulateWeChatCapsule') else '否'} | {rep.get('totalScreens', 0)} | "
            f"**{rep.get('totalP0', 0)}** | {rep.get('totalP1', 0)} | {rep.get('totalP2', 0)} | "
            f"**{rep.get('avgAestheticScore', 0):.1f}** / {rep.get('minAestheticScore', 0):.1f} | {rep.get('consoleErrorCount', 0)} |"
        )
    lines.append(
        f"| **合计** | — | — | **{sum(r.get('totalScreens', 0) for _, _, r in reports)}** | "
        f"**{total_p0}** | **{total_p1}** | **{total_p2}** | **{avg_aes:.1f}** / {min_aes:.1f} | **{total_err}** |"
    )
    lines.append("")

    cat_counts = Counter()
    cat_examples = defaultdict(list)
    for name, _, rep in reports:
        for sc in rep.get("screens", []):
            for iss in sc.get("issues", []):
                key = (iss.get("severity", "P1"), iss.get("category", "mechanical"), iss.get("code", "UNKNOWN"))
                cat_counts[key] += 1
                if len(cat_examples[key]) < 3:
                    cat_examples[key].append(f"`{name}/{sc['screenId']}`: {iss.get('message')}")

    lines.append("## 2. 问题分类统计（按严重度 × 维度排序）")
    lines.append("")
    if not cat_counts:
        lines.append("> 全部界面与分辨率通过，0 违规。")
    else:
        lines.append("| 级别 | 维度 | 问题码 | 命中次数 | 典型案例 |")
        lines.append("| :--- | :--- | :--- | ---: | :--- |")
        for (sev, cat, code), cnt in sorted(cat_counts.items(), key=lambda kv: (kv[0][0], -kv[1])):
            ex = "；".join(cat_examples[(sev, cat, code)])
            lines.append(f"| **{sev}** | `{cat}` | `{code}` | {cnt} | {ex} |")
    lines.append("")

    lines.append("## 3. 逐页面精确缺陷与审美遥测明细")
    lines.append("")
    for name, prof_dir, rep in reports:
        lines.append(f"### 档位：`{name}` (`{rep.get('screenWidth')}×{rep.get('screenHeight')}`)")
        lines.append("")
        for sc in rep.get("screens", []):
            iss_list = sc.get("issues", [])
            status = "PASS" if (sc.get("p0Count", 0) == 0 and sc.get("p1Count", 0) == 0) else f"P0={sc.get('p0Count',0)}, P1={sc.get('p1Count',0)}"
            extra = [f"审美分:{sc.get('aestheticScore', 100):.0f}", f"字号档:{sc.get('distinctFontSizes', 0)}"]
            if sc.get("activeRedDotCount", 0) > 0:
                extra.append(f"红点:{sc.get('activeRedDotCount')}")
            if sc.get("motionVitalityChecked"):
                extra.append(f"舞台动态:{sc.get('motionDeltaScore', 0)*100:.2f}%")
            if "stageLuminanceSpan" in sc:
                extra.append(f"舞台反差:{sc['stageLuminanceSpan']:.2f}")
            lines.append(
                f"#### `{sc['screenId']}` — {sc.get('label', '')} 【{status}】 "
                f"（Text:{sc.get('inspectedTexts',0)} / Btn:{sc.get('inspectedButtons',0)} / Img:{sc.get('inspectedImages',0)} / {' · '.join(extra)}）"
            )
            if not iss_list:
                lines.append("- 无检出问题。")
            else:
                for idx, iss in enumerate(iss_list, 1):
                    detail = f" — {iss['detail']}" if iss.get("detail") else ""
                    other = f" | 关联对象: `{iss['otherNodePath']}`" if iss.get("otherNodePath") else ""
                    lines.append(
                        f"- **#{idx} [{iss['severity']}][{iss.get('category','mechanical')}][`{iss['code']}`]** {iss['message']}  \n"
                        f"  节点: `{iss.get('nodePath', '')}`{other}{detail}"
                    )
            lines.append("")

    out_md.write_text("\n".join(lines), encoding="utf-8")


def parse_ttf_cmap_codepoints(ttf_path: Path) -> set[int]:
    """Pure-Python binary TTF/OTF cmap parser (Format 4 + Format 12) for 100% accurate subset-font glyph auditing."""
    codepoints = set()
    try:
        data = ttf_path.read_bytes()
        if len(data) < 12:
            return codepoints
        num_tables = struct.unpack(">H", data[4:6])[0]
        cmap_off = None
        for i in range(num_tables):
            rec = 12 + i * 16
            if rec + 16 > len(data):
                break
            tag = data[rec : rec + 4]
            off = struct.unpack(">I", data[rec + 8 : rec + 12])[0]
            if tag == b"cmap":
                cmap_off = off
                break
        if cmap_off is None or cmap_off + 4 > len(data):
            return codepoints
        num_sub = struct.unpack(">H", data[cmap_off + 2 : cmap_off + 4])[0]
        for i in range(num_sub):
            srec = cmap_off + 4 + i * 8
            if srec + 8 > len(data):
                break
            _, _, sub_off = struct.unpack(">HHI", data[srec : srec + 8])
            st = cmap_off + sub_off
            if st + 2 > len(data):
                continue
            fmt = struct.unpack(">H", data[st : st + 2])[0]
            if fmt == 4 and st + 14 <= len(data):
                seg2 = struct.unpack(">H", data[st + 6 : st + 8])[0]
                seg = seg2 // 2
                ends = struct.unpack(f">{seg}H", data[st + 14 : st + 14 + seg2])
                starts_off = st + 16 + seg2
                starts = struct.unpack(f">{seg}H", data[starts_off : starts_off + seg2])
                for s, e in zip(starts, ends):
                    if s == 0xFFFF and e == 0xFFFF:
                        continue
                    for cp in range(s, e + 1):
                        codepoints.add(cp)
            elif fmt == 12 and st + 16 <= len(data):
                n_groups = struct.unpack(">I", data[st + 12 : st + 16])[0]
                base = st + 16
                for g in range(n_groups):
                    goff = base + g * 12
                    if goff + 12 > len(data):
                        break
                    s, e, _ = struct.unpack(">III", data[goff : goff + 12])
                    if e - s <= 65536:
                        for cp in range(s, e + 1):
                            codepoints.add(cp)
    except Exception:
        pass
    return codepoints


def index_project_ttf_fonts(assets_dir: Path | None) -> dict[str, set[int]]:
    fonts = {}
    if assets_dir is None or not assets_dir.exists():
        return fonts
    for p in assets_dir.rglob("*.ttf"):
        cps = parse_ttf_cmap_codepoints(p)
        if cps:
            fonts[p.stem] = cps
    for p in assets_dir.rglob("*.otf"):
        cps = parse_ttf_cmap_codepoints(p)
        if cps:
            fonts[p.stem] = cps
    return fonts


def augment_with_ttf_glyph_audit(rep: dict, font_cmaps: dict[str, set[int]]):
    if not font_cmaps:
        return
    for sc in rep.get("screens", []):
        existing_keys = {
            (iss.get("code"), iss.get("nodePath"))
            for iss in sc.get("issues", [])
        }
        for sample in sc.get("renderedTexts", []):
            fname = sample.get("fontName", "")
            cmap = font_cmaps.get(fname)
            if not cmap:
                continue
            plain = sample.get("plainText", "")
            missing = []
            seen = set()
            for ch in plain:
                if ch.isspace() or ch in seen:
                    continue
                if ord(ch) not in cmap:
                    seen.add(ch)
                    missing.append(ch)
            if missing and ("MISSING_GLYPH", sample.get("nodePath", "")) not in existing_keys:
                missing_str = "".join(missing[:24])
                append_issue(
                    rep, sc, "P0", "MISSING_GLYPH", "mechanical",
                    f"子集字体 '{fname}' 缺失字形（真机会变方框/空白）: [{missing_str}]",
                    sample.get("nodePath", ""),
                    sample.get("box", {}),
                    detail=f"原文: \"{plain[:40]}\"（二进制 TTF cmap 核验）",
                )


def normalize_generic_node_pattern(node: str) -> str:
    """Cross-project generic node path normalizer (collapses indexed list/grid siblings like Slot_0..11 -> Slot_*)."""
    if not node:
        return ""
    s = re.sub(r"([A-Za-z]+[_-])\d+", r"\1*", node)
    s = re.sub(r"([A-Za-z]{3,})\d+(?=/|$)", r"\1*", s)
    return s


def build_issue_ledger(reports: list[tuple[str, Path, dict]]) -> dict:
    """Group raw per-screen findings into deduplicated root-cause repair tickets for TDD coding agents."""
    clusters = {}
    for prof_name, _, rep in reports:
        for sc in rep.get("screens", []):
            for iss in sc.get("issues", []):
                sev = iss.get("severity", "P1")
                cat = iss.get("category", "mechanical")
                code = iss.get("code", "UNKNOWN")
                node = iss.get("nodePath", "")
                detail = iss.get("detail", "")
                norm_node = normalize_generic_node_pattern(node)

                if code == "TALL_SCREEN_TOP_VOID":
                    cluster_key = (sev, cat, code, "PortraitViewport/PhoneRoot")
                elif code == "BOTTOM_SAFE_INTRUSION":
                    tail = "/".join(norm_node.split("/")[-2:]) if norm_node else "BottomNav"
                    cluster_key = (sev, cat, code, tail)
                elif code == "MISSING_GLYPH":
                    msg = iss.get("message", "")
                    font_tag = msg.split("'")[1] if "'" in msg else "Font"
                    cluster_key = (sev, cat, code, font_tag)
                elif code == "IMAGE_DISTORTED" and "贴图:" in detail:
                    tex_name = detail.split("贴图:")[-1].strip()
                    cluster_key = (sev, cat, code, f"texture:{tex_name}")
                elif code == "DECOR_ART_COLLISION" and node.endswith("/CloseBtn"):
                    cluster_key = (sev, cat, code, "ModalShell/CloseBtn vs Title/Plate")
                elif code == "FOCAL_ART_OCCLUDED":
                    other = iss.get("otherNodePath", "")
                    cluster_key = (sev, cat, code, f"{node.split('/')[-1]} <- {other.split('/')[-1]}")
                elif code == "TEXT_LOW_CONTRAST":
                    parts = [p for p in norm_node.split("/") if p]
                    tail = "/".join(parts[-2:]) if len(parts) >= 2 else norm_node
                    cluster_key = (sev, cat, code, tail)
                else:
                    cluster_key = (sev, cat, code, norm_node)

                if cluster_key not in clusters:
                    clusters[cluster_key] = {
                        "id": f"RC-{len(clusters) + 1:03d}",
                        "severity": sev,
                        "category": cat,
                        "code": code,
                        "target": cluster_key[3],
                        "count": 0,
                        "screens": [],
                        "sampleMessages": [],
                        "sampleNodes": [],
                    }
                c = clusters[cluster_key]
                c["count"] += 1
                tag = f"{prof_name}/{sc['screenId']}"
                if tag not in c["screens"]:
                    c["screens"].append(tag)
                msg = iss.get("message", "")
                if msg and msg not in c["sampleMessages"] and len(c["sampleMessages"]) < 4:
                    c["sampleMessages"].append(msg)
                if node and node not in c["sampleNodes"] and len(c["sampleNodes"]) < 4:
                    c["sampleNodes"].append(node)

    items = sorted(clusters.values(), key=lambda x: (x["severity"], -x["count"], x["code"]))
    for idx, it in enumerate(items, 1):
        it["id"] = f"RC-{idx:03d}"

    avg_aes = sum(r.get("avgAestheticScore", 0.0) for _, _, r in reports) / max(1, len(reports))
    min_aes = min((r.get("minAestheticScore", 0.0) for _, _, r in reports), default=0.0)

    return {
        "harnessVersion": "2.1.0",
        "totalP0": sum(r.get("totalP0", 0) for _, _, r in reports),
        "totalP1": sum(r.get("totalP1", 0) for _, _, r in reports),
        "totalP2": sum(r.get("totalP2", 0) for _, _, r in reports),
        "consoleErrorCount": sum(r.get("consoleErrorCount", 0) for _, _, r in reports),
        "avgAestheticScore": round(avg_aes, 1),
        "minAestheticScore": round(min_aes, 1),
        "rootCauseCount": len(items),
        "clusters": items,
    }


def build_before_after_diff(
    before_root: Path,
    after_root: Path,
    after_reports: list[tuple[str, Path, dict]],
    font_cmaps: dict[str, set[int]],
    ux_review: dict | None = None,
):
    before_reports = {}
    for sub in sorted(before_root.iterdir()):
        rf = sub / "audit_report.json"
        if sub.is_dir() and rf.exists():
            rep = json.loads(rf.read_text(encoding="utf-8"))
            augment_with_ttf_glyph_audit(rep, font_cmaps)
            augment_with_pixel_aesthetic_audit(sub, rep)
            compute_aesthetic_scores(rep)
            before_reports[sub.name] = (sub, rep)

    diff_dir = after_root / "before_after"
    diff_dir.mkdir(parents=True, exist_ok=True)
    diff_pairs = []

    b_p0 = sum(r.get("totalP0", 0) for _, r in before_reports.values())
    b_p1 = sum(r.get("totalP1", 0) for _, r in before_reports.values())
    b_p2 = sum(r.get("totalP2", 0) for _, r in before_reports.values())
    b_err = sum(r.get("consoleErrorCount", 0) for _, r in before_reports.values())
    b_aes = sum(r.get("avgAestheticScore", 0.0) for _, r in before_reports.values()) / max(1, len(before_reports))

    a_p0 = sum(r.get("totalP0", 0) for _, _, r in after_reports)
    a_p1 = sum(r.get("totalP1", 0) for _, _, r in after_reports)
    a_p2 = sum(r.get("totalP2", 0) for _, _, r in after_reports)
    a_err = sum(r.get("consoleErrorCount", 0) for _, _, r in after_reports)
    a_aes = sum(r.get("avgAestheticScore", 0.0) for _, _, r in after_reports) / max(1, len(after_reports))

    for prof_name, after_prof_dir, after_rep in after_reports:
        if prof_name not in before_reports:
            continue
        before_prof_dir, before_rep = before_reports[prof_name]
        before_map = {s["screenId"]: (idx + 1, s) for idx, s in enumerate(before_rep.get("screens", []))}
        for idx, asc in enumerate(after_rep.get("screens", []), 1):
            sid = asc["screenId"]
            if sid not in before_map:
                continue
            b_idx, bsc = before_map[sid]
            b_issues = bsc.get("p0Count", 0) + bsc.get("p1Count", 0) + bsc.get("p2Count", 0)
            a_issues = asc.get("p0Count", 0) + asc.get("p1Count", 0) + asc.get("p2Count", 0)
            if b_issues == 0 and a_issues == 0:
                continue
            b_img_p = before_prof_dir / "annotated" / f"{b_idx:02d}_{sid}.png"
            a_img_p = after_prof_dir / "annotated" / f"{idx:02d}_{sid}.png"
            if not b_img_p.exists() or not a_img_p.exists():
                continue

            bim = Image.open(b_img_p).convert("RGB")
            aim = Image.open(a_img_p).convert("RGB")
            target_w = 540
            bh = int(round(bim.height * (target_w / bim.width)))
            ah = int(round(aim.height * (target_w / aim.width)))
            bim = bim.resize((target_w, bh), Image.Resampling.LANCZOS)
            aim = aim.resize((target_w, ah), Image.Resampling.LANCZOS)
            hdr_h = 46
            pad = 16
            comp = Image.new("RGB", (target_w * 2 + pad * 3, max(bh, ah) + hdr_h + pad * 2), (20, 20, 24))
            dr = ImageDraw.Draw(comp)
            fnt = load_cjk_font(19)
            a_bad = asc.get("p0Count", 0) + asc.get("p1Count", 0)
            dr.rectangle([0, 0, comp.width, hdr_h], fill=(32, 82, 48) if a_bad == 0 else (120, 74, 18))
            dr.text(
                (16, 10),
                f"[{prof_name}] {sid} ({asc.get('label', '')}) | BEFORE P0:{bsc.get('p0Count',0)} P1:{bsc.get('p1Count',0)} ({bsc.get('aestheticScore',0):.0f}分) -> AFTER P0:{asc.get('p0Count',0)} P1:{asc.get('p1Count',0)} ({asc.get('aestheticScore',0):.0f}分)",
                fill=(255, 255, 255),
                font=fnt,
            )
            comp.paste(bim, (pad, hdr_h + pad))
            comp.paste(aim, (pad * 2 + target_w, hdr_h + pad))
            out_p = diff_dir / f"diff_{prof_name}_{sid}.png"
            comp.save(out_p, quality=92)
            diff_pairs.append((
                prof_name, sid, asc.get("label", ""),
                bsc.get("p0Count", 0), bsc.get("p1Count", 0), bsc.get("aestheticScore", 0.0),
                asc.get("p0Count", 0), asc.get("p1Count", 0), asc.get("aestheticScore", 0.0),
                out_p,
            ))

    md = [
        "# TDD 自闭环 UI + 审美体验体检结案报告（Before vs After · v2.1）",
        "",
        "## 1. 闭环总指标对照",
        "",
        "| 指标 | 修复前（Baseline） | 修复后（Current） | 变化 | 门禁结果 |",
        "| :--- | ---: | ---: | ---: | :--- |",
        f"| **P0 阻断缺陷** | {b_p0} | **{a_p0}** | {a_p0 - b_p0:+d} | {'PASS' if a_p0 == 0 else 'FAIL'} |",
        f"| **P1 功能/审美/适配警告** | {b_p1} | **{a_p1}** | {a_p1 - b_p1:+d} | {'PASS' if a_p1 == 0 else 'FAIL'} |",
        f"| **P2 体验/排版精修建议** | {b_p2} | **{a_p2}** | {a_p2 - b_p2:+d} | {'CLEAN' if a_p2 == 0 else 'INFO'} |",
        f"| **综合审美遥测均分（0-100）** | {b_aes:.1f} | **{a_aes:.1f}** | {a_aes - b_aes:+.1f} | {'PASS' if a_aes >= 90 else 'CHECK'} |",
        f"| **运行期 Console 报错** | {b_err} | **{a_err}** | {a_err - b_err:+d} | {'PASS' if a_err == 0 else 'FAIL'} |",
        "",
        "## 2. 逐屏前后对照明细",
        "",
        "| 档位 | 页面 | 修复前 (P0/P1 · 审美分) | 修复后 (P0/P1 · 审美分) | 状态 |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    for prof, sid, lbl, bp0, bp1, baes, ap0, ap1, aaes, _ in diff_pairs:
        st = "已清零" if (ap0 == 0 and ap1 == 0) else f"余 P0:{ap0} P1:{ap1}"
        md.append(f"| `{prof}` | `{sid}` ({lbl}) | {bp0}/{bp1} · {baes:.0f}分 | **{ap0}/{ap1} · {aaes:.0f}分** | {st} |")

    if ux_review:
        md.extend(["", "## 3. 玩家视角 6 维体验与美学评审（L4 UX Critic）", ""])
        dims = ux_review.get("dimensions", [])
        if dims:
            md.append("| 体验维度 | 优化前 (/5) | 优化后 (/5) | 核心玩家体验评语 |")
            md.append("| :--- | :---: | :---: | :--- |")
            for d in dims:
                md.append(f"| **{d.get('name', '')}** | {d.get('before', '-')} | **{d.get('after', '-')}** | {d.get('comment', '')} |")
            tot_b = sum(float(d.get("before", 0)) for d in dims)
            tot_a = sum(float(d.get("after", 0)) for d in dims)
            md.append(f"| **综合体验总分（满分 30）** | {tot_b:.1f} | **{tot_a:.1f}** | 较修复前提升 **+{tot_a - tot_b:.1f}** 分 |")
        proposals = ux_review.get("constructiveProposals", [])
        if proposals:
            md.extend(["", "## 4. 玩家视角建设性体验优化清单", ""])
            md.append("| 优先级 | 场景/模块 | 玩家视角痛点 | 建设性优化方案 | 状态 |")
            md.append("| :--- | :--- | :--- | :--- | :--- |")
            for p in proposals:
                md.append(f"| **{p.get('priority', 'P1')}** | {p.get('scope', '')} | {p.get('painPoint', '')} | {p.get('proposal', '')} | {p.get('status', '已落地')} |")

    out_md = after_root / "FINAL_CLOSURE_REPORT.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[render_audit_report] Closure report written -> {out_md} ({len(diff_pairs)} before/after visual diffs)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit-root", required=True, help="Root dir containing profile subdirs with audit_report.json")
    parser.add_argument("--unity-assets", default="", help="Optional Unity Assets dir to verify subset TTF binary cmaps")
    parser.add_argument("--gate", default="none", choices=["none", "p0", "p1", "aesthetic", "all"], help="TDD exit-code gate")
    parser.add_argument("--baseline", default="", help="Optional prior audit-root dir to emit Before/After FINAL_CLOSURE_REPORT.md")
    parser.add_argument("--ux-review", default="", help="Optional L4 6-dimension player UX review JSON path")
    parser.add_argument("--min-ux-score", type=float, default=24.0, help="Minimum total 6-dim UX score (out of 30) when --ux-review is set")
    args = parser.parse_args()

    audit_root = Path(args.audit_root).resolve()
    assets_dir = Path(args.unity_assets).resolve() if args.unity_assets else None
    font_cmaps = index_project_ttf_fonts(assets_dir)
    if font_cmaps:
        print(f"[render_audit_report] Indexed {len(font_cmaps)} TTF/OTF font cmaps: {', '.join(sorted(font_cmaps.keys()))}")

    reports = []
    for sub in sorted(audit_root.iterdir()):
        if not sub.is_dir():
            continue
        rep_file = sub / "audit_report.json"
        if not rep_file.exists():
            continue
        rep = json.loads(rep_file.read_text(encoding="utf-8"))
        augment_with_ttf_glyph_audit(rep, font_cmaps)
        augment_with_pixel_aesthetic_audit(sub, rep)
        compute_aesthetic_scores(rep)
        reports.append((sub.name, sub, rep))

    if not reports:
        print(f"[render_audit_report] 未在 {audit_root} 下找到任何 audit_report.json", file=sys.stderr)
        sys.exit(1)

    for name, prof_dir, rep in reports:
        ann_dir = prof_dir / "annotated"
        ann_paths = []
        fail_paths = []
        for idx, sc in enumerate(rep.get("screens", []), 1):
            out_png = ann_dir / f"{idx:02d}_{sc['screenId']}.png"
            p = annotate_screen(prof_dir, sc, out_png)
            if p is not None:
                ann_paths.append(p)
                if sc.get("p0Count", 0) > 0 or sc.get("p1Count", 0) > 0:
                    fail_paths.append(p)

        sheets = build_contact_sheets(ann_paths, audit_root, f"all_{name}", cols=4, thumb_w=380)
        fail_sheets = build_contact_sheets(fail_paths, audit_root, f"issues_{name}", cols=3, thumb_w=460)
        print(
            f"[render_audit_report] {name}: annotated={len(ann_paths)} failing={len(fail_paths)} "
            f"avgAesthetic={rep.get('avgAestheticScore', 0):.1f} minAesthetic={rep.get('minAestheticScore', 0):.1f} "
            f"sheets={len(sheets)} fail_sheets={len(fail_sheets)}"
        )

    out_md = audit_root / "AUDIT_REPORT.md"
    generate_markdown(reports, out_md)
    print(f"[render_audit_report] Markdown report written -> {out_md}")

    ledger = build_issue_ledger(reports)
    ledger_path = audit_root / "issue_ledger.json"
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[render_audit_report] Issue Ledger -> {ledger_path} "
        f"(rootCauses={ledger['rootCauseCount']}, P0={ledger['totalP0']}, P1={ledger['totalP1']}, P2={ledger['totalP2']}, "
        f"avgAesthetic={ledger['avgAestheticScore']}, consoleErr={ledger['consoleErrorCount']})"
    )

    ux_review = None
    if args.ux_review:
        ux_path = Path(args.ux_review).resolve()
        if ux_path.exists():
            ux_review = json.loads(ux_path.read_text(encoding="utf-8"))

    if args.baseline:
        base_path = Path(args.baseline).resolve()
        if base_path.exists():
            build_before_after_diff(base_path, audit_root, reports, font_cmaps, ux_review=ux_review)

    # TDD Gate exit code enforcement (L1 + L2 + L3 + optional L4 UX Score Gate)
    p0 = ledger["totalP0"]
    p1 = ledger["totalP1"]
    p2 = ledger["totalP2"]
    cerr = ledger["consoleErrorCount"]
    min_aes = ledger["minAestheticScore"]
    failed = False
    if args.gate == "p0":
        failed = (p0 > 0 or cerr > 0)
    elif args.gate == "p1":
        failed = (p0 > 0 or p1 > 0 or cerr > 0)
    elif args.gate == "aesthetic":
        failed = (p0 > 0 or p1 > 0 or cerr > 0 or min_aes < 85.0)
    elif args.gate == "all":
        failed = (p0 > 0 or p1 > 0 or p2 > 0 or cerr > 0)

    ux_failed = False
    if ux_review and args.gate != "none":
        dims = ux_review.get("dimensions", [])
        if dims:
            tot_after = sum(float(d.get("after", 0)) for d in dims)
            min_dim = min(float(d.get("after", 0)) for d in dims)
            if tot_after < args.min_ux_score or min_dim < 3.0:
                ux_failed = True
                print(
                    f"[UX GATE: RED] 6-dim UX score={tot_after:.1f}/30 (min_dim={min_dim:.1f}) < required {args.min_ux_score:.1f} (each dim >= 3.0)",
                    file=sys.stderr,
                )

    if failed or ux_failed:
        print(
            f"[TDD GATE: RED] gate={args.gate} FAILED (P0={p0}, P1={p1}, P2={p2}, minAesthetic={min_aes}, consoleErr={cerr}, uxFailed={ux_failed})",
            file=sys.stderr,
        )
        sys.exit(2)
    elif args.gate != "none":
        print(f"[TDD GATE: GREEN] gate={args.gate} PASSED (P0=0, P1={p1}, P2={p2}, minAesthetic={min_aes}, consoleErr=0)")


if __name__ == "__main__":
    main()
