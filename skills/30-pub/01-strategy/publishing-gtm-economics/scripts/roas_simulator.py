#!/usr/bin/env python3
"""
零依赖发行单位经济（LT / LTV / ROAS / 回本天数 / 盈亏平衡 CPI）仿真脚本（Python 3.9+）
采用幂律留存曲线 R(t) = a * t^(-b) 拟合（t >= 1，R(0) = 1.0）。
"""
from __future__ import annotations

import argparse
import math
import sys


def fit_power_law(d1: float, d7: float, d30: float | None = None) -> tuple[float, float]:
    # R(t) = a * t^(-b), ln(R) = ln(a) - b * ln(t)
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


def simulate(
    d1: float,
    d7: float,
    d30: float | None,
    arpdau: float,
    cpi: float,
    net_share: float,
    rebate_rate: float,
    horizon: int = 180,
) -> dict[str, object]:
    a, b = fit_power_law(d1, d7, d30)
    lt_by_day: dict[int, float] = {}
    cum_lt = 1.0  # Day 0 install day = 1.0 active day
    lt_by_day[0] = cum_lt
    payback_bare: int | None = None
    payback_rebate: int | None = None
    eff_cpi = cpi * (1.0 - rebate_rate)

    for day in range(1, horizon + 1):
        ret = min(1.0, max(0.0, a * (day ** (-b))))
        cum_lt += ret
        lt_by_day[day] = cum_lt
        net_ltv = cum_lt * arpdau * net_share
        if payback_bare is None and net_ltv >= cpi:
            payback_bare = day
        if payback_rebate is None and net_ltv >= eff_cpi:
            payback_rebate = day

    return {
        "a": a,
        "b": b,
        "lt_by_day": lt_by_day,
        "payback_bare": payback_bare,
        "payback_rebate": payback_rebate,
        "eff_cpi": eff_cpi,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="游戏发行 LTV / ROAS / 回本周期单位经济仿真器")
    ap.add_argument("--d1", type=float, required=True, help="次日留存（小数，如 0.32）")
    ap.add_argument("--d7", type=float, required=True, help="7 日留存（小数，如 0.11）")
    ap.add_argument("--d30", type=float, default=None, help="可选：30 日留存（小数，如 0.04）")
    ap.add_argument("--arpdau", type=float, required=True, help="毛 ARPDAU（元）")
    ap.add_argument("--cpi", type=float, required=True, help="单用户买量成本 CPI（元）")
    ap.add_argument("--net-share", type=float, default=0.85, help="扣除分成/税费后的净到手比例（默认 0.85）")
    ap.add_argument("--rebate-rate", type=float, default=0.0, help="官方广告金返还等效降本比例（默认 0.0）")
    ap.add_argument("--organic-lift", type=float, default=0.0, help="免费/矩阵/CPS自然带量系数（如 0.30 表示每买 1 人额外带 0.30 自然新增，用于算 Blended CPI）")
    ap.add_argument("--l1-pass-rate", type=float, default=None, help="可选：实测第 1 关通关率（0-1），用于触发买量前产品漏水阀闸门检查")
    ap.add_argument("--ad-penetration", type=float, default=None, help="可选：实测日广告渗透率（0-1），用于触发变现漏水阀检查")
    args = ap.parse_args()

    if not (0 < args.d7 <= args.d1 < 1.0) or args.arpdau <= 0 or args.cpi <= 0:
        print("错误：请检查参数范围（0 < d7 <= d1 < 1，arpdau > 0，cpi > 0）。", file=sys.stderr)
        return 1

    res = simulate(args.d1, args.d7, args.d30, args.arpdau, args.cpi, args.net_share, args.rebate_rate)
    lt = res["lt_by_day"]
    assert isinstance(lt, dict)
    eff_cpi = float(res["eff_cpi"])
    blended_cpi = eff_cpi / (1.0 + max(0.0, args.organic_lift))

    print("# 发行单位经济测算报告 `[模型推演]`\n")
    print(
        f"- 输入参数：`D1={args.d1*100:.1f}%` · `D7={args.d7*100:.1f}%`"
        + (f" · `D30={args.d30*100:.1f}%`" if args.d30 else "")
        + f" · `ARPDAU=¥{args.arpdau:.3f}` · `买量 CPI=¥{args.cpi:.2f}` · `净分成={args.net_share*100:.0f}%`"
        + f" · `返还降本={args.rebate_rate*100:.0f}%` · `自然/矩阵带量系数={args.organic_lift:.2f}`（Blended CPI=¥{blended_cpi:.2f}）"
    )
    print(f"- 拟合留存幂律：`R(t) = {res['a']:.4f} * t^(-{res['b']:.4f})`\n")

    gate_blocks: list[str] = []
    if args.l1_pass_rate is not None and args.l1_pass_rate < 0.75:
        gate_blocks.append(f"L1 通关率 `{args.l1_pass_rate*100:.1f}% < 75%`（首关漏水严重，买量将浪费大量新客）")
    if args.ad_penetration is not None and args.ad_penetration < 0.35:
        gate_blocks.append(f"日广告渗透率 `{args.ad_penetration*100:.1f}% < 35%`（大盘零广告比例过高，单客回收不足）")
    if gate_blocks:
        print("> **🔴 [STOP-GATE 放量拦截]**：检测到产品漏水阀未关闭，**严禁开启大额付费买量**，请先按 `liveops-data-iteration` 止血再进测试池：")
        for b in gate_blocks:
            print(f"> - {b}")
        print("")

    print("| 周期 | 累计活跃天数 (LT) | 毛 LTV (¥) | 净 LTV (¥) | 裸 ROAS | 含激励 ROAS | 全渠道 Blended ROAS | 盈亏平衡 CPI (¥) |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for d in (1, 7, 14, 30, 60, 90, 180):
        c_lt = lt[d]
        g_ltv = c_lt * args.arpdau
        n_ltv = g_ltv * args.net_share
        roas_bare = n_ltv / args.cpi * 100.0
        roas_reb = (n_ltv / eff_cpi * 100.0) if eff_cpi > 0 else 0.0
        roas_blended = (n_ltv / blended_cpi * 100.0) if blended_cpi > 0 else 0.0
        print(
            f"| D{d} | {c_lt:.2f} | {g_ltv:.2f} | {n_ltv:.2f} | {roas_bare:.1f}% | {roas_reb:.1f}% | {roas_blended:.1f}% | {n_ltv:.2f} |"
        )

    pb_bare = res["payback_bare"]
    pb_reb = res["payback_rebate"]
    print("")
    print(f"- **裸回本周期**：{'第 ' + str(pb_bare) + ' 天' if pb_bare is not None else '> 180 天（未回本）'}")
    if args.rebate_rate > 0:
        print(f"- **含激励回本周期**：{'第 ' + str(pb_reb) + ' 天' if pb_reb is not None else '> 180 天（未回本）'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
