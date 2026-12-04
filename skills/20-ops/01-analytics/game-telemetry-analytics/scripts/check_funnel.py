#!/usr/bin/env python3
"""
零依赖游戏漏斗转化与断崖诊断脚本（Python 3.9+）

支持输入：
  1. CSV（需包含 step,users 两列，或自定义 --step-col / --count-col）
  2. JSON（列表 [{"step": "boot_start", "users": 1000}, ...]）

输出：Markdown 漏斗表、步进转化、累计转化、断崖告警与低样本告警。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def load_rows(path: Path, step_col: str, count_col: str) -> list[tuple[str, int]]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "steps" in data:
            data = data["steps"]
        return [(str(r[step_col]), int(r[count_col])) for r in data]
    rows: list[tuple[str, int]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if not r.get(step_col):
                continue
            rows.append((str(r[step_col]).strip(), int(float(r[count_col]))))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="游戏漏斗转化与断崖自动诊断工具")
    ap.add_argument("input_file", help="漏斗数据文件路径（CSV 或 JSON）")
    ap.add_argument("--step-col", default="step", help="步骤列名（默认 step）")
    ap.add_argument("--count-col", default="users", help="人数列名（默认 users）")
    ap.add_argument("--drop-threshold", type=float, default=0.25, help="单步流失告警阈值（默认 0.25 即 25%%）")
    ap.add_argument("--min-sample", type=int, default=100, help="低样本告警线（默认 100）")
    args = ap.parse_args()

    path = Path(args.input_file)
    if not path.exists():
        print(f"错误：文件不存在: {path}", file=sys.stderr)
        return 1

    rows = load_rows(path, args.step_col, args.count_col)
    if not rows:
        print("错误：未解析到任何漏斗数据行。", file=sys.stderr)
        return 1

    base = rows[0][1]
    if base <= 0:
        print("错误：首步人数必须大于 0。", file=sys.stderr)
        return 1

    print(f"# 漏斗诊断报告（源文件：`{path.name}`）\n")
    print(f"- 首步基数：`N = {base}` | 断崖阈值：`流失 > {args.drop_threshold * 100:.1f}%` | 低样本线：`N < {args.min_sample}`\n")
    print("| 序号 | 步骤 | 人数 (N) | 步进转化率 | 单步流失率 | 累计转化率 | 状态标记 |")
    print("|---:|---|---:|---:|---:|---:|---|")

    alerts: list[str] = []
    prev = base
    for idx, (step, cnt) in enumerate(rows, 1):
        step_conv = (cnt / prev) if prev > 0 else 0.0
        step_drop = 1.0 - step_conv if idx > 1 else 0.0
        cum_conv = cnt / base
        flags: list[str] = []
        if idx > 1 and cnt > prev:
            flags.append("⚠️ 倒挂(人数大于上步)")
            alerts.append(f"步骤 `{step}` 人数({cnt})大于上步({prev})，请核查埋点去重或口径。")
        elif idx > 1 and step_drop > args.drop_threshold:
            flags.append("🔴 断崖流失")
            alerts.append(
                f"步骤 `{step}` 单步流失 **{step_drop * 100:.1f}%**（流失 {prev - cnt} 人），超过阈值 {args.drop_threshold * 100:.1f}%。"
            )
        if cnt < args.min_sample:
            flags.append("🟡 低样本")
        flag_str = " / ".join(flags) if flags else "✅ 正常"
        print(
            f"| {idx} | `{step}` | {cnt} | {step_conv * 100:.1f}% | {step_drop * 100:.1f}% | {cum_conv * 100:.1f}% | {flag_str} |"
        )
        prev = cnt

    print("\n## 关键诊断告警\n")
    if alerts:
        for a in alerts:
            print(f"- {a}")
    else:
        print("- 未检测到超过阈值的单步断崖或数据倒挂。")
    if base < args.min_sample:
        print(f"- ⚠️ 整体首步样本量仅 {base}（< {args.min_sample}），所有转化率仅供趋势参考，不可直接拍板大改。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
