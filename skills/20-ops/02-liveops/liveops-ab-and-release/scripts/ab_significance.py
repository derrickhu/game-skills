#!/usr/bin/env python3
"""
零依赖 A/B 实验样本量估算与双比例显著性 Z 检验脚本（Python 3.9+）
"""
from __future__ import annotations

import argparse
import math
import sys


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def z_crit_two_sided(alpha: float) -> float:
    # 常用显著性水平精确查表 + 二分近似兜底
    table = {0.10: 1.6448536, 0.05: 1.9599640, 0.01: 2.5758293}
    if alpha in table:
        return table[alpha]
    target = 1.0 - alpha / 2.0
    lo, hi = 0.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if norm_cdf(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def z_power(power: float) -> float:
    target = power
    lo, hi = 0.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if norm_cdf(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def cmd_size(args: argparse.Namespace) -> int:
    p1 = args.baseline
    delta = args.mde
    p2 = p1 + delta
    if not (0.0 < p1 < 1.0) or not (0.0 < p2 < 1.0) or delta == 0:
        print("错误：baseline 与 baseline+mde 必须位于 (0, 1) 且 mde != 0", file=sys.stderr)
        return 1
    za = z_crit_two_sided(args.alpha)
    zb = z_power(args.power)
    p_bar = (p1 + p2) / 2.0
    num = (za * math.sqrt(2 * p_bar * (1 - p_bar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    n_per_group = math.ceil(num / (delta ** 2))
    print("# A/B 实验最小样本量估算\n")
    print(f"- 基线转化率 (`p1`)：`{p1 * 100:.2f}%`")
    print(f"- 最小可探测绝对提升 (`MDE`)：`{delta * 100:+.2f}pp` → 目标 `{p2 * 100:.2f}%`")
    print(f"- 显著性水平 `alpha = {args.alpha}` | 统计功效 `power = {args.power}`")
    print(f"- **每组最少需要样本量：`{n_per_group:,}`**（A+B 两组共需 **`{n_per_group * 2:,}`**）")
    if args.daily_new and args.daily_new > 0:
        days = math.ceil((n_per_group * 2) / args.daily_new)
        print(f"- 按日均有效入桶 `{args.daily_new:,}` 人计，至少需连续运行 **`{max(7, days)}` 天**（含至少 1 个完整周周期）")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    if args.a_total <= 0 or args.b_total <= 0:
        print("错误：a-total 与 b-total 必须为正整数", file=sys.stderr)
        return 1
    pa = args.a_conv / args.a_total
    pb = args.b_conv / args.b_total
    diff = pb - pa
    rel_lift = (diff / pa * 100.0) if pa > 0 else 0.0

    p_pool = (args.a_conv + args.b_conv) / (args.a_total + args.b_total)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / args.a_total + 1.0 / args.b_total))
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = 2.0 * (1.0 - norm_cdf(abs(z)))

    se_unpooled = math.sqrt(pa * (1.0 - pa) / args.a_total + pb * (1.0 - pb) / args.b_total)
    zc = z_crit_two_sided(args.alpha)
    ci_lo = diff - zc * se_unpooled
    ci_hi = diff + zc * se_unpooled
    sig = p_val < args.alpha

    print("# A/B 实验双比例显著性检验结果\n")
    print(f"| 分组 | 转化人数 | 总样本 (N) | 转化率 |")
    print(f"|---|---:|---:|---:|")
    print(f"| A (对照组) | {args.a_conv:,} | {args.a_total:,} | {pa * 100:.2f}% |")
    print(f"| B (实验组) | {args.b_conv:,} | {args.b_total:,} | {pb * 100:.2f}% |")
    print("")
    print(f"- 绝对差值 (`B - A`)：**`{diff * 100:+.2f}pp`**（相对变化 `{rel_lift:+.2f}%`）")
    print(f"- 95% 置信区间：`[{ci_lo * 100:+.2f}pp, {ci_hi * 100:+.2f}pp]`")
    print(f"- Z 统计量：`{z:.4f}` | 双侧 `p-value = {p_val:.6f}`（阈值 `alpha = {args.alpha}`）")
    verdict = "✅ 统计显著" if sig else "⚠️ 未达统计显著（不可据此宣称胜出，建议继续攒样或判定持平）"
    print(f"- **结论**：{verdict}")
    if min(args.a_total, args.b_total) < 100:
        print("- 🟡 低样本警示：存在单组样本量 < 100，正态近似不可靠。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="A/B 实验样本量与双比例显著性检验")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sz = sub.add_parser("size", help="估算每组最小样本量")
    p_sz.add_argument("--baseline", type=float, required=True, help="基线转化率，如 0.30")
    p_sz.add_argument("--mde", type=float, required=True, help="期望探测的绝对提升，如 0.03")
    p_sz.add_argument("--alpha", type=float, default=0.05)
    p_sz.add_argument("--power", type=float, default=0.80)
    p_sz.add_argument("--daily-new", type=int, default=0, help="可选：日均入桶总人数，用于估算天数")

    p_t = sub.add_parser("test", help="双比例 Z 检验")
    p_t.add_argument("--a-conv", type=int, required=True)
    p_t.add_argument("--a-total", type=int, required=True)
    p_t.add_argument("--b-conv", type=int, required=True)
    p_t.add_argument("--b-total", type=int, required=True)
    p_t.add_argument("--alpha", type=float, default=0.05)

    args = ap.parse_args()
    return cmd_size(args) if args.cmd == "size" else cmd_test(args)


if __name__ == "__main__":
    raise SystemExit(main())
