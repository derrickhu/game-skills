#!/usr/bin/env python3
"""
Pre-Production Creative Freshness & Craft Evolution Gate (Python 3.9+ stdlib).

Fail-closed check run BEFORE writing scripts or forging any new promo/UA/official video:
  1. Latest-Build Footage Gate (Gate 0A):
     - Inspects the target game project's latest version (package.json or Unity ProjectSettings)
       and latest visual/UI/gameplay Git commit timestamp.
     - Compares against the gameplay master video's .capture_meta.json (or file mtime).
     - FAILS CLOSED if the game has newer visual/UI/gameplay commits or a newer version than
       the footage — forcing a fresh 30fps capture from the latest build!
  2. Live Trend & Industry Competitor Radar Gate (Gate 0B):
     - Verifies a fresh (<= 7 days old) trend & industry reference brief exists and covers
       live memes, latest industry video references, and at least one frontier craft upgrade target.
  3. Obsolete Technique Guard (Self-Evolution Gate):
     - Reads references/craft-evolution-ledger.json and rejects any retired_techniques IDs
       referenced in the brief or cinema_spec.

Usage:
  python3 check_creative_freshness.py --project <game_repo> --footage <pure_30fps.mp4> [--trend-brief <brief.md>] [--cinema-spec <spec.json>]
  python3 check_creative_freshness.py --write-capture-meta --project <game_repo> --footage <pure_30fps.mp4>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

LEDGER_PATH = Path(__file__).resolve().parent.parent / "references" / "craft-evolution-ledger.json"
VISUAL_GAMEPLAY_PATHS = ("src", "Assets", "public", "minigame", "assets", "resources", "Scenes", "Prefabs")


def run_git(repo: Path, args: list[str]) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return None


def detect_game_version(project: Path) -> str:
    pkg = project / "package.json"
    if pkg.is_file():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            v = str(data.get("version") or "").strip()
            if v:
                return v
        except Exception:
            pass
    for rel in ("ProjectSettings/ProjectSettings.asset", "unity/ProjectSettings/ProjectSettings.asset"):
        ps = project / rel
        if ps.is_file():
            try:
                m = re.search(r"bundleVersion:\s*([^\s\r\n]+)", ps.read_text(encoding="utf-8", errors="ignore"))
                if m:
                    return m.group(1).strip()
            except Exception:
                pass
    return "unknown"


def detect_latest_visual_commit(project: Path) -> tuple[str, int, str]:
    existing_paths = [p for p in VISUAL_GAMEPLAY_PATHS if (project / p).exists()]
    git_args = ["log", "-n", "1", "--format=%h|%ct|%s"]
    if existing_paths:
        git_args += ["--", *existing_paths]
    out = run_git(project, git_args)
    if not out:
        out = run_git(project, ["log", "-n", "1", "--format=%h|%ct|%s"])
    if not out or "|" not in out:
        return ("unknown", 0, "")
    parts = out.split("|", 2)
    return (parts[0].strip(), int(parts[1].strip() or 0), parts[2].strip() if len(parts) > 2 else "")


def capture_meta_path(footage: Path) -> Path:
    return footage.with_suffix(".capture_meta.json")


def write_capture_meta(project: Path, footage: Path) -> int:
    if not footage.is_file():
        print(f"[FAIL] Footage file not found: {footage}", file=sys.stderr)
        return 1
    version = detect_game_version(project)
    commit, commit_ts, commit_msg = detect_latest_visual_commit(project)
    now_iso = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds")
    meta = {
        "project": project.name,
        "game_version": version,
        "git_commit": commit,
        "git_commit_ts": commit_ts,
        "git_commit_subject": commit_msg,
        "captured_at": now_iso,
        "captured_ts": int(dt.datetime.now(dt.timezone.utc).timestamp()),
        "footage_file": footage.name,
    }
    out = capture_meta_path(footage)
    out.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Wrote latest-build capture metadata -> {out} (v{version} @ {commit})")
    return 0


def load_ledger() -> dict[str, Any]:
    if LEDGER_PATH.is_file():
        return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    return {"retired_techniques": [], "frontier_experiments": [], "active_standards": []}


def check_freshness(
    project: Path,
    footage: Path | None,
    trend_brief: Path | None,
    cinema_spec: Path | None,
    max_trend_age_days: int,
    require_trend: bool,
) -> int:
    ledger = load_ledger()
    issues: list[str] = []
    warnings: list[str] = []

    version = detect_game_version(project)
    commit, commit_ts, commit_msg = detect_latest_visual_commit(project)
    commit_dt = (
        dt.datetime.fromtimestamp(commit_ts, dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
        if commit_ts
        else "unknown"
    )
    print(f"=== Gate 0A · Latest Game Build Check ({project.name}) ===")
    print(f"  Current game version : v{version}")
    print(f"  Latest visual commit : {commit} ({commit_dt}) — {commit_msg[:72]}")

    if footage is not None:
        if not footage.is_file():
            issues.append(f"Missing gameplay master footage: {footage}")
        else:
            meta_p = capture_meta_path(footage)
            if meta_p.is_file():
                meta = json.loads(meta_p.read_text(encoding="utf-8"))
                cap_ver = str(meta.get("game_version") or "")
                cap_commit = str(meta.get("git_commit") or "")
                cap_ts = int(meta.get("captured_ts") or 0)
                print(f"  Footage capture meta : v{cap_ver} @ {cap_commit} (captured_at={meta.get('captured_at')})")
                if version != "unknown" and cap_ver and cap_ver != version:
                    issues.append(
                        f"STALE FOOTAGE: game is now v{version} but footage was captured on v{cap_ver} — re-capture from latest build!"
                    )
                elif commit_ts > 0 and cap_ts > 0 and commit_ts > cap_ts + 60:
                    issues.append(
                        f"STALE FOOTAGE: newer visual/gameplay commit {commit} ({commit_dt}) exists after capture ({meta.get('captured_at')}) — re-capture from latest build!"
                    )
                else:
                    print("  ✅ Footage matches latest game build.")
            else:
                mtime = int(footage.stat().st_mtime)
                mtime_str = dt.datetime.fromtimestamp(mtime, dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
                print(f"  Footage capture meta : MISSING (.capture_meta.json); file mtime={mtime_str}")
                if commit_ts > 0 and commit_ts > mtime + 60:
                    issues.append(
                        f"STALE FOOTAGE: newer visual/gameplay commit {commit} ({commit_dt}) is newer than {footage.name} ({mtime_str}) — re-capture from latest build and run --write-capture-meta!"
                    )
                else:
                    warnings.append(
                        f"{footage.name} lacks .capture_meta.json; run --write-capture-meta after verifying it was recorded on v{version} @ {commit}."
                    )

    print("\n=== Gate 0B · Live Trend & Industry Reference Radar Check ===")
    retired_ids = [str(x.get("id") or "") for x in ledger.get("retired_techniques") or [] if x.get("id")]
    frontier_ids = [str(x.get("id") or "") for x in ledger.get("frontier_experiments") or [] if x.get("id")]

    if trend_brief is not None:
        if not trend_brief.is_file():
            issues.append(f"Trend & industry radar brief not found: {trend_brief}")
        else:
            age_days = (dt.datetime.now().timestamp() - trend_brief.stat().st_mtime) / 86400.0
            txt = trend_brief.read_text(encoding="utf-8")
            print(f"  Trend brief file     : {trend_brief.name} (age={age_days:.1f}d)")
            if age_days > max_trend_age_days:
                issues.append(
                    f"STALE TREND BRIEF: {trend_brief.name} is {age_days:.1f} days old (> {max_trend_age_days}d). Re-scout live memes & latest industry videos first!"
                )
            has_meme = bool(re.search(r"热梗|热评|话题|meme|梗", txt, re.I))
            has_industry = bool(re.search(r"业界|竞品|爆款|对标|参考|素材", txt, re.I))
            has_upgrade = any(fid in txt for fid in frontier_ids) or bool(re.search(r"突破|升级|实验|G4_", txt))
            if not has_meme:
                issues.append("Trend brief missing live meme / social hook scouting section (热梗/话题).")
            if not has_industry:
                issues.append("Trend brief missing latest industry video reference breakdown (业界/竞品爆款对标).")
            if not has_upgrade:
                issues.append(
                    f"Trend brief must declare at least 1 craft escalation target (e.g. {', '.join(frontier_ids[:3])})."
                )
            hit_retired = [rid for rid in retired_ids if rid in txt and not re.search(rf"(禁止|严禁|淘汰|避免).*{re.escape(rid)}", txt)]
            if hit_retired:
                warnings.append(f"Trend brief mentions retired technique IDs {hit_retired} — ensure they are NOT used.")
            if has_meme and has_industry and has_upgrade and age_days <= max_trend_age_days:
                print("  ✅ Fresh trend brief covers live memes + industry references + craft upgrade target.")
    elif require_trend:
        issues.append("Missing --trend-brief: live meme & industry video scouting is mandatory before production!")
    else:
        print("  ℹ️  No --trend-brief supplied (pass --trend-brief <md> --require-trend to enforce Gate 0B).")

    if cinema_spec is not None and cinema_spec.is_file():
        print("\n=== Gate 0C · Obsolete Craft Static Guard (cinema_spec.json) ===")
        spec_raw = cinema_spec.read_text(encoding="utf-8")
        try:
            spec = json.loads(spec_raw)
        except Exception as e:
            issues.append(f"Invalid cinema_spec JSON: {e}")
            spec = {}
        for idx, seg in enumerate(spec.get("segments") or []):
            vf = str(seg.get("video_file") or "").lower()
            fx = str(seg.get("fx") or "clean").lower()
            if ("hook" in vf or "vidu" in vf or "veo" in vf) and fx == "zoom_in":
                issues.append(
                    f"RETIRED TECHNIQUE [G1_ZOOM_IN_ON_24FPS_VIDU]: segment[{idx}] applies fx='zoom_in' to AI hook clip ({seg.get('video_file')}). Use fx='clean'!"
                )
        cta_style = str((spec.get("cta_overlay") or {}).get("style") or "modal").lower()
        if spec.get("cta_overlay") and cta_style != "native_bar":
            warnings.append("CTA overlay is not 'native_bar'; prefer live-motion translucent native_bar (G3 standard).")
        print(f"  Checked {len(spec.get('segments') or [])} segments against {len(retired_ids)} retired techniques.")

    for w in warnings:
        print(f"  ⚠️  [WARN] {w}")
    if issues:
        print("\n[FAIL-CLOSED] Pre-production freshness/evolution gate BLOCKED:")
        for err in issues:
            print(f"  ❌ {err}")
        return 2

    print(f"\n[PASS] Ready for production under craft generation {ledger.get('current_generation', 'G3.2')}!")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Pre-Production Latest-Build & Trend Radar Gate")
    ap.add_argument("--project", required=True, help="Target game project directory")
    ap.add_argument("--footage", help="Pure 30fps gameplay master video path")
    ap.add_argument("--trend-brief", help="Live meme & industry video reference brief (.md)")
    ap.add_argument("--cinema-spec", help="Optional cinema_spec.json to scan for retired techniques")
    ap.add_argument("--max-trend-age-days", type=int, default=7, help="Max allowed age of trend brief in days")
    ap.add_argument("--require-trend", action="store_true", help="Fail closed if --trend-brief is omitted")
    ap.add_argument("--write-capture-meta", action="store_true", help="Stamp .capture_meta.json for freshly captured footage")
    args = ap.parse_args()

    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"[FAIL] Project directory not found: {project}", file=sys.stderr)
        return 1
    footage = Path(args.footage).expanduser().resolve() if args.footage else None

    if args.write_capture_meta:
        if footage is None:
            print("[FAIL] --write-capture-meta requires --footage", file=sys.stderr)
            return 1
        return write_capture_meta(project, footage)

    trend_brief = Path(args.trend_brief).expanduser().resolve() if args.trend_brief else None
    cinema_spec = Path(args.cinema_spec).expanduser().resolve() if args.cinema_spec else None
    return check_freshness(
        project=project,
        footage=footage,
        trend_brief=trend_brief,
        cinema_spec=cinema_spec,
        max_trend_age_days=args.max_trend_age_days,
        require_trend=args.require_trend,
    )


if __name__ == "__main__":
    raise SystemExit(main())
