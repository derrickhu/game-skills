#!/usr/bin/env python3
"""
Four-Track Publishing Attribution & Tracking Pack Validator (Python 3.9+ stdlib).

Validates a game's publishing attribution artifacts before launch:
  - tracking_links.json (Track B standardized query parameters)
  - gift_code_attribution_map.json (Track D cross-platform code backfill uniqueness & taxonomy)
  - creative_registry.json (creative_id gene metadata completeness)
  - Optional event_samples.json (checks WeChat scene coverage against wechat_scene_map.json)

Usage:
  python3 validate_attribution_pack.py --links tracking_links.json --codes gift_codes.json --creatives creative_registry.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

SCENE_MAP_PATH = Path(__file__).resolve().parent / "wechat_scene_map.json"
VALID_CHANNEL_GROUPS = {
    "paid_ua",
    "official_pool",
    "creator_content",
    "cps_partner",
    "studio_matrix",
    "social_viral",
    "organic_other",
}
CREATIVE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,95}$")
GIFT_CODE_RE = re.compile(r"^[A-Z0-9_-]{4,32}$")


def load_json(path_str: str | None) -> Any:
    if not path_str:
        return None
    p = Path(path_str).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"File not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate four-track publishing attribution artifacts")
    ap.add_argument("--links", help="Path to tracking_links.json")
    ap.add_argument("--codes", help="Path to gift_code_attribution_map.json")
    ap.add_argument("--creatives", help="Path to creative_registry.json")
    ap.add_argument("--events", help="Optional path to raw event sample JSON array")
    args = ap.parse_args()

    if not any([args.links, args.codes, args.creatives, args.events]):
        ap.error("Provide at least one of --links, --codes, --creatives, or --events")

    scene_data = json.loads(SCENE_MAP_PATH.read_text(encoding="utf-8"))
    known_scenes = set((scene_data.get("scenes") or {}).keys())

    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, int] = {"links": 0, "codes": 0, "creatives": 0, "events": 0}

    creative_ids_known: set[str] = set()

    # 1. Creative gene registry
    creatives_doc = load_json(args.creatives)
    if creatives_doc is not None:
        items = creatives_doc if isinstance(creatives_doc, list) else creatives_doc.get("creatives") or []
        stats["creatives"] = len(items)
        seen_cids: set[str] = set()
        for idx, c in enumerate(items, start=1):
            cid = str(c.get("creative_id", "")).strip()
            if not cid or not CREATIVE_ID_RE.match(cid):
                errors.append(f"[creatives #{idx}] 非法或缺失 creative_id: '{cid}'")
                continue
            if cid in seen_cids:
                errors.append(f"[creatives #{idx}] 重复 creative_id: '{cid}'")
            seen_cids.add(cid)
            creative_ids_known.add(cid)
            for req in ("game_key", "hook_type"):
                if not str(c.get(req, "")).strip():
                    errors.append(f"[creatives:{cid}] 缺少必填基因字段 '{req}'")
            if not str(c.get("format", "")).strip():
                warnings.append(f"[creatives:{cid}] 建议补充 format（如 9x16_video / 16x9_video / 5x4_share）")

    # 2. Tracking links (Track B)
    links_doc = load_json(args.links)
    if links_doc is not None:
        items = links_doc if isinstance(links_doc, list) else links_doc.get("links") or []
        stats["links"] = len(items)
        seen_queries: set[str] = set()
        for idx, lk in enumerate(items, start=1):
            lid = str(lk.get("id") or f"link_{idx}")
            q_str = str(lk.get("query", "")).lstrip("?")
            if not q_str:
                errors.append(f"[links:{lid}] query 为空")
                continue
            parsed = parse_qs(q_str, keep_blank_values=False)
            cg = str(lk.get("channel_group", "")).strip()
            if cg and cg not in VALID_CHANNEL_GROUPS:
                errors.append(f"[links:{lid}] 非法 channel_group '{cg}'（合法值: {sorted(VALID_CHANNEL_GROUPS)}）")
            if "utm_source" not in parsed and "inviter_id" not in parsed:
                errors.append(f"[links:{lid}] 缺少 utm_source 或 inviter_id，归因将退化为 organic")
            if "utm_campaign" not in parsed and "share_scene" not in parsed:
                warnings.append(f"[links:{lid}] 建议携带 utm_campaign 或 share_scene 以便按批次复盘")
            if parsed.get("utm_source") == ["studio_matrix"] and "from_game" not in parsed:
                errors.append(f"[links:{lid}] 工作室矩阵互推链接缺少 from_game 参数")
            if parsed.get("utm_source") == ["cps"] and "cps_id" not in parsed:
                errors.append(f"[links:{lid}] CPS 合作链接缺少 cps_id 参数")
            cid = (parsed.get("utm_content") or parsed.get("creative_id") or [""])[0]
            if cid and creative_ids_known and cid not in creative_ids_known:
                warnings.append(f"[links:{lid}] creative_id='{cid}' 未在 creative_registry.json 登记")
            if q_str in seen_queries:
                warnings.append(f"[links:{lid}] 存在完全重复的 query 参数: {q_str}")
            seen_queries.add(q_str)

    # 3. Gift code reverse backfill map (Track D)
    codes_doc = load_json(args.codes)
    if codes_doc is not None:
        items = codes_doc if isinstance(codes_doc, list) else codes_doc.get("codes") or []
        stats["codes"] = len(items)
        seen_codes: set[str] = set()
        for idx, row in enumerate(items, start=1):
            code = str(row.get("code", "")).strip().upper()
            if not code or not GIFT_CODE_RE.match(code):
                errors.append(f"[codes #{idx}] 非法口令码 '{code}'（要求 4–32 位大写字母/数字/_/-）")
                continue
            if code in seen_codes:
                errors.append(f"[codes #{idx}] 重复口令码 '{code}'，会导致多渠道归因串账")
            seen_codes.add(code)
            cg = str(row.get("channel_group", "")).strip()
            if cg not in VALID_CHANNEL_GROUPS:
                errors.append(f"[codes:{code}] 非法 channel_group '{cg}'")
            for req in ("game_key", "provider", "channel"):
                if not str(row.get(req, "")).strip():
                    errors.append(f"[codes:{code}] 缺少必填字段 '{req}'")

    # 4. Event samples (Track C WeChat scene check)
    events_doc = load_json(args.events)
    if events_doc is not None:
        ev_list = events_doc if isinstance(events_doc, list) else events_doc.get("events") or []
        stats["events"] = len(ev_list)
        unmapped_scenes: set[str] = set()
        for ev in ev_list:
            params = ev.get("params") if isinstance(ev.get("params"), dict) else ev
            sc = str(params.get("launch_scene") or params.get("scene") or "").strip()
            if sc and sc.isdigit() and sc not in known_scenes:
                unmapped_scenes.add(sc)
        if unmapped_scenes:
            warnings.append(f"[events] 发现未收录的微信 scene 值（建议补充到 wechat_scene_map.json）: {sorted(unmapped_scenes)}")

    print("# 四轨发行归因资产包校验报告\n")
    print(
        f"- 检查统计：追踪链接 `{stats['links']}` 条 · 口令码映射 `{stats['codes']}` 条 · "
        f"创意基因 `{stats['creatives']}` 条 · 样本事件 `{stats['events']}` 条"
    )
    print(f"- 错误：**`{len(errors)}`** | 告警：**`{len(warnings)}`**\n")
    for e in errors:
        print(f"  - ERROR: {e}")
    for w in warnings:
        print(f"  - WARN : {w}")
    if not errors:
        print("✅ 四轨归因协议校验通过，可直接入库 `game-analysis` 与外发投放！")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
