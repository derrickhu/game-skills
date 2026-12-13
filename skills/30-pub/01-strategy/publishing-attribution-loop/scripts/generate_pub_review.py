#!/usr/bin/env python3
"""
Omni-Channel Publishing Review & Feedback Loop Generator (Python 3.9+ stdlib).

Consumes a game-analysis `/api/publishing/digest` JSON response (via --file or --url)
and emits a deterministic executive publishing report + Draft-Only feedback actions
for ua-creative-factory, channel-creator-publishing, ua-campaign-ops, and liveops-data-iteration.

Usage:
  python3 generate_pub_review.py --file digest.json --target-cpi 3.5 --target-d1 0.22
  python3 generate_pub_review.py --url "http://127.0.0.1:3001/api/publishing/digest?game_key=biehuang&days=7"
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any


def load_digest(file_path: str | None, url: str | None) -> dict[str, Any]:
    if file_path:
        return json.loads(Path(file_path).expanduser().resolve().read_text(encoding="utf-8"))
    if url:
        with urllib.request.urlopen(url, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    raise ValueError("Provide --file or --url")


def fmt_pct(val: float | None) -> str:
    if val is None:
        return "-"
    return f"{val * 100:.1f}%"


def fmt_cny(val: float | None) -> str:
    if val is None:
        return "-"
    return f"¥{val:.2f}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate omni-channel publishing review from game-analysis digest")
    ap.add_argument("--file", help="Path to local digest JSON file")
    ap.add_argument("--url", help="Live game-analysis /api/publishing/digest URL")
    ap.add_argument("--target-cpi", type=float, default=3.5, help="Target Blended/Paid CPI ceiling (CNY)")
    ap.add_argument("--target-d1", type=float, default=0.22, help="Target D1 retention rate (0-1)")
    ap.add_argument("--target-roas", type=float, default=1.15, help="Target projected D30 ROAS")
    ap.add_argument("--out", help="Optional Markdown output path")
    args = ap.parse_args()

    digest = load_digest(args.file, args.url)
    game_key = digest.get("game_key", "unknown")
    from_date = digest.get("from_date", "-")
    to_date = digest.get("to_date", "-")
    summary = digest.get("summary") or {}
    channels = digest.get("channel_groups") or []
    creatives = digest.get("creative_rankings") or []
    backfills = digest.get("code_backfills") or []

    lines: list[str] = [
        f"# GameOS 全渠道发行复盘与行动单（`{game_key}` · `{from_date} ~ {to_date}`）`[实测数据]`",
        "",
        "## 一、大盘总览（Blended 综合账本）",
        "",
        f"- **总新增归因用户**：`{int(summary.get('total_new_users', 0)):,}`（付费/合作已知渠道 `{int(summary.get('known_channel_users', 0)):,}` · 口令码反向染色 `{int(summary.get('code_backfill_users', 0)):,}` · 纯自然 `{int(summary.get('organic_users', 0)):,}`）",
        f"- **全渠道总成本**：`{fmt_cny(summary.get('total_cost_cny', 0.0))}` | **全渠道综合 Blended CPI**：`{fmt_cny(summary.get('blended_cpi_cny'))}`",
        f"- **总真实/估算变现收入**：`{fmt_cny(summary.get('total_revenue_cny', 0.0))}` | **综合估算 ROAS**：`{fmt_pct(summary.get('blended_roas'))}`",
        "",
        "## 二、七大渠道组表现对比",
        "",
        "| 渠道组 | 新增用户 | 渠道成本(¥) | CPI(¥) | D1 留存 | 人均广告 | 估算 LTV(¥) | 预估 ROAS | 建议动作 (Draft) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    scale_channels: list[str] = []
    cut_channels: list[str] = []
    product_warnings: list[str] = []

    for ch in channels:
        grp = ch.get("channel_group", "-")
        label = ch.get("label") or grp
        users = int(ch.get("new_users", 0))
        cost = float(ch.get("cost_cny", 0.0))
        cpi = ch.get("cpi_cny")
        d1 = ch.get("d1_retention_rate")
        ad_per_user = ch.get("avg_ad_show_per_user")
        ltv = ch.get("avg_ltv_estimated_cny")
        roas = ch.get("estimated_roas")

        if users < 20:
            action = "⏳ 样本不足(<20)，继续观察"
        elif cost <= 0 and (d1 is None or d1 >= args.target_d1):
            action = "🟢 免费/高质渠道：放大内容或互推位"
            scale_channels.append(f"`{label}`（零现金新增 {users}，D1={fmt_pct(d1)}）")
        elif roas is not None and roas >= args.target_roas and (cpi is None or cpi <= args.target_cpi):
            action = "🟢 [SCALE] 建议+20%~30%放量"
            scale_channels.append(f"`{label}`（CPI={fmt_cny(cpi)}，ROAS={fmt_pct(roas)}）")
        elif cost > 0 and ((cpi is not None and cpi > args.target_cpi * 1.35) or (roas is not None and roas < 0.7)):
            action = "🔴 [KILL/TUNE] 成本超标，暂停扩量并换钩子"
            cut_channels.append(f"`{label}`（成本 ¥{cost:.0f}，CPI={fmt_cny(cpi)}，ROAS={fmt_pct(roas)}）")
        elif d1 is not None and d1 < args.target_d1 * 0.75:
            action = "🟠 留存偏低：核查货不对板或首关流失"
            product_warnings.append(f"`{label}` 渠道 D1={fmt_pct(d1)} 低于目标线 {fmt_pct(args.target_d1)}")
        else:
            action = "🟡 稳定观察，持续换新素材"

        ad_str = f"{ad_per_user:.2f}" if isinstance(ad_per_user, (int, float)) else "-"
        lines.append(
            f"| {label} (`{grp}`) | {users:,} | {cost:.2f} | {fmt_cny(cpi)} | {fmt_pct(d1)} | {ad_str} | {fmt_cny(ltv)} | {fmt_pct(roas)} | {action} |"
        )

    lines.extend(["", "## 三、创意基因排行榜（反哺 `ua-creative-factory`）", ""])
    if creatives:
        lines.append("| Creative ID | 钩子类型 | 形式 | 新增用户 | D1 留存 | 估算 LTV(¥) | 结论 |")
        lines.append("|---|---|---|---:|---:|---:|---|")
        for cr in creatives[:12]:
            cid = cr.get("creative_id", "-")
            hook = cr.get("hook_type") or "untagged"
            fmt = cr.get("format") or "-"
            users = int(cr.get("new_users", 0))
            d1 = cr.get("d1_retention_rate")
            ltv = cr.get("avg_ltv_estimated_cny")
            if users < 15:
                verdict = "⏳ 冷启样本"
            elif d1 is not None and d1 >= args.target_d1:
                verdict = "🏆 赢家基因（复制衍生 L1 变体）"
            else:
                verdict = "🔄 衰减/偏弱（替换前3秒钩子）"
            lines.append(
                f"| `{cid}` | `{hook}` | `{fmt}` | {users:,} | {fmt_pct(d1)} | {fmt_cny(ltv)} | {verdict} |"
            )
    else:
        lines.append("- *(当前窗口暂无带 `creative_id` 的归因样本，请先通过 `batch_remix_ua_videos.py` / `build_tracking_links.py` 注入 `utm_content` 并登记 `promo_creatives`)*")

    if backfills:
        lines.extend(["", "## 四、域外种草口令码反向归因表现（小红书 / B站 / 达人口播）", ""])
        lines.append("| 口令码 | 渠道 | 达人/批次 | 染色人数 | D1 留存 | 估算 LTV(¥) |")
        lines.append("|---|---|---|---:|---:|---:|")
        for bf in backfills[:15]:
            lines.append(
                f"| `{bf.get('code','-')}` | `{bf.get('channel','-')}` | `{bf.get('creator_id') or bf.get('campaign_id') or '-'}` | "
                f"{int(bf.get('users', 0)):,} | {fmt_pct(bf.get('d1_retention_rate'))} | {fmt_cny(bf.get('avg_ltv_estimated_cny'))} |"
            )

    lines.extend(["", "## 五、下一轮行动草稿（Draft-Only · 经人工确认后执行）", ""])
    if scale_channels:
        lines.append("- **放大赢家渠道（`channel-creator-publishing` / `ua-campaign-ops`）**：" + "；".join(scale_channels))
    if cut_channels:
        lines.append("- **止损/换钩子渠道（`ua-campaign-ops` / `ua-creative-factory`）**：" + "；".join(cut_channels))
    if product_warnings:
        lines.append("- **产品留存预警（回流 `liveops-data-iteration`）**：" + "；".join(product_warnings))
    if not (scale_channels or cut_channels or product_warnings):
        lines.append("- 当前处于冷启小样本观察期，继续按计划收集 48h 干净 Cohort 后再做扩量/止损裁决。")

    output = "\n".join(lines) + "\n"
    if args.out:
        out_p = Path(args.out).expanduser().resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(output, encoding="utf-8")
        print(f"Report written to {out_p}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
