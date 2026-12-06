#!/usr/bin/env python3
"""
零依赖买量投放报表审计与 48h 止损/放量草稿建议脚本（Draft-Only，绝不调用任何投放写 API）
支持两种输入（按扩展名自动识别）：
  1. CSV 报表：campaign,channel,spend_cny,impressions,clicks,installs,d1_rev_cny,d7_rev_cny,hours_live
  2. game-analysis `/api/publishing/digest` 导出的 JSON（自动抽取 channel_groups / campaign_rows）
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def load_rows(p: Path) -> list[dict]:
    rows: list[dict] = []
    if p.suffix.lower() == ".json":
        doc = json.loads(p.read_text(encoding="utf-8"))
        src = doc.get("campaign_rows") or doc.get("channel_groups") or (doc if isinstance(doc, list) else [])
        for r in src:
            name = str(r.get("campaign") or r.get("label") or r.get("channel_group") or "").strip()
            if not name:
                continue
            spend = float(r.get("spend_cny") or r.get("cost_cny") or 0)
            users = int(float(r.get("installs") or r.get("new_users") or 0))
            est_rev = float(r.get("d1_rev_cny") or r.get("ad_revenue_estimated_cny") or 0)
            d7_rev = float(r.get("d7_rev_cny") or est_rev)
            rows.append(
                {
                    "campaign": name,
                    "channel": str(r.get("channel") or r.get("channel_group") or "-").strip(),
                    "spend": spend,
                    "imp": int(float(r.get("impressions") or 0)),
                    "clicks": int(float(r.get("clicks") or 0)),
                    "installs": users,
                    "d1_rev": est_rev,
                    "d7_rev": d7_rev,
                    "hours": float(r.get("hours_live") or (float(r.get("sample_days") or 2) * 24.0)),
                }
            )
        return rows

    with p.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not r.get("campaign"):
                continue
            rows.append(
                {
                    "campaign": r["campaign"].strip(),
                    "channel": str(r.get("channel", "-")).strip(),
                    "spend": float(r.get("spend_cny", 0) or 0),
                    "imp": int(float(r.get("impressions", 0) or 0)),
                    "clicks": int(float(r.get("clicks", 0) or 0)),
                    "installs": int(float(r.get("installs", 0) or 0)),
                    "d1_rev": float(r.get("d1_rev_cny", 0) or 0),
                    "d7_rev": float(r.get("d7_rev_cny", 0) or 0),
                    "hours": float(r.get("hours_live", 0) or 0),
                }
            )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="买量投放 ROAS 审计与 48h 止损/放量草稿建议（Draft-Only）")
    ap.add_argument("csv_file", help="投放计划报表 CSV 或 game-analysis digest JSON 文件")
    ap.add_argument("--max-cpi", type=float, required=True, help="目标上限 CPI（元）")
    ap.add_argument("--min-d1-roas", type=float, default=0.30, help="目标 D1 ROAS（小数，默认 0.30）")
    ap.add_argument("--min-d7-roas", type=float, default=0.75, help="目标 D7 ROAS（小数，默认 0.75）")
    ap.add_argument("--kill-hours", type=float, default=48.0, help="止损观察窗口（小时，默认 48）")
    args = ap.parse_args()

    p = Path(args.csv_file)
    if not p.exists():
        print(f"错误：文件不存在: {p}", file=sys.stderr)
        return 1

    rows = load_rows(p)
    if not rows:
        print("错误：未解析到有效投放数据行。", file=sys.stderr)
        return 1

    print(f"# 买量计划审计报告 [DRAFT-ONLY 仅供人工审批]（源文件：`{p.name}`）\n")
    print(
        f"- 护栏阈值：`上限 CPI ≤ ¥{args.max_cpi:.2f}` · `目标 D1 ROAS ≥ {args.min_d1_roas*100:.0f}%` · "
        f"`目标 D7 ROAS ≥ {args.min_d7_roas*100:.0f}%` · `止损窗口 {args.kill_hours:.0f}h`\n"
    )
    print("| 计划 | 渠道 | 在投(h) | 消耗(¥) | CTR | CPI(¥) | D1 ROAS | D7 ROAS | 建议动作 (Draft) |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---|")

    tot_spend = tot_inst = 0.0
    tot_d1 = tot_d7 = 0.0
    kills: list[str] = []
    scales: list[str] = []

    for r in rows:
        sp, imp, clk, inst, d1r, d7r, hrs = (
            r["spend"], r["imp"], r["clicks"], r["installs"], r["d1_rev"], r["d7_rev"], r["hours"]
        )
        tot_spend += sp
        tot_inst += inst
        tot_d1 += d1r
        tot_d7 += d7r

        ctr = (clk / imp * 100.0) if imp > 0 else 0.0
        cpi = (sp / inst) if inst > 0 else float("inf")
        d1_roas = (d1r / sp) if sp > 0 else 0.0
        d7_roas = (d7r / sp) if sp > 0 else 0.0

        if hrs < 24.0 or sp < args.max_cpi * 10:
            action = "⏳ [LEARN] 冷启观察"
        elif hrs >= args.kill_hours and (cpi > args.max_cpi * 1.35 or d1_roas < args.min_d1_roas * 0.70):
            action = "🔴 [KILL] 建议关停止损"
            kills.append(f"`{r['campaign']}` ({r['channel']}): 消耗 ¥{sp:.0f}, CPI=¥{cpi:.2f}, D1 ROAS={d1_roas*100:.1f}%")
        elif cpi <= args.max_cpi and d1_roas >= args.min_d1_roas and (hrs < 168 or d7_roas >= args.min_d7_roas):
            action = "🟢 [SCALE] 建议+20%~30%预算"
            scales.append(f"`{r['campaign']}` ({r['channel']}): CPI=¥{cpi:.2f}, D1 ROAS={d1_roas*100:.1f}%, D7 ROAS={d7_roas*100:.1f}%")
        else:
            action = "🟡 [WATCH] 换素材/观察"

        cpi_str = f"{cpi:.2f}" if cpi != float("inf") else "∞"
        print(
            f"| `{r['campaign']}` | {r['channel']} | {hrs:.0f} | {sp:.0f} | {ctr:.2f}% | {cpi_str} | "
            f"{d1_roas*100:.1f}% | {d7_roas*100:.1f}% | {action} |"
        )

    bl_cpi = (tot_spend / tot_inst) if tot_inst > 0 else 0.0
    bl_d1 = (tot_d1 / tot_spend * 100.0) if tot_spend > 0 else 0.0
    bl_d7 = (tot_d7 / tot_spend * 100.0) if tot_spend > 0 else 0.0
    print(
        f"\n- **大盘汇总**：总消耗 `¥{tot_spend:.0f}` | 总新增 `{int(tot_inst):,}` | "
        f"综合 CPI `¥{bl_cpi:.2f}` | 综合 D1 ROAS `{bl_d1:.1f}%` | 综合 D7 ROAS `{bl_d7:.1f}%`"
    )
    print(f"- **待审批止损计划**：{len(kills)} 个 | **待审批放量计划**：{len(scales)} 个")
    for k in kills:
        print(f"  - 🔴 KILL: {k}")
    for sc in scales:
        print(f"  - 🟢 SCALE (+20%~30%): {sc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
