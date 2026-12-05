#!/usr/bin/env python3
"""
One-command installer for Studio Unity TDD Test Harness (`com.studio.test-harness`).

Installs into any Unity / Tuanjie 2022.3+ project with ZERO production build impact:
  1. Copies embedded UPM package `Packages/com.studio.test-harness` (all code gated by
     `defineConstraints: ["STUDIO_TEST_HARNESS"]` so Release/WeChat/Douyin builds have 0 bytes).
  2. Scaffolds `Assets/Tests/Harness/<Project>TestHarness.asmdef` + `<Project>AuditDriver.cs`
     if missing (or with `--force`).
  3. Generates a standalone Node runner `run-unity-ui-audit.mjs` supporting:
       --gate none|p0|p1|all
       --baseline <before_audit_dir>
       --skip-build
       --tuanjie-bin <path>

Usage:
  python3 "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-tdd-test-agent/scripts/install_test_harness.py" \
    --unity-project /path/to/game/unity \
    --project-name mygame \
    --runtime-asmdef MyGame.Runtime
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path


def pascal_case(raw: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", raw) if p]
    if not parts:
        return "Game"
    out = "".join(p[:1].upper() + p[1:] for p in parts)
    if out[0].isdigit():
        out = "Game" + out
    return out


def slugify(raw: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw.strip().lower()).strip("_")
    return s or "game"


def detect_runtime_asmdef(unity_project: Path) -> str:
    scripts_dir = unity_project / "Assets" / "Scripts"
    if not scripts_dir.is_dir():
        return ""
    candidates: list[str] = []
    for p in sorted(scripts_dir.rglob("*.asmdef")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        name = data.get("name", "")
        if not name:
            continue
        if any(tok in name.lower() for tok in ("editor", "test", "harness")):
            continue
        if data.get("includePlatforms") == ["Editor"]:
            continue
        if data.get("noEngineReferences") is True:
            continue
        candidates.append(name)
    for c in candidates:
        if "runtime" in c.lower():
            return c
    return candidates[0] if candidates else ""


def build_asmdef(asm_name: str, runtime_ref: str) -> str:
    refs = ["Studio.TestHarness.Runtime"]
    if runtime_ref:
        refs.append(runtime_ref)
    payload = {
        "name": asm_name,
        "rootNamespace": asm_name,
        "references": refs,
        "includePlatforms": [],
        "excludePlatforms": [],
        "allowUnsafeCode": False,
        "overrideReferences": False,
        "precompiledReferences": [],
        "autoReferenced": True,
        "defineConstraints": ["STUDIO_TEST_HARNESS"],
        "versionDefines": [],
        "noEngineReferences": False,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def build_driver_cs(pascal: str, asm_name: str) -> str:
    return f"""#if STUDIO_TEST_HARNESS
using System.Collections;
using System.Collections.Generic;
using Studio.TestHarness;
using UnityEngine;

