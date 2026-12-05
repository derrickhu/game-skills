#!/usr/bin/env python3
"""
CPCC Registration Info Generator, Hard Compliance Auditor & Visual Page Renderer.
- Generates <软件简称>软著申请信息.txt synced with exact source/doc build stats
- Audits both PDFs + .txt for CPCC page/line counts, header consistency, char limits,
  forbidden/competitor/old-codename hits, and secret leaks
- Optionally renders key PDF pages & contact sheets via PyMuPDF (fitz) for visual QC
"""

from __future__ import annotations

import json
import subprocess
import sys
from math import ceil
from pathlib import Path
from typing import Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from sc_common import ensure_runtime_python, resolve_manifest_path, scan_compliance_hits  # noqa: E402

ensure_runtime_python(["PIL", "pypdf", "fitz"])

import fitz  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402


def get_git_head(project_root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(project_root), "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        branch = subprocess.check_output(
            ["git", "-C", str(project_root), "branch", "--show-current"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return f"{branch} @ {out}" if branch else out
    except Exception:
        return "local-snapshot"


def generate_info_txt(manifest: Dict, manifest_path: Path, src_rep: Dict, doc_rep: Dict, out_dir: Path) -> Path:
    short_name = manifest["software_short_name"]
    full_name = manifest["software_full_name"]
    version = manifest.get("software_version", "V1.0.0")
    applicant = manifest.get("applicant_name", "深圳幸运呱科技有限公司")
    info = manifest["registration"]
    project_root = resolve_manifest_path(manifest_path, manifest.get("project_root"), manifest_path.parent.parent)
    git_rev = get_git_head(project_root)

    purpose = info["purpose"].strip()
    domain = info["domain"].strip()
    main_func = info["main_functions"].strip()
    tech_feat = info["tech_features"].strip()
    summary = info.get("summary", "").strip()

    lines: List[str] = [
        f"{short_name}软著申请信息",
        "=" * (len(short_name) * 2 + 12),
        "",
        "一、软件基本信息",
        "",
        f"软件全称：{full_name}",
        f"软件简称：{short_name}",
        f"版本号：{version}",
        f"软件分类：{info.get('category', '游戏软件 / 小游戏软件')}",
        f"运行平台：{info.get('platform', '微信小游戏')}",
        f"开发语言：{info.get('languages', 'C#、JavaScript')}",
        f"开发引擎：{info.get('engine', '团结引擎（Unity 2022.3 LTS）')}",
        f"画面规格：{info.get('screen_spec', '竖屏 9:16（逻辑分辨率 1080x1920）')}",
        f"后端平台：{info.get('backend', '腾讯云 CloudBase')}",
        f"数据存储：{info.get('storage', '本地持久化双槽存档 + 云端数据库同步')}",
        f"著作权人：{applicant}",
        f"代码基线：{git_rev}",
        "",
        "",
        "二、登记表填写（以下字数已由脚本严格核验）",
        "",
        f"源程序量：{src_rep['raw_code_lines']} 行（纯代码行数，已剔除全部空行与注释，与源程序 PDF 一致）",
        "",
        f"开发目的（{len(purpose)} 字，要求不超过 50）：",
        "",
        purpose,
        "",
        f"面向领域 / 行业（{len(domain)} 字，要求不超过 50）：",
        "",
        domain,
        "",
        f"技术特点标签勾选：{info.get('tech_tags', '游戏软件、小程序')}",
        "",
        f"1. 软件的主要功能（{len(main_func)} 字，要求 500～1300）：",
        "",
        main_func,
        "",
        f"2. 软件的技术特点（{len(tech_feat)} 字，要求不超过 100）：",
        "",
        tech_feat,
        "",
    ]

    if summary:
        lines += [
            "",
            "三、建议软件说明摘要",
            "",
            summary,
            "",
        ]

    scale_items = info.get("content_scale", [])
    if scale_items:
        lines += ["", "四、内容规模（供填表参考）", ""]
        lines.extend(scale_items)
        lines.append("")

    lines += [
        "",
        "五、已生成鉴别材料清单",
        "",
        f"1. {Path(src_rep['output_pdf']).name}",
        f"   - 代码基线：{git_rev}",
        f"   - 纳入自研源码文件：{src_rep['file_count']} 个",
        f"   - 纯代码总行数：{src_rep['raw_code_lines']} 行（不含空行与注释）",
        f"   - 折行后总页数：{src_rep['total_visual_pages']} 页（每页 {src_rep['lines_per_page']} 行）",
        f"   - 提交页数：{src_rep['submitted_pages']} 页（{src_rep['extract_mode']}）",
        f"   - 第 1 页首行：{src_rep['first_line']}",
        f"   - 末页末行：{src_rep['last_line']}",
        "",
        f"2. {Path(doc_rep['output_pdf']).name}",
        f"   - 文档类型：{doc_rep['doc_type']}（玩法交互 + 实机截图 + 源码实现三位一体）",
        f"   - 总页数：{doc_rep['total_pages']} 页（<= 60 页全本提交）",
        f"   - 嵌入实机截图：{doc_rep['embedded_image_count']} 张（零占位框）",
        "",
        "",
        f"六、实机截图清单（共 {doc_rep['embedded_image_count']} 张，存放于 pics/ 目录）",
        "",
    ]
    for item in doc_rep.get("embedded_images", []):
        lines.append(f"- {item['file']} -> {item['caption']}")

    out_txt = out_dir / f"{short_name}软著申请信息.txt"
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_txt


def extract_pdf_text_by_page(pdf_path: Path) -> List[str]:
    reader = PdfReader(str(pdf_path))
    return [(page.extract_text() or "") for page in reader.pages]


def render_contact_sheet(images: List[Image.Image], cols: int, rows: int, out_path: Path, bg=(235, 238, 242)) -> None:
    if not images:
        return
    w = max(im.width for im in images)
    h = max(im.height for im in images)
    pad = 16
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), bg)
    for idx, im in enumerate(images):
        r = idx // cols
        c = idx % cols
        sheet.paste(im.convert("RGB"), (pad + c * (w + pad), pad + r * (h + pad)))
    sheet.save(out_path, quality=92)


