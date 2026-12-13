#!/usr/bin/env python3
"""
顶级游戏运营 5 维健康分卡与 6 大实证反模式诊断器（零外部依赖，Python 3.9+）

用途：
  输入来自 `game-analysis` MySQL / `/api/ai/v1/*` 的单游戏真实统计快照 JSON，
  确定性核算 5 维健康评分（0-100）、自动检出 6 类高频生产反模式，并按 ICE 优先级
  输出可直接用于周一运营例会的 Markdown + JSON 迭代处方卡片。

示例：
  python3 ops_health_scorecard.py --input snapshot.json --out-md scorecard.md
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    code: str
    severity: str  # P0 | P1 | P2
    title: str
    evidence: str
    root_cause_hint: str
    prescription: str
    impact: int
    confidence: int
    effort_days: float
    ice_score: float


def clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def grade(score: float) -> str:
    if score >= 80:
        return "🟢 GREEN"
    if score >= 55:
        return "🟡 YELLOW"
    return "🔴 RED"


def compute_scorecard(data: dict[str, Any]) -> dict[str, Any]:
    meta = data.get("meta", {})
    anom = data.get("anomalies", {})
    ret = data.get("retention", {})
    fun = data.get("funnel", {})
    mon = data.get("monetization", {})
    vir = data.get("viral", {})

    findings: list[Finding] = []

    def add_finding(
        code: str,
        severity: str,
        title: str,
        evidence: str,
        root_cause_hint: str,
        prescription: str,
        impact: int,
        confidence: int,
        effort_days: float,
    ) -> None:
        ice = round((impact * confidence) / max(0.5, effort_days), 1)
        findings.append(
            Finding(
                code=code,
                severity=severity,
                title=title,
                evidence=evidence,
                root_cause_hint=root_cause_hint,
                prescription=prescription,
                impact=impact,
                confidence=confidence,
                effort_days=effort_days,
                ice_score=ice,
            )
        )

    # 1. Data Radar Health (0-100)
    p1_flags = []
    if anom.get("dummy_app_version"):
        p1_flags.append("dummy_app_version(占位版本号)")
    if anom.get("missing_attribution"):
        p1_flags.append("missing_attribution(缺归因触点)")
    if anom.get("missing_duration"):
        p1_flags.append("missing_duration(缺会话时长)")
    if anom.get("device_misclassified"):
        p1_flags.append("device_misclassified(设备误标)")
    if anom.get("cohort_rollup_incomplete"):
        p1_flags.append("cohort_rollup_incomplete(D7/D14预聚合未完结)")

    radar_score = clamp(100 - len(p1_flags) * 20)
    if p1_flags:
        add_finding(
            code="TELEMETRY_P1_BLIND",
            severity="P0",
            title="GameOS 数据雷达存在核心盲区，无法精确评估版本迭代效果",
            evidence=f"检测到 {len(p1_flags)} 项数据质量异常：{', '.join(p1_flags)}",
            root_cause_hint="客户端硬编码版本号、切后台未报 duration_ms、冷启动/分享未解析 scene/query 参数或未迁入统一包 com.gp.publish-sdk",
            prescription="第一波 P0 先清零真实 app_version、session_duration_ms、attribution 与分享/活动埋点，确保后续版本可按版本号精准对比 Cohort",
            impact=9,
            confidence=10,
            effort_days=1.5,
        )

    # 2. Retention & Newbie Acquisition Health (0-100)
    d1 = float(ret.get("d1_pct", 0.0))
    d3 = float(ret.get("d3_pct", 0.0))
    d7 = float(ret.get("d7_pct", 0.0))
    n_d1 = int(ret.get("n_d1", 0))
    n_d7 = int(ret.get("n_d7", 0))
    l1_pass = float(fun.get("l1_attempt_pass_pct", 100.0))
    tut_finish = float(fun.get("tutorial_finish_pct", 100.0))
    one_day_pct = float(ret.get("one_day_only_pct", 0.0))

    # Benchmark anchors for IAA TD/Casual: D1=21%, D3=10%, D7=6%
    ret_score = clamp(
        (min(d1, 25.0) / 21.0) * 45.0
        + (min(d3, 14.0) / 10.0) * 25.0
        + (min(d7, 9.0) / 6.0) * 30.0
    )

    if d1 < 17.0 or l1_pass < 85.0 or tut_finish < 82.0:
        low_sample_tag = " [低样本]" if n_d1 < 100 else ""
        add_finding(
            code="NEWBIE_EARLY_CHURN",
            severity="P0",
            title="新手前 4 关与首日留存低于 IAA 塔防合格线（D1 < 17%）",
            evidence=(
                f"D1={d1:.2f}% (N={n_d1}{low_sample_tag}), D3={d3:.2f}%, "
                f"L1 单局通过率={l1_pass:.1f}%, 引导完播={tut_finish:.1f}%, 一日游占比={one_day_pct:.1f}%"
            ),
            root_cause_hint="前 90 秒核心爽点触达太慢、首关难度尖刺或单局耗时过长、缺少 D1-D7 强预期主轴与次日预告心锚",
            prescription="平滑 L1-L2 难度并 90 秒内必出高潮大招 + 上线「七日目标主轴」+ 每日特色玩法解锁前移至 L2-L3 + L4 植入明日大奖预告卡",
            impact=10,
            confidence=9,
            effort_days=4.0,
        )

    if d1 >= 10.0 and d3 < d1 * 0.45:
        add_finding(
            code="D1_TO_D3_CLIFF",
            severity="P1",
            title="D1→D3 衰减过陡（留存腰斩超 55%），缺乏次日与三日承接钩子",
            evidence=f"D1={d1:.2f}% → D3={d3:.2f}%（折损 {(1 - d3 / max(0.01, d1)) * 100:.1f}%），D7={d7:.2f}% (N={n_d7})",
            root_cause_hint="次日上线无即领正反馈（无离线挂机翻倍），第 3 天无强力成长里程碑或轻度竞争目标",
            prescription="上线「离线收益挂机 + 2.5× 激励翻倍」+ 七日目标 D2/D3 高价值名兵/限定外观里程碑 + 14 天纯 IAA 战令",
            impact=9,
            confidence=8,
            effort_days=4.0,
        )

    # 3. Monetization & eCPM Structural Health (0-100)
    exp_rate = float(mon.get("publisher_exposure_rate_pct", 100.0))
    ad_pen = float(mon.get("daily_ad_penetration_pct", 0.0))
    zero_ad_pct = float(mon.get("zero_ad_user_days_pct", 100.0 - ad_pen))
    whale_share = float(mon.get("heavy_21plus_ad_share_pct", 0.0))
    ecpm = float(mon.get("weighted_ecpm_cny", 0.0))
    ecpm_min = float(mon.get("min_recent_ecpm_cny", ecpm))
    ltv_d7 = float(mon.get("ltv_d7_cny", 0.0))

    mon_score = clamp(
        (min(exp_rate, 90.0) / 85.0) * 25.0
        + (min(ad_pen, 70.0) / 65.0) * 35.0
        + (min(ecpm, 35.0) / 28.0) * 20.0
        + (min(ltv_d7, 0.45) / 0.35) * 20.0
        - (15.0 if whale_share > 30.0 else 0.0)
    )

    if exp_rate < 65.0:
        add_finding(
            code="AD_DOUBLE_LOAD_WASTE",
            severity="P0",
            title="流量主请求→曝光率异常偏低，存在 SDK 重复拉取浪费并拉低 eCPM",
            evidence=f"流量主曝光率={exp_rate:.1f}%（健康标准 ≥ 85%），超过 {100.0 - exp_rate:.1f}% 的成功请求未产生曝光",
            root_cause_hint="常见于微信 RewardedVideoAd multiton 每次新建实例自动请求 #1 后同帧盲调 Show() 失败再 Load() 触发请求 #2，或开机并发过度预加载",
            prescription="改造广告管理器：等待 OnLoad 就绪或明确单次 Load 成功后 Show，严禁新建同帧盲调 Show；目标将曝光率拉回 85%-95%",
            impact=9,
            confidence=10,
            effort_days=1.0,
        )

    if zero_ad_pct > 50.0:
        add_finding(
            code="ZERO_AD_MAJORITY",
            severity="P0",
            title="超半数活跃人日零广告变现，错失最高 eCPM 的首 1-3 次黄金曝光",
            evidence=f"零广告人日占比={zero_ad_pct:.1f}%（日广告渗透率仅 {ad_pen:.1f}%，目标 ≥ 65%）；D7 预估 LTV=¥{ltv_d7:.4f}",
            root_cause_hint="现有激励点位诱因单薄或埋得太深，缺乏“每日看满 3/6/10 次必得硬通货”与“上线即弹离线翻倍”的广度抓手",
            prescription="上线「每日广告里程碑宝箱（3/6/10 次）」+「离线挂机 2.5×」+「重构低渗透死点位为复利组合包」+「局内核心痛点救急激励」",
            impact=10,
            confidence=9,
            effort_days=3.0,
        )

    if whale_share > 25.0 and ecpm_min < 8.0:
        add_finding(
            code="WHALE_ECPM_COLLAPSE",
            severity="P1",
            title="超高频用户（21+次/天）吃掉过量曝光，触发微信边际 eCPM 地板衰减",
            evidence=f"21+次/天超高频档贡献 {whale_share:.1f}% 全盘曝光，近期低谷 eCPM 跌至 ¥{ecpm_min:.2f}（均价 ¥{ecpm:.2f}）",
            root_cause_hint="重度铁粉单日狂刷 20-45 次广告被腾讯广告降价至地板，且未承接微信官方畅玩权益",
            prescription="广度上拉升低频用户首曝稀释集中度；深度上接入微信「小游戏畅玩卡（畅玩权益）」将重度铁粉转为稳定平台均摊收益并吃满 180 天激励",
            impact=8,
            confidence=8,
            effort_days=3.0,
        )

    # 4. Content Depth, Bimodal Split & Challenge Freshness (0-100)
    endgame_win = float(fun.get("endgame_win_rate_pct", 70.0))
    endgame_share = float(fun.get("endgame_battle_share_pct", 0.0))
    weekend_lift = float(fun.get("weekend_dau_lift_pct", 0.0))

    challenge_penalty = 0.0
    if endgame_win > 85.0:
        challenge_penalty += 30.0
    if l1_pass < 80.0 and endgame_win > 85.0:
        challenge_penalty += 20.0
    depth_score = clamp(85.0 - challenge_penalty + (10.0 if weekend_lift >= 40.0 else 0.0))

    if endgame_win > 85.0:
        add_finding(
            code="BIMODAL_ENDGAME_STALE",
            severity="P1",
            title="终局无尽胜率过高（>85%），老玩家成长后缺乏持续升压挑战",
            evidence=f"终局模式胜率={endgame_win:.1f}%，占全盘对局 {endgame_share:.1f}%；周末自然 DAU 弹性 +{weekend_lift:.0f}%",
            root_cause_hint="终局数值与敌方机制固定，成型号一套固定阵容即可稳赢平推，缺乏周期性环境克制与微分组竞争",
            prescription="推出「周末 20 人同段位分组冲阵小榜」+ 每周主题词缀轮换 + 终局动态反制敕令与可选高难试炼开关，把终局刺激胜率锚定在 60%-72%",
            impact=8,
            confidence=9,
            effort_days=4.5,
        )

    # 5. Free Growth & Viral Revisit Health (0-100)
    shares = int(vir.get("total_shares", 0))
    recent_new_daily = float(vir.get("recent_daily_new_users", 0.0))
    peak_new_daily = float(vir.get("peak_daily_new_users", max(1.0, recent_new_daily)))
    has_shortcut = bool(vir.get("has_desktop_shortcut_reward", False))
    has_subscribe = bool(vir.get("has_subscribe_msg", False))

    viral_score = clamp(
        (40.0 if shares > 0 else 0.0)
        + (min(recent_new_daily / max(1.0, peak_new_daily), 1.0) * 30.0)
        + (15.0 if has_shortcut else 0.0)
        + (15.0 if has_subscribe else 0.0)
    )

    if shares == 0 or (peak_new_daily >= 20 and recent_new_daily < peak_new_daily * 0.2):
        add_finding(
            code="SHARE_ZERO_BLIND",
            severity="P1",
            title="自然新增大幅萎缩且社交裂变为零，缺乏微信免费复访与互助循环",
            evidence=f"统计期总分享={shares}，近期日新增={recent_new_daily:.1f}/天（较峰值 {peak_new_daily:.0f}/天 跌去 {(1 - recent_new_daily / max(1.0, peak_new_daily)) * 100:.0f}%）",
            root_cause_hint="分享卡片无 query 归因参数、缺少紧扣核心痛点的主动求助/炫耀分享入口、未接桌面快捷方式礼与订阅消息召回",
            prescription="上线带归因参数的「痛点求助互助分享 + 战绩炫耀卡」+「添加我的小程序/桌面启动每日礼」+「一次性订阅消息」+ 微信官方社交红包组件",
            impact=9,
            confidence=8,
            effort_days=3.5,
        )

    # Sort findings by severity then ICE desc
    sev_rank = {"P0": 0, "P1": 1, "P2": 2}
    findings.sort(key=lambda f: (sev_rank.get(f.severity, 9), -f.ice_score))

    overall = round(
        radar_score * 0.15
        + ret_score * 0.30
        + mon_score * 0.25
        + depth_score * 0.15
        + viral_score * 0.15,
        1,
    )

    return {
        "game_key": meta.get("game_key", "unknown"),
        "game_name": meta.get("game_name", "unknown"),
        "window": meta.get("window", "unspecified"),
        "overall_score": overall,
        "overall_grade": grade(overall),
        "axes": {
            "data_radar": {"score": round(radar_score, 1), "grade": grade(radar_score)},
            "retention_newbie": {"score": round(ret_score, 1), "grade": grade(ret_score)},
            "monetization_ecpm": {"score": round(mon_score, 1), "grade": grade(mon_score)},
            "depth_challenge": {"score": round(depth_score, 1), "grade": grade(depth_score)},
            "viral_revisit": {"score": round(viral_score, 1), "grade": grade(viral_score)},
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(res: dict[str, Any]) -> str:
    lines = [
        f"# 运营 5 维健康分卡与 ICE 迭代诊断报告：{res['game_name']}（`{res['game_key']}`）",
        "",
        f"- **统计窗口**：`{res['window']}`",
        f"- **综合健康分**：**{res['overall_score']} / 100**（{res['overall_grade']}）",
        "",
        "## 一、五维健康评分",
        "",
        "| 维度 | 得分（0–100） | 状态 |",
        "|---|---:|---|",
        f"| 1. 数据雷达可信度（15%） | {res['axes']['data_radar']['score']} | {res['axes']['data_radar']['grade']} |",
        f"| 2. 新客占有与留存健康度（30%） | {res['axes']['retention_newbie']['score']} | {res['axes']['retention_newbie']['grade']} |",
        f"| 3. IAA 商业化与 eCPM 结构（25%） | {res['axes']['monetization_ecpm']['score']} | {res['axes']['monetization_ecpm']['grade']} |",
        f"| 4. 内容深度与终局挑战保鲜（15%） | {res['axes']['depth_challenge']['score']} | {res['axes']['depth_challenge']['grade']} |",
        f"| 5. 社交裂变与平台复访（15%） | {res['axes']['viral_revisit']['score']} | {res['axes']['viral_revisit']['grade']} |",
        "",
        "## 二、自动检出反模式与 ICE 优先级迭代卡片",
        "",
    ]
    if not res["findings"]:
        lines.append("✅ 未检出高危反模式，可维持常规双周活服节奏与 A/B 精调。")
    else:
        lines.append("| 优先级 | 反模式代码 | 诊断标题 | ICE 分 | 预估工时(人天) |")
        lines.append("|---|---|---|---:|---:|")
        for f in res["findings"]:
            lines.append(
                f"| **{f['severity']}** | `{f['code']}` | {f['title']} | **{f['ice_score']}** | {f['effort_days']} |"
            )
        lines.append("")
        for idx, f in enumerate(res["findings"], 1):
            lines.extend(
                [
                    f"### {idx}. [{f['severity']}] `{f['code']}` — {f['title']}（ICE = {f['ice_score']}）",
                    f"- **实测证据**：{f['evidence']}",
                    f"- **根因排查方向**：{f['root_cause_hint']}",
                    f"- **推荐处方**：{f['prescription']}",
                    f"- **评分明细**：Impact `{f['impact']}` × Confidence `{f['confidence']}` / Effort `{f['effort_days']}d`",
                    "",
                ]
            )
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="顶级游戏运营 5 维健康分卡与 ICE 诊断脚本")
    parser.add_argument("--input", required=True, help="真实指标快照 JSON 路径")
    parser.add_argument("--out-md", help="输出 Markdown 报告路径（可选）")
    parser.add_argument("--out-json", help="输出 JSON 结果路径（可选）")
    args = parser.parse_args()

    raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    res = compute_scorecard(raw)
    md = render_markdown(res)

    if args.out_md:
        p = Path(args.out_md)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(md, encoding="utf-8")
    if args.out_json:
        p = Path(args.out_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