namespace {asm_name}
{{
    /// <summary>
    /// Project-specific thin audit driver for {pascal} (v2.0 Aesthetic + Mechanical TDD Harness).
    /// Auto-bootstraps ONLY when launched with `-studio-audit &lt;outDir&gt;`.
    /// Compiled out completely unless `STUDIO_TEST_HARNESS` scripting define is set.
    /// </summary>
    public sealed class {pascal}AuditDriver : IAestheticAuditDriver
    {{
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void AutoAttachIfAuditMode()
        {{
            if (!DualResAuditRunner.HasCliAuditFlag(out string outDir, out string profile, out bool capsule))
                return;
            DualResAuditRunner.StartAudit(new {pascal}AuditDriver(), outDir, profile, capsule);
        }}

        public string ProjectName => "{pascal}";
        public float DesignWidth => 1080f;
        public float DesignHeight => 1920f;

        public ArtStyleProfile GetArtStyleProfile() => new ArtStyleProfile
        {{
            styleName = "{pascal}_default",
            description = "Update this Art Bible profile to match your game's palette and contrast standard.",
            maxPureWhiteRatio = 0.22f,
            maxNeonGlareRatio = 0.12f,
            minStageLuminanceSpan = 0.35f,
            minStageFigureGroundSep = 0.05f,
            enforceTextContrast = true,
        }};

        public IEnumerator WaitUntilGameReady()
        {{
            for (int i = 0; i < 15; i++) yield return null;
        }}

        public RectTransform ResolvePhoneRoot()
        {{
            // TODO: Return your portrait PhoneRoot RectTransform, or null to audit main Canvas.
            return null;
        }}

        public void ConfigureResolutionProfile(string profileName, bool simulateCapsule, float simulatedCapsuleBottomPx)
        {{
            // TODO: Forward simulated WeChat capsule top inset & bottom Home safe area to your viewport manager.
        }}

        public IReadOnlyList<AuditScenario> BuildScenarios() => new List<AuditScenario>
        {{
            new AuditScenario
            {{
                Id = "home",
                Label = "主界面（初始态）",
                IsGameplayStage = true,
                IsFtueStart = true,
                CheckMotionVitality = true,
                SettleFrames = 10,
                ExtraWaitSec = 0.25f,
            }},
        }};
    }}
}}
#endif
"""


def build_runner_mjs(slug: str, unity_rel_expr: str) -> str:
    return f"""#!/usr/bin/env node
/**
 * Self-closing TDD Dual-Resolution Unity UI & Layout Audit runner for {slug}.
 *
 * 1. Incrementally syncs Unity project into a persistent shadow clone (/tmp/{slug}_audit_shadow)
 *    so it NEVER touches your working Library (WeChat/Douyin/Android) or an open Tuanjie/Unity GUI.
 * 2. Builds a clean non-Development macOS Standalone Audit Player with STUDIO_TEST_HARNESS define.
 * 3. Runs dual real-GPU portrait profiles (std_9x16 720x1280 + tall_195_wx 585x1266 capsule=1).
 * 4. Runs render_audit_report.py:
 *      - Binary TTF/OTF cmap glyph verification (catches subset tofu boxes missed on macOS)
 *      - Red/orange bounding-box screenshots + contact sheets
 *      - Deduplicated root-cause issue_ledger.json
 *      - Optional --baseline <before_dir> side-by-side Before/After closure report
 *      - Optional --ux-review <ux.json> --min-ux-score 25 L4 6-dim UX critic gate
 *      - TDD Gate exit code (--gate none|p0|p1|aesthetic|all; non-zero on RED, 0 on GREEN)
 */
import fs from 'node:fs';
import path from 'node:path';
import {{ execFileSync }} from 'node:child_process';
import {{ fileURLToPath }} from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const unitySrc = {unity_rel_expr};
const repoRoot = path.basename(unitySrc).toLowerCase() === 'unity' ? path.resolve(unitySrc, '..') : unitySrc;
const shadowRoot = '/tmp/{slug}_audit_shadow';
const appOut = path.join(shadowRoot, 'Builds', 'StudioAudit.app');
const outRoot = path.join(repoRoot, 'tmp', 'ui_audit');

function getFlagValue(flag, fallback = '') {{
  const idx = process.argv.indexOf(flag);
  return idx >= 0 && idx + 1 < process.argv.length ? process.argv[idx + 1] : fallback;
}}

const skipBuild = process.argv.includes('--skip-build');
const gate = getFlagValue('--gate', 'none');
const baseline = getFlagValue('--baseline', '');
const uxReview = getFlagValue('--ux-review', '');
const minUxScore = getFlagValue('--min-ux-score', '');
const explicitBin = getFlagValue('--tuanjie-bin', process.env.UNITY_BIN || process.env.TUANJIE_BIN || '');