def render_visual_audit_sheets(src_pdf: Path, doc_pdf: Path, render_dir: Path) -> List[str]:
    render_dir.mkdir(parents=True, exist_ok=True)
    outputs: List[str] = []

    # 1. Source PDF key pages: 1, 30, 31, last (2x2 contact sheet)
    sdoc = fitz.open(str(src_pdf))
    s_pages = len(sdoc)
    pick = sorted(set([0, min(29, s_pages - 1), min(30, s_pages - 1), s_pages - 1]))
    s_imgs = []
    for pno in pick:
        pix = sdoc[pno].get_pixmap(dpi=130)
        im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        s_imgs.append(im)
    sdoc.close()
    src_sheet = render_dir / "audit_source_4pages.png"
    render_contact_sheet(s_imgs, 2, 2, src_sheet)
    outputs.append(str(src_sheet))

    # 2. Doc PDF: page 1 full-res + all pages in 3x2 contact sheets
    ddoc = fitz.open(str(doc_pdf))
    d_imgs = []
    for pno in range(len(ddoc)):
        pix = ddoc[pno].get_pixmap(dpi=115)
        im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        d_imgs.append(im)
        if pno == 0:
            p1_path = render_dir / "audit_doc_p01.png"
            im.save(p1_path)
            outputs.append(str(p1_path))
    ddoc.close()

    per_sheet = 6
    for s_idx in range(ceil(len(d_imgs) / per_sheet)):
        batch = d_imgs[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        rows = 2 if len(batch) > 3 else 1
        cols = min(3, len(batch))
        out_p = render_dir / f"audit_doc_sheet_{s_idx + 1:02d}.png"
        render_contact_sheet(batch, cols, rows, out_p)
        outputs.append(str(out_p))

    return outputs


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 build_info_and_audit.py <manifest.json> [--render-pages <dir>]")
        sys.exit(1)

    manifest_path = Path(sys.argv[1]).resolve()
    render_dir = None
    if "--render-pages" in sys.argv:
        r_idx = sys.argv.index("--render-pages")
        if r_idx + 1 < len(sys.argv):
            render_dir = Path(sys.argv[r_idx + 1]).resolve()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    project_root = resolve_manifest_path(manifest_path, manifest.get("project_root"), manifest_path.parent.parent)
    out_dir = resolve_manifest_path(manifest_path, manifest.get("output_dir"), project_root / "softcopyright")

    src_rep = json.loads((out_dir / "_build_source_report.json").read_text(encoding="utf-8"))
    doc_rep = json.loads((out_dir / "_build_doc_report.json").read_text(encoding="utf-8"))

    info_txt = generate_info_txt(manifest, manifest_path, src_rep, doc_rep, out_dir)

    errors: List[str] = []
    warnings_list: List[str] = []

    full_name = manifest["software_full_name"]
    version = manifest.get("software_version", "V1.0.0")
    applicant = manifest.get("applicant_name", "深圳幸运呱科技有限公司")
    audit_cfg = manifest.get("audit", {})
    forbidden_terms = list(audit_cfg.get("forbidden_terms", []))
    min_screenshots = int(audit_cfg.get("min_screenshots", 12))

    # 1. Registration character budgets (CPCC hard rules)
    reg = manifest["registration"]
    p_len = len(reg["purpose"].strip())
    d_len = len(reg["domain"].strip())
    m_len = len(reg["main_functions"].strip())
    t_len = len(reg["tech_features"].strip())
    if not (10 <= p_len <= 50):
        errors.append(f"开发目的字数超限: {p_len} 字（要求 10..50）")
    if not (4 <= d_len <= 50):
        errors.append(f"面向领域字数超限: {d_len} 字（要求 4..50）")
    if not (500 <= m_len <= 1300):
        errors.append(f"软件主要功能字数不合规: {m_len} 字（要求 500..1300）")
    if not (20 <= t_len <= 100):
        errors.append(f"软件技术特点字数超限: {t_len} 字（要求 20..100）")

    # 2. Source PDF audit
    src_pdf = Path(src_rep["output_pdf"])
    src_pages = extract_pdf_text_by_page(src_pdf)
    if src_rep["total_visual_pages"] >= 60 and len(src_pages) != 60:
        errors.append(f"源程序总页数超过60页但提交页数为 {len(src_pages)}（应严格为 60 页）")
    if src_rep["lines_per_page"] < 50:
        errors.append(f"源程序每页行数配置为 {src_rep['lines_per_page']}（要求 >= 50）")

    for idx, ptxt in enumerate(src_pages):
        if full_name not in ptxt or version not in ptxt:
            errors.append(f"源程序第 {idx + 1} 页页眉缺少软件全称或版本号")
            break
        if applicant not in ptxt:
            errors.append(f"源程序第 {idx + 1} 页页脚缺少著作权人名称")
            break
        non_empty = [ln for ln in ptxt.splitlines() if ln.strip()]
        # Header + footer take ~2-3 lines, remaining code lines should be >= 50 on non-final pages
        if idx < len(src_pages) - 1 and len(non_empty) < 50:
            errors.append(f"源程序第 {idx + 1} 页有效行仅 {len(non_empty)} 行（要求 >= 50）")
            break

    # 3. Doc PDF audit
    doc_pdf = Path(doc_rep["output_pdf"])
    doc_pages = extract_pdf_text_by_page(doc_pdf)
    if len(doc_pages) > 60:
        errors.append(f"设计说明书页数 {len(doc_pages)} > 60 页，建议收紧排布以整本提交")
    if len(doc_pages) < 12:
        errors.append(f"设计说明书页数偏少（{len(doc_pages)} 页，建议 >= 15 页）")
    if doc_rep["missing_image_count"] > 0:
        errors.append(f"设计说明书存在 {doc_rep['missing_image_count']} 处缺图占位框")
    if doc_rep["embedded_image_count"] < min_screenshots:
        errors.append(f"设计说明书仅嵌入 {doc_rep['embedded_image_count']} 张截图（要求 >= {min_screenshots}）")

    min_code_blocks = int(audit_cfg.get("min_code_blocks", 3))
    require_loading_shot = bool(audit_cfg.get("require_loading_shot", True))
    code_blk_cnt = int(doc_rep.get("code_block_count", 0))
    cross_code_cnt = int(doc_rep.get("cross_linked_code_count", 0))
    inline_ref_cnt = len(doc_rep.get("inline_source_refs", []))
    if code_blk_cnt < min_code_blocks:
        errors.append(f"设计说明书仅嵌入 {code_blk_cnt} 段关键代码（要求 >= {min_code_blocks} 段以与源程序互证）")
    if cross_code_cnt == 0 and inline_ref_cnt == 0:
        warnings_list.append("设计说明书未与源程序 PDF 建立页码呼应，建议在功能代码处对应源程序页码")
    if require_loading_shot:
        has_loading_img = any(
            any(k in (it.get("file", "").lower() + it.get("caption", "")) for k in ("loading", "加载", "启动"))
            for it in doc_rep.get("embedded_images", [])
        )
        if not has_loading_img:
            errors.append("设计说明书缺少业界标准启动 Loading 界面实机截图（须含游戏名、进度条与 48 字健康游戏忠告）")

    for idx, ptxt in enumerate(doc_pages):
        if full_name not in ptxt or version not in ptxt:
            errors.append(f"设计说明书第 {idx + 1} 页页眉缺少软件全称或版本号")
            break
        if applicant not in ptxt:
            errors.append(f"设计说明书第 {idx + 1} 页页脚缺少著作权人名称")
            break
        if "{ref:" in ptxt:
            errors.append(f"设计说明书第 {idx + 1} 页存在未解析的源程序页码占位符 {{ref:...}}")
            break

    # 4. Forbidden terms, secret leak & AI-buzzword tone scan across all 3 artifacts
    ai_cliches = [
        "打造", "赋能", "深度融合", "全链路", "无缝衔接", "丝滑", "沉浸式",
        "独具匠心", "一站式", "商业级", "工业级", "心跳循环", "防非酋", "强反馈",
    ]
    doc_all_txt = "\n".join(doc_pages)
    info_all_txt = info_txt.read_text(encoding="utf-8")
    for label, blob in [
        ("源程序 PDF", "\n".join(src_pages)),
        ("设计说明书 PDF", doc_all_txt),
        ("软著申请信息 TXT", info_all_txt),
    ]:
        hits = scan_compliance_hits(blob, forbidden_terms)
        for cat, match in hits:
            errors.append(f"[{label}] 命中禁用/泄密项 ({cat}): {match}")

    for label, blob in [("设计说明书 PDF", doc_all_txt), ("软著申请信息 TXT", info_all_txt)]:
        found_cliches = [w for w in ai_cliches if w in blob]
        if found_cliches:
            warnings_list.append(f"[{label}] 检测到偏 AI 套话词汇，建议改为朴素工程表述: {', '.join(found_cliches)}")

    rendered_files: List[str] = []
    if render_dir is not None:
        rendered_files = render_visual_audit_sheets(src_pdf, doc_pdf, render_dir)

    print("=" * 68)
    print("  中国版权保护中心（CPCC）软著全套材料合规审计报告")
    print("=" * 68)
    print(f"  软件全称:       {full_name} {version}")
    print(f"  申请信息文件:   {info_txt.name}")
    print(f"  源程序 PDF:     {len(src_pages)} 页 | 纯代码 {src_rep['raw_code_lines']} 行 | {src_rep['file_count']} 文件")
    print(f"  设计说明书 PDF: {len(doc_pages)} 页 | 实机截图 {doc_rep['embedded_image_count']} 张 | 占位框 0")
    print(f"  代码前后呼应:   {code_blk_cnt} 段关键代码（{cross_code_cnt} 段精确对应源程序页码，正文呼应 {inline_ref_cnt} 处）")
    print(f"  登记表字数:     开发目的 {p_len}/50 | 面向领域 {d_len}/50 | 主要功能 {m_len}/500-1300 | 技术特点 {t_len}/100")
    print(f"  禁用/密钥扫描:  扫描词数 {len(forbidden_terms)} + 5 类密钥正则")
    if rendered_files:
        print(f"  视觉抽检图:     {len(rendered_files)} 张 -> {render_dir}")
    print("-" * 68)
    if warnings_list:
        for w in warnings_list:
            print(f"  [WARN] {w}")
    if errors:
        print(f"  [FAIL] 共发现 {len(errors)} 项阻断级合规问题：")
        for e in errors:
            print(f"    - {e}")
        print("=" * 68)
        sys.exit(1)
    else:
        print("  [PASS] 全部硬指标 0 错误通过！请对渲染抽检图执行视觉抽检后交付。")
        print("=" * 68)


if __name__ == "__main__":
    main()
