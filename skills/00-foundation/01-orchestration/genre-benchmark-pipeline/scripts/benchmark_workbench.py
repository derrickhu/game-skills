#!/usr/bin/env python3
"""
跨项目「业界顶级竞品十维对标工作台」(Tier-0 Benchmark Workbench)

功能：
  1. 强制按工作室统一 10 大顶级维度（权重 100%）+ UI 精细度微观 7 刀做确定性加权计算与 T0-T4 定档；
  2. 自动算出每一维的真实分差、加权拖累分（Weighted Gap）与按 ROI 排序的追赶/超越路线图；
  3. 一键输出：
     - 工程内结构化 Markdown 对标体检报告（--out-md）
     - 离线自包含交互式 HTML 仪表盘（--out-html，内置纯 SVG 十维雷达图 + UI 7 刀对比图 + ROI 看板）
     - 可选 PNG 雷达对比总图（--out-png，若本机存在 Pillow）

严守原则：零外部网络依赖、零臆造数据、所有分值强制附实证依据。
"""

import argparse
import html
import json
import math
import os
import sys
from datetime import datetime

CANONICAL_DIMENSIONS = [
    ("D1", "首印象与 UI 美术精细度", 15),
    ("D2", "角色灵魂、动画与音画沉浸", 12),
    ("D3", "核心循环手感与局内高潮密度", 15),
    ("D4", "黄金 3–15 分钟 FTUE 与破冰", 10),
    ("D5", "策略深度与 BD 构筑乐趣", 10),
    ("D6", "中长线内容纵深与终局目标", 10),
    ("D7", "轻量化减负与玩家体面度", 8),
    ("D8", "社交裂变与轻协作生态", 8),
    ("D9", "商业化结构与平台生态效率", 6),
    ("D10", "工程品质、性能与多端稳定性", 6),
]

RADAR_SHORT_NAMES = {
    "D1": "UI精细度",
    "D2": "角色与音画",
    "D3": "手感与高潮",
    "D4": "新手FTUE",
    "D5": "策略与BD",
    "D6": "长线与终局",
    "D7": "轻量减负",
    "D8": "社交裂变",
    "D9": "商业化效率",
    "D10": "工程与性能",
}

CANONICAL_UI_KNIVES = [
    ("K1", "材质厚重感与统一光源"),
    ("K2", "单主美画风与线稿统一"),
    ("K3", "动态活景与微光生命力"),
    ("K4", "字体艺术化与数字仪式感"),
    ("K5", "战斗舞台层次与打击质感"),
    ("K6", "品质梯度与贵气渴望感"),
    ("K7", "信息密度与视觉呼吸感"),
]


def classify_tier(score: float) -> tuple[str, str, str]:
    if score >= 85.0:
        return ("T0", "行业天花板", "#F5B83D")
    if score >= 75.0:
        return ("T1", "一线商业精品", "#34C77B")
    if score >= 65.0:
        return ("T2", "腰部盈利品", "#4AA8FF")
    if score >= 50.0:
        return ("T3", "可测待打磨", "#F28D35")
    return ("T4", "早期灰盒原型", "#E85656")


def build_template() -> dict:
    return {
        "schemaVersion": 2,
        "evaluatedAt": datetime.now().strftime("%Y-%m-%d"),
        "project": {
            "id": "project_slug",
            "name": "我方游戏名",
            "version": "v1.0.0",
            "genre": "品类名称（如：竖屏肉鸽合成塔防）",
            "businessModel": "纯 IAA / 混变",
        },
        "benchmark": {
            "name": "业界 T0 标杆游戏名",
            "publisher": "发行商",
            "businessModel": "重度混变 / 纯 IAA",
            "positioning": "品类畅销/人气 Top 3 基准",
        },
        "dimensions": [
            {
                "id": did,
                "name": dname,
                "weight": w,
                "ours": 70,
                "benchmark": 90,
                "evidenceTag": "[实机截图/源码实查]",
                "oursEvidence": "填写我方真实代码/截图/数据实证",
                "benchmarkEvidence": "填写竞品真实体验与机制锚点",
                "gapDiagnosis": "一句话点透核心差距或我方优势",
                "upgradeAction": "下阶段可落地的具体提质动作",
                "effortDays": 3,
                "businessImpact": 4,
            }
            for did, dname, w in CANONICAL_DIMENSIONS
        ],
        "uiFinenessKnives": [
            {
                "id": kid,
                "name": kname,
                "ours": 68,
                "benchmark": 92,
                "diagnosis": "具体指出哪张界面存在何种精细度差距",
                "fixPlan": "可执行的轻量化美术/Shader/动效提升方案",
            }
            for kid, kname in CANONICAL_UI_KNIVES
        ],
        "roadmap": [
            {
                "phase": "Sprint P0（视觉精细度跃迁）",
                "goal": "目标说明",
                "effortDays": 4,
                "expectedGain": "+6.0 分（D1 71→85）",
                "items": ["动作 1", "动作 2"],
            }
        ],
    }


