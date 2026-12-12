#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作室统一小游戏启动 Loading 封面合成器（行业顶尖标准 v2.0）
核心原则：
  1. 零代码硬绘丑陋矩形：官方 T/CADPA 1—2021 适龄标（绿8+ / 蓝12+ / 黄16+）、雕塑感进度条槽框、
     底部自然大气暗场底板、健康游戏忠告菱纹饰线全部复用本 Skill 的 assets/loading/*.png 套件；
  2. 资质信息「有多少加多少，没有不加，严禁伪造」：支持著作权人、软著登记号、软著版本、证书号、
     小程序/ICP备案号、出版服务单位、ISBN 出版物号、审批文号、IP 正版授权声明；
  3. 1080×1920（720×1280 × 1.5）单一真相源：同时输出 Unity 运行时底图（不含静态版本号）与
     微信小游戏封面 background.jpg（自动同步真实版本号 vX.Y.Z），严格保证 9:16 / 19.5:9 / 21:9
     全面屏 noBorder 铺满下零裁切、零跳变；
  4. 可选自动同步修补微信 game.js 的 loadingPageConfig 坐标与 8s 防卡死揭幕兜底，以及输出多屏安全区验收图。

用法：
  /usr/bin/python3 scripts/compose_loading_cover.py --config <loading-cover.json> [--version 2.0.1] [--preview out_audit.png]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    if sys.executable != "/usr/bin/python3" and Path("/usr/bin/python3").exists():
        raise SystemExit(subprocess.call(["/usr/bin/python3", __file__, *sys.argv[1:]]))
    raise

SKILL_DIR = Path(__file__).resolve().parents[1]
KIT_DIR = SKILL_DIR / "assets" / "loading"

# 基准画幅：720×1280 设计空间 × 1.5 = 1080×1920
DW, DH = 720, 1280
SCALE = 1.5
W, H = round(DW * SCALE), round(DH * SCALE)  # 1080 x 1920
SAFE_TEXT_MAX_W = 792  # 21:9 极长屏 noBorder 裁切后可见安全宽度 822px，再留 30px 余量

HEALTH_TITLE = "健康游戏忠告"
HEALTH_LINES = [
    "抵制不良游戏，拒绝盗版游戏。注意自我保护，谨防受骗上当。",
    "适度游戏益脑，沉迷游戏伤身。合理安排时间，享受健康生活。",
]

THEME_ASSETS: dict[str, dict[str, Any]] = {
    "jade_gold": {
        "plate": "plate_bottom_jade.png",
        "slot": "bar_slot_jade_gold.png",
        "fill": "bar_fill_jade_gold.png",
        "head": "bar_head_glow.png",
        "divider": "divider_jade_gold.png",
        "title_color": (244, 212, 134, 255),
        "advice_color": (244, 238, 224, 242),
        "meta_primary": (228, 224, 212, 224),
        "meta_secondary": (210, 208, 198, 202),
        "ver_color": (236, 228, 208, 195),
        "bar_fill_hex": "#E8B84E",
        "text_color_hex": "#F5ECD6",
        "night_rgb": (7, 19, 19),
    },
    "gold": {
        "plate": "plate_bottom_obsidian.png",
        "slot": "bar_slot_gold.png",
        "fill": "bar_fill_gold.png",
        "head": "bar_head_glow.png",
        "divider": "divider_gold.png",
        "title_color": (232, 196, 120, 255),
        "advice_color": (240, 230, 208, 240),
        "meta_primary": (226, 216, 196, 220),
        "meta_secondary": (208, 198, 180, 198),
        "ver_color": (235, 221, 190, 190),
        "bar_fill_hex": "#E6B54A",
        "text_color_hex": "#EBDDBE",
        "night_rgb": (16, 10, 7),
    },
    "modern": {
        "plate": "plate_bottom_obsidian.png",
        "slot": "bar_slot_modern.png",
        "fill": "bar_fill_gold.png",
        "head": "bar_head_glow.png",
        "divider": "divider_gold.png",
        "title_color": (236, 241, 248, 255),
        "advice_color": (235, 240, 246, 240),
        "meta_primary": (212, 220, 230, 218),
        "meta_secondary": (192, 202, 214, 196),
        "ver_color": (220, 228, 238, 190),
        "bar_fill_hex": "#E6B54A",
        "text_color_hex": "#EDF3FA",
        "night_rgb": (10, 15, 24),
    },
}

CADPA_MAP = {
    "8+": "cadpa_8.png",
    "12+": "cadpa_12.png",
    "16+": "cadpa_16.png",
}


def resolve_path(base_dir: Path, raw: str | None) -> Path | None:
    if not raw:
        return None
    p = Path(raw)
    return p if p.is_absolute() else (base_dir / p).resolve()


def load_font(candidates: list[Path | str], size: int, index: int = 0) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for c in candidates:
        if not c:
            continue
        p = Path(c)
        if not p.exists():
            continue
        for idx in (index, 0):
            try:
                return ImageFont.truetype(str(p), size, index=idx)
            except Exception:
                continue
    return ImageFont.load_default()


def read_version_from_source(path: Path | None) -> str:
    if not path or not path.exists():
        return "1.0.0"
    txt = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix == ".json":
        try:
            v = str(json.loads(txt).get("version") or "").strip().lstrip("vV")
            if v:
                return v
        except Exception:
            pass
    m = re.search(r"^\s*bundleVersion:\s*v?([0-9]+\.[0-9]+\.[0-9]+[^\s#]*)", txt, re.M)
    if m:
        return m.group(1).strip()
    return "1.0.0"


def text_width(draw: ImageDraw.ImageDraw, text: str, font: Any) -> float:
    b = draw.textbbox((0, 0), text, font=font)
    return float(b[2] - b[0])


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    cx: float,
    cy: float,
    fill: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int] | None = (0, 0, 0, 155),
    shadow_offset: tuple[int, int] = (0, 2),
) -> None:
    b = draw.textbbox((0, 0), text, font=font)
    tw, th = b[2] - b[0], b[3] - b[1]
    x = cx - tw / 2 - b[0]
    y = cy - th / 2 - b[1]
    if shadow is not None:
        draw.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def build_compliance_lines(
    draw: ImageDraw.ImageDraw,
    comp: dict[str, Any],
    font_primary: Any,
    font_secondary: Any,
) -> list[tuple[str, Any, bool]]:
    """
    按工作室「有多少加多少、没有不加、严禁伪造」标准自动编排资质行，并确保每行宽度 <= SAFE_TEXT_MAX_W (792px)。
    返回 [(line_text, font, is_primary), ...]
    """
    def clean(k: str) -> str:
        return str(comp.get(k) or "").strip()

    owner = clean("copyrightOwner")
    sr_no = clean("softcopyrightNo")
    sr_ver = clean("softcopyrightVersion")
    sr_cert = clean("softcopyrightCertNo")
    icp = clean("icpFilingNo")
    publisher = clean("publisher")
    isbn = clean("isbn")
    approval = clean("approvalNo")
    ip_notice = clean("ipNotice")

    groups: list[tuple[list[str], Any, bool]] = []

    # 1. 著作权人 & 软著登记号（核心权属行）
    row1: list[str] = []
    if owner:
        row1.append(f"著作权人：{owner}")
    if sr_no:
        sr_str = f"软著登记号：{sr_no}"
        if sr_ver and not sr_cert:
            sr_str += f"（{sr_ver}）"
        row1.append(sr_str)
    if row1:
        groups.append((row1, font_primary, True))

    # 2. 软著版本 / 证书号 / 小程序备案号（扩展资质行，有则显、无则藏）
    row2: list[str] = []
    if sr_ver and sr_cert:
        row2.append(f"软著版本：{sr_ver}")
        row2.append(f"证书号：{sr_cert}")
    elif sr_ver and not sr_no:
        row2.append(f"软著版本：{sr_ver}")
    elif sr_cert:
        row2.append(f"证书号：{sr_cert}")
    if icp:
        row2.append(f"备案号：{icp}")
    if row2:
        groups.append((row2, font_secondary, False))

    # 3. 版号信息（仅已获版号游戏填写，无版号小游戏严禁伪造）
    row3: list[str] = []
    if publisher:
        row3.append(f"出版服务单位：{publisher}")
    if isbn:
        row3.append(f"出版物号：{isbn}")
    if approval:
        row3.append(f"审批文号：{approval}")
    if row3:
        groups.append((row3, font_secondary, False))

    # 4. IP 正版授权声明（仅联名/IP 授权游戏填写，无则藏）
    if ip_notice:
        groups.append(([ip_notice], font_secondary, False))

    # 自动按 SAFE_TEXT_MAX_W 折分，防止任何单行在 21:9 极长屏上被裁切
    lines: list[tuple[str, Any, bool]] = []
    sep = "  ·  "
    for items, font, is_primary in groups:
        cur = ""
        for item in items:
            candidate = item if not cur else f"{cur}{sep}{item}"
            if cur and text_width(draw, candidate, font) > SAFE_TEXT_MAX_W:
                lines.append((cur, font, is_primary))
                cur = item
            else:
                cur = candidate
        if cur:
            lines.append((cur, font, is_primary))
    return lines


def load_kit_asset(filename: str) -> Image.Image:
    p = KIT_DIR / filename
    if not p.exists():
        raise FileNotFoundError(
            f"缺少团队可复用 Loading 套件素材 {p}，请先运行 {SKILL_DIR / 'scripts' / 'render_loading_kit.py'}"
        )
    return Image.open(p).convert("RGBA")


def cover_fit_rgba(src_path: Path, target_w: int, target_h: int) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    scale = max(target_w / im.width, target_h / im.height)
    nw, nh = round(im.width * scale), round(im.height * scale)
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    lx = (nw - target_w) // 2
    ty = (nh - target_h) // 2
    return rs.crop((lx, ty, lx + target_w, ty + target_h)).convert("RGBA")


def patch_wechat_game_js(game_js: Path, bar_cfg: dict[str, Any]) -> None:
    if not game_js.exists():
        print(f"  [SKIP] 未找到 {game_js}，跳过 game.js 修补")
        return
    js = game_js.read_text(encoding="utf-8")
    start = js.find("loadingPageConfig:")
    if start < 0:
        print(f"  [WARN] {game_js} 中未找到 loadingPageConfig")
        return
    brace = js.find("{", start)
    depth = 0
    end = None
    for i in range(brace, len(js)):
        if js[i] == "{":
            depth += 1
        elif js[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end is None:
        raise RuntimeError(f"{game_js} 中 loadingPageConfig 括号不配对")

    bar_w = int(bar_cfg["barW"])
    bar_h = int(bar_cfg["barH"])
    bar_bottom = int(bar_cfg["barBottom"])
    text_bottom = int(bar_cfg["textBottom"])
    text_h = int(bar_cfg.get("textH", 22))
    bar_fill_hex = str(bar_cfg["barFillHex"])
    text_color_hex = str(bar_cfg["textColorHex"])
    complete_text = str(bar_cfg.get("completeText", "进入游戏"))

    block = f"""loadingPageConfig: {{
                totalLaunchTime: 7000,
                animationDuration: 100,
                designWidth: {DW},
                designHeight: {DH},
                scaleMode: scaleMode.noBorder,
                textConfig: {{
                    firstStartText: '首次加载请耐心等待',
                    downloadingText: ['正在加载资源'],
                    compilingText: '编译中',
                    initText: '初始化中',
                    completeText: '{complete_text}',
                    textDuration: 1500,
                    style: {{
                        bottom: {text_bottom},
                        height: {text_h},
                        width: {bar_w},
                        lineHeight: {text_h},
                        color: '{text_color_hex}',
                        fontSize: 13,
                    }},
                }},
                barConfig: {{
                    style: {{
                        width: {bar_w},
                        height: {bar_h},
                        padding: 0,
                        bottom: {bar_bottom},
                        backgroundColor: '{bar_fill_hex}',
                        borderRadius: {bar_h // 2},
                    }},
                }},
                iconConfig: {{
                    visible: false,
                    style: {{
                        width: 64,
                        height: 23,
                        bottom: 20,
                    }},
                }},
                materialConfig: {{
                    backgroundImage: 'images/background.jpg',
                    backgroundVideo: '',
                    iconImage: 'images/unity_logo.png',
                }},
            }}"""
    js = js[:start] + block + js[end:]
    js = js.replace("hideAfterCallmain: true", "hideAfterCallmain: false")
    needle = "if (e.type === launchEventType.prepareGame) {\n            }"
    guard = """if (e.type === launchEventType.prepareGame) {
                setTimeout(() => {
                    if (gameManager && gameManager.hideLoadingPage) gameManager.hideLoadingPage();
                }, 8000);
            }"""
    pos = js.find("onLaunchProgress")
    if needle in js and pos >= 0 and "hideLoadingPage" not in js[pos:pos + 1200]:
        js = js.replace(needle, guard, 1)

    game_js.write_text(js, encoding="utf-8")
    print(f"  [OK] 已对齐修补 {game_js}（bar={bar_w}x{bar_h} @ bottom={bar_bottom}, text @ bottom={text_bottom}）")


def render_preview_audit(cover: Image.Image, bar_cfg: dict[str, Any], theme_cfg: dict[str, Any], out_path: Path) -> None:
    """生成 3 联多屏模拟验收图：9:16 标准屏 + 19.5:9 iPhone 全面屏 + 21:9 极长屏（带模拟 68% 进度条与安全框）。"""
    sim = cover.copy().convert("RGBA")
    bar_w_px = round(bar_cfg["barW"] * SCALE)
    bar_h_px = round(bar_cfg["barH"] * SCALE)
    bar_bottom_px = round(bar_cfg["barBottom"] * SCALE)
    text_bottom_px = round(bar_cfg["textBottom"] * SCALE)
    text_h_px = round(bar_cfg.get("textH", 22) * SCALE)

    fill_img = load_kit_asset(theme_cfg["fill"]).resize((bar_w_px, bar_h_px), Image.Resampling.LANCZOS)
    head_img = load_kit_asset(theme_cfg["head"])
    pct = 0.68
    fw = round(bar_w_px * pct)
    bx = (W - bar_w_px) // 2
    by = H - bar_bottom_px - bar_h_px
    sim.alpha_composite(fill_img.crop((0, 0, fw, bar_h_px)), (bx, by))
    hs = round(bar_h_px * 3.1)
    head_rs = head_img.resize((hs, hs), Image.Resampling.LANCZOS)
    sim.alpha_composite(head_rs, (bx + fw - hs // 2, by + bar_h_px // 2 - hs // 2))

    draw = ImageDraw.Draw(sim)
    f_status = load_font(
        [Path("/System/Library/Fonts/Hiragino Sans GB.ttc"), Path("/System/Library/Fonts/STHeiti Medium.ttc"), Path("/System/Library/Fonts/Supplemental/Songti.ttc")],
        24,
        index=0,
    )
    draw_centered_text(
        draw,
        "正在连接云端存档... 68%",
        f_status,
        W / 2,
        H - text_bottom_px - text_h_px / 2,
        (248, 240, 222, 248),
    )

    # 3 个设备裁切视图：9:16 (1080), 19.5:9 (886), 21:9 (822)
    specs = [
        ("9:16 Standard (1080x1920)", 1080),
        ("19.5:9 iPhone Pro (noBorder)", 886),
        ("21:9 Tall Android (noBorder)", 822),
    ]
    thumb_h = 960
    pad = 24
    thumbs: list[tuple[str, Image.Image]] = []
    for label, vis_w in specs:
        lx = (W - vis_w) // 2
        cropped = sim.crop((lx, 0, lx + vis_w, H))
        tw = round(vis_w * thumb_h / H)
        thumbs.append((label, cropped.resize((tw, thumb_h), Image.Resampling.LANCZOS)))

    total_w = sum(t.width for _, t in thumbs) + pad * (len(thumbs) + 1)
    sheet = Image.new("RGB", (total_w, thumb_h + 72), (18, 22, 26))
    sd = ImageDraw.Draw(sheet)
    f_lbl = load_font([Path("/System/Library/Fonts/Hiragino Sans GB.ttc"), Path("/System/Library/Fonts/Helvetica.ttc")], 20, index=0)
    x_cur = pad
    for label, t_img in thumbs:
        sheet.paste(t_img.convert("RGB"), (x_cur, 48))
        sd.rectangle([x_cur - 1, 47, x_cur + t_img.width, 48 + thumb_h], outline=(90, 105, 120), width=1)
        draw_centered_text(sd, label, f_lbl, x_cur + t_img.width / 2, 24, (230, 238, 245, 255), shadow=None)
        x_cur += t_img.width + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    print(f"  [OK] 多屏安全区验收图 -> {out_path} ({sheet.size[0]}x{sheet.size[1]})")


def compose_from_config(
    config_path: Path,
    override_version: str | None = None,
    base_dir_override: Path | None = None,
    preview_out: Path | None = None,
    skip_game_js: bool = False,
) -> dict[str, Any]:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    base_dir = base_dir_override.resolve() if base_dir_override else config_path.resolve().parent

    theme_name = str(cfg.get("theme") or "gold")
    if theme_name not in THEME_ASSETS:
        raise ValueError(f"未知 theme: {theme_name}，可选: {sorted(THEME_ASSETS)}")
    theme = THEME_ASSETS[theme_name]

    age_rating = str(cfg.get("ageRating") or "8+").strip()
    if age_rating not in CADPA_MAP:
        raise ValueError(f"未知 ageRating: {age_rating}，官方 T/CADPA 1—2021 仅允许 8+ / 12+ / 16+")

    kv_path = resolve_path(base_dir, cfg.get("kvPath"))
    logo_path = resolve_path(base_dir, cfg.get("logoPath"))
    if not kv_path or not kv_path.exists():
        raise FileNotFoundError(f"未找到主视觉 KV: {kv_path}")

    # 1. 铺满 1080x1920 主视觉 KV
    canvas = cover_fit_rgba(kv_path, W, H)

    # 2. 叠加团队可复用底部大气暗场渐变底板 PNG（零硬边方框！）
    plate = load_kit_asset(theme["plate"])
    if plate.width != W:
        plate = plate.resize((W, round(plate.height * W / plate.width)), Image.Resampling.LANCZOS)
    canvas.alpha_composite(plate, (0, H - plate.height))

    # 轻微四周暗角增强中心聚焦（柔和高斯暗角，非矩形框）
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse((-W * 0.20, -H * 0.06, W * 1.20, H * 1.00), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(88))
    vig_layer = Image.new("RGBA", (W, H), theme["night_rgb"] + (255,))
    vig_layer.putalpha(vig.point(lambda v: round((255 - v) * 0.22)))
    canvas.alpha_composite(vig_layer)

    # 3. 合成游戏主标题 Logo（柔光背衬 + 立体阴影 + 高清透明 Logo）
    if logo_path and logo_path.exists():
        ll = cfg.get("logoLayout") or {}
        max_w = int(ll.get("maxWidth", 740))
        max_h = int(ll.get("maxHeight", 280))
        cy = int(ll.get("centerY", 316))
        glow_rgb = tuple(ll.get("glowColor", [255, 246, 218]))
        glow_opacity = float(ll.get("glowOpacity", 0.42))
        shadow_opacity = float(ll.get("shadowOpacity", 0.48))

        lg = Image.open(logo_path).convert("RGBA")
        ls = min(max_w / lg.width, max_h / lg.height)
        lw, lh = round(lg.width * ls), round(lg.height * ls)
        lg = lg.resize((lw, lh), Image.Resampling.LANCZOS)
        cx = W // 2

        if glow_opacity > 0:
            glow_mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(glow_mask).ellipse((cx - lw * 0.56, cy - lh * 0.72, cx + lw * 0.56, cy + lh * 0.72), fill=255)
            glow_mask = glow_mask.filter(ImageFilter.GaussianBlur(54))
            glow_layer = Image.new("RGBA", (W, H), glow_rgb + (255,))
            glow_layer.putalpha(glow_mask.point(lambda v: round(v * glow_opacity)))
            canvas.alpha_composite(glow_layer)

        if shadow_opacity > 0:
            sh = Image.new("RGBA", lg.size, theme["night_rgb"] + (0,))
            sh.putalpha(lg.getchannel("A").point(lambda v: round(v * shadow_opacity)))
            sh = sh.filter(ImageFilter.GaussianBlur(8))
            canvas.alpha_composite(sh, (cx - lw // 2, cy - lh // 2 + 8))

        canvas.alpha_composite(lg, (cx - lw // 2, cy - lh // 2))

    # 4. 贴入官方 T/CADPA 1—2021 适龄提示可复用 PNG 徽章（强制 >= 1/10 短边 = 108px，默认 112px）
    bl = cfg.get("badgeLayout") or {}
    badge_w = max(int(bl.get("width", 112)), 110)
    badge_left = int(bl.get("left", 144))
    badge_top = int(bl.get("top", 94))
    badge_src = load_kit_asset(CADPA_MAP[age_rating])
    badge_h = round(badge_src.height * badge_w / badge_src.width)
    badge = badge_src.resize((badge_w, badge_h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(badge, (badge_left, badge_top))

    # 5. 字体准备（优先项目字体，回退系统高品质字体）
    fonts_cfg = cfg.get("fonts") or {}
    title_font_p = resolve_path(base_dir, fonts_cfg.get("titleFont"))
    body_font_p = resolve_path(base_dir, fonts_cfg.get("bodyFont"))
    meta_font_p = resolve_path(base_dir, fonts_cfg.get("metaFont"))

    f_advice_title = load_font(
        [title_font_p, Path("/System/Library/Fonts/Supplemental/Songti.ttc"), Path("/System/Library/Fonts/Hiragino Sans GB.ttc")],
        33,
        index=1,
    )
    f_advice_body = load_font(
        [body_font_p, Path("/System/Library/Fonts/Supplemental/Songti.ttc"), Path("/System/Library/Fonts/Hiragino Sans GB.ttc")],
        23,
        index=1,
    )
    f_meta_primary = load_font(
        [meta_font_p, Path("/System/Library/Fonts/Hiragino Sans GB.ttc"), Path("/System/Library/Fonts/STHeiti Medium.ttc"), Path("/System/Library/Fonts/Supplemental/Songti.ttc")],
        19,
        index=0,
    )
    f_meta_secondary = load_font(
        [meta_font_p, Path("/System/Library/Fonts/Hiragino Sans GB.ttc"), Path("/System/Library/Fonts/STHeiti Medium.ttc"), Path("/System/Library/Fonts/Supplemental/Songti.ttc")],
        18,
        index=0,
    )

    # 6. 自底向上计算合规排版区，自动兼容 1~4 行资质扩展（「有多少加多少」）
    draw = ImageDraw.Draw(canvas)
    comp_lines = build_compliance_lines(draw, cfg.get("compliance") or {}, f_meta_primary, f_meta_secondary)

    # 底部版本号水印中心固定在 y = H - 40 = 1880（安全避开 Home 指示条）
    version_cy = H - 40
    meta_step = 30
    # 资质区最底行位于版本号上方 46px
    if comp_lines:
        meta_bottom_cy = version_cy - 44
        meta_top_cy = meta_bottom_cy - (len(comp_lines) - 1) * meta_step
    else:
        meta_top_cy = version_cy - 20

    # 48 字《健康游戏忠告》（2 行平衡排布）位于资质区上方
    advice_step = 34
    advice_line2_cy = meta_top_cy - 46
    advice_line1_cy = advice_line2_cy - advice_step
    advice_title_cy = advice_line1_cy - 44

    # 计算进度槽垂直位置（自动确保与健康游戏忠告标题保持 >= 74px 呼吸留白）
    bar_cfg = dict(cfg.get("barLayout") or {})
    bar_w_design = int(bar_cfg.get("barW", 400))
    bar_h_design = int(bar_cfg.get("barH", 12))
    min_bar_cy = advice_title_cy - 86
    requested_bottom = bar_cfg.get("barBottom")
    if requested_bottom is not None:
        req_cy = H - round((int(requested_bottom) + bar_h_design / 2) * SCALE)
        bar_cy = min(req_cy, min_bar_cy)
    else:
        bar_cy = min_bar_cy
    # 反算严格对齐到 720x1280 整数像素的 barBottom / textBottom
    bar_bottom_design = round((H - bar_cy) / SCALE - bar_h_design / 2)
    bar_cy = H - round((bar_bottom_design + bar_h_design / 2) * SCALE)
    text_h_design = int(bar_cfg.get("textH", 22))
    text_bottom_design = bar_bottom_design + bar_h_design + 13

    resolved_bar = {
        "designWidth": DW,
        "designHeight": DH,
        "barW": bar_w_design,
        "barH": bar_h_design,
        "barBottom": bar_bottom_design,
        "textBottom": text_bottom_design,
        "textH": text_h_design,
        "barFillHex": str(bar_cfg.get("barFillHex") or theme["bar_fill_hex"]),
        "textColorHex": str(bar_cfg.get("textColorHex") or theme["text_color_hex"]),
        "completeText": str(bar_cfg.get("completeText") or "进入游戏"),
        "artW": W,
        "artH": H,
        "barWpx": round(bar_w_design * SCALE),
        "barHpx": round(bar_h_design * SCALE),
        "barBottomPx": round(bar_bottom_design * SCALE),
        "textBottomPx": round(text_bottom_design * SCALE),
        "versionCenterFromBottomPx": H - version_cy,
    }

    # 7. 贴入团队可复用雕塑进度条槽 PNG（内窗 600x18 精确对齐 400x12 × 1.5）
    slot_img = load_kit_asset(theme["slot"])
    if bar_w_design != 400:
        sx = (bar_w_design * SCALE) / 600.0
        slot_img = slot_img.resize((round(slot_img.width * sx), slot_img.height), Image.Resampling.LANCZOS)
    canvas.alpha_composite(slot_img, ((W - slot_img.width) // 2, bar_cy - slot_img.height // 2))

    # 8. 贴入团队可复用《健康游戏忠告》菱纹饰线 PNG + 金字标题 + 48 字忠告
    div_img = load_kit_asset(theme["divider"])
    canvas.alpha_composite(div_img, ((W - div_img.width) // 2, advice_title_cy - div_img.height // 2))
    draw = ImageDraw.Draw(canvas)
    draw_centered_text(draw, HEALTH_TITLE, f_advice_title, W / 2, advice_title_cy, theme["title_color"])
    draw_centered_text(draw, HEALTH_LINES[0], f_advice_body, W / 2, advice_line1_cy, theme["advice_color"])
    draw_centered_text(draw, HEALTH_LINES[1], f_advice_body, W / 2, advice_line2_cy, theme["advice_color"])

    # 9. 绘制动态合规资质行（按实有资质自动编排）
    for idx, (line_text, font, is_primary) in enumerate(comp_lines):
        cy_line = meta_top_cy + idx * meta_step
        col = theme["meta_primary"] if is_primary else theme["meta_secondary"]
        draw_centered_text(draw, line_text, font, W / 2, cy_line, col, shadow=(0, 0, 0, 145), shadow_offset=(0, 1))

    outputs = cfg.get("outputs") or {}
    # 10. 输出 Unity 运行时纯净底图（不含静态版本号，运行时由 AppVersionInfo.Display 动态叠放，零重复！）
    unity_cover = resolve_path(base_dir, outputs.get("unityCover"))
    if unity_cover:
        unity_cover.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(unity_cover, format="JPEG", quality=92, subsampling=0, optimize=True)
        print(f"  [OK] Unity 运行时统一封面 -> {unity_cover} ({W}x{H}, {unity_cover.stat().st_size // 1024}KB)")

    # 同步团队可复用进度条填充与流光星芒 PNG 到工程，供 Unity/Pixi 运行时零手绘直接复用
    for key, asset_key in (("unityBarFill", "fill"), ("unityBarHead", "head")):
        dst = resolve_path(base_dir, outputs.get(key))
        if dst:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(KIT_DIR / theme[asset_key], dst)
            print(f"  [OK] 复用套件素材 {theme[asset_key]} -> {dst}")

    # 11. 输出微信小游戏启动封面（在完全同一底图底部安全区印刻动态真实版本号 vX.Y.Z）
    ver = (override_version or "").strip().lstrip("vV")
    if not ver:
        ver_src = resolve_path(base_dir, cfg.get("versionSource"))
        ver = read_version_from_source(ver_src)
    ver_label = f"v{ver}"

    wx_canvas = canvas.copy()
    wx_draw = ImageDraw.Draw(wx_canvas)
    f_ver = load_font(
        [meta_font_p, Path("/System/Library/Fonts/Hiragino Sans GB.ttc"), Path("/System/Library/Fonts/Helvetica.ttc")],
        19,
        index=0,
    )
    draw_centered_text(wx_draw, ver_label, f_ver, W / 2, version_cy, theme["ver_color"], shadow=(0, 0, 0, 165), shadow_offset=(0, 1))

    wechat_cover = resolve_path(base_dir, outputs.get("wechatCover"))
    if wechat_cover:
        wechat_cover.parent.mkdir(parents=True, exist_ok=True)
        wx_canvas.convert("RGB").save(wechat_cover, format="JPEG", quality=92, subsampling=0, optimize=True)
        print(f"  [OK] 微信启动封面 -> {wechat_cover} ({W}x{H}, {wechat_cover.stat().st_size // 1024}KB, 版本 {ver_label})")

    # 12. 对齐修补微信 game.js loadingPageConfig
    if not skip_game_js:
        game_js = resolve_path(base_dir, outputs.get("gameJs"))
        if game_js:
            patch_wechat_game_js(game_js, resolved_bar)

    # 13. 可选生成多屏安全区验收图
    audit_path = preview_out or resolve_path(base_dir, outputs.get("previewAudit"))
    if audit_path:
        render_preview_audit(wx_canvas, resolved_bar, theme, audit_path)

    return {
        "version": ver_label,
        "theme": theme_name,
        "ageRating": age_rating,
        "complianceLines": [t for t, _, _ in comp_lines],
        "bar": resolved_bar,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="工作室统一小游戏启动 Loading 封面合成器（复用官方 CADPA / 槽框 / 暗场底板套件）")
    ap.add_argument("--config", required=True, help="游戏专属 loading-cover.json 配置文件路径")
    ap.add_argument("--base-dir", default="", help="覆盖配置内相对路径的基准目录（如影子工程目录）")
    ap.add_argument("--version", default="", help="显式覆盖封面底部版本号（默认自动读取 versionSource）")
    ap.add_argument("--preview", default="", help="输出 9:16 / 19.5:9 / 21:9 三屏安全区验收图路径")
    ap.add_argument("--skip-game-js", action="store_true", help="跳过修补 game.js")
    args = ap.parse_args()

    res = compose_from_config(
        Path(args.config).resolve(),
        override_version=args.version or None,
        base_dir_override=Path(args.base_dir).resolve() if args.base_dir else None,
        preview_out=Path(args.preview).resolve() if args.preview else None,
        skip_game_js=args.skip_game_js,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
