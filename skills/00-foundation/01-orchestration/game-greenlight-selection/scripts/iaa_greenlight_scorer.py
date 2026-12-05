#!/usr/bin/env python3
"""
零依赖纯 IAA 小游戏立项选品评分与双平台单位经济压力测试引擎（Python 3.9+）
口径严格对齐 2026 微信 / 抖音官方政策：
1. 微信小游戏：后台显示为分成前毛 eCPM；普通小游戏基础 50% 现金分成；买量长线激励 1-180天 35% 广告金（或 1-30天 40%）。
2. 抖音小游戏：后台显示为分成前毛 eCPM；投广场景 90% 现金 + 5% 投放金（非投广自然量 60% 现金）。
3. 激励视频单日同用户 eCPM 阶梯衰减：1-3次 100%，4-6次 78%，7-10次 58%，>10次 40%。
4. 强制校验 5 条一票否决（含 V2 自动财务倒挂拦截）+ 6 维 100 分量化评分 + 悲观/基准/乐观三情景压测。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

WEIGHTS = {
    "marketability": 25,
    "native_iaa": 20,
    "retention_meta": 20,
    "window_edge": 15,
    "studio_fit": 10,
    "risk_upside": 10,
}

VETO_LABELS = {
    "V1_compliance_ip": "V1 合规与版权死线",
    "V2_unit_econ_broken": "V2 单位经济倒挂死线",
    "V3_3s_hook_unclear": "V3 首屏3秒不可理解死线",
    "V4_non_native_iaa": "V4 激励点非原生死线",
    "V5_velocity_mismatch": "V5 产能与窗口错配死线",
    "V6_domestic_saturated": "V6 国内双端饱和红海死线",
}


def fit_power_law(d1: float, d7: float, d30: float | None = None) -> tuple[float, float]:
    """拟合幂律留存曲线 R(t) = a * t^(-b) (t >= 1, R(0) = 1.0)。"""
    pts = [(1.0, d1), (7.0, d7)]
    if d30 is not None and d30 > 0:
        pts.append((30.0, d30))
    xs = [math.log(t) for t, _ in pts]
    ys = [math.log(r) for _, r in pts]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    var_x = sum((x - mx) ** 2 for x in xs)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = cov / var_x if var_x > 0 else -0.5
    b = max(0.05, -slope)
    a = math.exp(my + b * mx)
    return a, b


def effective_gross_arpdau(ipu: float, gross_rv_ecpm: float, other_ad_gross_arpdau: float = 0.045) -> tuple[float, float]:
    """
    计算考虑单日同用户 eCPM 边际衰减后的「分成前毛 ARPDAU」（元）与衰减后等效毛 eCPM（元）。
    衰减阶梯：1-3次 100%，4-6次 78%，7-10次 58%，>10次 40%。
    """
    tiers = [(3.0, 1.00), (3.0, 0.78), (4.0, 0.58), (1e9, 0.40)]
    rem = max(0.0, ipu)
    weighted_impr = 0.0
    for cap, mult in tiers:
        if rem <= 0:
            break
        take = min(rem, cap)
        weighted_impr += take * mult
        rem -= take
    rev_rewarded = weighted_impr * (gross_rv_ecpm / 1000.0)
    gross_arpdau = rev_rewarded + max(0.0, other_ad_gross_arpdau)
    eff_ecpm = (rev_rewarded / ipu * 1000.0) if ipu > 0 else 0.0
    return gross_arpdau, eff_ecpm


def simulate_scenario(
    d1: float,
    d7: float,
    d30: float | None,
    ipu: float,
    wx_gross_ecpm: float,
    wx_cpi: float,
    dy_gross_ecpm: float | None = None,
    dy_cpi: float | None = None,
    other_ad_gross_arpdau: float = 0.045,
    k_factor: float = 0.15,
    wx_cash_share: float = 0.50,
    wx_inc_180: float = 0.35,
    wx_inc_30: float = 0.40,
    dy_paid_cash_share: float = 0.90,
    dy_ad_credit_share: float = 0.05,
    horizon: int = 180,
) -> dict[str, Any]:
    a, b = fit_power_law(d1, d7, d30)
    if dy_gross_ecpm is None:
        dy_gross_ecpm = wx_gross_ecpm * 1.65
    if dy_cpi is None:
        dy_cpi = wx_cpi * 1.80

    wx_gross_arpdau, wx_eff_ecpm = effective_gross_arpdau(ipu, wx_gross_ecpm, other_ad_gross_arpdau)
    dy_gross_arpdau, dy_eff_ecpm = effective_gross_arpdau(ipu, dy_gross_ecpm, other_ad_gross_arpdau * 1.4)

    lt: dict[int, float] = {0: 1.0}
    cum_lt = 1.0

    payback_wx_cash: int | None = None
    payback_wx_180: int | None = None
    payback_wx_180_blended: int | None = None
    payback_dy_total: int | None = None
    payback_dy_blended: int | None = None

    eff_wx_cpi_blended = wx_cpi / (1.0 + max(0.0, k_factor))
    eff_dy_cpi_blended = dy_cpi / (1.0 + max(0.0, k_factor))

    daily_wx_cash: dict[int, float] = {}
    daily_wx_180: dict[int, float] = {}
    daily_dy_total: dict[int, float] = {}

    wx_opt30_at_180 = 0.0
    wx_opt180_at_180 = 0.0

    for day in range(0, horizon + 1):
        if day > 0:
            ret = min(1.0, max(0.0, a * (day ** (-b))))
            cum_lt += ret
            lt[day] = cum_lt

        wx_gross_ltv = cum_lt * wx_gross_arpdau
        wx_cash = wx_gross_ltv * wx_cash_share
        wx_180 = wx_gross_ltv * (wx_cash_share + wx_inc_180)

        dy_gross_ltv = cum_lt * dy_gross_arpdau
        dy_total = dy_gross_ltv * (dy_paid_cash_share + dy_ad_credit_share)

        daily_wx_cash[day] = wx_cash
        daily_wx_180[day] = wx_180
        daily_dy_total[day] = dy_total

        if day == 180:
            lt_30 = lt[30]
            wx_opt30_at_180 = (lt_30 * wx_gross_arpdau * (wx_cash_share + wx_inc_30)) + (
                (cum_lt - lt_30) * wx_gross_arpdau * wx_cash_share
            )
            wx_opt180_at_180 = wx_180

        if payback_wx_cash is None and wx_cash >= wx_cpi:
            payback_wx_cash = day
        if payback_wx_180 is None and wx_180 >= wx_cpi:
            payback_wx_180 = day
        if payback_wx_180_blended is None and wx_180 >= eff_wx_cpi_blended:
            payback_wx_180_blended = day
        if payback_dy_total is None and dy_total >= dy_cpi:
            payback_dy_total = day
        if payback_dy_blended is None and dy_total >= eff_dy_cpi_blended:
            payback_dy_blended = day

    lt_ratio_180_30 = lt[180] / lt[30] if lt[30] > 0 else 1.0
    better_wx_option = "180天35%长线激励" if wx_opt180_at_180 >= wx_opt30_at_180 else "30天40%快回收激励"

    return {
        "a": a,
        "b": b,
        "wx_gross_arpdau": wx_gross_arpdau,
        "wx_eff_ecpm": wx_eff_ecpm,
        "dy_gross_arpdau": dy_gross_arpdau,
        "dy_eff_ecpm": dy_eff_ecpm,
        "wx_cpi": wx_cpi,
        "dy_cpi": dy_cpi,
        "eff_wx_cpi_blended": eff_wx_cpi_blended,
        "k_factor": k_factor,
        "lt": {d: lt[d] for d in (1, 7, 14, 30, 90, 180)},
        "wx_cash_ltv": {d: daily_wx_cash[d] for d in (1, 7, 14, 30, 90, 180)},
        "wx_180_ltv": {d: daily_wx_180[d] for d in (1, 7, 14, 30, 90, 180)},
        "dy_total_ltv": {d: daily_dy_total[d] for d in (1, 7, 14, 30, 90, 180)},
        "wx_cash_roas": {d: daily_wx_cash[d] / wx_cpi * 100.0 for d in (1, 7, 14, 30, 90, 180)},
        "wx_180_roas": {d: daily_wx_180[d] / wx_cpi * 100.0 for d in (1, 7, 14, 30, 90, 180)},
        "wx_180_blended_roas": {d: daily_wx_180[d] / eff_wx_cpi_blended * 100.0 for d in (1, 7, 14, 30, 90, 180)},
        "dy_total_roas": {d: daily_dy_total[d] / dy_cpi * 100.0 for d in (1, 7, 14, 30, 90, 180)},
        "dy_blended_roas": {d: daily_dy_total[d] / eff_dy_cpi_blended * 100.0 for d in (1, 7, 14, 30, 90, 180)},
        "payback_wx_cash": payback_wx_cash,
        "payback_wx_180": payback_wx_180,
        "payback_wx_180_blended": payback_wx_180_blended,
        "payback_dy_total": payback_dy_total,
        "payback_dy_blended": payback_dy_blended,
        "lt_ratio_180_30": lt_ratio_180_30,
        "wx_opt30_at_180": wx_opt30_at_180,
        "wx_opt180_at_180": wx_opt180_at_180,
        "better_wx_option": better_wx_option,
    }


def evaluate_candidate(cand: dict[str, Any]) -> dict[str, Any]:
    scores = dict(cand["scores"])
    saturation = cand.get("saturation", {})
    dom_months = float(saturation.get("domestic_age_months", 0))
    dom_clones = int(saturation.get("domestic_clones_est", 0))
    has_structural_fusion = bool(saturation.get("has_structural_fusion", False))
    saturation_warning = ""

    # Domestic Saturation Audit Gate: if base mechanic >4 months in WeChat/Douyin with >=10 clones
    # and no structural multi-mechanic fusion / aesthetic blue-ocean shift, hard-cap window_edge <= 6
    if dom_months > 4 and dom_clones >= 10 and not has_structural_fusion:
        if float(scores.get("window_edge", 0)) > 6:
            saturation_warning = (
                f"饱和度强纠偏：母玩法国内已上线 {dom_months:.0f} 月且换皮约 {dom_clones}+ 款，"
                f"窗口分由 {scores['window_edge']} 自动封顶压至 6"
            )
            scores["window_edge"] = 6

    total_score = 0.0
    for key, max_pts in WEIGHTS.items():
        val = float(scores.get(key, 0))
        if val < 0 or val > max_pts:
            raise ValueError(f"{cand['id']} 维度 {key} 分值 {val} 超出 [0, {max_pts}]")
        total_score += val

    econ = cand["economics"]
    base_cfg = econ["base"]
    dy_ecpm_base = base_cfg.get("dy_gross_ecpm", base_cfg["wx_gross_ecpm"] * 1.65)
    dy_cpi_base = base_cfg.get("dy_cpi", base_cfg["wx_cpi"] * 1.80)

    pess_cfg = econ.get(
        "pessimistic",
        {
            "d1": max(0.10, base_cfg["d1"] * 0.84),
            "d7": max(0.02, base_cfg["d7"] * 0.75),
            "d30": max(0.005, base_cfg.get("d30", base_cfg["d7"] * 0.30) * 0.68),
            "ipu": max(1.5, base_cfg["ipu"] * 0.82),
            "wx_gross_ecpm": base_cfg["wx_gross_ecpm"] * 0.82,
            "wx_cpi": base_cfg["wx_cpi"] * 1.25,
            "dy_gross_ecpm": dy_ecpm_base * 0.82,
            "dy_cpi": dy_cpi_base * 1.25,
            "k_factor": max(0.0, base_cfg.get("k_factor", 0.15) * 0.5),
            "other_ad_gross_arpdau": base_cfg.get("other_ad_gross_arpdau", 0.045) * 0.8,
        },
    )
    opt_cfg = econ.get(
        "optimistic",
        {
            "d1": min(0.65, base_cfg["d1"] * 1.10),
            "d7": min(0.35, base_cfg["d7"] * 1.18),
            "d30": min(0.18, base_cfg.get("d30", base_cfg["d7"] * 0.32) * 1.22),
            "ipu": base_cfg["ipu"] * 1.12,
            "wx_gross_ecpm": base_cfg["wx_gross_ecpm"] * 1.15,
            "wx_cpi": max(0.5, base_cfg["wx_cpi"] * 0.80),
            "dy_gross_ecpm": dy_ecpm_base * 1.15,
            "dy_cpi": max(0.8, dy_cpi_base * 0.80),
            "k_factor": base_cfg.get("k_factor", 0.15) * 1.4,
            "other_ad_gross_arpdau": base_cfg.get("other_ad_gross_arpdau", 0.045) * 1.2,
        },
    )

    sim_pess = simulate_scenario(**pess_cfg)
    sim_base = simulate_scenario(**base_cfg)
    sim_opt = simulate_scenario(**opt_cfg)

    triggered_vetoes: list[str] = []
    manual_vetoes = cand.get("vetoes", {})
    for vk, label in VETO_LABELS.items():
        if manual_vetoes.get(vk, False):
            triggered_vetoes.append(label)

    # Auto V2 rule: in base scenario, WeChat D30 total-with-incentive LTV < 0.75 * wx_cpi
    # OR both WeChat 180d payback > 45d and Douyin paid payback > 45d
    wx_be_30 = sim_base["wx_180_ltv"][30]
    pb_wx = sim_base["payback_wx_180"]
    pb_dy = sim_base["payback_dy_total"]
    if wx_be_30 < base_cfg["wx_cpi"] * 0.75 or (
        (pb_wx is None or pb_wx > 45) and (pb_dy is None or pb_dy > 45)
    ):
        v2_label = VETO_LABELS["V2_unit_econ_broken"] + "（自动财务触发）"
        if not any(x.startswith("V2") for x in triggered_vetoes):
            triggered_vetoes.append(v2_label)

    # Auto V6 rule: extreme domestic saturation (>6 months & >=25 clones without structural fusion)
    if dom_months >= 6 and dom_clones >= 25 and not has_structural_fusion:
        v6_label = f"{VETO_LABELS['V6_domestic_saturated']}（已上线{dom_months:.0f}月/约{dom_clones}+换皮）"
        if not any(x.startswith("V6") for x in triggered_vetoes):
            triggered_vetoes.append(v6_label)

    if triggered_vetoes:
        verdict = "KILL（一票否决）"
    elif total_score >= 78:
        verdict = "GO（进入 Gate 0B 测款）"
    elif total_score >= 65:
        verdict = "WATCH（备选 / 仅限赛马）"
    else:
        verdict = "KILL（总分未过 65 线）"

    return {
        "id": cand["id"],
        "name": cand["name"],
        "genre": cand.get("genre", ""),
        "scores": scores,
        "total_score": total_score,
        "triggered_vetoes": triggered_vetoes,
        "saturation_warning": saturation_warning,
        "saturation": saturation,
        "verdict": verdict,
        "sim_pess": sim_pess,
        "sim_base": sim_base,
        "sim_opt": sim_opt,
        "notes": cand.get("notes", ""),
    }


def fmt_pb(day: int | None) -> str:
    return f"D{day}" if day is not None else ">180天"


def render_markdown(project: str, results: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append(f"# {project} 纯 IAA 立项选品确定性评分与双平台单位经济压测报告 `[模型推演]`\n")
    lines.append(
        "> **口径声明**：本表由 `iaa_greenlight_scorer.py` 确定性生成，输入参数源自 2026 微信直玩与抖音公开 `[行业基准]`，输出结果属 `[模型推演]`，绝非线上 `[实测数据]`。"
    )
    lines.append(
        "> **分成与衰减硬口径**：eCPM 为**分成前毛激励视频 eCPM**，已按 `1–3次 100% / 4–6次 78% / 7–10次 58% / >10次 40%` 阶梯衰减折算；微信按 `50% 现金 + 180天 35% 广告金`（并自动对比 `30天 40%`），抖音投广按 `90% 现金 + 5% 投放金`。\n"
    )

    ranked = sorted(results, key=lambda r: (len(r["triggered_vetoes"]) > 0, -r["total_score"]))
    lines.append("## 1. 候选总榜与六维评分卡（100 分制）\n")
    lines.append(
        "| 排名 | 候选项目 | 吸量(25) | 原生IAA(20) | 长留存(20) | 窗口代差(15) | 团队契合(10) | 风控弹性(10) | **总分** | 一票否决 | **Gate 0A 裁决** |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for idx, r in enumerate(ranked, 1):
        s = r["scores"]
        veto_str = "无" if not r["triggered_vetoes"] else "；".join(r["triggered_vetoes"])
        lines.append(
            f"| {idx} | **{r['name']}** | {s['marketability']:.0f} | {s['native_iaa']:.0f} | {s['retention_meta']:.0f} | "
            f"{s['window_edge']:.0f} | {s['studio_fit']:.0f} | {s['risk_upside']:.0f} | **{r['total_score']:.0f}** | {veto_str} | **{r['verdict']}** |"
        )

    lines.append("\n## 2. 纯 IAA 双平台三情景单位经济压力测试（悲观 / 基准 / 乐观）\n")
    for r in ranked:
        lines.append(f"### {r['name']}（{r['genre']} · 总分 {r['total_score']:.0f} · {r['verdict']}）\n")
        if r["notes"]:
            lines.append(f"- 核心定位：{r['notes']}")
        if r.get("saturation_warning"):
            lines.append(f"- ⚠️ **{r['saturation_warning']}**")
        sat = r.get("saturation", {})
        if sat:
            lines.append(
                f"- 国内双端饱和度实查：母玩法国内上线约 `{sat.get('domestic_age_months', '?')} 个月` · 估算换皮数 `{sat.get('domestic_clones_est', '?')}+ 款` · 具备结构性跨机制/题材代差：`{'是' if sat.get('has_structural_fusion') else '否'}`"
            )
        sb = r["sim_base"]
        lines.append(
            f"- 微信激励选档自动判定（基准）：`LT(180)/LT(30) = {sb['lt_ratio_180_30']:.2f}` → 推荐 **`{sb['better_wx_option']}`**"
            f"（180天档总价值 `¥{sb['wx_opt180_at_180']:.2f}` vs 30天档 `¥{sb['wx_opt30_at_180']:.2f}`）\n"
        )
        lines.append(
            "| 情景 | 微信CPI/毛eCPM | 微信毛ARPDAU | D7/D30/D180 LT | 微信D30裸现金ROAS | 微信D30含180激励ROAS | 微信含K D30 ROAS | 微信回本(纯买量/含K) | 抖音CPI/D30 ROAS/回本 | 微信D30盈亏CPI |"
        )
        lines.append("|---|---:|---:|---|---:|---:|---:|---|---|---:|")
        for label, sim in (("悲观", r["sim_pess"]), ("基准", r["sim_base"]), ("乐观", r["sim_opt"])):
            lt_str = f"{sim['lt'][7]:.2f} / {sim['lt'][30]:.2f} / {sim['lt'][180]:.2f}"
            lines.append(
                f"| {label} | ¥{sim['wx_cpi']:.2f} / ¥{sim['wx_eff_ecpm']:.0f} | ¥{sim['wx_gross_arpdau']:.3f} | {lt_str} | "
                f"{sim['wx_cash_roas'][30]:.1f}% | **{sim['wx_180_roas'][30]:.1f}%** | {sim['wx_180_blended_roas'][30]:.1f}% | "
                f"{fmt_pb(sim['payback_wx_180'])} / {fmt_pb(sim['payback_wx_180_blended'])} | "
                f"¥{sim['dy_cpi']:.2f} / {sim['dy_total_roas'][30]:.1f}% / {fmt_pb(sim['payback_dy_total'])} | ¥{sim['wx_180_ltv'][30]:.2f} |"
            )
        lines.append(
            f"\n> **现金流安全审计（基准）**：微信纯现金（50%）D30 ROAS = `{sb['wx_cash_roas'][30]:.1f}%`、D180 纯现金 ROAS = `{sb['wx_cash_roas'][180]:.1f}%`（纯现金独立回本 `{fmt_pb(sb['payback_wx_cash'])}`）；"
            f"抖音投广（90%现金+5%投放金）D7 ROAS = `{sb['dy_total_roas'][7]:.1f}%`、D30 ROAS = `{sb['dy_total_roas'][30]:.1f}%`（含 K 因子回本 `{fmt_pb(sb['payback_dy_blended'])}`）。\n"
        )

    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="纯 IAA 小游戏 Stage 0 立项选品评分与双平台单位经济压测工具")
    ap.add_argument("input_json", help="候选项目配置 JSON 文件路径")
    ap.add_argument("--out", default=None, help="可选：输出 Markdown 报告文件路径")
    args = ap.parse_args()

    src = Path(args.input_json)
    if not src.exists():
        print(f"错误：找不到输入文件 {src}", file=sys.stderr)
        return 1

    data = json.loads(src.read_text(encoding="utf-8"))
    project = data.get("project", src.stem)
    candidates = data.get("candidates", [])
    if not candidates:
        print("错误：JSON 中 candidates 列表为空。", file=sys.stderr)
        return 1

    results = [evaluate_candidate(c) for c in candidates]
    md = render_markdown(project, results)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"已生成立项评分与经济压测报告：{out_path}")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