function resolveUnityBinary() {{
  if (explicitBin && fs.existsSync(explicitBin)) return explicitBin;
  const candidates = [
    '/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie',
    '/Applications/Unity/Hub/Editor',
  ];
  if (fs.existsSync(candidates[0])) return candidates[0];
  if (fs.existsSync(candidates[1])) {{
    const dirs = fs.readdirSync(candidates[1]).sort().reverse();
    for (const d of dirs) {{
      const bin = path.join(candidates[1], d, 'Unity.app', 'Contents', 'MacOS', 'Unity');
      if (fs.existsSync(bin)) return bin;
    }}
  }}
  return '';
}}

const unityBin = resolveUnityBinary();
if (!unityBin) {{
  console.error('[audit] 未找到 Tuanjie / Unity 可执行文件，请通过 --tuanjie-bin 或 UNITY_BIN 指定');
  process.exit(1);
}}

function run(cmd, args, opts = {{}}) {{
  console.log(`\\n$ ${{cmd}} ${{args.join(' ')}}`);
  return execFileSync(cmd, args, {{ stdio: 'inherit', ...opts }});
}}

fs.mkdirSync(shadowRoot, {{ recursive: true }});
fs.rmSync(outRoot, {{ recursive: true, force: true }});
fs.mkdirSync(outRoot, {{ recursive: true }});

if (!skipBuild) {{
  console.log(`[audit] 增量同步工程至影子目录: ${{shadowRoot}}`);
  for (const sub of ['Assets', 'Packages', 'ProjectSettings']) {{
    const srcSub = path.join(unitySrc, sub);
    if (!fs.existsSync(srcSub)) continue;
    run('rsync', [
      '-a', '--delete',
      '--exclude', '.git',
      '--exclude', '.DS_Store',
      srcSub + '/',
      path.join(shadowRoot, sub) + '/',
    ]);
  }}

  // 将影子工程 Packages/manifest.json 里的相对 file:.. UPM 依赖改写为绝对路径，避免影子目录解析失败
  const shadowManifestPath = path.join(shadowRoot, 'Packages', 'manifest.json');
  if (fs.existsSync(shadowManifestPath)) {{
    const mf = JSON.parse(fs.readFileSync(shadowManifestPath, 'utf8'));
    let changed = false;
    if (mf.dependencies && typeof mf.dependencies === 'object') {{
      for (const [k, v] of Object.entries(mf.dependencies)) {{
        if (typeof v === 'string' && v.startsWith('file:.')) {{
          const absPkg = path.resolve(unitySrc, 'Packages', v.slice('file:'.length));
          mf.dependencies[k] = `file:${{absPkg}}`;
          changed = true;
        }}
      }}
    }}
    if (changed) {{
      fs.writeFileSync(shadowManifestPath, JSON.stringify(mf, null, 2) + '\\n', 'utf8');
    }}
  }}

  const buildLog = path.join(outRoot, 'tuanjie_audit_build.log');
  console.log(`[audit] 构建 Mac Audit Player -> ${{appOut}} (log: ${{buildLog}})`);
  try {{
    run(unityBin, [
      '-batchmode',
      '-nographics',
      '-quit',
      '-buildTarget', 'OSXUniversal',
      '-projectPath', shadowRoot,
      '-executeMethod', 'Studio.TestHarness.Editor.AuditBuildAndRunEditor.BuildMacAuditPlayer',
      '-audit-build-out', appOut,
      '-logFile', buildLog,
    ]);
  }} catch {{
    console.error(`[audit] 构建失败，打印最后 80 行日志 (${{buildLog}}):`);
    if (fs.existsSync(buildLog)) {{
      const lines = fs.readFileSync(buildLog, 'utf8').split('\\n');
      console.error(lines.slice(-80).join('\\n'));
    }}
    process.exit(1);
  }}
}}

const macOsDir = path.join(appOut, 'Contents', 'MacOS');
if (!fs.existsSync(macOsDir)) {{
  console.error(`[audit] 未找到构建产物: ${{macOsDir}}`);
  process.exit(1);
}}
const bins = fs.readdirSync(macOsDir).filter((f) => !f.startsWith('.'));
if (bins.length === 0) {{
  console.error(`[audit] ${{macOsDir}} 下无可执行文件`);
  process.exit(1);
}}
const appBin = path.join(macOsDir, bins[0]);