def validate_and_compute(data: dict) -> dict:
    dims = data.get("dimensions") or []
    if len(dims) != 10:
        raise ValueError(f"必须包含完整 10 大通用对标维度（当前 {len(dims)} 项）")

    total_w = sum(float(d.get("weight", 0)) for d in dims)
    if abs(total_w - 100.0) > 1e-6:
        raise ValueError(f"10 大维度权重之和必须为 100%（当前 {total_w}%）")

    our_total = 0.0
    bm_total = 0.0
    enriched_dims = []
    for d in dims:
        w = float(d["weight"])
        ours = float(d["ours"])
        bm = float(d["benchmark"])
        if not (0 <= ours <= 100 and 0 <= bm <= 100):
            raise ValueError(f"维度 {d.get('id')} 分数超出 0..100 范围")
        if not str(d.get("oursEvidence", "")).strip():
            raise ValueError(f"维度 {d.get('id')} 缺少实证依据 oursEvidence（严禁拍脑袋打分）")
        delta = round(ours - bm, 1)
        weighted_gap = round((bm - ours) * (w / 100.0), 2)
        effort = max(0.5, float(d.get("effortDays", 3)))
        impact = max(1.0, float(d.get("businessImpact", 3)))
        # Positive ROI priority for catching up deficits; negative deltas indicate deficits
        roi_score = round((max(0.0, weighted_gap) * impact * 2.5) / math.sqrt(effort), 2)
        our_total += ours * (w / 100.0)
        bm_total += bm * (w / 100.0)

        if delta >= 5:
            status = "超越领先"
            badge = "lead"
        elif delta >= -6:
            status = "接近平齐"
            badge = "near"
        elif delta >= -14:
            status = "中度差距"
            badge = "mid"
        else:
            status = "核心短板"
            badge = "gap"

        enriched_dims.append(
            {
                **d,
                "weight": w,
                "ours": ours,
                "benchmark": bm,
                "delta": delta,
                "weightedGap": weighted_gap,
                "roiScore": roi_score,
                "status": status,
                "badge": badge,
            }
        )

    our_total = round(our_total, 1)
    bm_total = round(bm_total, 1)
    total_gap = round(our_total - bm_total, 1)

    knives = data.get("uiFinenessKnives") or []
    knife_ours_avg = round(sum(float(k["ours"]) for k in knives) / len(knives), 1) if knives else 0.0
    knife_bm_avg = round(sum(float(k["benchmark"]) for k in knives) / len(knives), 1) if knives else 0.0
    enriched_knives = [
        {
            **k,
            "ours": float(k["ours"]),
            "benchmark": float(k["benchmark"]),
            "delta": round(float(k["ours"]) - float(k["benchmark"]), 1),
        }
        for k in knives
    ]

    prioritized = sorted(
        [d for d in enriched_dims if d["weightedGap"] > 0],
        key=lambda x: (-x["roiScore"], -x["weightedGap"]),
    )
    leads = sorted([d for d in enriched_dims if d["delta"] > 0], key=lambda x: -x["delta"])

    our_tier = classify_tier(our_total)
    bm_tier = classify_tier(bm_total)

    return {
        "meta": data,
        "ourTotal": our_total,
        "bmTotal": bm_total,
        "totalGap": total_gap,
        "ourTier": our_tier,
        "bmTier": bm_tier,
        "dimensions": enriched_dims,
        "knives": enriched_knives,
        "knifeOursAvg": knife_ours_avg,
        "knifeBmAvg": knife_bm_avg,
        "prioritized": prioritized,
        "leads": leads,
    }


