#!/usr/bin/env python3
"""Read-only Codex task routing. Never build or publish from discovery."""
import argparse
import json
import shlex
import subprocess
from pathlib import Path

import skillctl

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {"unity-tuanjie": "unity-tuanjie", "pixijs-ts": "pixijs-ts-minigame"}
WX = ("Assets/WX-WASM-SDK-V2", "wechat-minigame", "tools/upload_cdn.mjs",
      "project.config.json", "docs/release-greenlight.json")


def git(path, *args):
    run = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else ""


def delivery(project, mode, local, query):
    if mode not in ("visual", "change"):
        return {"status": "no-runtime-change"}
    if local:
        return {"status": "local-only"}
    if not any((project / p).exists() for p in WX):
        return {"status": "no-wx-fingerprint"}
    top = git(project, "rev-parse", "--show-toplevel")
    if not top or Path(top).resolve() != project:
        return {"status": "verify-project-root"}
    branch = git(project, "branch", "--show-current")
    default = git(project, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    default = default.removeprefix("origin/") or next(
        (x for x in ("main", "master") if git(project, "rev-parse", "--verify", "refs/heads/" + x)), "")
    primary = git(project, "worktree", "list", "--porcelain").splitlines()
    if not default or branch != default or not primary or primary[0] != "worktree " + str(project):
        return {"status": "defer-until-main", "branch": branch, "default": default}
    release = ROOT / "skills/10-dev/04-platform/wechat-minigame-export/scripts/release_minigame.mjs"
    if not release.is_file():
        raise FileNotFoundError(release)
    return {"status": "wx-trial-after-build-and-qa", "branch": branch,
            "command": shlex.join(["node", str(release), "--project", str(project),
                                   "--platform", "wx", "--desc", query]),
            "verify": ["版本号", "CDN HTTP 200", "微信体验版上传回执", "版本中心同步"]}


def plan(project, mode, local, query):
    project = project.resolve(strict=True)
    domain = {"ops": "ops", "pub": "pub", "governance": "foundation"}.get(mode, "dev")
    engine = skillctl.detect_project_engine(str(project)) if domain == "dev" else None
    entries = json.loads((ROOT / "registry.json").read_text())["skills"]
    live = {e["id"]: ROOT / e["path"] for e in entries if e["lifecycle"] == "active"}
    ids = ["studio-router"]
    refs = []
    if domain == "dev":
        if engine in ENGINES:
            ids.append(ENGINES[engine])
            refs.append(live[ENGINES[engine]] / "references/pitfalls.md")
        if mode != "review":
            ids += ["game-prototype-floors", "game-qa-verification"]
            if engine in ENGINES:
                tag = "unity" if engine == "unity-tuanjie" else "pixi"
                refs.append(live["game-qa-verification"] / f"references/self-check-{tag}.md")
        if mode == "visual":
            ids += ["game-art-direction", "minigame-ui-ux", "game-art-pipeline", "gameplay-feel-juice", "game-tdd-test-agent"]
        if mode == "visual" or (mode in ("change", "review") and any(
            word in query for word in ("美术替换", "替换美术", "美术重构", "重构美术", "旧资源", "废弃资源",
                                       "资源替换", "替换资源", "旧图集", "旧立绘", "retired art", "art replacement")
        )):
            refs.append(live["minigame-cdn-subpkg"] / "references/art-retirement.md")
    if mode == "governance":
        ids += ["skill-author", "skill-evolver"]
    wx = delivery(project, mode, local, query)
    if "command" in wx:
        ids.append("wechat-minigame-export")
    hits = skillctl.route_query(query, str(project) if engine else None, domain=domain)
    # A mention of art in a description alone should not trigger a full critique.
    if mode in ("review", "change") and any(
        h["id"] == "game-art-direction" and
        any(r.startswith(("kw:", "id:")) for r in h["reasons"]) for h in hits
    ):
        ids.append("game-art-direction")
    optional = [h["id"] for h in hits if h["id"] not in ids and
                (h["id"] not in ENGINES.values() or h["id"] == ENGINES.get(engine))]
    rules = [p for d in (["core", domain] if domain != "foundation" else ["core"])
             for p in sorted((ROOT / "rules" / d).glob("*.mdc"))]
    paths = rules + [live[s] / "SKILL.md" for s in ids] + refs
    context = project / "docs/00-game-context.md"
    return dict(project=str(project), engine=engine, domain=domain,
                context=str(context) if context.is_file() else None,
                root=str(ROOT), read=[str(p.relative_to(ROOT)) for p in paths],
                missing=[str(p) for p in paths if not p.is_file()],
                suggested=[str((live[s] / "SKILL.md").relative_to(ROOT)) for s in optional],
                delivery=wx, review="skill-evolver → capture 或更新既有 Skill 和回归用例")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--mode", choices=("review","change","visual","ops","pub","governance"), required=True)
    parser.add_argument("--local-only", action="store_true")
    parser.add_argument("summary", help="简短、可用于版本说明的任务摘要")
    args = parser.parse_args()
    result = plan(args.project, args.mode, args.local_only, args.summary)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(1 if result["missing"] else 0)