const profiles = [
  {{ name: 'std_9x16', width: 720, height: 1280, capsule: 0 }},
  {{ name: 'tall_195_wx', width: 585, height: 1266, capsule: 1 }},
];

for (const p of profiles) {{
  const profOut = path.join(outRoot, p.name);
  fs.mkdirSync(profOut, {{ recursive: true }});
  const playerLog = path.join(profOut, 'player.log');
  console.log(`\\n[audit] 运行实机巡检档位 ${{p.name}} (${{p.width}}x${{p.height}}, capsule=${{p.capsule}})...`);
  run(appBin, [
    '-screen-fullscreen', '0',
    '-screen-width', String(p.width),
    '-screen-height', String(p.height),
    '-studio-audit', profOut,
    '-audit-profile', p.name,
    '-audit-capsule', String(p.capsule),
    '-audit-artcdn-parent', path.join(unitySrc, 'Assets'),
    '-logFile', playerLog,
  ], {{ timeout: 120_000 }});
}}

function resolvePythonWithPil() {{
  const candidates = [
    process.env.STUDIO_AUDIT_PYTHON,
    'python3',
    '/usr/bin/python3',
    '/opt/homebrew/bin/python3',
    path.join(process.env.HOME || '', '.venv-html-to-docx/bin/python3'),
  ].filter(Boolean);
  for (const py of candidates) {{
    try {{
      execFileSync(py, ['-c', 'import PIL'], {{ stdio: 'ignore' }});
      return {{ cmd: py, prefix: [] }};
    }} catch {{
      // try next
    }}
  }}
  const uvCandidates = [
    path.join(process.env.HOME || '', '.local/bin/uv'),
    'uv',
  ];
  for (const uv of uvCandidates) {{
    try {{
      execFileSync(uv, ['--version'], {{ stdio: 'ignore' }});
      return {{ cmd: uv, prefix: ['run', '--with', 'pillow', 'python3'] }};
    }} catch {{
      // try next
    }}
  }}
  return {{ cmd: 'python3', prefix: [] }};
}}

const pyScript = path.join(unitySrc, 'Packages/com.studio.test-harness/Tools/render_audit_report.py');
const pyExec = resolvePythonWithPil();
const pyArgs = [
  ...pyExec.prefix,
  pyScript,
  '--audit-root', outRoot,
  '--unity-assets', path.join(unitySrc, 'Assets'),
  '--gate', gate,
];
if (baseline) {{
  pyArgs.push('--baseline', baseline);
}}
if (uxReview) {{
  pyArgs.push('--ux-review', uxReview);
}}
if (minUxScore) {{
  pyArgs.push('--min-ux-score', minUxScore);
}}
try {{
  run(pyExec.cmd, pyArgs);
}} catch (err) {{
  process.exit(err.status || 2);
}}