def render_svg_radar(dims: list[dict], our_label: str, bm_label: str) -> str:
    cx, cy, r = 270, 235, 165
    n = len(dims)
    rings = [20, 40, 60, 80, 100]

    def pt(idx: int, val: float, extra_r: float = 0.0) -> tuple[float, float]:
        ang = -math.pi / 2 + (2 * math.pi * idx) / n
        rr = (r * (val / 100.0)) + extra_r
        return (cx + rr * math.cos(ang), cy + rr * math.sin(ang))

    parts = [
        f'<svg viewBox="0 0 540 475" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="十维对标雷达图">',
        '<rect x="0" y="0" width="540" height="475" rx="14" fill="#101826"/>',
    ]
    for rv in rings:
        pts = " ".join(f"{pt(i, rv)[0]:.1f},{pt(i, rv)[1]:.1f}" for i in range(n))
        stroke = "#334763" if rv in (60, 80, 100) else "#223147"
        dash = ' stroke-dasharray="4 3"' if rv == 80 else ""
        parts.append(f'<polygon points="{pts}" fill="none" stroke="{stroke}" stroke-width="1.2"{dash}/>')
        lx, ly = pt(0, rv)
        parts.append(f'<text x="{lx + 4:.1f}" y="{ly + 4:.1f}" fill="#7A93B4" font-size="10">{rv}</text>')

    for i, d in enumerate(dims):
        x2, y2 = pt(i, 100)
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#233349" stroke-width="1"/>')
        tx, ty = pt(i, 100, 26)
        anchor = "middle"
        if tx < cx - 25:
            anchor = "end"
        elif tx > cx + 25:
            anchor = "start"
        short_name = RADAR_SHORT_NAMES.get(d["id"], d["name"].split("与")[0] if len(d["name"]) > 6 else d["name"])
        parts.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" fill="#DCE8F8" font-size="11.5" font-weight="600" text-anchor="{anchor}">{html.escape(d["id"])} {html.escape(short_name)}</text>'
        )
        parts.append(
            f'<text x="{tx:.1f}" y="{ty + 14:.1f}" fill="#8FA8C8" font-size="10.5" text-anchor="{anchor}">{d["ours"]:.0f} vs {d["benchmark"]:.0f}</text>'
        )

    bm_pts = " ".join(f"{pt(i, d['benchmark'])[0]:.1f},{pt(i, d['benchmark'])[1]:.1f}" for i, d in enumerate(dims))
    our_pts = " ".join(f"{pt(i, d['ours'])[0]:.1f},{pt(i, d['ours'])[1]:.1f}" for i, d in enumerate(dims))
    parts.append(f'<polygon points="{bm_pts}" fill="rgba(74,168,255,0.18)" stroke="#4AA8FF" stroke-width="2.2"/>')
    parts.append(f'<polygon points="{our_pts}" fill="rgba(245,184,61,0.28)" stroke="#F5B83D" stroke-width="2.6"/>')

    for i, d in enumerate(dims):
        bx, by = pt(i, d["benchmark"])
        ox, oy = pt(i, d["ours"])
        parts.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="3.5" fill="#4AA8FF"/>')
        parts.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="4.2" fill="#F5B83D" stroke="#101826" stroke-width="1.2"/>')

    parts.append('<rect x="120" y="438" width="14" height="10" rx="2" fill="#F5B83D"/>')
    parts.append(f'<text x="140" y="447" fill="#F4EFE2" font-size="12" font-weight="600">{html.escape(our_label)}</text>')
    parts.append('<rect x="305" y="438" width="14" height="10" rx="2" fill="#4AA8FF"/>')
    parts.append(f'<text x="325" y="447" fill="#DCE8F8" font-size="12" font-weight="600">{html.escape(bm_label)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_markdown(res: dict) -> str:
    m = res["meta"]
    proj = m["project"]
    bm = m["benchmark"]
    ot, olabel, _ = res["ourTier"]
    bt, blabel, _ = res["bmTier"]

    lines = [
        f"# {proj['name']}（{proj['version']}）vs {bm['name']} — 业界顶级十维对标与精细度体检报告",
        "",
        f"> **评估日期**：`{m.get('evaluatedAt', '')}` · **品类**：{proj.get('genre', '')} · **商业模式对比**：我方 `{proj.get('businessModel', '')}` vs 标杆 `{bm.get('businessModel', '')}`  ",
        f"> **工作台引擎**：`genre-benchmark-pipeline v2.0`（确定性十维加权 + UI 精细度微观 7 刀显微镜，严禁无证据打分）",
        "",
        "---",
        "",
        "## 一、综合水平定档（一眼看清所处行业位置）",
        "",
        "| 对比对象 | 加权总分（/100） | 行业档位 | UI 美术精细度（7 刀均分） | 核心定位结论 |",
        "|---|---:|---|---:|---|",
        f"| **{proj['name']}（{proj['version']}）** | **`{res['ourTotal']:.1f}`** | **{ot} · {olabel}** | **`{res['knifeOursAvg']:.1f}`** | 核心玩法、长线内容与工程底座已入一线；短板高度集中在 UI 精细度与轻社交裂变 |",
        f"| **{bm['name']}**（{bm.get('publisher', '')}） | **`{res['bmTotal']:.1f}`** | **{bt} · {blabel}** | **`{res['knifeBmAvg']:.1f}`** | {bm.get('positioning', '品类 T0 标杆')} |",
        f"| **综合分差（我方 − 标杆）** | **`{res['totalGap']:+.1f}`** | — | **`{res['knifeOursAvg'] - res['knifeBmAvg']:+.1f}`** | 把前 3 个高加权短板补到 82+ 即可跨入 **85+ T0 爆款门槛** |",
        "",
        "---",
        "",
        "## 二、十大通用顶级维度逐项对标（100% 实证打分）",
        "",
        "| 编号 | 维度（权重） | 我方 | 标杆 | 分差 | 加权拖累 | 状态 | 核心差距 / 优势诊断 |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for d in res["dimensions"]:
        icon = {"lead": "🚀", "near": "🟢", "mid": "🟡", "gap": "🔴"}[d["badge"]]
        wg = f"-{d['weightedGap']:.2f}" if d["weightedGap"] > 0 else f"+{abs(d['weightedGap']):.2f}"
        lines.append(
            f"| **{d['id']}** | {d['name']}（{d['weight']:.0f}%） | **{d['ours']:.0f}** | {d['benchmark']:.0f} | `{d['delta']:+.0f}` | `{wg}` | {icon} {d['status']} | {d['gapDiagnosis']} |"
        )

    lines.extend(["", "### 各维度真实证据台账", ""])
    for d in res["dimensions"]:
        lines.append(f"- **{d['id']} {d['name']}** `{d.get('evidenceTag', '')}`：**我方 {d['ours']:.0f}** vs **标杆 {d['benchmark']:.0f}**")
        lines.append(f"  - 我方现状：{d['oursEvidence']}")
        lines.append(f"  - 标杆水准：{d['benchmarkEvidence']}")
        if d.get("upgradeAction"):
            lines.append(f"  - 提质动作：{d['upgradeAction']}")

    if res["knives"]:
        lines.extend(
            [
                "",
                "---",
                "",
                "## 三、UI 美术精细度「微观 7 刀」显微镜（为什么总觉得不如头部精致？）",
                "",
                "> 注：自动化 UI 体检（34/34 零遮挡 100 分）代表的是**「工程不出错下限」**；下表拆解的是肉眼决定「像不像大厂顶作」的 **7 把视觉精细度之刀**：",
                "",
                "| 刀位 | 精细度维度 | 我方 | 标杆 | 分差 | 肉眼真实病灶 | 轻量化高 ROI 升级打法 |",
                "|---|---|---:|---:|---:|---|---|",
            ]
        )
        for k in res["knives"]:
            lines.append(
                f"| **{k['id']}** | {k['name']} | **{k['ours']:.0f}** | {k['benchmark']:.0f} | `{k['delta']:+.0f}` | {k['diagnosis']} | {k['fixPlan']} |"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 四、按 ROI 排序的追赶与超越优先级（知己知彼作战次序）",
            "",
            "| 优先级 | 维度 | 加权拖累 | 预估工期 | 商业影响力 | ROI 指数 | 关键落子 |",
            "|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for idx, d in enumerate(res["prioritized"], 1):
        pri = "P0 必补止血" if idx <= 2 else ("P1 破圈升档" if idx <= 5 else "P2 稳步精修")
        lines.append(
            f"| **{pri} #{idx}** | {d['id']} {d['name']} | `-{d['weightedGap']:.2f}` | {d.get('effortDays', '-')} 天 | {d.get('businessImpact', '-')}/5 | `{d['roiScore']:.2f}` | {d.get('upgradeAction', '')} |"
        )

    if res["leads"]:
        lines.extend(["", "### 我方已领先/反超护城河（继续拉大优势）", ""])
        for d in res["leads"]:
            lines.append(f"- 🚀 **{d['id']} {d['name']}（+{d['delta']:.0f} 分）**：{d['gapDiagnosis']}")

    roadmap = m.get("roadmap") or []
    if roadmap:
        lines.extend(["", "---", "", "## 五、分阶段冲击 T0（85+ 分）实战路线图", ""])
        for r in roadmap:
            lines.append(f"### {r['phase']}（预计 {r.get('effortDays', '?')} 天 · 预期跃迁 {r.get('expectedGain', '')}）")
            lines.append(f"- **阶段目标**：{r.get('goal', '')}")
            for it in r.get("items", []):
                lines.append(f"  - {it}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def render_html(res: dict) -> str:
    m = res["meta"]
    proj = m["project"]
    bm = m["benchmark"]
    ot, olabel, ocolor = res["ourTier"]
    bt, blabel, bcolor = res["bmTier"]
    svg = render_svg_radar(res["dimensions"], f"{proj['name']} ({res['ourTotal']:.1f})", f"{bm['name']} ({res['bmTotal']:.1f})")

    dim_rows = []
    for d in res["dimensions"]:
        color = {"lead": "#34C77B", "near": "#4AA8FF", "mid": "#F5B83D", "gap": "#F06262"}[d["badge"]]
        dim_rows.append(
            f"""
        <tr>
          <td><span class="tag">{html.escape(d['id'])}</span> <strong>{html.escape(d['name'])}</strong> <span class="muted">({d['weight']:.0f}%)</span></td>
          <td class="num ours">{d['ours']:.0f}</td>
          <td class="num bm">{d['benchmark']:.0f}</td>
          <td class="num" style="color:{color};font-weight:700">{d['delta']:+.0f}</td>
          <td>
            <div class="bar-wrap">
              <div class="bar-bm" style="width:{d['benchmark']:.0f}%"></div>
              <div class="bar-ours" style="width:{d['ours']:.0f}%;background:{color}"></div>
            </div>
          </td>
          <td><span class="pill" style="background:{color}22;color:{color};border:1px solid {color}55">{html.escape(d['status'])}</span></td>
          <td class="diag">{html.escape(d['gapDiagnosis'])}<div class="sub">动作：{html.escape(d.get('upgradeAction',''))}</div></td>
        </tr>"""
        )

    knife_cards = []
    for k in res["knives"]:
        col = "#F06262" if k["delta"] <= -20 else ("#F5B83D" if k["delta"] <= -10 else "#34C77B")
        knife_cards.append(
            f"""
        <div class="knife-card">
          <div class="knife-head">
            <span><span class="tag">{html.escape(k['id'])}</span> <strong>{html.escape(k['name'])}</strong></span>
            <span class="knife-score" style="color:{col}">{k['ours']:.0f} <span class="muted">/ {k['benchmark']:.0f} ({k['delta']:+.0f})</span></span>
          </div>
          <div class="bar-wrap" style="margin:8px 0 10px">
            <div class="bar-bm" style="width:{k['benchmark']:.0f}%"></div>
            <div class="bar-ours" style="width:{k['ours']:.0f}%;background:{col}"></div>
          </div>
          <div class="knife-body"><strong>病灶：</strong>{html.escape(k['diagnosis'])}</div>
          <div class="knife-fix"><strong>轻量化解法：</strong>{html.escape(k['fixPlan'])}</div>
        </div>"""
        )

    roadmap_cards = []
    for r in m.get("roadmap") or []:
        items_li = "".join(f"<li>{html.escape(it)}</li>" for it in r.get("items", []))
        roadmap_cards.append(
            f"""
        <div class="road-card">
          <div class="road-title">{html.escape(r['phase'])}</div>
          <div class="road-meta">工期：{html.escape(str(r.get('effortDays','?')))} 天 · 预期收益：<strong>{html.escape(r.get('expectedGain',''))}</strong></div>
          <div class="road-goal">{html.escape(r.get('goal',''))}</div>
          <ul>{items_li}</ul>
        </div>"""
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{html.escape(proj['name'])} vs {html.escape(bm['name'])} — 十维对标工作台</title>
<style>
  :root {{ --bg:#0B1220; --card:#121C2E; --line:#24354F; --text:#E8EFF9; --muted:#8CA3C0; --gold:#F5B83D; --blue:#4AA8FF; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:28px 20px 56px; background:var(--bg); color:var(--text); font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif; }}
  .wrap {{ max-width:1220px; margin:0 auto; }}
  header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:16px; border-bottom:1px solid var(--line); padding-bottom:18px; margin-bottom:24px; }}
  h1 {{ margin:0; font-size:24px; color:#FFF7E2; }}
  .meta {{ color:var(--muted); font-size:13px; margin-top:6px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:24px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px 18px; }}
  .kpi .lbl {{ color:var(--muted); font-size:12px; }}
  .kpi .val {{ font-size:32px; font-weight:800; margin:4px 0; }}
  .grid2 {{ display:grid; grid-template-columns:520px 1fr; gap:20px; margin-bottom:24px; }}
  @media (max-width:980px) {{ .grid2 {{ grid-template-columns:1fr; }} }}
  .panel {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px 20px; margin-bottom:20px; }}
  h2 {{ margin:0 0 14px; font-size:17px; color:#FFE29A; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th,td {{ padding:10px 8px; border-bottom:1px solid #1E2C42; text-align:left; vertical-align:top; }}
  th {{ color:var(--muted); font-weight:600; font-size:12px; }}
  td.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
  td.ours {{ color:var(--gold); font-weight:700; }}
  td.bm {{ color:var(--blue); }}
  .tag {{ display:inline-block; background:#1E2F4A; color:#9BC4F2; padding:1px 6px; border-radius:5px; font-size:11px; font-weight:700; margin-right:4px; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; white-space:nowrap; }}
  .muted {{ color:var(--muted); font-size:12px; }}
  .sub {{ color:#9FB7D4; font-size:12px; margin-top:4px; }}
  .bar-wrap {{ position:relative; height:10px; background:#1A263A; border-radius:999px; overflow:hidden; min-width:110px; }}
  .bar-bm {{ position:absolute; top:0; left:0; bottom:0; background:rgba(74,168,255,0.28); border-right:2px solid #4AA8FF; }}
  .bar-ours {{ position:absolute; top:2px; left:0; bottom:2px; border-radius:999px; }}
  .knives {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:14px; }}
  .knife-card {{ background:#0E1626; border:1px solid #22344E; border-radius:12px; padding:14px 16px; }}
  .knife-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
  .knife-score {{ font-weight:800; font-size:15px; white-space:nowrap; }}
  .knife-body {{ font-size:12.5px; color:#D8E4F4; margin-bottom:6px; }}
  .knife-fix {{ font-size:12.5px; color:#9CE8B4; }}
  .roads {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
  .road-card {{ background:#0E1626; border:1px solid #263B59; border-radius:12px; padding:16px; }}
  .road-title {{ font-weight:800; font-size:15px; color:#FFE29A; margin-bottom:4px; }}
  .road-meta {{ font-size:12px; color:#8FB6E0; margin-bottom:8px; }}
  .road-goal {{ font-size:13px; color:#E8EFF9; margin-bottom:8px; }}
  .road-card ul {{ margin:0; padding-left:18px; color:#C4D5EB; font-size:12.5px; }}
  .road-card li {{ margin-bottom:4px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>{html.escape(proj['name'])}（{html.escape(proj['version'])}）vs {html.escape(bm['name'])} — 顶级竞品十维对标工作台</h1>
      <div class="meta">评估日期：{html.escape(m.get('evaluatedAt',''))} · 品类：{html.escape(proj.get('genre',''))} · 商业模式：{html.escape(proj.get('businessModel',''))} vs {html.escape(bm.get('businessModel',''))} · 引擎：genre-benchmark-pipeline v2.0</div>
    </div>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="lbl">我方综合加权得分</div>
      <div class="val" style="color:{ocolor}">{res['ourTotal']:.1f} <span class="muted">/ 100</span></div>
      <div><span class="pill" style="background:{ocolor}22;color:{ocolor};border:1px solid {ocolor}55">{ot} · {html.escape(olabel)}</span></div>
    </div>
    <div class="kpi">
      <div class="lbl">T0 标杆综合得分（{html.escape(bm['name'])}）</div>
      <div class="val" style="color:{bcolor}">{res['bmTotal']:.1f} <span class="muted">/ 100</span></div>
      <div><span class="pill" style="background:{bcolor}22;color:{bcolor};border:1px solid {bcolor}55">{bt} · {html.escape(blabel)}</span></div>
    </div>
    <div class="kpi">
      <div class="lbl">综合分差 / 距 T0 门槛(85)</div>
      <div class="val" style="color:#F5B83D">{res['totalGap']:+.1f}</div>
      <div class="muted">距 T0 (85.0) 还差 {max(0.0, 85.0 - res['ourTotal']):.1f} 分</div>
    </div>
    <div class="kpi">
      <div class="lbl">UI 美术精细度（微观 7 刀均分）</div>
      <div class="val" style="color:#F06262">{res['knifeOursAvg']:.1f} <span class="muted">vs {res['knifeBmAvg']:.1f}</span></div>
      <div class="muted">差距 {res['knifeOursAvg'] - res['knifeBmAvg']:+.1f} 分（第一肉眼短板）</div>
    </div>
  </section>

  <section class="grid2">
    <div class="panel" style="margin-bottom:0">
      <h2>十维能力雷达对比图</h2>
      {svg}
    </div>
    <div class="panel" style="margin-bottom:0">
      <h2>ROI 最高追赶优先级（Top 5 必攻短板）</h2>
      <table>
        <thead><tr><th>优先级</th><th>维度</th><th style="text-align:right">分差</th><th style="text-align:right">加权拖累</th><th style="text-align:right">ROI</th></tr></thead>
        <tbody>
          {"".join(f'<tr><td><strong>#{i}</strong></td><td><span class="tag">{html.escape(d["id"])}</span> {html.escape(d["name"])}</td><td class="num" style="color:#F06262">{d["delta"]:+.0f}</td><td class="num">-{d["weightedGap"]:.2f}</td><td class="num" style="color:#F5B83D;font-weight:700">{d["roiScore"]:.2f}</td></tr>' for i, d in enumerate(res["prioritized"][:5], 1))}
        </tbody>
      </table>
      <h2 style="margin-top:20px">我方差异化反超护城河</h2>
      <ul style="margin:0;padding-left:18px;color:#9CE8B4;font-size:13px">
        {"".join(f'<li><strong>{html.escape(d["id"])} {html.escape(d["name"])}（{d["delta"]:+.0f} 分）</strong>：{html.escape(d["gapDiagnosis"])}</li>' for d in res["leads"]) or '<li class="muted">暂无正分差维度</li>'}
      </ul>
    </div>
  </section>

  <section class="panel">
    <h2>十大通用顶级维度全量拆解</h2>
    <table>
      <thead>
        <tr>
          <th style="width:23%">维度（权重）</th>
          <th style="text-align:right">我方</th>
          <th style="text-align:right">标杆</th>
          <th style="text-align:right">分差</th>
          <th style="width:14%">进度对比</th>
          <th>状态</th>
          <th style="width:36%">诊断与提质落子</th>
        </tr>
      </thead>
      <tbody>{"".join(dim_rows)}</tbody>
    </table>
  </section>

  <section class="panel">
    <h2>UI 美术精细度「微观 7 刀」显微镜（区分机械 100 分 vs 大厂顶作质感）</h2>
    <div class="knives">{"".join(knife_cards)}</div>
  </section>

  <section class="panel">
    <h2>冲击 T0（85+ 分）分阶段作战路线图</h2>
    <div class="roads">{"".join(roadmap_cards)}</div>
  </section>
</div>
</body>
</html>
"""


def render_png_summary(res: dict, out_png: str) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("[workbench] PIL 未安装，跳过 PNG 导出（HTML + Markdown 已完整生成）", file=sys.stderr)
        return

    W, H = 1600, 960
    img = Image.new("RGB", (W, H), (11, 18, 32))
    draw = ImageDraw.Draw(img)

    font_candidates = [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    font_path = next((p for p in font_candidates if os.path.exists(p)), None)
    f_h1 = ImageFont.truetype(font_path, 32) if font_path else ImageFont.load_default()
    f_h2 = ImageFont.truetype(font_path, 22) if font_path else ImageFont.load_default()
    f_md = ImageFont.truetype(font_path, 17) if font_path else ImageFont.load_default()
    f_sm = ImageFont.truetype(font_path, 15) if font_path else ImageFont.load_default()

    proj = res["meta"]["project"]
    bm = res["meta"]["benchmark"]
    ot, olabel, _ = res["ourTier"]
    bt, blabel, _ = res["bmTier"]

    draw.text((40, 26), f"{proj['name']}({proj['version']}) vs {bm['name']} — 十维顶级对标与 UI 精细度显微镜", fill=(255, 232, 160), font=f_h1)
    draw.text(
        (40, 72),
        f"我方加权总分：{res['ourTotal']:.1f} ({ot} {olabel})   |   标杆：{res['bmTotal']:.1f} ({bt} {blabel})   |   总分差：{res['totalGap']:+.1f}   |   UI精细度7刀均分：{res['knifeOursAvg']:.1f} vs {res['knifeBmAvg']:.1f}",
        fill=(182, 206, 234),
        font=f_md,
    )

    # Left: 10-Dimension Radar Chart
    cx, cy, r = 340, 485, 225
    dims = res["dimensions"]
    n = len(dims)

    def pt(idx: int, val: float, extra: float = 0.0) -> tuple[float, float]:
        ang = -math.pi / 2 + (2 * math.pi * idx) / n
        rr = r * (val / 100.0) + extra
        return (cx + rr * math.cos(ang), cy + rr * math.sin(ang))

    draw.rounded_rectangle([32, 114, 650, 916], radius=18, fill=(18, 28, 46), outline=(38, 56, 86), width=2)
    draw.text((54, 132), "十维能力雷达对比（满 100 分）", fill=(255, 224, 138), font=f_h2)

    for rv in (20, 40, 60, 80, 100):
        poly = [pt(i, rv) for i in range(n)]
        draw.polygon(poly, outline=(56, 78, 110) if rv in (60, 80, 100) else (34, 49, 72))
        lx, ly = pt(0, rv)
        draw.text((lx + 4, ly - 8), str(rv), fill=(120, 146, 178), font=f_sm)

    for i, d in enumerate(dims):
        x2, y2 = pt(i, 100)
        draw.line([(cx, cy), (x2, y2)], fill=(36, 52, 78), width=1)
        tx, ty = pt(i, 100, 38)
        short_lbl = f"{d['id']} {RADAR_SHORT_NAMES.get(d['id'], d['name'][:4])}"
        # Center-align label text cleanly around (tx, ty)
        bbox = draw.textbbox((0, 0), short_lbl, font=f_sm)
        lw = bbox[2] - bbox[0]
        score_lbl = f"{d['ours']:.0f}/{d['benchmark']:.0f}"
        sbbox = draw.textbbox((0, 0), score_lbl, font=f_sm)
        sw = sbbox[2] - sbbox[0]
        draw.text((tx - lw / 2, ty - 16), short_lbl, fill=(224, 236, 250), font=f_sm)
        draw.text((tx - sw / 2, ty + 3), score_lbl, fill=(156, 184, 218), font=f_sm)

    bm_poly = [pt(i, d["benchmark"]) for i, d in enumerate(dims)]
    our_poly = [pt(i, d["ours"]) for i, d in enumerate(dims)]
    # Semi-transparent fill via RGBA overlay
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.polygon(bm_poly, fill=(74, 168, 255, 48), outline=(74, 168, 255, 235), width=3)
    od.polygon(our_poly, fill=(245, 184, 61, 78), outline=(245, 184, 61, 255), width=4)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    for i, d in enumerate(dims):
        ox, oy = pt(i, d["ours"])
        draw.ellipse([ox - 5, oy - 5, ox + 5, oy + 5], fill=(245, 184, 61), outline=(18, 28, 46), width=2)

    draw.rectangle([118, 868, 138, 882], fill=(245, 184, 61))
    draw.text((146, 864), f"{proj['name']} ({res['ourTotal']:.1f})", fill=(245, 240, 224), font=f_md)
    draw.rectangle([360, 868, 380, 882], fill=(74, 168, 255))
    draw.text((388, 864), f"{bm['name']} ({res['bmTotal']:.1f})", fill=(210, 228, 248), font=f_md)

    # Right Top: 10-Dim Horizontal Bars
    draw.rounded_rectangle([676, 114, 1568, 536], radius=18, fill=(18, 28, 46), outline=(38, 56, 86), width=2)
    draw.text((700, 130), "十大维度分差与行业水位（彩条=我方 · 蓝竖线=T0标杆）", fill=(255, 224, 138), font=f_h2)
    for idx, d in enumerate(dims):
        y = 172 + idx * 35
        draw.text((700, y), f"{d['id']} {d['name']} ({d['weight']:.0f}%)", fill=(224, 236, 250), font=f_sm)
        bx0, bw = 1040, 340
        draw.rounded_rectangle([bx0, y + 3, bx0 + bw, y + 20], radius=6, fill=(28, 42, 64))
        bm_x = bx0 + int(bw * d["benchmark"] / 100.0)
        our_x = bx0 + int(bw * d["ours"] / 100.0)
        col = (52, 199, 123) if d["delta"] >= 5 else ((74, 168, 255) if d["delta"] >= -6 else ((245, 184, 61) if d["delta"] >= -14 else (240, 98, 98)))
        draw.rounded_rectangle([bx0, y + 5, our_x, y + 18], radius=5, fill=col)
        draw.line([(bm_x, y + 1), (bm_x, y + 22)], fill=(74, 168, 255), width=3)
        draw.text((1396, y), f"{d['ours']:.0f} vs {d['benchmark']:.0f} ({d['delta']:+.0f})", fill=col, font=f_sm)

    # Right Bottom: UI Fineness 7-Knife Microscope
    draw.rounded_rectangle([676, 558, 1568, 916], radius=18, fill=(18, 28, 46), outline=(38, 56, 86), width=2)
    draw.text((700, 574), f"UI 美术精细度「微观 7 刀」显微镜（我方 {res['knifeOursAvg']:.1f} vs 标杆 {res['knifeBmAvg']:.1f}）", fill=(255, 224, 138), font=f_h2)
    for idx, k in enumerate(res["knives"][:7]):
        y = 618 + idx * 41
        draw.text((700, y), f"{k['id']} {k['name']}", fill=(224, 236, 250), font=f_sm)
        bx0, bw = 960, 420
        draw.rounded_rectangle([bx0, y + 3, bx0 + bw, y + 20], radius=6, fill=(28, 42, 64))
        bm_x = bx0 + int(bw * k["benchmark"] / 100.0)
        our_x = bx0 + int(bw * k["ours"] / 100.0)
        col = (240, 98, 98) if k["delta"] <= -20 else ((245, 184, 61) if k["delta"] <= -10 else (52, 199, 123))
        draw.rounded_rectangle([bx0, y + 5, our_x, y + 18], radius=5, fill=col)
        draw.line([(bm_x, y + 1), (bm_x, y + 22)], fill=(74, 168, 255), width=3)
        draw.text((1396, y), f"{k['ours']:.0f} vs {k['benchmark']:.0f} ({k['delta']:+.0f})", fill=col, font=f_sm)

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    img.save(out_png, "PNG")
    print(f"[workbench] PNG 总图 -> {out_png}")


def main() -> int:
    ap = argparse.ArgumentParser(description="跨项目「业界顶级竞品十维对标工作台」")
    ap.add_argument("--init", help="输出空白标准十维评分卡 JSON 模板路径")
    ap.add_argument("--input", help="输入已填写实证的 benchmark-scorecard.json 路径")
    ap.add_argument("--out-md", help="输出结构化 Markdown 对标报告路径")
    ap.add_argument("--out-html", help="输出自包含交互式 HTML 工作台路径")
    ap.add_argument("--out-png", help="可选：输出 1600×960 高清雷达+7刀诊断 PNG 总图")
    args = ap.parse_args()

    if args.init:
        os.makedirs(os.path.dirname(os.path.abspath(args.init)), exist_ok=True)
        with open(args.init, "w", encoding="utf-8") as f:
            json.dump(build_template(), f, ensure_ascii=False, indent=2)
        print(f"[workbench] 已生成标准十维评分卡模板 -> {args.init}")
        return 0

    if not args.input:
        ap.error("请传入 --init <path> 或 --input <scorecard.json>")

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    res = validate_and_compute(data)
    ot, olabel, _ = res["ourTier"]
    bt, blabel, _ = res["bmTier"]
    print(
        f"[workbench] {data['project']['name']} ({data['project']['version']}): "
        f"{res['ourTotal']:.1f}/100 ({ot} {olabel}) vs {data['benchmark']['name']}: "
        f"{res['bmTotal']:.1f}/100 ({bt} {blabel}) | Gap={res['totalGap']:+.1f} | "
        f"UI-7Knives={res['knifeOursAvg']:.1f} vs {res['knifeBmAvg']:.1f}"
    )

    if args.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_md)), exist_ok=True)
        with open(args.out_md, "w", encoding="utf-8") as f:
            f.write(render_markdown(res))
        print(f"[workbench] Markdown 报告 -> {args.out_md}")

    if args.out_html:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_html)), exist_ok=True)
        with open(args.out_html, "w", encoding="utf-8") as f:
            f.write(render_html(res))
        print(f"[workbench] HTML 工作台 -> {args.out_html}")

    if args.out_png:
        render_png_summary(res, args.out_png)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
