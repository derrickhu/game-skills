#!/usr/bin/env python3
"""
零依赖活服活动/热更配置 JSON 安全校验脚本（Python 3.9+）
拦截：时间倒挂、缺时区、ID 重复、互斥组时间重叠、未知道具 ID、奖励数量超上限。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def parse_dt(val: str, label: str, errors: list[str]) -> datetime | None:
    if not val:
        errors.append(f"{label}: 缺少时间字段")
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{label}: 非法 ISO-8601 时间格式 `{val}`")
        return None
    if dt.tzinfo is None:
        errors.append(f"{label}: 缺少显式时区偏移（如 +08:00），禁止裸时间 `{val}`")
    return dt


def main() -> int:
    ap = argparse.ArgumentParser(description="LiveOps 远程热更配置安全校验器")
    ap.add_argument("config_json", help="待校验的 liveops 配置 JSON 文件")
    ap.add_argument("--catalog", help="可选：合法 itemId 白名单 JSON 文件（数组或 {items:[...]}）")
    ap.add_argument("--max-reward-qty", type=int, default=50000, help="单个奖励数量硬上限（默认 50000）")
    args = ap.parse_args()

    p = Path(args.config_json)
    if not p.exists():
        print(f"错误：文件不存在: {p}", file=sys.stderr)
        return 1

    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"错误：JSON 解析失败: {exc}", file=sys.stderr)
        return 1

    catalog: set[str] | None = None
    if args.catalog:
        c_raw = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
        if isinstance(c_raw, list):
            catalog = {str(x) for x in c_raw}
        elif isinstance(c_raw, dict):
            catalog = {str(x) for x in (c_raw.get("items") or c_raw.keys())}

    errors: list[str] = []
    warnings: list[str] = []

    if "schemaVersion" not in data:
        errors.append("顶层缺少 schemaVersion 字段")
    if "killSwitch" not in data:
        warnings.append("顶层建议显式声明 killSwitch 布尔开关，便于 1 分钟紧急熔断")

    events = data.get("events")
    if not isinstance(events, list):
        errors.append("顶层 events 必须为数组")
        events = []

    seen_ids: set[str] = set()
    exclusive_windows: dict[str, list[tuple[datetime, datetime, str]]] = {}

    for idx, ev in enumerate(events):
        eid = str(ev.get("id", "")).strip()
        prefix = f"events[{idx}]({eid or 'NO_ID'})"
        if not eid:
            errors.append(f"{prefix}: 缺少活动 id")
        elif eid in seen_ids:
            errors.append(f"{prefix}: 重复的活动 id `{eid}`")
        else:
            seen_ids.add(eid)

        if not ev.get("type"):
            errors.append(f"{prefix}: 缺少活动 type")
        if not ev.get("minClientVersion"):
            warnings.append(f"{prefix}: 未设置 minClientVersion，请确认旧版客户端兼容")

        start_dt = parse_dt(str(ev.get("startAt", "")), f"{prefix}.startAt", errors)
        end_dt = parse_dt(str(ev.get("endAt", "")), f"{prefix}.endAt", errors)
        if start_dt and end_dt and start_dt >= end_dt:
            errors.append(f"{prefix}: startAt ({start_dt.isoformat()}) 必须早于 endAt ({end_dt.isoformat()})")

        claim_raw = ev.get("claimEndAt")
        if claim_raw:
            claim_dt = parse_dt(str(claim_raw), f"{prefix}.claimEndAt", errors)
            if end_dt and claim_dt and claim_dt < end_dt:
                errors.append(f"{prefix}: claimEndAt 不能早于 endAt")

        grp = ev.get("exclusiveGroup")
        if grp and start_dt and end_dt and start_dt.tzinfo and end_dt.tzinfo:
            for prev_s, prev_e, prev_id in exclusive_windows.get(grp, []):
                if start_dt < prev_e and prev_s < end_dt:
                    errors.append(
                        f"{prefix}: 与同互斥组 `{grp}` 活动 `{prev_id}` 时间重叠"
                    )
            exclusive_windows.setdefault(grp, []).append((start_dt, end_dt, eid))

        for r_idx, rw in enumerate(ev.get("rewards") or []):
            item_id = str(rw.get("itemId", "")).strip()
            qty = rw.get("qty")
            if not item_id:
                errors.append(f"{prefix}.rewards[{r_idx}]: 缺少 itemId")
            elif catalog is not None and item_id not in catalog:
                errors.append(f"{prefix}.rewards[{r_idx}]: 未知道具 itemId `{item_id}`（不在白名单）")
            if not isinstance(qty, (int, float)) or qty <= 0:
                errors.append(f"{prefix}.rewards[{r_idx}]: qty 必须为正数，当前={qty}")
            elif qty > args.max_reward_qty:
                errors.append(
                    f"{prefix}.rewards[{r_idx}]: qty={qty} 超过安全上限 {args.max_reward_qty}，疑似多敲 0！"
                )

    print(f"校验完成: {p.name} | 活动数: {len(events)} | 错误: {len(errors)} | 告警: {len(warnings)}")
    for e in errors:
        print(f"  ERROR: {e}")
    for w in warnings:
        print(f"  WARN : {w}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