console.log(`\\n[audit] 全部完成！体检报告: ${{path.join(outRoot, 'AUDIT_REPORT.md')}}`);
"""


def copy_package(src_pkg: Path, dst_pkg: Path) -> None:
    if not src_pkg.is_dir():
        raise FileNotFoundError(f"Missing package template: {src_pkg}")
    dst_pkg.mkdir(parents=True, exist_ok=True)
    # Copy cleanly without deleting existing Unity .meta files in destination
    for root, dirs, files in os.walk(src_pkg):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = Path(root).relative_to(src_pkg)
        target_dir = dst_pkg / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname.endswith((".pyc", ".meta")) or fname == ".DS_Store":
                continue
            shutil.copy2(Path(root) / fname, target_dir / fname)


def main() -> int:
    parser = argparse.ArgumentParser(description="Install com.studio.test-harness into a Unity project")
    parser.add_argument("--unity-project", required=True, help="Path to Unity project root (contains Assets/ and Packages/)")
    parser.add_argument("--project-name", default="", help="Short project slug (default: inferred from path)")
    parser.add_argument("--runtime-asmdef", default="", help="Main runtime asmdef name (auto-detected if omitted)")
    parser.add_argument("--runner-out", default="", help="Output path for run-unity-ui-audit.mjs")
    parser.add_argument("--force", action="store_true", help="Overwrite existing AuditDriver stub and runner script")
    args = parser.parse_args()

    unity_proj = Path(args.unity_project).expanduser().resolve()
    if not (unity_proj / "Assets").is_dir() or not (unity_proj / "ProjectSettings").is_dir():
        print(f"[ERROR] Invalid Unity project directory (expected Assets/ and ProjectSettings/): {unity_proj}", file=sys.stderr)
        return 1

    inferred = unity_proj.parent.name if unity_proj.name.lower() == "unity" else unity_proj.name
    slug = slugify(args.project_name or inferred)
    pascal = pascal_case(args.project_name or inferred)

    skill_dir = Path(__file__).resolve().parent.parent
    src_pkg = skill_dir / "assets" / "com.studio.test-harness"
    dst_pkg = unity_proj / "Packages" / "com.studio.test-harness"
    copy_package(src_pkg, dst_pkg)
    print(f"[OK] Installed UPM package -> {dst_pkg}")

    runtime_ref = args.runtime_asmdef or detect_runtime_asmdef(unity_proj)
    harness_dir = unity_proj / "Assets" / "Tests" / "Harness"
    harness_dir.mkdir(parents=True, exist_ok=True)
    asm_name = f"{pascal}.TestHarness"
    asm_path = harness_dir / f"{asm_name}.asmdef"
    driver_path = harness_dir / f"{pascal}AuditDriver.cs"

    if runtime_ref:
        if args.force or not asm_path.exists():
            asm_path.write_text(build_asmdef(asm_name, runtime_ref), encoding="utf-8")
            print(f"[OK] Wrote asmdef -> {asm_path} (runtime ref: {runtime_ref})")
        else:
            print(f"[SKIP] Exists (use --force to overwrite): {asm_path}")
    else:
        print(f"[OK] Detected default Assembly-CSharp runtime (skipped separate asmdef; driver guarded by #if STUDIO_TEST_HARNESS)")

    if args.force or not driver_path.exists():
        driver_path.write_text(build_driver_cs(pascal, asm_name), encoding="utf-8")
        print(f"[OK] Wrote audit driver stub -> {driver_path}")
    else:
        print(f"[SKIP] Exists (use --force to overwrite): {driver_path}")

    if args.runner_out:
        runner_path = Path(args.runner_out).expanduser().resolve()
    elif unity_proj.name.lower() == "unity":
        runner_path = unity_proj.parent / "scripts" / "run-unity-ui-audit.mjs"
    else:
        runner_path = unity_proj / "Tools" / "run-unity-ui-audit.mjs"

    runner_path.parent.mkdir(parents=True, exist_ok=True)
    rel_to_unity = os.path.relpath(unity_proj, runner_path.parent).replace("\\", "/")
    unity_rel_expr = f"path.resolve(__dirname, '{rel_to_unity}')"
    if args.force or not runner_path.exists():
        runner_path.write_text(build_runner_mjs(slug, unity_rel_expr), encoding="utf-8")
        st = runner_path.stat()
        runner_path.chmod(st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print(f"[OK] Wrote audit runner -> {runner_path}")
    else:
        print(f"[SKIP] Exists (use --force to overwrite): {runner_path}")

    print("\nNext steps:")
    print(f"  1. Wire your screens in {driver_path}")
    print(f"  2. Capture baseline:   node {runner_path} --gate none && cp -R <repo>/tmp/ui_audit /tmp/{slug}_audit_before")
    print(f"  3. Run TDD Gate loop:  node {runner_path} --gate p1 --baseline /tmp/{slug}_audit_before")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
