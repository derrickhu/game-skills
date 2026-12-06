#!/usr/bin/env python3
"""
Omni-Channel Tracking Link, Studio Cross-Promo Matrix & Gift-Code Pack Builder (Python 3.9+ stdlib).

Generates 100% standardized Track-B attribution query strings, publish_sdk remote
cross-promo matrix configs, and Track-D gift-code backfill maps from a single
project-agnostic `distribution_plan.json`.

Usage:
  python3 build_tracking_links.py distribution_plan.json --out-dir ./out/tracking
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode


def build_query(params: dict[str, Any]) -> str:
    clean = [(k, str(v).strip()) for k, v in params.items() if v is not None and str(v).strip() != ""]
    return urlencode(clean)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build standardized multi-channel tracking links and studio matrix configs")
    ap.add_argument("plan", help="Path to distribution_plan.json")
    ap.add_argument("--out-dir", help="Output directory")
    args = ap.parse_args()

    plan_p = Path(args.plan).expanduser().resolve()
    plan = json.loads(plan_p.read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (plan_p.parent / "tracking_out")
    out_dir.mkdir(parents=True, exist_ok=True)

    game_key = str(plan["game_key"]).strip()
    game_name = str(plan.get("game_name") or game_key).strip()
    wx_appid = str(plan.get("wechat_app_id") or "").strip()
    campaign = str(plan.get("campaign") or "launch_v1").strip()

    links: list[dict[str, Any]] = []
    cross_promo_slots: list[dict[str, Any]] = []
    gift_codes: list[dict[str, Any]] = []

    # 1. Studio Cross-Promo Matrix (zero-cash sibling games)
    for m in plan.get("studio_matrix") or []:
        src_game = str(m["from_game"]).strip()
        slot = str(m.get("slot") or "lobby_float").strip()
        cid = str(m.get("creative_id") or f"{game_key}_matrix_{src_game}_{slot}").strip()
        q = build_query(
            {
                "utm_source": "studio_matrix",
                "utm_medium": slot,
                "utm_campaign": campaign,
                "utm_content": cid,
                "from_game": src_game,
            }
        )
        links.append(
            {
                "id": f"matrix_{src_game}_{slot}",
                "channel_group": "studio_matrix",
                "provider": "studio_matrix",
                "label": f"工作室矩阵互推: {m.get('from_game_name', src_game)} ({slot})",
                "wechat_app_id": wx_appid,
                "path": f"?{q}",
                "query": q,
            }
        )
        cross_promo_slots.append(
            {
                "source_game_key": src_game,
                "slot_id": slot,
                "target_game_key": game_key,
                "target_game_name": game_name,
                "target_wechat_appid": wx_appid,
                "creative_id": cid,
                "path": f"?{q}",
                "badge": str(m.get("badge") or "同厂新作"),
                "cta": str(m.get("cta") or "试玩领礼"),
                "enabled": bool(m.get("enabled", True)),
            }
        )

    # 2. CPS Partners & Alliance Swaps
    for p in plan.get("cps_partners") or []:
        pid = str(p["cps_id"]).strip()
        med = str(p.get("medium") or "cps_component").strip()
        cid = str(p.get("creative_id") or f"{game_key}_cps_{pid}").strip()
        q = build_query(
            {
                "utm_source": "cps",
                "utm_medium": med,
                "utm_campaign": campaign,
                "utm_content": cid,
                "cps_id": pid,
            }
        )
        links.append(
            {
                "id": f"cps_{pid}",
                "channel_group": "cps_partner",
                "provider": "cps",
                "label": f"CPS/联运合作: {p.get('name', pid)}",
                "wechat_app_id": wx_appid,
                "path": f"?{q}",
                "query": q,
            }
        )

    # 3. WeChat Video Channels / Official Account / Official Site
    for ch in plan.get("content_links") or []:
        lid = str(ch["id"]).strip()
        src = str(ch.get("utm_source") or "wx_channels").strip()
        med = str(ch.get("utm_medium") or "short_video").strip()
        cid = str(ch.get("creative_id") or f"{game_key}_{lid}").strip()
        grp = str(ch.get("channel_group") or "creator_content").strip()
        q = build_query(
            {
                "utm_source": src,
                "utm_medium": med,
                "utm_campaign": str(ch.get("utm_campaign") or campaign),
                "utm_content": cid,
                "creator_id": ch.get("creator_id", ""),
            }
        )
        links.append(
            {
                "id": lid,
                "channel_group": grp,
                "provider": src,
                "label": str(ch.get("label") or lid),
                "wechat_app_id": wx_appid,
                "path": f"?{q}",
                "query": q,
            }
        )

    # 4. Social Viral Share Cards
    for sh in plan.get("social_shares") or []:
        sc = str(sh["share_scene"]).strip()
        cid = str(sh.get("creative_id") or f"{game_key}_share_{sc}").strip()
        q = build_query(
            {
                "utm_source": "share",
                "utm_medium": "share_card",
                "utm_campaign": campaign,
                "utm_content": cid,
                "share_scene": sc,
                "inviter_id": "{USER_OPENID}",
            }
        )
        links.append(
            {
                "id": f"share_{sc}",
                "channel_group": "social_viral",
                "provider": "share",
                "label": f"社交分享卡片: {sh.get('label', sc)}",
                "wechat_app_id": wx_appid,
                "path": f"?{q}",
                "query": q,
            }
        )

    # 5. Track-D Gift Codes (Xiaohongshu / Bilibili / KOL voiceover)
    for gc in plan.get("gift_codes") or []:
        code = str(gc["code"]).strip().upper()
        gift_codes.append(
            {
                "code": code,
                "game_key": game_key,
                "provider": str(gc["provider"]).strip(),
                "channel_group": str(gc.get("channel_group") or "creator_content").strip(),
                "channel": str(gc.get("channel") or gc["provider"]).strip(),
                "campaign_id": str(gc.get("campaign_id") or campaign).strip(),
                "creator_id": str(gc.get("creator_id") or "").strip(),
                "creative_id": str(gc.get("creative_id") or "").strip(),
                "note": str(gc.get("note") or "").strip(),
            }
        )

    (out_dir / "tracking_links.json").write_text(
        json.dumps({"game_key": game_key, "wechat_app_id": wx_appid, "links": links}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "cross_promo_remote_config.json").write_text(
        json.dumps({"schema_version": "1.0.0", "target_game": game_key, "slots": cross_promo_slots}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if gift_codes:
        (out_dir / "gift_code_attribution_map.json").write_text(
            json.dumps({"game_key": game_key, "codes": gift_codes}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    md = [
        f"# 《{game_name}》（`{game_key}`）全渠道标准追踪链接与矩阵互推清单",
        "",
        f"- **微信 AppID**：`{wx_appid or '待填'}` | **活动批次**：`{campaign}`",
        "",
        "| ID | 渠道组 | 用途说明 | 标准启动 Query（直接填入跳转路径/小程序码） |",
        "|---|---|---|---|",
    ]
    for lk in links:
        md.append(f"| `{lk['id']}` | `{lk['channel_group']}` | {lk['label']} | `?{lk['query']}` |")
    if gift_codes:
        md.extend(["", "## 域外口令码反向归因表（导入 `game-analysis /api/publishing/gift-codes`）", ""])
        md.append("| 口令码 | 渠道组 | 渠道 | 达人/批次 | Creative ID |")
        md.append("|---|---|---|---|---|")
        for g in gift_codes:
            md.append(f"| `{g['code']}` | `{g['channel_group']}` | `{g['channel']}` | `{g['creator_id'] or g['campaign_id']}` | `{g['creative_id'] or '-'}` |")

    (out_dir / "tracking_links.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Done: wrote {len(links)} tracking links, {len(cross_promo_slots)} matrix slots, {len(gift_codes)} gift codes to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
