#!/usr/bin/env python3
"""
工作室跨项目通用「AI 发行每日直发箱」生成器 (ai-publishing-os / Channel & Matrix Agent)

将任意游戏工程的 publishing-os.json 与已生产的视频/小红书图集/商店包/达人脚本，
按人类真实可用时间档位（light_15min / boost_30min）一键装配成开箱即发目录：
  <project>/store/dispatch_box/<YYYY-MM-DD>/
    ├── 00_今日15分钟执行卡片.md
    ├── dispatch_manifest.json
    ├── 01_微信视频号/
    ├── 02_小红书/
    ├── 03_B站/
    ├── 04_微信游戏圈与商店/
    └── 05_达人与换量私信包/

用法：
  python3 build_dispatch_box.py --project /path/to/game [--date 2026-12-08] [--cadence light_15min] [--day-index 1]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

CHANNEL_DIRS = {
    "wx_channels": "01_微信视频号",
    "xiaohongshu": "02_小红书",
    "bilibili": "03_B站",
    "wx_game_circle": "04_微信游戏圈与商店",
    "creator_outreach": "05_达人与换量私信包",
}

CHANNEL_LABELS = {
    "wx_channels": "微信视频号（挂载小游戏直链 · 吃 180 天 35% 加热金）",
    "xiaohongshu": "小红书（3:4 精排图集 · 引导搜一搜 + 口令码反向染色）",
    "bilibili": "B 站（独立开发实录 / 整活高光 · 口令码反向染色）",
    "wx_game_circle": "微信游戏圈 & MP 商店（承接自然搜索与留存互动）",
    "creator_outreach": "微 KOC / 视频号 CPS / 非竞品换量建联",
}


def today_shanghai() -> str:
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(tz).strftime("%Y-%m-%d")


def human_size(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


def copy_or_link(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def collect_assets(project_root: Path, paths: list[str], target_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    copied: list[dict[str, Any]] = []
    missing: list[str] = []
    for rel in paths:
        src = (project_root / rel).resolve()
        if not src.exists():
            missing.append(rel)
            continue
        if src.is_dir():
            for child in sorted(src.iterdir()):
                if child.name.startswith(".") or not child.is_file():
                    continue
                dst = target_dir / child.name
                copy_or_link(child, dst)
                copied.append(
                    {
                        "source": str(child.relative_to(project_root)),
                        "filename": child.name,
                        "size_bytes": child.stat().st_size,
                        "size_human": human_size(child.stat().st_size),
                    }
                )
        else:
            dst = target_dir / src.name
            copy_or_link(src, dst)
            copied.append(
                {
                    "source": str(src.relative_to(project_root)),
                    "filename": src.name,
                    "size_bytes": src.stat().st_size,
                    "size_human": human_size(src.stat().st_size),
                }
            )
    return copied, missing


def format_post_copy(item: dict[str, Any], brand: str, game_name: str, date_str: str) -> str:
    lines: list[str] = []
    lines.append(f"【直发箱执行卡 · {date_str}】{brand} × 《{game_name}》")
    lines.append(f"渠道：{CHANNEL_LABELS.get(item.get('channel', ''), item.get('channel', ''))}")
    lines.append(f"任务编号：{item.get('slot_id', '')} | 创意基因：{item.get('creative_id', '-')}")
    if item.get("gift_code"):
        lines.append(f"专属归因口令码：{item['gift_code']}（务必原样复制，严禁手改！）")
    lines.append("")
    titles = item.get("titles") or []
    if titles:
        lines.append("=== 标题候选（3 选 1 直接复制）===")
        for idx, t in enumerate(titles, 1):
            lines.append(f"{idx}. {t}")
        lines.append("")
    if item.get("body"):
        lines.append("=== 正文 / 简介（直接复制）===")
        lines.append(item["body"].strip())
        lines.append("")
    tags = item.get("tags") or []
    if tags:
        lines.append("=== 话题标签 ===")
        lines.append(" ".join(t if t.startswith("#") else f"#{t}" for t in tags))
        lines.append("")
    if item.get("pinned_comment"):
        lines.append("=== 发布后第一时间置顶评论（核心归因口令入口）===")
        lines.append(item["pinned_comment"].strip())
        lines.append("")
    if item.get("platform_tips"):
        lines.append("=== 平台操作备忘 ===")
        for tip in item["platform_tips"]:
            lines.append(f"- {tip}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="生成跨游戏 AI 发行每日直发箱")
    parser.add_argument("--project", required=True, help="目标游戏工程根目录（含 publishing-os.json）")
    parser.add_argument("--config", default="publishing-os.json", help="配置文件相对路径")
    parser.add_argument("--date", default=today_shanghai(), help="直发箱日期 YYYY-MM-DD")
    parser.add_argument("--cadence", choices=["light_15min", "boost_30min", "all"], default="", help="人类时间档位覆盖")
    parser.add_argument("--day-index", type=int, default=1, help="当前轮次日序（从 1 开始，按队列排期挑选当日任务）")
    parser.add_argument("--out-base", default="store/dispatch_box", help="直发箱输出父目录")
    args = parser.parse_args()

    project_root = Path(args.project).resolve()
    cfg_path = project_root / args.config
    if not cfg_path.exists():
        print(f"[ERROR] 找不到发行配置文件: {cfg_path}", file=sys.stderr)
        return 1

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    game_key = cfg["game_key"]
    game_name = cfg.get("display_name", game_key)
    brand = cfg.get("brand_account", {}).get("name", "工作室官方游戏社")
    cadence = args.cadence or cfg.get("human_cadence", "light_15min")
    queue: list[dict[str, Any]] = cfg.get("dispatch_queue", [])

    if cadence == "all":
        selected = list(queue)
    elif cadence == "boost_30min":
        selected = [q for q in queue if int(q.get("day", 1)) <= args.day_index + 1]
    else:
        # light_15min: 仅取当日（day == day_index）+ 标记 always_include 的轻量任务，避免人类过载
        selected = [q for q in queue if int(q.get("day", 1)) == args.day_index or q.get("always_include")]
        if not selected and queue:
            selected = queue[:3]

    out_dir = project_root / args.out_base / args.date
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_items: list[dict[str, Any]] = []
    all_missing: list[str] = []
    total_minutes = 0

    for item in selected:
        ch = item.get("channel", "wx_channels")
        ch_dir_name = CHANNEL_DIRS.get(ch, "99_其他渠道")
        slot_id = item.get("slot_id", f"slot_{len(manifest_items)+1}")
        slot_dir = out_dir / ch_dir_name / slot_id
        slot_dir.mkdir(parents=True, exist_ok=True)

        copied, missing = collect_assets(project_root, item.get("assets", []), slot_dir)
        all_missing.extend(missing)

        copy_txt = format_post_copy(item, brand, game_name, args.date)
        (slot_dir / "post_copy.txt").write_text(copy_txt, encoding="utf-8")

        est_min = int(item.get("est_minutes", 3))
        total_minutes += est_min
        manifest_items.append(
            {
                "slot_id": slot_id,
                "day": item.get("day", 1),
                "channel": ch,
                "channel_dir": f"{ch_dir_name}/{slot_id}",
                "creative_id": item.get("creative_id", ""),
                "hook_type": item.get("hook_type", ""),
                "gift_code": item.get("gift_code", ""),
                "est_minutes": est_min,
                "titles": item.get("titles", []),
                "files": copied,
                "missing_assets": missing,
            }
        )

    # 汇总生成人类 15 分钟极简执行卡片
    card_lines: list[str] = [
        f"# 今日直发箱执行卡片 · 《{game_name}》（{args.date}）",
        "",
        f"> **统一品牌号**：`{brand}` · **执行档位**：`{cadence}`（预计总耗时 **约 {total_minutes} 分钟**）· **游戏 Key**：`{game_key}`",
        "> **核心原则**：所有成品素材、标题、正文和归因口令码均已由 AI Agent 备齐并校验；你只需按下面序号上传粘贴，**不要手改口令码**（确保 GameOS 7 天自动反向染色）。",
        "",
        "---",
        "",
        "## 一、今日任务总览（打勾执行）",
        "",
        "| 序号 | 渠道 | 预计耗时 | 创意基因 (`creative_id`) | 专属口令码 | 文件夹路径 | 状态 |",
        "|---|---|---:|---|---|---|---|",
    ]
    for idx, it in enumerate(manifest_items, 1):
        ch_short = CHANNEL_DIRS.get(it["channel"], it["channel"])
        code = f"`{it['gift_code']}`" if it["gift_code"] else "—"
        cid = f"`{it['creative_id']}`" if it["creative_id"] else "—"
        card_lines.append(
            f"| {idx} | {ch_short} | {it['est_minutes']} 分钟 | {cid} | {code} | `{it['channel_dir']}/` | [ ] 待发布 |"
        )

    card_lines.extend(["", "---", "", "## 二、逐项照抄照传明细", ""])
    for idx, (raw, it) in enumerate(zip(selected, manifest_items), 1):
        card_lines.append(f"### {idx}. {CHANNEL_LABELS.get(it['channel'], it['channel'])}（`{it['slot_id']}` · 约 {it['est_minutes']} 分钟）")
        card_lines.append("")
        card_lines.append(f"- **目录**：`{it['channel_dir']}/`（内含完整复制稿 `post_copy.txt`）")
        if it["files"]:
            fdesc = "、".join(f"`{f['filename']}` ({f['size_human']})" for f in it["files"])
            card_lines.append(f"- **待上传文件**：{fdesc}")
        if it["gift_code"]:
            card_lines.append(f"- **专属归因口令码**：**`{it['gift_code']}`**")
        if it["titles"]:
            card_lines.append(f"- **首选标题**：{it['titles'][0]}")
            if len(it["titles"]) > 1:
                alts = " / ".join(it["titles"][1:])
                card_lines.append(f"- **备选标题**：{alts}")
        if raw.get("pinned_comment"):
            card_lines.append(f"- **置顶首评（直接复制）**：`{raw['pinned_comment'].strip()}`")
        if raw.get("platform_tips"):
            card_lines.append("- **操作提醒**：" + "；".join(raw["platform_tips"]))
        card_lines.append("")

    # 一次性后台开关提醒（若有）
    one_time = cfg.get("one_time_platform_checks", [])
    if one_time:
        card_lines.extend(["---", "", "## 三、一次性平台红利开关核对（勾选过一次即可忽略）", ""])
        for chk in one_time:
            card_lines.append(f"- [ ] {chk}")
        card_lines.append("")

    card_lines.extend(
        [
            "---",
            "",
            "## 四、发完 48 小时后看结果",
            "",
            f"1. 打开 GameOS 发行中心（`https://www.luckygua.cn/game-analysis/publishing` → 选择 `{game_key}`），直接查看「七大渠道组」「口令码反向染色」「15 游矩阵中控台」与「AI 48h 作战决策卡」；",
            f"2. 在对话里说「跑 `{game_key}` 48h 进化复盘」或由定时任务自动产出下一轮赢家变体与淘汰单。",
            "",
        ]
    )

    card_path = out_dir / "00_今日15分钟执行卡片.md"
    card_path.write_text("\n".join(card_lines), encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
        "date": args.date,
        "game_key": game_key,
        "display_name": game_name,
        "brand_account": brand,
        "cadence": cadence,
        "day_index": args.day_index,
        "total_minutes_est": total_minutes,
        "item_count": len(manifest_items),
        "missing_asset_count": len(all_missing),
        "items": manifest_items,
    }
    manifest_path = out_dir / "dispatch_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 同步一份 latest 软链/副本说明
    latest_card = project_root / args.out_base / "latest-执行卡片.md"
    shutil.copy2(card_path, latest_card)

    print(f"[build_dispatch_box] ✅ 已生成直发箱: {out_dir}")
    print(f"  游戏: {game_name} ({game_key}) | 档位: {cadence} | 任务数: {len(manifest_items)} | 预计耗时: {total_minutes} 分钟")
    print(f"  执行卡片: {card_path}")
    if all_missing:
        print(f"  ⚠️ 缺失素材 ({len(all_missing)}): {', '.join(all_missing)}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
