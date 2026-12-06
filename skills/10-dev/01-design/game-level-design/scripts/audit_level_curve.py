#!/usr/bin/env python3
"""
Deterministic Game Level Design Curve & Bot Calibration Auditor (game-level-design).

Zero third-party dependencies. Audits an exported level telemetry JSON array:
[
  {
    "levelId": 1,
    "role": "warmup" | "flow" | "pressure" | "boss" | "fiesta",
    "initialVisibleCount": 13,
    "initialTrackFillRatio": 0.52,
    "waveCount": 28,
    "totalHp": 28,
    "ammoMax": 6,
    "ammoTiers": [6],
    "colors": 3,
    "usableSlots": 5,
    "mechanics": ["3color"],
    "randomWinRate": 0.9,
    "greedyWinRate": 1.0,
    "smartWinRate": 1.0,
    "smartBoosterWinRate": 1.0,
    "avgPeakDanger": 0.48
  },
  ...
]

Usage:
  python3 audit_level_curve.py <level_audit.json> [--strict]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def audit(levels: list[dict[str, Any]]) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not levels:
        return ["Empty levels array"], [], {}

    levels = sorted(levels, key=lambda x: int(x["levelId"]))
    by_id = {int(x["levelId"]): x for x in levels}

    # Gate 1: Zero Deadlock Solvability (Smart + 1 Booster MUST be 100%)
    unsolvable = [x["levelId"] for x in levels if float(x.get("smartBoosterWinRate", 0)) < 0.999]
    if unsolvable:
        errors.append(f"[P0-DEADLOCK] Unsolvable levels with Smart+Booster: {unsolvable}")

    # Gate 2: First-Frame Visual Threat Density (Anti-Empty-Board)
    empty_boards = [
        (x["levelId"], x.get("initialVisibleCount"), x.get("initialTrackFillRatio"))
        for x in levels
        if int(x.get("initialVisibleCount", 0)) < 10 or float(x.get("initialTrackFillRatio", 0)) < 0.45
    ]
    if empty_boards:
        errors.append(
            f"[P0-EMPTY-BOARD] Levels fail First-Frame Density (need >=10 visible & >=0.45 track fill): {empty_boards[:8]}"
        )

    # Gate 3: Early-Game Numerical Escalation (L1 vs L9 must show clear visible scaling!)
    l1 = by_id.get(1)
    l9 = by_id.get(9)
    if l1 and l9:
        hp1 = max(1, float(l1.get("totalHp", 1)))
        hp9 = float(l9.get("totalHp", 1))
        if hp9 < hp1 * 2.2:
            errors.append(f"[P0-FLAT-NUMBERS] L9 totalHp ({hp9}) < 2.2x L1 totalHp ({hp1}); early numbers feel flat!")
        ammo1 = float(l1.get("ammoMax", 6))
        ammo9 = float(l9.get("ammoMax", 6))
        if ammo9 <= ammo1 + 3:
            errors.append(f"[P0-FLAT-AMMO] L9 ammoMax ({ammo9}) barely exceeds L1 ammoMax ({ammo1}); player sees no visible firepower growth!")

    # Gate 4: Early-Game Mechanic Pacing (First 9 levels must deploy >= 4 distinct mechanics)
    early_mechs: set[str] = set()
    for lid in range(1, min(10, len(levels) + 1)):
        row = by_id.get(lid)
        if row:
            for m in row.get("mechanics", []):
                early_mechs.add(str(m))
    if len(levels) >= 9 and len(early_mechs) < 4:
        errors.append(f"[P0-SPARSE-EARLY-MECHS] Only {len(early_mechs)} mechanics by L9 ({sorted(early_mechs)}); need >= 4!")

    # Gate 5: Strategy Skill Separation on Hard/Boss levels (L5..end)
    flat_hard: list[tuple[int, float, float]] = []
    too_brutal: list[tuple[int, float]] = []
    for x in levels:
        lid = int(x["levelId"])
        role = str(x.get("role", "flow"))
        rnd = float(x.get("randomWinRate", 0))
        grd = float(x.get("greedyWinRate", 0))
        smt = float(x.get("smartWinRate", 0))
        if lid >= 5 and role in ("pressure", "boss"):
            if rnd > 0.25:
                flat_hard.append((lid, rnd, smt))
            if smt < 0.50:
                too_brutal.append((lid, smt))
        if lid >= 5 and role == "boss" and grd > 0.70 and rnd > 0.15:
            warnings.append(f"[P1-SOFT-BOSS] L{lid} Boss Greedy WR={grd:.0%}, Random WR={rnd:.0%} (consider tightening pressure)")

    if flat_hard:
        errors.append(
            f"[P0-TOO-EASY-HARD] Hard/Boss levels (>=L5) beaten too easily by Random Bot (>25%): {flat_hard[:8]}"
        )
    if too_brutal:
        warnings.append(f"[P1-HIGH-FRICTION] Hard/Boss levels with Smart(no-booster) WR < 50%: {too_brutal[:8]}")

    # Gate 6: Sawtooth Alternation Check (Fiesta relief must be easier than preceding Boss!)
    sawtooth_breaks: list[str] = []
    for lid in range(5, len(levels) + 1, 5):
        boss = by_id.get(lid - 1)
        fiesta = by_id.get(lid)
        if boss and fiesta and boss.get("role") == "boss" and fiesta.get("role") == "fiesta":
            if float(fiesta.get("greedyWinRate", 0)) < float(boss.get("greedyWinRate", 0)):
                sawtooth_breaks.append(f"L{lid - 1}->{lid}")
    if sawtooth_breaks:
        warnings.append(f"[P1-SAWTOOTH-RELIEF] Fiesta not easier than preceding Boss on: {sawtooth_breaks}")

    # Gate 7: Peak Danger Vitality (Hard/Boss should actually reach exciting danger > 0.50)
    sleepy_bosses = [
        (x["levelId"], x.get("avgPeakDanger"))
        for x in levels
        if int(x["levelId"]) >= 5 and x.get("role") in ("pressure", "boss") and float(x.get("avgPeakDanger", 0)) < 0.48
    ]
    if sleepy_bosses:
        warnings.append(f"[P1-LOW-TENSION] Hard/Boss levels peak danger < 0.48 (monsters melt too early): {sleepy_bosses[:8]}")

    summary = {
        "totalLevels": len(levels),
        "earlyMechanicsByL9": sorted(early_mechs),
        "l1TotalHp": l1.get("totalHp") if l1 else None,
        "l9TotalHp": l9.get("totalHp") if l9 else None,
        "l30TotalHp": by_id[30].get("totalHp") if 30 in by_id else None,
        "avgRandomWrHardBoss": round(
            sum(float(x["randomWinRate"]) for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))
            / max(1, sum(1 for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))),
            3,
        ),
        "avgGreedyWrHardBoss": round(
            sum(float(x["greedyWinRate"]) for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))
            / max(1, sum(1 for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))),
            3,
        ),
        "avgSmartWrHardBoss": round(
            sum(float(x["smartWinRate"]) for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))
            / max(1, sum(1 for x in levels if int(x["levelId"]) >= 5 and x["role"] in ("pressure", "boss"))),
            3,
        ),
        "errors": len(errors),
        "warnings": len(warnings),
    }
    return errors, warnings, summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit game level difficulty curve & multi-tier bot calibration.")
    ap.add_argument("json_path", type=Path, help="Path to level audit JSON file")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on any P0 error")
    args = ap.parse_args()

    data = json.loads(args.json_path.read_text(encoding="utf-8"))
    levels = data["levels"] if isinstance(data, dict) and "levels" in data else data
    errors, warnings, summary = audit(levels)

    print("=== Game Level Design Audit Report ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    if errors:
        print("\n[P0 ERRORS]")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print("\n[P1 WARNINGS]")
        for w in warnings:
            print(f"  - {w}")
    if not errors:
        print("\nPASS: All P0 level design gates GREEN!")
    return 1 if (args.strict and errors) else 0


if __name__ == "__main__":
    raise SystemExit(main())
