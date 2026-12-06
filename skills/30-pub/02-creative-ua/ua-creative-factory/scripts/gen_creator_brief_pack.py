#!/usr/bin/env python3
"""
Anti-Saturation 5-Persona Creator Brief & Gift-Code Attribution Pack Generator (Python 3.9+ stdlib).

Generates differentiated creator script kits (to avoid Douyin/Video-Channels duplicate
throttling) AND allocates unique trackable gift codes per channel/persona for Track-D
cross-platform reverse attribution in game-analysis.

Usage:
  python3 gen_creator_brief_pack.py creator_plan.json --out-dir ./out/creator_pack
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

PERSONAS: list[dict[str, str]] = [
    {
        "id": "roast_fail",
        "name": "吐槽反差型（手残上头）",
        "hook_type": "fail_bait",
        "opening": "朋友安利说《{game}》超轻松，结果我连续手残翻车三次，彻底上头了！",
        "mid_beat": "展示前2步轻松连击建立信心 → 第3步故意手滑贪输出触发危急警报 → 关键时刻反杀翻盘",
        "cta": "不信邪的兄弟直接点下方入口/搜「{game}」，进游戏输入口令码【{code}】领开荒补给，看你能过几关！",
    },
    {
        "id": "asmr_clear",
        "name": "极致解压爽感型（零废话清屏）",
        "hook_type": "satisfying_clear",
        "opening": "下班回家大脑放空？看这10秒满屏清屏解压，直接治好强迫症！",
        "mid_beat": "全程放大清脆打击音效与满屏技能/连消数字，配极简弹幕字幕，零出镜高复用",
        "cta": "点开就能玩不占手机内存，进游戏输【{code}】直接白嫖开局加速礼包！",
    },
    {
        "id": "pro_guide",
        "name": "硬核攻略炫技型（隐藏套路）",
        "hook_type": "zero_to_hero",
        "opening": "玩《{game}》千万别乱升！开局记住这 1 个隐藏组合，战力翻倍一路平推！",
        "mid_beat": "对比普通玩法 vs 隐藏流派合成/配队瞬间蜕变，清晰标出 1→2→3 步操作",
        "cta": "趁还没暗改赶紧去试，搜「{game}」输入【{code}】直接领十连/核心启动资源！",
    },
    {
        "id": "mini_drama",
        "name": "短剧热点整活型（3秒强反转）",
        "hook_type": "mini_drama",
        "opening": "「{pain_hook}」——3秒丝滑切入《{game}》真机高燃画面！",
        "mid_beat": "前3秒真人/漫画反差冲突，第4秒无缝切30fps真机核心爽点，杜绝超过6秒不见游戏画面",
        "cta": "摸鱼3分钟一局超上头，搜「{game}」领福利码【{code}】立刻开局！",
    },
    {
        "id": "dev_authentic",
        "name": "真诚安利 / 独立开发 Vlog 型（TapTap & B站 & 小红书高转化）",
        "hook_type": "authentic_pov",
        "opening": "不逼氪、不占内存！这款团队爆肝打磨的《{game}》，单手3分钟就能玩到爽！",
        "mid_beat": "真诚展示真实实机战斗+美术细节+核心特色「{feature}」，自然引导评论区互动",
        "cta": "微信搜一搜「{game}」免下载即玩，在兑换码处填【{code}】领本频道专属福利！",
    },
]

CHANNEL_PREFIX = {
    "wechat_channels": ("WXC", "creator_content", "wx_channels"),
    "douyin": ("DY", "creator_content", "douyin_creator"),
    "xiaohongshu": ("XHS", "creator_content", "xiaohongshu_koc"),
    "bilibili": ("BILI", "creator_content", "bilibili_up"),
    "kuaishou": ("KS", "creator_content", "kuaishou_kol"),
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate 5-persona creator brief pack and gift-code attribution map")
    ap.add_argument("plan", help="Path to creator_plan.json")
    ap.add_argument("--out-dir", help="Output directory")
    args = ap.parse_args()

    plan_p = Path(args.plan).expanduser().resolve()
    plan = json.loads(plan_p.read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (plan_p.parent / "creator_pack")
    out_dir.mkdir(parents=True, exist_ok=True)

    game_key = str(plan["game_key"]).strip()
    game_name = str(plan["game_name"]).strip()
    core_loop = str(plan.get("core_loop") or "核心爽快玩法").strip()
    features = [str(x) for x in (plan.get("features") or [core_loop])]
    pain_hook = str(plan.get("pain_hook") or "敌军压境只剩最后一秒，换你能不能翻盘？")
    banned_words = [str(x) for x in (plan.get("banned_words") or ["提现", "赚钱", "现金红包", "100%中奖"])]
    batch = str(plan.get("batch") or "01").strip().upper()
    channels = [str(x) for x in (plan.get("channels") or ["wechat_channels", "xiaohongshu", "bilibili"])]
    reward_desc = str(plan.get("reward_desc") or "元宝 + 抽卡招募令 + 体力补给")

    code_rows: list[dict[str, Any]] = []
    md: list[str] = [
        f"# 《{game_name}》（`{game_key}`）防查重达人脚本包与口令码归因清单（批次 `{batch}`）",
        "",
        f"- **核心卖点**：{core_loop}",
        f"- **专属口令码奖励**：{reward_desc}",
        f"- **合规禁用红线**：严禁出现 {' / '.join(banned_words)}；视频前 5 秒必须出现真实实机画面，严禁货不对板。",
        "",
        "---",
        "",
        "## 一、5 类差异化达人人设脚本模板（防平台同质化限流）",
        "",
    ]

    for ch in channels:
        prefix, ch_grp, ch_name = CHANNEL_PREFIX.get(ch, (ch[:4].upper(), "creator_content", ch))
        md.append(f"### 渠道阵地：`{ch}`（归因组 `{ch_grp}` / 渠道 `{ch_name}`）")
        md.append("")
        for idx, per in enumerate(PERSONAS, start=1):
            code = f"{prefix}{batch}P{idx}"
            feat = features[(idx - 1) % len(features)]
            creative_id = f"{game_key}_kol_{ch}_{per['id']}_{batch.lower()}"
            code_rows.append(
                {
                    "code": code,
                    "game_key": game_key,
                    "provider": ch_name,
                    "channel_group": ch_grp,
                    "channel": ch_name,
                    "campaign_id": f"{ch}_creator_{batch.lower()}",
                    "creator_id": f"{ch}_{per['id']}_{batch.lower()}",
                    "creative_id": creative_id,
                    "hook_type": per["hook_type"],
                    "persona": per["name"],
                    "reward_desc": reward_desc,
                }
            )
            opening = per["opening"].format(game=game_name, pain_hook=pain_hook, code=code, feature=feat)
            cta = per["cta"].format(game=game_name, code=code)
            md.extend(
                [
                    f"#### {idx}. {per['name']}（口令码：`{code}` · 创意基因：`{per['hook_type']}`）",
                    f"- **0–3s 黄金钩子**：{opening}",
                    f"- **3–14s 实机节奏**：{per['mid_beat'].format(feature=feat)}",
                    f"- **14–18s 转化引导**：{cta}",
                    f"- **追踪标识**：`creative_id={creative_id}` | 兑换口令码：`{code}`",
                    "",
                ]
            )

    md.extend(
        [
            "---",
            "",
            "## 二、口令码归因映射汇总（直接导入 `game-analysis /api/publishing/gift-codes`）",
            "",
            "| 口令码 | 渠道 | 达人人设 | 钩子类型 | Creative ID |",
            "|---|---|---|---|---|",
        ]
    )
    for r in code_rows:
        md.append(f"| `{r['code']}` | `{r['channel']}` | {r['persona']} | `{r['hook_type']}` | `{r['creative_id']}` |")

    (out_dir / "creator_briefs.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out_dir / "gift_code_attribution_map.json").write_text(
        json.dumps({"game_key": game_key, "codes": code_rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Done: wrote creator_briefs.md + {len(code_rows)} gift codes to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
