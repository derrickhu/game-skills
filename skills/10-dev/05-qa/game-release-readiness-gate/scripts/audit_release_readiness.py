#!/usr/bin/env python3
"""
Industry Tier-1 8-Pillar Full-Game Release Readiness Gate & Gated WeChat Auto-Upload Pipeline.

Audits Unity/Tuanjie and PixiJS/TS minigames across 8 holistic pillars BEFORE uploading a Trial build:
  D1. Base Kit & Platform Compliance (delegates to audit_base_kit.py + bundle ID / version / IAP checks)
  D2. Audio Completeness & Acoustics (BGM + 5-family SFX + real ffprobe/ffmpeg 16kHz PCM onset/loudness/crest + WeChat lifecycle)
  D3. Art, Typography, Animation & Store/Social Assets (ASTC 4x4, fonts, anims, 5:4 share card, launch cover)
  D4. 4-Layer UI & Aesthetic TDD Gate (com.studio.test-harness issue_ledger.json + L4 6-dim ux_review.json)
  D5. Core Loop, FTUE & Game Feel (FTUE red-dot restraint, motion vitality, button press feedback, juice & fallback guards)
  D6. Engineering Health, Unit Tests & Performance (0 Missing Scripts, Update() GC scan, NUnit/Vitest XML, frame ms telemetry)
  D7. Telemetry, LiveOps & Monetization Readiness (analytics, remote config fallback, ad guards, share menu)
  D8. WeChat Build, CDN HTTP 200 & Gated Auto-Upload (upload_wx.mjs --check -> on 0 P0 optionally auto-uploads + Handoff Card)

Zero third-party Python dependencies (uses stdlib + optional ffprobe/ffmpeg + sibling studio scripts).
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
SKILLS_QA_DIR = SCRIPT_DIR.parent.parent  # .../10-dev/05-qa
DEV_DOMAIN_DIR = SKILLS_QA_DIR.parent     # .../10-dev
BASE_KIT_SCRIPT = DEV_DOMAIN_DIR / "04-platform" / "minigame-save-liveops" / "scripts" / "audit_base_kit.py"
UPLOAD_WX_SCRIPT = DEV_DOMAIN_DIR / "04-platform" / "wechat-minigame-export" / "scripts" / "upload_wx.mjs"
RELEASE_WX_SCRIPT = DEV_DOMAIN_DIR / "04-platform" / "wechat-minigame-export" / "scripts" / "release_wx.mjs"


@dataclass
class CheckItem:
    pillar: str
    code: str
    title: str
    severity: str       # P0 | P1 | P2
    status: str         # PASS | FAIL | WARN | SKIP
    evidence: str = ""
    fix_hint: str = ""


@dataclass
class AudioMetric:
    file: str
    kind: str           # bgm | sfx
    size_kb: float
    duration_s: float
    sample_rate: int
    channels: int
    bitrate_kbps: int
    lead_silence_ms: float
    peak_db: float
    rms_db: float
    crest_db: float
    flags: list[str] = field(default_factory=list)


def detect_project(root: Path, forced: str = "auto") -> tuple[str, Path, list[Path]]:
    """Return (engine, engine_root, source_dirs)."""
    if forced == "unity" or (forced == "auto" and (root / "ProjectSettings" / "ProjectVersion.txt").exists()):
        return "unity", root, [root / "Assets" / "Scripts"]
    if forced == "auto" and (root / "unity" / "ProjectSettings" / "ProjectVersion.txt").exists():
        return "unity", root / "unity", [root / "unity" / "Assets" / "Scripts"]
    if forced == "pixi" or (forced == "auto" and (root / "src").is_dir()):
        return "pixi", root, [root / "src"]
    if (root / "Assets" / "Scripts").is_dir():
        return "unity", root, [root / "Assets" / "Scripts"]
    if (root / "unity" / "Assets" / "Scripts").is_dir():
        return "unity", root / "unity", [root / "unity" / "Assets" / "Scripts"]
    return "pixi", root, [root / "src"]


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    return "\n".join(re.sub(r"(?<!:)//.*$", "", line) for line in text.splitlines())


def collect_source_corpus(source_dirs: list[Path], engine: str, include_editor: bool = False) -> dict[str, str]:
    exts = {".cs"} if engine == "unity" else {".ts", ".tsx", ".js", ".mjs"}
    corpus: dict[str, str] = {}
    for d in source_dirs:
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in exts:
                continue
            rel = str(p)
            if "/Tests/" in rel or "/__tests__/" in rel or ".test." in p.name or ".spec." in p.name:
                continue
            if not include_editor and "/Editor/" in rel:
                continue
            try:
                corpus[rel] = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
    return corpus


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout)


# ══════════════════════ D1: Base Kit & Platform Compliance ══════════════════════

def audit_d1_base_kit(
    repo_root: Path,
    engine: str,
    engine_root: Path,
    corpus: dict[str, str],
    items: list[CheckItem],
) -> dict[str, Any]:
    base_kit_data: dict[str, Any] = {}
    if BASE_KIT_SCRIPT.is_file():
        proc = run_cmd([sys.executable, str(BASE_KIT_SCRIPT), str(repo_root), "--json"], timeout=45)
        try:
            base_kit_data = json.loads(proc.stdout)
        except Exception:
            base_kit_data = {"parse_error": proc.stderr[:300]}

        bk_items = base_kit_data.get("checks") or base_kit_data.get("items") or []
        passed_cnt = sum(1 for it in bk_items if it.get("passed"))
        p0_fails = [it for it in bk_items if not it.get("passed") and it.get("severity") == "P0"]
        if bk_items:
            if not p0_fails:
                items.append(CheckItem(
                    "D1 基础底座与合规", "B1_BASE_KIT", "通用基础能力底座统一包（11项）", "P0", "PASS",
                    evidence=f"audit_base_kit.py {passed_cnt}/{len(bk_items)} 全绿（0 P0 违规）",
                ))
            else:
                fail_names = "；".join(f"{it.get('title')}: {', '.join(it.get('missing', [])[:2])}" for it in p0_fails[:4])
                items.append(CheckItem(
                    "D1 基础底座与合规", "B1_BASE_KIT", "通用基础能力底座统一包（11项）", "P0", "FAIL",
                    evidence=f"audit_base_kit.py {passed_cnt}/{len(bk_items)} 通过，{len(p0_fails)} 项 P0 未达标：{fail_names}",
                    fix_hint="按 minigame-save-liveops 接入统一包 com.gp.publish-sdk / @gp/publish-sdk 并跑 audit_base_kit.py --strict 至 11/11 全绿",
                ))
        else:
            items.append(CheckItem(
                "D1 基础底座与合规", "B1_BASE_KIT", "通用基础能力底座统一包（11项）", "P1", "WARN",
                evidence=f"audit_base_kit.py 输出解析失败：{base_kit_data.get('parse_error', 'unknown')}",
            ))
    else:
        items.append(CheckItem(
            "D1 基础底座与合规", "B1_BASE_KIT", "通用基础能力底座统一包（11项）", "P1", "SKIP",
            evidence=f"未找到 {BASE_KIT_SCRIPT}",
        ))

    # Unity Bundle Identifier 4-place sync check
    if engine == "unity":
        ps = engine_root / "ProjectSettings" / "ProjectSettings.asset"
        if ps.is_file():
            raw = ps.read_text(encoding="utf-8", errors="ignore")
            comp = re.search(r"^\s*companyName:\s*(.+)$", raw, re.M)
            prod = re.search(r"^\s*productName:\s*(.+)$", raw, re.M)
            exp = re.search(r"^\s*expectedBundleIdentifier:\s*(.+)$", raw, re.M)
            bver = re.search(r"^\s*bundleVersion:\s*(.+)$", raw, re.M)
            app_ids = re.findall(r"^\s*(?:Android|iPhone|Standalone|WeixinMiniGame):\s*(com\.\S+)$", raw, re.M)
            comp_v = comp.group(1).strip() if comp else ""
            prod_v = prod.group(1).strip() if prod else ""
            exp_v = exp.group(1).strip() if exp else ""
            ver_v = bver.group(1).strip() if bver else ""
            unique_ids = set(app_ids)
            if exp_v and unique_ids == {exp_v} and "DefaultCompany" not in comp_v:
                items.append(CheckItem(
                    "D1 基础底座与合规", "B7_BUNDLE_ID", "Unity 包名四处对齐与版本号", "P0", "PASS",
                    evidence=f"bundleId={exp_v} (company={comp_v}, product={prod_v}, bundleVersion={ver_v})",
                ))
            else:
                items.append(CheckItem(
                    "D1 基础底座与合规", "B7_BUNDLE_ID", "Unity 包名四处对齐与版本号", "P0", "FAIL",
                    evidence=f"company={comp_v}, product={prod_v}, expected={exp_v}, platformIds={sorted(unique_ids)}",
                    fix_hint="对齐 ProjectSettings.asset 中 companyName / productName / expectedBundleIdentifier / applicationIdentifier 各平台项",
                ))

    # Hardcoded version / unlicensed IAP / fake ISBN static compliance scan
    clean_corpus = {k: strip_comments(v) for k, v in corpus.items()}
    iap_hits = []
    fake_isbn_hits = []
    hardcoded_ver_hits = []
    ctx_file = repo_root / "docs" / "00-game-context.md"
    has_isbn = False
    if ctx_file.is_file():
        ctx_txt = ctx_file.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"ISBN\s*978-7-\d{4}-\d{4}-\d", ctx_txt):
            has_isbn = True

    for fpath, text in clean_corpus.items():
        fname = Path(fpath).name
        if not has_isbn and re.search(r"\b(requestMidasPayment|requestMidasFriendPayment|RequestMidasPayment)\b", text):
            iap_hits.append(fname)
        if re.search(r"ISBN\s*978-7-0000|新广出审\[20\d\d\]0000|版号[:：]\s*(?:待申请|占位|TBD|XXXX)", text):
            fake_isbn_hits.append(fname)
        if re.search(r'["\']v1\.0(?:\.0)?(?:\s*\([^)]*\))?["\']', text) and "Version" not in fname and "AppVersion" not in fname:
            # Exclude save-version constants like SaveVersion = "v1.0"
            for m in re.finditer(r'.{0,40}["\']v1\.0(?:\.0)?(?:\s*\([^)]*\))?["\'].{0,20}', text):
                seg = m.group(0)
                if not re.search(r"save|schema|protocol|api|fallback|default", seg, re.I):
                    hardcoded_ver_hits.append(f"{fname}:{seg.strip()[:36]}")
                    break

    if iap_hits:
        items.append(CheckItem(
            "D1 基础底座与合规", "B6_NO_UNLICENSED_IAP", "无版号严禁内购计费（IAP 红线）", "P0", "FAIL",
            evidence=f"未声明正式版号却检测到内购接口：{', '.join(iap_hits[:4])}",
            fix_hint="无版号大陆小游戏严禁任何 IAP 计费接口，请彻底移除或仅在持证分支启用",
        ))
    else:
        items.append(CheckItem(
            "D1 基础底座与合规", "B6_NO_UNLICENSED_IAP", "无版号严禁内购计费（IAP 红线）", "P0", "PASS",
            evidence="未检出违规内购计费调用" + ("（已声明版号）" if has_isbn else "（纯 IAA 合规）"),
        ))

    if fake_isbn_hits:
        items.append(CheckItem(
            "D1 基础底座与合规", "B7_NO_FAKE_ISBN", "严禁伪造版号/占位审批文号", "P0", "FAIL",
            evidence=f"检出疑似伪造/占位版号文案：{', '.join(fake_isbn_hits[:4])}",
            fix_hint="无版号阶段仅展示软著号/著作权人/版本号，严禁伪造 ISBN 或审批文号",
        ))
    else:
        items.append(CheckItem(
            "D1 基础底座与合规", "B7_NO_FAKE_ISBN", "严禁伪造版号/占位审批文号", "P0", "PASS",
            evidence="源码未检出伪造版号/占位文号",
        ))

    if hardcoded_ver_hits:
        items.append(CheckItem(
            "D1 基础底座与合规", "B5_DYNAMIC_VERSION", "真实动态版本号（禁硬编码 v1.0）", "P1", "WARN",
            evidence=f"疑似硬编码展示版本号：{'; '.join(hardcoded_ver_hits[:3])}",
            fix_hint="统一经 Gp.PublishSdk.AppVersionInfo / resolveAppVersion 动态读取 Application.version",
        ))
    else:
        items.append(CheckItem(
            "D1 基础底座与合规", "B5_DYNAMIC_VERSION", "真实动态版本号（禁硬编码 v1.0）", "P1", "PASS",
            evidence="未检出写死 UI 展示版本号",
        ))

    # Unity WeChat PublishSdk anti-stripping guard (prevents UnityLinker silently stripping Gp.PublishSdk.WeChat!)
    if engine == "unity" and (engine_root / "Packages" / "com.qq.weixin.minigame").is_dir():
        manifest_p = engine_root / "Packages" / "manifest.json"
        has_pub_sdk = manifest_p.is_file() and "com.gp.publish-sdk" in manifest_p.read_text(encoding="utf-8", errors="ignore")
        if has_pub_sdk:
            all_src = "\n".join(clean_corpus.values())
            link_xml = engine_root / "Assets" / "link.xml"
            has_link_xml = link_xml.is_file() and "Gp.PublishSdk.WeChat" in link_xml.read_text(encoding="utf-8", errors="ignore")
            has_hard_ref = "WxRuntimeDriver.EnsureRegistered" in all_src
            if has_hard_ref or has_link_xml:
                items.append(CheckItem(
                    "D1 基础底座与合规", "B1_WX_LINKER_GUARD", "微信驱动防 IL2CPP 裁剪保护（OpenID/UnionID/GM）", "P0", "PASS",
                    evidence=f"hardRef={has_hard_ref}, Assets/link.xml={has_link_xml}（确保 Gp.PublishSdk.WeChat.dll 永不被 UnityLinker 裁剪）",
                ))
            else:
                items.append(CheckItem(
                    "D1 基础底座与合规", "B1_WX_LINKER_GUARD", "微信驱动防 IL2CPP 裁剪保护（OpenID/UnionID/GM）", "P0", "FAIL",
                    evidence="检测到 com.gp.publish-sdk + com.qq.weixin.minigame，但未在业务层调用 WxRuntimeDriver.EnsureRegistered() 且缺少 Assets/link.xml",
                    fix_hint="在 CloudBackend.Init() 的微信分支显式调用 Gp.PublishSdk.WeChat.WxRuntimeDriver.EnsureRegistered() 并补充 Assets/link.xml 保留 Gp.PublishSdk.WeChat",
                ))

    return base_kit_data


# ══════════════════════ D2: Audio Completeness & Acoustics ══════════════════════

AUDIO_EXTS = {".mp3", ".ogg", ".wav", ".m4a", ".aac"}
SFX_VERB_FAMILIES = [
    ("UI点击/确认", r"(click|tap|btn|button|select|confirm|tab|ui_)"),
    ("普攻/操作命中", r"(slash|hit|attack|shoot|match|swap|move|pop|strike|chop|swing)"),
    ("暴击/技能/连消", r"(crit|skill|cast|whirl|cleave|combo|special|ult|burst|slam|rain|spell)"),
    ("掉落/拾取/开箱", r"(loot|drop|coin|chest|summon|gacha|reward|pickup|gem|treasure|open)"),
    ("升级/强化/结算", r"(levelup|upgrade|win|victory|unlock|star|equip|complete|salvage|merge|clear)"),
]


def discover_audio_files(repo_root: Path, engine: str, engine_root: Path) -> list[Path]:
    search_roots = []
    if engine == "unity":
        for rel in ("Assets/Resources", "Assets/Audio", "Assets/ArtCdn", "Assets/StreamingAssets"):
            p = engine_root / rel
            if p.is_dir():
                search_roots.append(p)
    else:
        for rel in ("public", "assets", "src/assets", "minigame/subpackages", "minigame/audio"):
            p = repo_root / rel
            if p.is_dir():
                search_roots.append(p)

    found: list[Path] = []
    seen: set[Path] = set()
    for sr in search_roots:
        for p in sorted(sr.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in AUDIO_EXTS:
                continue
            rp = p.resolve()
            if rp in seen:
                continue
            if any(skip in p.parts for skip in ("WX-WASM-SDK-V2", "Tests", "node_modules", "Library", "Temp")):
                continue
            seen.add(rp)
            found.append(p)
    return found


def analyze_audio_file(p: Path, has_ffmpeg: bool) -> AudioMetric:
    size_kb = p.stat().st_size / 1024.0
    low = p.stem.lower()
    dur = 0.0
    sr = 0
    ch = 0
    br = 0
    lead_ms = 0.0
    peak_db = -99.0
    rms_db = -99.0
    crest_db = 0.0
    flags: list[str] = []

    if has_ffmpeg:
        pr = run_cmd(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(p)], timeout=20)
        if pr.returncode == 0 and pr.stdout.strip():
            try:
                info = json.loads(pr.stdout)
                dur = float(info.get("format", {}).get("duration", 0.0) or 0.0)
                br = int(float(info.get("format", {}).get("bit_rate", 0) or 0) // 1000)
                streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
                if streams:
                    sr = int(streams[0].get("sample_rate", 0) or 0)
                    ch = int(streams[0].get("channels", 0) or 0)
            except Exception:
                pass

        # Measure true onset latency & loudness via 16kHz mono PCM (cap probe at 45s for long BGM)
        ff_cmd = ["ffmpeg", "-v", "error", "-t", "45", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        pcm_proc = subprocess.run(ff_cmd, capture_output=True, timeout=20)
        pcm = pcm_proc.stdout
        n = len(pcm) // 2
        if n > 0:
            samples = struct.unpack(f"<{n}h", pcm)
            thresh = int(32767 * (10 ** (-42.0 / 20.0)))  # -42 dBFS onset threshold
            lead_idx = next((i for i, s in enumerate(samples) if abs(s) >= thresh), n)
            lead_ms = lead_idx / 16.0
            peak = max(abs(s) for s in samples)
            peak_db = 20.0 * math.log10(peak / 32767.0) if peak > 0 else -99.0
            rms = math.sqrt(sum(s * s for s in samples) / float(n))
            rms_db = 20.0 * math.log10(rms / 32767.0) if rms > 0 else -99.0
            crest_db = max(0.0, peak_db - rms_db)

    is_bgm = bool(re.search(r"(bgm|music|theme|ambient|loop_bg|ost)", low)) or dur >= 15.0
    kind = "bgm" if is_bgm else "sfx"

    if p.stat().st_size == 0 or (has_ffmpeg and (dur < 0.03 or peak_db < -28.0)):
        flags.append("P0:DEAD_SILENT")
    if p.suffix.lower() == ".wav" and size_kb > 500.0 and "ArtCdn" not in p.parts:
        flags.append("P0:UNCOMPRESSED_WAV")
    if has_ffmpeg and kind == "sfx" and dur < 3.0:
        is_ui_tap = bool(re.search(r"(click|tap|ui_)", low))
        max_lead = 20.0 if is_ui_tap else 35.0
        if lead_ms > max_lead:
            flags.append(f"P0:LEAD_SILENCE({lead_ms:.0f}ms>{max_lead:.0f}ms)")
        if peak_db >= -0.05:
            flags.append("P1:CLIP_CEILING")
        if dur >= 0.25 and not is_ui_tap and crest_db > 19.0:
            flags.append(f"P1:HIGH_CREST({crest_db:.1f}dB)")
    elif has_ffmpeg and kind == "bgm":
        if dur < 25.0:
            flags.append(f"P1:SHORT_BGM({dur:.1f}s<25s)")
        if rms_db < -24.0:
            flags.append(f"P1:QUIET_BGM(rms={rms_db:.1f}dB)")
        elif rms_db > -10.0:
            flags.append(f"P1:LOUD_BGM(rms={rms_db:.1f}dB)")
        if peak_db > -0.5:
            flags.append("P1:BGM_HOT_PEAK")

    return AudioMetric(
        file=p.name,
        kind=kind,
        size_kb=round(size_kb, 1),
        duration_s=round(dur, 2),
        sample_rate=sr,
        channels=ch,
        bitrate_kbps=br,
        lead_silence_ms=round(lead_ms, 1),
        peak_db=round(peak_db, 1),
        rms_db=round(rms_db, 1),
        crest_db=round(crest_db, 1),
        flags=flags,
    )


def audit_d2_audio(
    repo_root: Path,
    engine: str,
    engine_root: Path,
    corpus: dict[str, str],
    items: list[CheckItem],
) -> list[AudioMetric]:
    audio_files = discover_audio_files(repo_root, engine, engine_root)
    has_ffmpeg = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
    metrics = [analyze_audio_file(p, has_ffmpeg) for p in audio_files]

    bgms = [m for m in metrics if m.kind == "bgm"]
    sfxs = [m for m in metrics if m.kind == "sfx"]

    # A1. BGM presence & loop length
    valid_bgms = [m for m in bgms if "P0:DEAD_SILENT" not in m.flags]
    if not valid_bgms:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A1_BGM_EXIST", "循环背景音乐（BGM）覆盖", "P0", "FAIL",
            evidence=f"未找到可用循环 BGM 音频文件（共扫描音频 {len(metrics)} 条）",
            fix_hint="通过 vertex-media (lyria-002) 生成至少 1 首 >=30s 无缝循环主 BGM 并接入音频管理器",
        ))
    else:
        longest = max(valid_bgms, key=lambda m: m.duration_s)
        if has_ffmpeg and longest.duration_s < 25.0:
            items.append(CheckItem(
                "D2 音频完整度（BGM/SFX/声学）", "A1_BGM_EXIST", "循环背景音乐（BGM）覆盖", "P1", "WARN",
                evidence=f"检出 {len(valid_bgms)} 首 BGM，但最长仅 {longest.duration_s:.1f}s (<25s 易产生重复疲劳)",
                fix_hint="建议主循环 BGM 至少 30~60s，并可增配 Boss/紧张阶段变奏曲",
            ))
        else:
            extra_note = "" if len(valid_bgms) >= 2 else "（仅 1 首主 BGM，后续可增配独立 Boss/局外曲）"
            items.append(CheckItem(
                "D2 音频完整度（BGM/SFX/声学）", "A1_BGM_EXIST", "循环背景音乐（BGM）覆盖", "P0", "PASS",
                evidence=f"已配置 {len(valid_bgms)} 首循环 BGM：{', '.join(f'{m.file}({m.duration_s:.1f}s)' for m in valid_bgms[:4])}{extra_note}",
            ))

    # A2. 5 Core Verb SFX Coverage
    sfx_names_blob = " ".join(m.file.lower() for m in sfxs)
    covered_fams = []
    missing_fams = []
    for label, pat in SFX_VERB_FAMILIES:
        if re.search(pat, sfx_names_blob):
            covered_fams.append(label)
        else:
            missing_fams.append(label)

    if len(covered_fams) < 3:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A2_SFX_VERBS", "核心游戏动词音效覆盖（5大动词族）", "P0", "FAIL",
            evidence=f"仅覆盖 {len(covered_fams)}/5 类动词（共 {len(sfxs)} 条 SFX）；缺失：{'、'.join(missing_fams)}",
            fix_hint="使用 game-sfx-gen 补齐点击、攻击命中、技能暴击、掉落开箱、升级胜利核心动词短音效",
        ))
    elif missing_fams:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A2_SFX_VERBS", "核心游戏动词音效覆盖（5大动词族）", "P1", "WARN",
            evidence=f"已覆盖 {len(covered_fams)}/5 类动词（共 {len(sfxs)} 条 SFX）；建议补充：{'、'.join(missing_fams)}",
        ))
    else:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A2_SFX_VERBS", "核心游戏动词音效覆盖（5大动词族）", "P0", "PASS",
            evidence=f"5/5 核心动词族全部覆盖（共 {len(sfxs)} 条实采样 SFX）",
        ))

    # A3/A4/A6. Acoustic P0 defects (dead silent / leading silence latency / giant wav)
    dead_files = [m.file for m in metrics if "P0:DEAD_SILENT" in m.flags]
    lead_bad = [f"{m.file}({m.lead_silence_ms:.0f}ms)" for m in metrics if any(f.startswith("P0:LEAD_SILENCE") for f in m.flags)]
    wav_bad = [f"{m.file}({m.size_kb:.0f}KB)" for m in metrics if "P0:UNCOMPRESSED_WAV" in m.flags]

    if dead_files:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A3_AUDIO_ALIVE", "音频零废条/哑音检测", "P0", "FAIL",
            evidence=f"检出 0 字节或哑音废条（<-28dB）：{', '.join(dead_files[:6])}",
            fix_hint="重制或重新压限上述哑音文件",
        ))
    else:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A3_AUDIO_ALIVE", "音频零废条/哑音检测", "P0", "PASS",
            evidence=f"全部 {len(metrics)} 条音频均有效发声（峰值 >= -28 dBFS）" if has_ffmpeg else "未安装 ffmpeg，仅完成字节数检查",
        ))

    if lead_bad:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A4_LEAD_SILENCE", "短音效首部零死静音（防手感迟滞）", "P0", "FAIL",
            evidence=f"短 SFX 首部静音超标（UI>20ms / 常规>35ms）：{', '.join(lead_bad[:6])}",
            fix_hint="用 ffmpeg silenceremove=start_periods=1:start_threshold=-45dB 裁除前导静音，避免点击发黏延迟",
        ))
    else:
        max_lead_sfx = max((m.lead_silence_ms for m in sfxs), default=0.0)
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A4_LEAD_SILENCE", "短音效首部零死静音（防手感迟滞）", "P0", "PASS",
            evidence=f"全部 {len(sfxs)} 条短 SFX 前导静音达标（实测最大 {max_lead_sfx:.1f}ms <= 35ms）",
        ))

    if wav_bad:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A6_AUDIO_CODEC", "小游戏音频编码与包体规范", "P0", "FAIL",
            evidence=f"首包含未压缩巨型 WAV：{', '.join(wav_bad[:5])}",
            fix_hint="将首包音频统一压缩为 MP3（短 SFX 单声道 64-96k，BGM 64-128k）",
        ))
    else:
        total_audio_kb = sum(m.size_kb for m in metrics)
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A6_AUDIO_CODEC", "小游戏音频编码与包体规范", "P0", "PASS",
            evidence=f"音频编码规范，总计 {len(metrics)} 轨 / {total_audio_kb:.1f} KB（无未压缩大 WAV）",
        ))

    # A5. Loudness & dynamic balance (P1)
    p1_acoustics = []
    for m in metrics:
        for fl in m.flags:
            if fl.startswith("P1:"):
                p1_acoustics.append(f"{m.file}[{fl[3:]}]")
    if has_ffmpeg and valid_bgms and sfxs:
        bgm_rms_avg = sum(m.rms_db for m in valid_bgms) / len(valid_bgms)
        hottest_sfx = max(sfxs, key=lambda m: m.rms_db)
        jump = hottest_sfx.rms_db - bgm_rms_avg
        if jump > 20.0:
            p1_acoustics.append(f"响度突跳({hottest_sfx.file} {hottest_sfx.rms_db:.1f}dB vs BGM {bgm_rms_avg:.1f}dB, +{jump:.1f}dB)")

    if p1_acoustics:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A5_LOUDNESS_BALANCE", "三层响度与峰均比平衡（BGM vs SFX）", "P1", "WARN",
            evidence=f"检出 {len(p1_acoustics)} 处响度/压限可优化项：{'；'.join(p1_acoustics[:6])}",
            fix_hint="按 game-sfx-gen 三层响度基准：BGM 归一化至 ~-16.4 LUFS，SFX 峰均比 <=18dB 且峰值限位至 -1.0 ~ -2.0 dB 避免削顶与突跳",
        ))
    else:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A5_LOUDNESS_BALANCE", "三层响度与峰均比平衡（BGM vs SFX）", "P1", "PASS",
            evidence="BGM 与 SFX 响度层级、峰均比与动态跳变均处于商业舒适区间",
        ))

    # A7. WeChat audio lifecycle & mixer safety (scoped strictly to audio-player scripts so ad-mute or cloud-save pause never masks missing audio recovery!)
    clean_files = {k: strip_comments(v) for k, v in corpus.items()}
    all_code = "\n".join(clean_files.values())
    audio_player_code = "\n".join(
        txt for fpath, txt in clean_files.items()
        if re.search(r"\b(AudioSource|InnerAudioContext|CreateInnerAudioContext|PlayOneShot)\b", txt)
    )
    has_interrupt_recovery = bool(re.search(
        r"(OnAudioInterruptionBegin|OnAudioInterruptionEnd|onAudioInterruptionEnd)",
        all_code, re.I,
    )) or bool(re.search(
        r"(OnApplicationPause|OnApplicationFocus|WX\.OnShow|WX\.OnHide|wx\.onShow|wx\.onHide)",
        audio_player_code, re.I,
    ))
    has_mute_persist = bool(re.search(
        r"(PlayerPrefs\.(Set|Get)(Int|Float)\s*\([^)]*(mute|sound|sfx|bgm|music|vol)|localStorage\.(set|get)Item\s*\([^)]*(mute|sound|sfx|bgm|music|vol)|SetStorageSync\s*\([^)]*(mute|sound|sfx|bgm|music|vol))",
        all_code, re.I,
    ))
    has_dual_track_ctrl = bool(re.search(r"(bgmVol|musicVol|bgmMute|SetBgmMute|SetMusicMuted|bgmEnabled|musicEnabled|BgmVolume|MusicVolume)", all_code, re.I)) and bool(
        re.search(r"(sfxVol|soundVol|sfxMute|SetSfxMute|SetSfxMuted|sfxEnabled|soundEnabled|SfxVolume|SoundVolume)", all_code, re.I)
    )
    has_throttle_or_duck = bool(re.search(r"(minGap|DuckBgm|duckFactor|_lastPlay|playCooldown|duck)", audio_player_code or all_code, re.I))

    if not has_interrupt_recovery:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A7_AUDIO_LIFECYCLE", "微信切后台/来电音频中断恢复", "P0", "FAIL",
            evidence="源码未检测到 OnApplicationPause / WX.OnAudioInterruptionBegin / OnAudioInterruptionEnd 音频恢复钩子",
            fix_hint="在音频管理器增加 OnApplicationPause/OnApplicationFocus 及 #if WEIXINMINIGAME WX.OnAudioInterruptionBegin/End 恢复 BGM 与 AudioListener，防真机切后台永久静音",
        ))
    else:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A7_AUDIO_LIFECYCLE", "微信切后台/来电音频中断恢复", "P0", "PASS",
            evidence="已接入后台暂停/来电中断音频恢复逻辑",
        ))

    mixer_gaps = []
    if not has_mute_persist:
        mixer_gaps.append("静音/音量状态未持久化")
    if not has_dual_track_ctrl:
        mixer_gaps.append("未区分音乐(BGM)与音效(SFX)双轨独立开关/调节")
    if not has_throttle_or_duck:
        mixer_gaps.append("缺少并发防炸音节流或高光 BGM 闪避")
    if mixer_gaps:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A7_MIXER_UX", "双轨音量持久化与混音体验（Ducking/节流）", "P1", "WARN",
            evidence="；".join(mixer_gaps),
            fix_hint="在设置页提供独立 BGM/SFX 开关或滑条并持久化至本地存储；高频命中加 minGap 节流与高光 BGM Ducking",
        ))
    else:
        items.append(CheckItem(
            "D2 音频完整度（BGM/SFX/声学）", "A7_MIXER_UX", "双轨音量持久化与混音体验（Ducking/节流）", "P1", "PASS",
            evidence="已具备 BGM/SFX 双轨控制、持久化、并发节流与高光闪避",
        ))

    return metrics


# ══════════════════════ D3: Art, Typography, Animation & Social Assets ══════════════════════

def find_wx_export_dir(repo_root: Path, explicit: str = "") -> Path | None:
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if (p / "project.config.json").is_file():
            return p
        if (p / "minigame" / "project.config.json").is_file():
            return p / "minigame"
        return None
    for cand in (
        repo_root / "wechat-minigame" / "minigame",
        repo_root / "unity" / "wechat-minigame" / "minigame",
        repo_root / "build" / "wechat",
    ):
        if (cand / "project.config.json").is_file():
            return cand
    return None


def audit_d3_art_and_visuals(
    repo_root: Path,
    engine: str,
    engine_root: Path,
    wx_dir: Path | None,
    items: list[CheckItem],
) -> None:
    # V1. ASTC 4x4 quality redline (Unity)
    if engine == "unity":
        editor_corpus = collect_source_corpus([engine_root / "Assets" / "Scripts", engine_root / "Assets" / "Editor"], "unity", include_editor=True)
        editor_only = {k: strip_comments(v) for k, v in editor_corpus.items() if "/Editor/" in k}
        downgrades = []
        has_astc4 = False
        for fpath, text in editor_only.items():
            if "ASTC_4x4" in text:
                has_astc4 = True
            m = re.findall(r"\bASTC_(?:6x6|8x8|10x10|12x12)\b", text)
            if m:
                downgrades.append(f"{Path(fpath).name}({','.join(sorted(set(m)))})")
        if downgrades:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V1_ASTC_QUALITY", "美术画质红线（ASTC 4×4 原尺寸零降质）", "P0", "FAIL",
                evidence=f"Editor 导入脚本存在低质压缩格式：{', '.join(downgrades)}",
                fix_hint="遵循 art-quality-over-package-size：微信贴图一律 ASTC_4x4 原尺寸质量 100，包体走 CDN",
            ))
        elif has_astc4:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V1_ASTC_QUALITY", "美术画质红线（ASTC 4×4 原尺寸零降质）", "P0", "PASS",
                evidence="已检出 ASTC_4x4 导入规则且无 6x6/8x8 降质压缩",
            ))
        else:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V1_ASTC_QUALITY", "美术画质红线（ASTC 4×4 原尺寸零降质）", "P1", "WARN",
                evidence="未检测到统一 ArtImporter ASTC_4x4 导入规范脚本",
                fix_hint="建议配置 Assets/Scripts/Editor/ArtImporter.cs 强制微信贴图 ASTC_4x4 原尺寸质量 100",
            ))

        # Fonts check
        fonts = [p for p in (engine_root / "Assets").rglob("*") if p.is_file() and p.suffix.lower() in (".ttf", ".otf") and "WX-WASM-SDK-V2" not in p.parts]
        if fonts:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V3_FONTS_PRESENT", "中文字库资产就绪（防微信真机缺字）", "P0", "PASS",
                evidence=f"随包字体 {len(fonts)} 套：{', '.join(f'{f.name}({f.stat().st_size//1024}KB)' for f in fonts[:5])}",
            ))
        else:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V3_FONTS_PRESENT", "中文字库资产就绪（防微信真机缺字）", "P0", "FAIL",
                evidence="Assets 下未找到任何 .ttf/.otf 中文字体文件",
                fix_hint="随包嵌入完整子集 TTF/OTF 字体，并通过 com.studio.test-harness 核验二进制 cmap 零缺字",
            ))

        # Art & animation assets count
        art_imgs = [
            p for p in (engine_root / "Assets").rglob("*")
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and "WX-WASM-SDK-V2" not in p.parts
        ]
        anim_hits = [
            p for p in art_imgs
            if re.search(r"(walk|run|atk|attack|idle|fly|frame|sheet|anim|boss|monster|mob|enemy|hero)", p.as_posix().lower())
        ]
        if len(art_imgs) >= 10 and len(anim_hits) >= 4:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V4_ART_ANIM_ASSETS", "角色/怪物/场景美术与动作帧资产完整度", "P1", "PASS",
                evidence=f"美术贴图共 {len(art_imgs)} 张，其中角色/怪物/动作序列相关贴图 {len(anim_hits)} 张",
            ))
        else:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V4_ART_ANIM_ASSETS", "角色/怪物/场景美术与动作帧资产完整度", "P1", "WARN",
                evidence=f"美术贴图 {len(art_imgs)} 张（角色/动作相关仅 {len(anim_hits)} 张），请确认主角与怪物均有真实移动/攻击动画",
            ))

        # V5. Skill VFX Production Parity (forbid procedural CircleSoft/WhiteRect shortcuts for active skills)
        fx_imgs = [
            p for p in art_imgs
            if re.search(r"(/fx/|/vfx/|fx_)", p.as_posix().lower())
        ]
        stage_hits = []
        for fpath, text in editor_corpus.items():
            clean_txt = strip_comments(text)
            for m in re.finditer(r"void\s+Spawn(?:SwordRain|Skill|Ult|IronShield|Meteor|Beam)\w*\s*\([^)]*\)\s*\{.{0,1200}", clean_txt, re.S):
                block = m.group(0)
                if re.search(r"ArtLib\.(CircleSoft|WhiteRect)\b", block):
                    stage_hits.append(f"{Path(fpath).name}:{m.group(0).splitlines()[0].strip()[:48]}")
        if stage_hits:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V5_SKILL_VFX_PARITY", "全技能手绘特效制作一致性（禁程序几何敷衍）", "P1", "WARN",
                evidence=f"检出疑似程序圆点/白块替代技能特效：{'；'.join(stage_hits[:3])}",
                fix_hint="按 game-vfx-pipeline §1.1 为全部主动技能配备独立手绘光学去黑 VFX PNG 套组与 5 层编排",
            ))
        elif len(fx_imgs) >= 4:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V5_SKILL_VFX_PARITY", "全技能手绘特效制作一致性（禁程序几何敷衍）", "P1", "PASS",
                evidence=f"已就绪 {len(fx_imgs)} 张独立手绘 VFX 贴图，核心技能演出未检出 CircleSoft/WhiteRect 替代品",
            ))

    # V6. WeChat storefront / social assets (launch cover + 5:4 share card)
    if wx_dir is not None:
        img_dir = wx_dir / "images"
        bg_cands = []
        share_cands = []
        if img_dir.is_dir():
            for p in sorted(img_dir.rglob("*")):
                if not p.is_file() or p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                    continue
                low_rel = p.relative_to(img_dir).as_posix().lower()
                if low_rel.startswith("background.") or "loading" in low_rel or low_rel.startswith("bg/"):
                    bg_cands.append(p)
                if "share" in low_rel:
                    share_cands.append(p)
        missing_wx_art = []
        ev_parts = []
        if bg_cands:
            bg = bg_cands[0]
            ev_parts.append(f"启动封面={bg.name}({bg.stat().st_size//1024}KB)")
        else:
            missing_wx_art.append("启动封面 images/background.jpg")
        if share_cands:
            sh = share_cands[0]
            sh_kb = sh.stat().st_size / 1024.0
            ev_parts.append(f"分享图={sh.name}({sh_kb:.0f}KB)")
            if sh_kb > 500.0:
                missing_wx_art.append(f"分享图体积超 500KB ({sh_kb:.0f}KB)")
        else:
            missing_wx_art.append("5:4 随包分享图 images/*share*.jpg/png")

        if missing_wx_art:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V6_WX_SOCIAL_ART", "微信随包启动封面与 5:4 分享图", "P0", "FAIL",
                evidence=f"缺失或不合规：{'；'.join(missing_wx_art)}",
                fix_hint="导出钩子自动注入含 48 字《健康游戏忠告》的启动封面与 <=500KB 无 HUD 裁切的 5:4 分享图",
            ))
        else:
            items.append(CheckItem(
                "D3 美术、字体与动效", "V6_WX_SOCIAL_ART", "微信随包启动封面与 5:4 分享图", "P0", "PASS",
                evidence="，".join(ev_parts),
            ))


# ══════════════════════ D4 & D5: 4-Layer UI/Aesthetic Gate + Gameplay/Feel ══════════════════════

def find_ux_review(repo_root: Path, explicit: str = "") -> Path | None:
    if explicit:
        p = Path(explicit).expanduser().resolve()
        return p if p.is_file() else None
    cands = [repo_root / "tmp" / "ui_audit" / "ux_review.json"]
    if (repo_root / "docs").is_dir():
        cands.extend(sorted((repo_root / "docs").glob("ux_review*.json")))
    for cand in cands:
        if cand.is_file():
            return cand
    return None


def audit_d4_d5_ui_and_gameplay(
    repo_root: Path,
    corpus: dict[str, str],
    explicit_ledger: str,
    explicit_ux: str,
    items: list[CheckItem],
) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    ledger_path = Path(explicit_ledger).expanduser().resolve() if explicit_ledger else (repo_root / "tmp" / "ui_audit" / "issue_ledger.json")
    if not ledger_path.is_file():
        items.append(CheckItem(
            "D4 4层UI审美与双分辨率实机", "U1_UI_LEDGER", "双分辨率 4 层 UI 实机巡检账本", "P0", "FAIL",
            evidence=f"未找到实机体检账本：{ledger_path}",
            fix_hint="先按 game-tdd-test-agent 跑通双分辨率实机巡检（--gate aesthetic）生成 tmp/ui_audit/issue_ledger.json",
        ))
    else:
        age_hours = (datetime.datetime.now().timestamp() - ledger_path.stat().st_mtime) / 3600.0
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        summary["ledger"] = ledger
        p0 = int(ledger.get("totalP0", 0))
        p1 = int(ledger.get("totalP1", 0))
        p2 = int(ledger.get("totalP2", 0))
        cerr = int(ledger.get("consoleErrorCount", 0))
        avg_aes = ledger.get("avgAestheticScore")
        min_aes = ledger.get("minAestheticScore")

        if p0 > 0 or cerr > 0:
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U2_UI_P0_GATE", "L1+L2 实机 0 P0 与 0 Console 报错", "P0", "FAIL",
                evidence=f"issue_ledger 检出 P0={p0}, P1={p1}, consoleErr={cerr}（账本龄 {age_hours:.1f}h）",
                fix_hint="按 issue_ledger.json 根因清剿所有 P0/Console 报错并复跑至绿灯",
            ))
        else:
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U2_UI_P0_GATE", "L1+L2 实机 0 P0 与 0 Console 报错", "P0", "PASS",
                evidence=f"P0=0, consoleErr=0（账本龄 {age_hours:.1f}h，harness={ledger.get('harnessVersion', '2.x')}）",
            ))

        if p1 > 0 or (avg_aes is not None and float(avg_aes) < 90.0):
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U3_UI_AESTHETIC", "L2 审美/对比度/微碰撞（0 P1 & 审美分>=90）", "P1", "WARN",
                evidence=f"P1={p1}, P2={p2}, avgAesthetic={avg_aes}, minAesthetic={min_aes}",
                fix_hint="清零全部 P1 审美与适配警告，拉升综合审美遥测均分至 >=90",
            ))
        else:
            aes_str = f"avgAesthetic={avg_aes} / min={min_aes}" if avg_aes is not None else "0 P1 / 0 P2"
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U3_UI_AESTHETIC", "L2 审美/对比度/微碰撞（0 P1 & 审美分>=90）", "P1", "PASS",
                evidence=f"P1=0, P2={p2}（{aes_str}）",
            ))

        if age_hours > 72.0:
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U1_FRESHNESS", "实机体检账本时效性（<=72h）", "P1", "WARN",
                evidence=f"issue_ledger.json 距今已 {age_hours:.1f} 小时，建议发版前重跑确认未引入回归",
            ))

        # Inspect profile audit_report.json files for screen count, motion vitality & frame ms
        audit_root = ledger_path.parent
        total_screens = 0
        motion_checked = 0
        max_avg_frame = 0.0
        for sub in sorted(audit_root.iterdir()):
            rf = sub / "audit_report.json"
            if not sub.is_dir() or not rf.is_file():
                continue
            try:
                rep = json.loads(rf.read_text(encoding="utf-8"))
                screens = rep.get("screens", [])
                total_screens += len(screens)
                for sc in screens:
                    if sc.get("motionVitalityChecked"):
                        motion_checked += 1
                    fm = float(sc.get("avgFrameMs", 0.0) or 0.0)
                    if fm > max_avg_frame:
                        max_avg_frame = fm
            except Exception:
                continue
        summary["totalScreens"] = total_screens
        summary["motionChecked"] = motion_checked
        summary["maxAvgFrameMs"] = round(max_avg_frame, 1)

        if motion_checked > 0:
            items.append(CheckItem(
                "D5 核心玩法、FTUE 与手感", "G2_MOTION_VITALITY", "实机战斗舞台 0.35s 动画活力实测", "P1", "PASS",
                evidence=f"已对 {motion_checked} 屏战斗态执行 0.35s 双帧像素活力核验（0 静态木桩僵直）",
            ))
        else:
            items.append(CheckItem(
                "D5 核心玩法、FTUE 与手感", "G2_MOTION_VITALITY", "实机战斗舞台 0.35s 动画活力实测", "P1", "WARN",
                evidence="AuditDriver 尚未标注 CheckMotionVitality 战斗活力场景",
                fix_hint="在 AuditDriver 主战/Boss 场景开启 IsGameplayStage=true & CheckMotionVitality=true",
            ))

    # L4 6-dim Player UX Review
    ux_path = find_ux_review(repo_root, explicit_ux)
    if ux_path is None:
        items.append(CheckItem(
            "D4 4层UI审美与双分辨率实机", "U5_UX_CRITIC", "L4 玩家视角 6 维体验评审（/30）", "P1", "WARN",
            evidence="未提供 ux_review.json（L4 6 维玩家体验评分卡）",
            fix_hint="按 game-tdd-test-agent/references/ux-critic-rubric.md 产出 docs/ux_review.json（总分 >=25/30）",
        ))
    else:
        ux = json.loads(ux_path.read_text(encoding="utf-8"))
        summary["uxReview"] = ux
        dims = ux.get("dimensions", [])
        tot_after = sum(float(d.get("after", 0)) for d in dims)
        tot_before = sum(float(d.get("before", 0)) for d in dims)
        min_dim = min((float(d.get("after", 0)) for d in dims), default=0.0)
        if tot_after < 24.0 or min_dim < 3.0:
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U5_UX_CRITIC", "L4 玩家视角 6 维体验评审（/30）", "P0", "FAIL",
                evidence=f"6 维玩家体验总分 {tot_after:.1f}/30（最低单项 {min_dim:.1f}）低于底线 24.0 / 单项 3.0",
                fix_hint="落地 P0/P1 玩家建设性体验优化单，重新评审达标后再发体验版",
            ))
        else:
            items.append(CheckItem(
                "D4 4层UI审美与双分辨率实机", "U5_UX_CRITIC", "L4 玩家视角 6 维体验评审（/30）", "P1", "PASS",
                evidence=f"6 维总分 {tot_before:.1f} -> {tot_after:.1f}/30（+{tot_after - tot_before:.1f}，最低单项 {min_dim:.1f}/5，来源 {ux_path.name}）",
            ))

    # D5. Gameplay feel / juice & offline resilience hooks
    all_code = "\n".join(strip_comments(v) for v in corpus.values())
    juice_found = []
    for lbl, pat in (
        ("按钮按压弹动", r"(UiPressScale|PressScale|PunchScale|bounce|tween)"),
        ("震屏/顿帧", r"(Shake|HitStop|hitStop|trauma|screenShake)"),
        ("受击闪白/飘字", r"(FloatingText|SpawnFloatingText|DmgText|Flash|hitFlash)"),
        ("连击升调/反馈", r"(PlayCombo|pitchJitter|comboStep)"),
    ):
        if re.search(pat, all_code, re.I):
            juice_found.append(lbl)
    if len(juice_found) >= 3:
        items.append(CheckItem(
            "D5 核心玩法、FTUE 与手感", "G3_JUICE_HOOKS", "核心操作与打击手感反馈体系（Juice）", "P1", "PASS",
            evidence=f"已实现 {len(juice_found)}/4 类手感机制：{'、'.join(juice_found)}",
        ))
    else:
        items.append(CheckItem(
            "D5 核心玩法、FTUE 与手感", "G3_JUICE_HOOKS", "核心操作与打击手感反馈体系（Juice）", "P1", "WARN",
            evidence=f"仅检出 {len(juice_found)}/4 类手感机制（{'、'.join(juice_found) or '无'}）",
            fix_hint="参考 gameplay-feel-juice 补齐按钮按压弹动、震屏/顿帧、受击闪白与飘字反馈",
        ))

    return summary


# ══════════════════════ D6: Engineering Health, Unit Tests & Performance ══════════════════════

def audit_d6_engineering(
    repo_root: Path,
    engine: str,
    engine_root: Path,
    corpus: dict[str, str],
    test_xml: str,
    ui_summary: dict[str, Any],
    items: list[CheckItem],
) -> None:
    if engine == "unity":
        # Missing Script scan across Assets/
        missing_scripts = []
        for ext in ("*.prefab", "*.unity", "*.scene"):
            for p in (engine_root / "Assets").rglob(ext):
                if "WX-WASM-SDK-V2" in p.parts:
                    continue
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                cnt = txt.count("m_Script: {fileID: 0}")
                if cnt > 0:
                    missing_scripts.append(f"{p.name}({cnt})")
        if missing_scripts:
            items.append(CheckItem(
                "D6 工程健康、单测与性能", "E1_MISSING_SCRIPT", "场景/预制体零 Missing Script", "P0", "FAIL",
                evidence=f"检出 Missing Script：{', '.join(missing_scripts[:6])}",
                fix_hint="修复断链脚本 GUID 或清理废弃组件挂载，确保 m_Script: {fileID: 0} == 0",
            ))
        else:
            items.append(CheckItem(
                "D6 工程健康、单测与性能", "E1_MISSING_SCRIPT", "场景/预制体零 Missing Script", "P0", "PASS",
                evidence="全量 .prefab/.unity/.scene 扫描 m_Script: {fileID: 0} == 0",
            ))

    # Update() GC anti-pattern heuristic scan
    gc_hits = []
    for fpath, raw in corpus.items():
        text = strip_comments(raw)
        for m in re.finditer(r"\b(?:void\s+)?(?:Update|FixedUpdate|LateUpdate|tick)\s*\([^)]*\)\s*\{", text):
            start = m.end()
            # Slice first 1200 chars of method body (lightweight brace-balanced window)
            depth = 1
            i = start
            end = min(len(text), start + 3000)
            while i < end and depth > 0:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            body = text[start:i]
            bad = re.findall(r"(GameObject\.Find\b|FindObjectOfType\b|\.ToList\s*\(|\.Where\s*\(|\.Select\s*\()", body)
            if bad:
                gc_hits.append(f"{Path(fpath).name}({','.join(sorted(set(bad)))})")
    if gc_hits:
        items.append(CheckItem(
            "D6 工程健康、单测与性能", "E3_UPDATE_GC", "帧循环零高频 GC 反模式（Update/FixedUpdate）", "P1", "WARN",
            evidence=f"帧循环内检出高频分配/查找：{', '.join(gc_hits[:5])}",
            fix_hint="将 Find/LINQ 移出 Update，改为初始化缓存与手写 for 循环",
        ))
    else:
        items.append(CheckItem(
            "D6 工程健康、单测与性能", "E3_UPDATE_GC", "帧循环零高频 GC 反模式（Update/FixedUpdate）", "P1", "PASS",
            evidence="帧循环未检出 GameObject.Find / FindObjectOfType / LINQ 高频 GC 隐患",
        ))

    # Unit test result XML check (optional explicit or auto-discovered)
    xml_path = Path(test_xml).expanduser().resolve() if test_xml else None
    if xml_path and xml_path.is_file():
        try:
            root = ET.parse(xml_path).getroot()
            total = int(root.attrib.get("total", root.attrib.get("testcasecount", 0)))
            passed = int(root.attrib.get("passed", 0))
            failed = int(root.attrib.get("failed", 0))
            if failed > 0 or total == 0:
                items.append(CheckItem(
                    "D6 工程健康、单测与性能", "E2_UNIT_TESTS", "自动化单元测试全通过", "P0", "FAIL",
                    evidence=f"单测失败：{passed}/{total} Passed, {failed} Failed ({xml_path.name})",
                    fix_hint="先修复全部失败的自动化单测再发体验版",
                ))
            else:
                items.append(CheckItem(
                    "D6 工程健康、单测与性能", "E2_UNIT_TESTS", "自动化单元测试全通过", "P0", "PASS",
                    evidence=f"{passed}/{total} Passed, 0 Failed ({xml_path.name})",
                ))
        except Exception as exc:
            items.append(CheckItem(
                "D6 工程健康、单测与性能", "E2_UNIT_TESTS", "自动化单元测试全通过", "P1", "WARN",
                evidence=f"解析测试结果 XML 失败：{exc}",
            ))
    else:
        test_files = list((engine_root / "Assets" / "Tests").rglob("*.cs")) if (engine_root / "Assets" / "Tests").is_dir() else []
        items.append(CheckItem(
            "D6 工程健康、单测与性能", "E2_UNIT_TESTS", "自动化单元测试全通过", "P1", "WARN" if test_files else "SKIP",
            evidence=f"工程内含 {len(test_files)} 个测试脚本但本次未传入 --test-xml（请确认已在本轮改动后跑通 EditMode/Vitest 单测）",
            fix_hint="传入 --test-xml <TestResults.xml> 将单测结果纳入硬门禁",
        ))

    # Frame time telemetry from real-GPU audit
    max_fm = ui_summary.get("maxAvgFrameMs")
    if max_fm is not None and max_fm > 0:
        if max_fm > 20.0:
            items.append(CheckItem(
                "D6 工程健康、单测与性能", "E4_FRAME_BUDGET", "实机帧耗时预算（<=20ms）", "P1", "WARN",
                evidence=f"实机巡检最高单页均帧耗时 {max_fm:.1f}ms (>20ms 警戒线)",
                fix_hint="参考 game-perf-memory 排查 DrawCall 合批、阴影与每帧重建布局",
            ))
        else:
            items.append(CheckItem(
                "D6 工程健康、单测与性能", "E4_FRAME_BUDGET", "实机帧耗时预算（<=20ms）", "P1", "PASS",
                evidence=f"全部 {ui_summary.get('totalScreens', 0)} 屏实机最高均帧耗时 {max_fm:.1f}ms <= 20ms",
            ))


# ══════════════════════ D7: Telemetry, LiveOps & Monetization ══════════════════════

def audit_d7_liveops(
    repo_root: Path,
    corpus: dict[str, str],
    base_kit_data: dict[str, Any],
    items: list[CheckItem],
) -> None:
    all_code = "\n".join(strip_comments(v) for v in corpus.values())
    bk_list = base_kit_data.get("checks") or base_kit_data.get("items") or []
    bk_map = {it.get("id", it.get("key", "")): it for it in bk_list}

    # Check ad safety & share menu from base kit
    ads_it = bk_map.get("ads_and_share")
    if ads_it:
        ev = ads_it.get("evidence", "")
        if isinstance(ev, list):
            ev = ", ".join(ev)
        items.append(CheckItem(
            "D7 埋点、活服与商业化", "L3_ADS_SHARE", "激励广告防重入/multiton 与启动即开转发", "P0",
            "PASS" if ads_it.get("passed") else "FAIL",
            evidence=str(ev) if ads_it.get("passed") else f"缺失：{', '.join(ads_it.get('missing', []))}",
            fix_hint="" if ads_it.get("passed") else "补齐 isAdShowing 互斥、isEnded 验奖、微信 multiton:true 与首帧 ShowShareMenu",
        ))

    # LiveOps remote config / fallback presence
    has_liveops = bool(re.search(r"(liveops|remoteConfig|GameManage|game-config|FetchLiveOps)", all_code, re.I))
    has_funnels = bool(re.search(r"(session_start|TrackEvent|TrackSessionStart|ad_reward|stage_clear|tutorial)", all_code, re.I))
    items.append(CheckItem(
        "D7 埋点、活服与商业化", "L1_L2_TELEMETRY_LIVEOPS", "核心埋点漏斗与活服配置兜底", "P1",
        "PASS" if (has_liveops and has_funnels) else "WARN",
        evidence=f"埋点漏斗={'已接入' if has_funnels else '未检出'}，活服/远程管理={'已接入' if has_liveops else '未检出'}",
        fix_hint="" if (has_liveops and has_funnels) else "参考 game-telemetry-analytics 与 liveops-event-and-config 补齐 5 漏斗与活服默认兜底",
    ))

    # Shared game context doc
    ctx = repo_root / "docs" / "00-game-context.md"
    items.append(CheckItem(
        "D7 埋点、活服与商业化", "L0_GAME_CONTEXT", "研运发共享上下文 docs/00-game-context.md", "P2",
        "PASS" if ctx.is_file() else "WARN",
        evidence="已维护 docs/00-game-context.md" if ctx.is_file() else "尚未建立 docs/00-game-context.md",
        fix_hint="" if ctx.is_file() else "按 game-product-context 补建 docs/00-game-context.md 对齐买量/商店/前 3 分钟体验",
    ))


# ══════════════════════ D8: WeChat Package, CDN HTTP 200 & Auto-Upload ══════════════════════

def audit_d8_wechat_channel(
    wx_dir: Path | None,
    items: list[CheckItem],
) -> dict[str, Any]:
    wx_info: dict[str, Any] = {"ready": False, "wxDir": str(wx_dir) if wx_dir else ""}
    if wx_dir is None:
        items.append(CheckItem(
            "D8 微信出包、CDN 与自动发版", "R1_WX_EXPORT", "微信小游戏导出包与 CDN HTTP 200", "P0", "FAIL",
            evidence="未找到包含 project.config.json 的微信导出目录（wechat-minigame/minigame 或 build/wechat）",
            fix_hint="先执行 wechat-minigame-export 影子导出并上传首包/分包至 CDN",
        ))
        return wx_info

    if not UPLOAD_WX_SCRIPT.is_file():
        items.append(CheckItem(
            "D8 微信出包、CDN 与自动发版", "R3_UPLOAD_TOOL", "微信自动上传通道脚本", "P0", "FAIL",
            evidence=f"未找到通用上传脚本：{UPLOAD_WX_SCRIPT}",
        ))
        return wx_info

    proc = run_cmd(["node", str(UPLOAD_WX_SCRIPT), "--project", str(wx_dir), "--check"], timeout=45)
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    wx_info["checkOutput"] = out.strip()
    m_app = re.search(r"AppID\s*:\s*(\S+)", out)
    m_ver = re.search(r"目标版本\s*:\s*([\d.]+)", out)
    m_pkg = re.search(r"代码包体\s*:\s*(.+)", out)
    m_cdn = re.search(r"首包 CDN\s*:\s*(.+)", out)
    m_port = re.search(r"DevTools HTTP:\s*(.+)", out)
    wx_info["appid"] = m_app.group(1) if m_app else ""
    wx_info["nextVersion"] = m_ver.group(1) if m_ver else ""
    wx_info["pkgSummary"] = m_pkg.group(1).strip() if m_pkg else ""
    wx_info["cdnSummary"] = m_cdn.group(1).strip() if m_cdn else ""
    wx_info["portSummary"] = m_port.group(1).strip() if m_port else ""

    if proc.returncode == 0:
        wx_info["ready"] = True
        items.append(CheckItem(
            "D8 微信出包、CDN 与自动发版", "R1_R3_WX_READY", "微信导出包体、首包 CDN HTTP 200 与上传通道", "P0", "PASS",
            evidence=f"AppID={wx_info['appid']} | {wx_info['pkgSummary']} | {wx_info['cdnSummary']} | {wx_info['portSummary']}",
        ))
    else:
        items.append(CheckItem(
            "D8 微信出包、CDN 与自动发版", "R1_R3_WX_READY", "微信导出包体、首包 CDN HTTP 200 与上传通道", "P0", "FAIL",
            evidence=f"upload_wx.mjs --check 未通过：{wx_info['cdnSummary'] or wx_info['portSummary'] or out.strip()[-220:]}",
            fix_hint="确认已上传最新 CDN 首包且微信开发者工具已登录并开启「设置 -> 安全设置 -> 服务端口」",
        ))
    return wx_info


# ══════════════════════ Report & Handoff Card Rendering ══════════════════════

def render_reports(
    out_dir: Path,
    repo_root: Path,
    engine: str,
    items: list[CheckItem],
    audio_metrics: list[AudioMetric],
    wx_info: dict[str, Any],
    ui_summary: dict[str, Any],
    upload_result: dict[str, Any] | None,
) -> tuple[Path, Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    p0_fails = [it for it in items if it.severity == "P0" and it.status == "FAIL"]
    p1_issues = [it for it in items if it.severity == "P1" and it.status in ("FAIL", "WARN")]
    passed = [it for it in items if it.status == "PASS"]
    gate_green = len(p0_fails) == 0

    payload = {
        "generatedAt": datetime.datetime.now().isoformat(timespec="seconds"),
        "project": repo_root.name,
        "engine": engine,
        "gateStatus": "GREEN" if gate_green else "RED",
        "p0Failures": len(p0_fails),
        "p1Warnings": len(p1_issues),
        "passedChecks": len(passed),
        "totalChecks": len(items),
        "wechat": wx_info,
        "uiSummary": {k: v for k, v in ui_summary.items() if k != "ledger"},
        "uploadResult": upload_result,
        "items": [asdict(it) for it in items],
        "audioMetrics": [asdict(m) for m in audio_metrics],
    }
    json_path = out_dir / "readiness_report.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 1. Full 8-Pillar Readiness Report
    md = [
        f"# 全维度游戏上线完整性体检报告 — `{repo_root.name}`",
        "",
        f"- **体检时间**：{payload['generatedAt']} | **引擎**：`{engine}`",
        f"- **总门禁结论**：**{'✅ GREEN（满足微信体验版自动发版条件）' if gate_green else '🛑 RED（存在 P0 阻断，禁止上传体验版）'}**",
        f"- **总计**：`{len(passed)}/{len(items)}` 通过 · **P0 阻断 `{len(p0_fails)}`** · P1 建议 `{len(p1_issues)}`",
        "",
        "## 1. 八大维度逐项实测总表",
        "",
        "| 维度 | 检查项 | 级别 | 状态 | 实测证据 |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    icon_map = {"PASS": "✅ PASS", "FAIL": "❌ FAIL", "WARN": "⚠️ WARN", "SKIP": "⏭️ SKIP"}
    for it in items:
        md.append(f"| {it.pillar} | `{it.code}` {it.title} | **{it.severity}** | {icon_map.get(it.status, it.status)} | {it.evidence} |")

    if p0_fails or p1_issues:
        md.extend(["", "## 2. 待清剿根因行动清单", ""])
        for it in p0_fails + p1_issues:
            md.append(f"- **[{it.severity}][`{it.code}`] {it.title}**：{it.evidence}")
            if it.fix_hint:
                md.append(f"  - 修复建议：{it.fix_hint}")

    if audio_metrics:
        md.extend([
            "",
            "## 3. 全量音频资产声学实测明细（BGM & SFX）",
            "",
            "| 文件 | 类型 | 体积 | 时长 | 采样/声道/码率 | 首部静音 | 峰值 dBFS | 均值 RMS | 峰均比 | 诊断标记 |",
            "| :--- | :---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | :--- |",
        ])
        for m in audio_metrics:
            flag_str = ", ".join(m.flags) if m.flags else "OK"
            md.append(
                f"| `{m.file}` | {m.kind.upper()} | {m.size_kb:.1f}KB | {m.duration_s:.2f}s | "
                f"{m.sample_rate}Hz/{m.channels}ch/{m.bitrate_kbps}k | {m.lead_silence_ms:.1f}ms | "
                f"{m.peak_db:.1f} | {m.rms_db:.1f} | {m.crest_db:.1f}dB | {flag_str} |"
            )

    md_path = out_dir / "READINESS_REPORT.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")

    # 2. One-Page Owner Trial Build Handoff Card
    ux = ui_summary.get("uxReview") or {}
    dims = ux.get("dimensions", [])
    ux_str = f"{sum(float(d.get('after', 0)) for d in dims):.1f} / 30" if dims else "待补充"
    up_line = "未触发自动上传（仅预检模式）"
    if upload_result:
        if upload_result.get("ok"):
            up_line = f"✅ **已自动上传微信开发版**（版本 `{upload_result.get('version', wx_info.get('nextVersion', ''))}`，请在微信公众平台设为体验版或扫描预览码）"
        else:
            up_line = f"❌ 上传失败：{upload_result.get('error', 'unknown')}"
    elif not gate_green:
        up_line = f"🛑 **已拦截自动上传**：尚有 {len(p0_fails)} 项 P0 阻断未清零"

    card = [
        f"# 负责人微信体验版验收单 — `{repo_root.name}`",
        "",
        f"> **发版状态**：{up_line}",
        f"> **AppID**：`{wx_info.get('appid') or '未检出'}` · **版本**：`{wx_info.get('nextVersion') or '待定'}` · **包体**：{wx_info.get('pkgSummary') or '—'} · **CDN**：{wx_info.get('cdnSummary') or '—'}",
        "",
        "## 一、自动化门禁已替你兜底的 8 项硬验证",
        "",
        f"- **P0 阻断**：`{len(p0_fails)}` 项 | **P1 建议**：`{len(p1_issues)}` 项 | **通过项**：`{len(passed)}/{len(items)}`",
        f"- **4 层 UI 审美巡检**：已覆盖 `{ui_summary.get('totalScreens', 0)}` 屏（双分辨率含微信胶囊模拟）· L4 6 维体验分 `{ux_str}`",
        f"- **音频资产体检**：共 `{len(audio_metrics)}` 轨（BGM `{sum(1 for m in audio_metrics if m.kind=='bgm')}` 首 + SFX `{sum(1 for m in audio_metrics if m.kind=='sfx')}` 条），全量完成 PCM 前导静音/哑音/削顶/响度实测",
    ]
    if p0_fails:
        card.extend(["", "### 🛑 本轮拦截原因（清零后方可提测）"])
        for it in p0_fails:
            card.append(f"- **`{it.code}` {it.title}**：{it.evidence}")
    if p1_issues:
        card.extend(["", "### ⚠️ 已知 P1 优化项（体验时可重点留意）"])
        for it in p1_issues[:6]:
            card.append(f"- **`{it.code}` {it.title}**：{it.evidence}")

    card.extend([
        "",
        "## 二、负责人真机体验版 5 分钟终验焦点（只需看高价值主观体验）",
        "",
        "1. **首 10 秒第一眼高级感**：启动封面 → 主战场过渡是否丝滑？美术冷暖分层与字体气质是否统一高级？",
        "2. **前 3 分钟核心上头度**：不看说明能否立刻上手？前 3 次爆装/消除/升星反馈是否爽快上头？",
        "3. **耳机/外放听感**：BGM 氛围是否贴合且久听不烦？点击/命中/暴击/奖励音效的轻重层次与切后台恢复是否舒服？",
        "4. **单手握持与长屏人因**：拇指高频热区是否顺手？真机微信胶囊、底部手势条与弹窗返回直觉是否自然？",
        "5. **中后期目标与商业化节奏**：15 分钟内追求是否清晰？激励广告与转发点是否顺滑自然、不打断心流？",
    ])
    card_path = out_dir / "TRIAL_HANDOFF_CARD.md"
    card_path.write_text("\n".join(card) + "\n", encoding="utf-8")
    return json_path, md_path, card_path


def main() -> int:
    parser = argparse.ArgumentParser(description="8-Pillar Full-Game Release Readiness Gate & Auto-Upload to WeChat")
    parser.add_argument("--project", required=True, help="Game repository root (or Unity project root)")
    parser.add_argument("--engine", default="auto", choices=["auto", "unity", "pixi"])
    parser.add_argument("--wx-dir", default="", help="Optional WeChat minigame export dir (contains project.config.json)")
    parser.add_argument("--ui-ledger", default="", help="Optional path to com.studio.test-harness issue_ledger.json")
    parser.add_argument("--ux-review", default="", help="Optional path to L4 6-dim ux_review.json")
    parser.add_argument("--test-xml", default="", help="Optional path to NUnit/EditMode XML test result")
    parser.add_argument("--out-dir", default="", help="Output directory (default: <project>/tmp/release_gate)")
    parser.add_argument("--strict-p1", action="store_true", help="Also fail gate on any P1 warning")
    parser.add_argument("--stamp-greenlight", action="store_true", help="When gate is GREEN, stamp <project>/docs/release-greenlight.json to activate automatic Dev-to-WeChat-Trial publishing on future iterations")
    parser.add_argument("--check-greenlight", action="store_true", help="Check whether <project>/docs/release-greenlight.json has greenlight=true and exit 0/1 immediately")
    parser.add_argument("--auto-upload", action="store_true", help="When gate is GREEN, automatically upload existing export to WeChat via upload_wx.mjs")
    parser.add_argument("--ship", action="store_true", help="When gate is GREEN, run full release_wx.mjs pipeline (version bump -> shadow export -> CDN -> WeChat Trial upload)")
    parser.add_argument("--preview", action="store_true", help="When --auto-upload/--ship succeeds, also generate WeChat preview QR code")
    parser.add_argument("--ver", default="", help="Optional explicit WeChat upload version")
    parser.add_argument("--desc", default="", help="Optional WeChat upload description")
    args = parser.parse_args()

    repo_root = Path(args.project).expanduser().resolve()
    if not repo_root.is_dir():
        print(f"[ERROR] Project directory not found: {repo_root}", file=sys.stderr)
        return 1

    gl_path = repo_root / "docs" / "release-greenlight.json"
    if args.check_greenlight:
        if gl_path.is_file():
            try:
                g = json.loads(gl_path.read_text(encoding="utf-8"))
                if g.get("greenlight") is True:
                    print(f"[GREENLIGHT: ON] {repo_root.name} v{g.get('approvedVersion', '?')} (approvedAt={g.get('approvedAt', '')}) -> {gl_path}")
                    return 0
            except Exception:
                pass
        print(f"[GREENLIGHT: OFF] {repo_root.name} 尚未点亮品质绿灯（{gl_path}）")
        return 1

    engine, engine_root, source_dirs = detect_project(repo_root, args.engine)
    corpus = collect_source_corpus(source_dirs, engine, include_editor=False)
    wx_dir = find_wx_export_dir(repo_root, args.wx_dir)
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (repo_root / "tmp" / "release_gate")

    items: list[CheckItem] = []
    base_kit_data = audit_d1_base_kit(repo_root, engine, engine_root, corpus, items)
    audio_metrics = audit_d2_audio(repo_root, engine, engine_root, corpus, items)
    audit_d3_art_and_visuals(repo_root, engine, engine_root, wx_dir, items)
    ui_summary = audit_d4_d5_ui_and_gameplay(repo_root, corpus, args.ui_ledger, args.ux_review, items)
    audit_d6_engineering(repo_root, engine, engine_root, corpus, args.test_xml, ui_summary, items)
    audit_d7_liveops(repo_root, corpus, base_kit_data, items)
    wx_info = audit_d8_wechat_channel(wx_dir, items)

    p0_fails = [it for it in items if it.severity == "P0" and it.status == "FAIL"]
    p1_warns = [it for it in items if it.severity == "P1" and it.status in ("FAIL", "WARN")]
    gate_passed = (len(p0_fails) == 0) and (not args.strict_p1 or len(p1_warns) == 0)

    upload_result: dict[str, Any] | None = None
    if args.ship:
        if not gate_passed:
            print(
                f"[RELEASE GATE: RED] 拦截一键自动发版！P0 阻断={len(p0_fails)}，P1 警告={len(p1_warns)}（strict_p1={args.strict_p1}）",
                file=sys.stderr,
            )
        elif RELEASE_WX_SCRIPT.is_file():
            ship_cmd = ["node", str(RELEASE_WX_SCRIPT), "--project", str(repo_root)]
            if args.ver:
                ship_cmd.extend(["--ver", args.ver])
            if args.desc:
                ship_cmd.extend(["--desc", args.desc])
            if args.preview:
                ship_cmd.extend(["--preview", "--qr-out", str(out_dir / "wechat_preview_qr.png")])
            ship_proc = run_cmd(ship_cmd, cwd=repo_root, timeout=900)
            out_lines = (ship_proc.stderr or ship_proc.stdout or "").strip().splitlines()
            upload_result = {
                "ok": ship_proc.returncode == 0,
                "version": args.ver or wx_info.get("nextVersion", ""),
                "stdout": ship_proc.stdout.strip(),
                "error": out_lines[-1].strip() if (ship_proc.returncode != 0 and out_lines) else "",
            }
    elif args.auto_upload:
        if not gate_passed:
            print(
                f"[RELEASE GATE: RED] 拦截自动上传！P0 阻断={len(p0_fails)}，P1 警告={len(p1_warns)}（strict_p1={args.strict_p1}）",
                file=sys.stderr,
            )
        elif wx_dir is not None and UPLOAD_WX_SCRIPT.is_file():
            up_cmd = ["node", str(UPLOAD_WX_SCRIPT), "--project", str(wx_dir)]
            if args.ver:
                up_cmd.extend(["--ver", args.ver])
            if args.desc:
                up_cmd.extend(["--desc", args.desc])
            up_proc = run_cmd(up_cmd, cwd=repo_root, timeout=180)
            raw_err = (up_proc.stderr or up_proc.stdout or "").strip()
            first_line = raw_err.splitlines()[0].strip() if raw_err else ""
            if "80082" in raw_err and "wxe5a48f1ed5f544b7" in raw_err:
                first_line = (
                    "微信错误码 80082：新 AppID 尚未开通官方 UnityPlugin (wxe5a48f1ed5f544b7) —— "
                    "请登录 https://mp.weixin.qq.com → 能力地图 → 开发提效包 → 快适配 开通（或在 设置→第三方设置→插件管理 添加 wxe5a48f1ed5f544b7），"
                    "5 秒生效后重跑本命令即可自动上传体验版"
                )
            upload_result = {
                "ok": up_proc.returncode == 0,
                "version": args.ver or wx_info.get("nextVersion", ""),
                "stdout": up_proc.stdout.strip(),
                "error": first_line if up_proc.returncode != 0 else "",
            }
            if args.preview and up_proc.returncode == 0:
                qr_out = out_dir / "wechat_preview_qr.png"
                prev_proc = run_cmd(
                    ["node", str(UPLOAD_WX_SCRIPT), "--project", str(wx_dir), "--preview", "--qr-out", str(qr_out)],
                    cwd=repo_root,
                    timeout=120,
                )
                upload_result["previewOk"] = prev_proc.returncode == 0
                if qr_out.is_file():
                    upload_result["previewQrPath"] = str(qr_out)

    if args.stamp_greenlight and gate_passed:
        pillar_status: dict[str, str] = {}
        for it in items:
            cur = pillar_status.get(it.pillar, "PASS")
            if it.status == "FAIL":
                pillar_status[it.pillar] = "FAIL"
            elif it.status == "WARN" and cur != "FAIL":
                pillar_status[it.pillar] = "WARN"
            elif it.pillar not in pillar_status:
                pillar_status[it.pillar] = it.status
        approved_ver = args.ver or (upload_result.get("version") if upload_result else "") or wx_info.get("bundleVersion") or wx_info.get("nextVersion") or "1.0.0"
        gl_payload = {
            "schemaVersion": 1,
            "greenlight": True,
            "project": repo_root.name,
            "engine": engine,
            "appid": wx_info.get("appid", ""),
            "approvedVersion": str(approved_ver).lstrip("v"),
            "approvedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "approvedBy": "game-release-readiness-gate",
            "summary": {
                "passed": sum(1 for i in items if i.status == "PASS"),
                "total": len(items),
                "p0Fail": len(p0_fails),
                "p1Warn": len(p1_warns),
                "uiScreens": ui_summary.get("totalScreens", 0),
                "audioTracks": len(audio_metrics),
            },
            "pillars": pillar_status,
            "autoPublishOnDevIteration": {
                "enabled": True,
                "platform": "wechat",
                "versionBump": "patch",
                "steps": [
                    "build_and_unit_tests",
                    "tdd_audit_on_ui_or_art_change",
                    "wx_shadow_export",
                    "cdn_upload_http200",
                    "wx_trial_upload",
                ],
                "command": "node \"$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-minigame-export/scripts/release_wx.mjs\" --project <project> --desc \"<summary>\"",
            },
        }
        gl_path.parent.mkdir(parents=True, exist_ok=True)
        gl_path.write_text(json.dumps(gl_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"🟢 已点亮品质绿灯标识 -> {gl_path}（后续每次 Feature/Bugfix 迭代将默认自动走微信体验版发版流）")

    json_p, md_p, card_p = render_reports(out_dir, repo_root, engine, items, audio_metrics, wx_info, ui_summary, upload_result)

    # Concise terminal summary
    print(f"=== 8-Pillar Release Readiness Gate ({repo_root.name} / {engine}) ===")
    for it in items:
        mark = {"PASS": "PASS", "FAIL": "FAIL", "WARN": "WARN", "SKIP": "SKIP"}[it.status]
        print(f"  [{mark:4s}][{it.severity}] {it.code:24s} {it.title}")
        if it.status in ("FAIL", "WARN"):
            print(f"               -> {it.evidence}")
    print(f"Summary: {sum(1 for i in items if i.status=='PASS')}/{len(items)} PASS | P0 FAIL={len(p0_fails)} | P1 WARN={len(p1_warns)}")
    print(f"Reports: {md_p}")
    print(f"Handoff: {card_p}")
    print(f"JSON   : {json_p}")

    if not gate_passed:
        return 2
    if upload_result is not None and not upload_result.get("ok"):
        print(f"[UPLOAD FAILED] {upload_result.get('error')}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
