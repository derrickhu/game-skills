#!/usr/bin/env python3
"""
零依赖小游戏广告点位漏斗与 eCPM 诊断脚本（Python 3.9+）
输入 CSV 列：placement,requests,fills,impressions,completions,revenue_cny,dau
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description="小游戏 IAA 广告点位漏斗与 eCPM 自动诊断")
    ap.add_argument("csv_file", help="广告点位报表 CSV 文件")
    ap.add_argument("--min-fill", type=float, default=0.80, help="填充率告警线（默认 0.80）")
    ap.add_argument("--min-show", type=float, default=0.75, help="展示率告警线（默认 0.75）")
    ap.add_argument("--min-complete", type=float, default=0.85, help="完播率告警线（默认 0.85）")
    ap.add_argument("--min-ecpm", type=float, default=15.0, help="eCPM 告警线（人民币元，默认 15.0）")
    args = ap.parse_args()

    p = Path(args.csv_file)
    if not p.exists():
        print(f"错误：文件不存在: {p}", file=sys.stderr)
        return 1

    rows = []
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not r.get("placement"):
                continue
            rows.append(
                {
                    "placement": r["placement"].strip(),
                    "requests": int(float(r.get("requests", 0) or 0)),
                    "fills": int(float(r.get("fills", 0) or 0)),
                    "impressions": int(float(r.get("impressions", 0) or 0)),
                    "completions": int(float(r.get("completions", 0) or 0)),
                    "revenue": float(r.get("revenue_cny", 0) or 0),
                    "dau": int(float(r.get("dau", 0) or 0)),
                }
            )
    if not rows:
        print("错误：未解析到有效广告位数据行。", file=sys.stderr)
        return 1

    print(f"# IAA 广告点位变现诊断报告（源文件：`{p.name}`）\n")
    print("| 广告位 | 展示量 | 填充率 | 展示率 | 完播率 | eCPM (¥) | 人均展示 | 收入 (¥) | 状态 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---|")

    tot_imp = 0
    tot_rev = 0.0
    max_dau = max(r["dau"] for r in rows)
    alerts: list[str] = []

    for r in rows:
        req, fill, imp, comp, rev, dau = (
            r["requests"],
            r["fills"],
            r["impressions"],
            r["completions"],
            r["revenue"],
            r["dau"],
        )
        tot_imp += imp
        tot_rev += rev
        fill_r = (fill / req) if req > 0 else 0.0
        show_r = (imp / fill) if fill > 0 else 0.0
        comp_r = (comp / imp) if imp > 0 else 0.0
        ecpm = (rev / imp * 1000.0) if imp > 0 else 0.0
        views_dau = (imp / dau) if dau > 0 else 0.0

        flags: list[str] = []
        if req > 0 and fill_r < args.min_fill:
            flags.append("🔴低填充")
            alerts.append(f"`{r['placement']}` 填充率仅 {fill_r * 100:.1f}%（< {args.min_fill * 100:.0f}%），请查广告位 ID / 预加载 / multiton。")
        if fill > 0 and show_r < args.min_show:
            flags.append("🟠低展示")
            alerts.append(f"`{r['placement']}` 展示率仅 {show_r * 100:.1f}%（< {args.min_show * 100:.0f}%），疑为加载慢导致用户放弃。")
        if imp > 0 and comp_r < args.min_complete:
            flags.append("🟠低完播")
            alerts.append(f"`{r['placement']}` 完播率仅 {comp_r * 100:.1f}%（< {args.min_complete * 100:.0f}%），奖励吸引力偏弱或广告过长。")
        if imp >= 100 and ecpm < args.min_ecpm:
            flags.append("🟡低eCPM")
            alerts.append(f"`{r['placement']}` eCPM=¥{ecpm:.2f}（< ¥{args.min_ecpm:.1f}），请按渠道/频次拆查衰减。")
        if imp < 100:
            flags.append("🟡低样本")

        status = " ".join(flags) if flags else "✅健康"
        print(
            f"| `{r['placement']}` | {imp:,} | {fill_r * 100:.1f}% | {show_r * 100:.1f}% | "
            f"{comp_r * 100:.1f}% | {ecpm:.2f} | {views_dau:.2f} | {rev:.2f} | {status} |"
        )

    blend_ecpm = (tot_rev / tot_imp * 1000.0) if tot_imp > 0 else 0.0
    arpdau = (tot_rev / max_dau) if max_dau > 0 else 0.0
    tot_views_dau = (tot_imp / max_dau) if max_dau > 0 else 0.0
    print("")
    print(
        f"- **大盘汇总**：总展示 `{tot_imp:,}` | 总收入 `¥{tot_rev:.2f}` | "
        f"综合 eCPM `¥{blend_ecpm:.2f}` | 人均展示 `{tot_views_dau:.2f}` | IAA ARPDAU `¥{arpdau:.3f}`（按 DAU={max_dau:,}）\n"
    )
    print("## 关键排查建议\n")
    if alerts:
        for a in alerts:
            print(f"- {a}")
    else:
        print("- 全部广告位漏斗与 eCPM 指标处于健康阈值内。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
