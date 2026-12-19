#!/usr/bin/env python3
"""
工作室小游戏基础能力底座统一包（com.gp.publish-sdk / @gp/publish-sdk）与八件套静态审计门禁（v2.0）
零外部依赖（Python 3.9+），支持 Unity/Tuanjie 与 PixiJS/TS 工程：
  0a. 强制校验已通过 manifest.json / package.json 接入唯一统一包（com.gp.publish-sdk / @gp/publish-sdk）；
  0b. 强制拦截业务代码内拷贝统一包文件或手写重复协议（登录/GameOS 埋点/GM/隐私门/剪贴板/主备域名）；
  1~8. 校验统一包与游戏薄适配层共同完成八件套接入闭环。

用法:
  python3 audit_base_kit.py <project_root> [--engine auto|unity|pixi] [--json] [--strict]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def unity_script_dirs(base: Path) -> list[Path]:
    """Prefer a conventional runtime root, otherwise find Assets/<module>/Scripts."""
    assets = base / "Assets"
    main = assets / "Scripts"
    if main.is_dir():
        return [main]
    skip = {"Editor", "Tests", "Plugins", "ThirdParty", "Packages"}
    return sorted(d for d in assets.glob("*/Scripts") if d.is_dir() and d.parent.name not in skip)


def detect_project(root: Path, forced: str) -> tuple[str, Path, list[Path]]:
    """返回 (engine, project_base_dir, source_dirs)。"""
    if forced in ("auto", "unity"):
        for base in (root, root / "unity"):
            if ((base / "ProjectSettings" / "ProjectVersion.txt").exists()
                    or (forced == "unity" and unity_script_dirs(base))):
                return "unity", base, unity_script_dirs(base)
        if forced == "unity":
            return "unity", root, []
    if forced == "pixi" or (forced == "auto" and (root / "src").is_dir()):
        return "pixi", root, [root / "src"]
    dirs = [d for d in (root / "Assets" / "Scripts", root / "unity" / "Assets" / "Scripts", root / "src") if d.is_dir()]
    if any("Assets" in str(d) for d in dirs):
        base = root / "unity" if (root / "unity" / "Assets" / "Scripts").is_dir() else root
        return "unity", base, dirs
    return "pixi", root, dirs


def strip_comments(text: str) -> str:
    # 去除块注释和行注释，避免注释中的说明性文字误触发正则
    no_block = re.sub(r"/\*[\s\S]*?\*/", "", text)
    lines = []
    for line in no_block.splitlines():
        # 保留 https:// 中的 //，只剥离非 URL 的 // 注释
        cleaned = re.sub(r"(?<!:)//.*$", "", line)
        lines.append(cleaned)
    return "\n".join(lines)


def collect_sources(dirs: list[Path], engine: str, include_comments: bool = True) -> dict[str, str]:
    exts = {".cs"} if engine == "unity" else {".ts", ".tsx", ".js", ".mjs"}
    files: dict[str, str] = {}
    for base in dirs:
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in exts:
                continue
            rel = str(p)
            if "/Tests/" in rel or "/__tests__/" in rel or ".test." in p.name or ".spec." in p.name:
                continue
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
                files[rel] = raw if include_comments else strip_comments(raw)
            except OSError:
                continue
    return files


def match_any(corpus: dict[str, str], patterns: list[str]) -> list[str]:
    hits: list[str] = []
    regs = [re.compile(pat, re.IGNORECASE) for pat in patterns]
    for path, text in corpus.items():
        if any(r.search(text) for r in regs):
            hits.append(Path(path).name)
            if len(hits) >= 4:
                break
    return hits


def match_all_groups(corpus: dict[str, str], groups: list[tuple[str, list[str]]]) -> tuple[bool, list[str], list[str]]:
    found: list[str] = []
    missing: list[str] = []
    for label, pats in groups:
        hits = match_any(corpus, pats)
        if hits:
            found.append(f"{label}({hits[0]})")
        else:
            missing.append(label)
    return len(missing) == 0, found, missing


def check_unified_package_installed(engine: str, base_dir: Path) -> tuple[bool, str, Path | None]:
    if engine == "unity":
        manifest = base_dir / "Packages" / "manifest.json"
        if not manifest.is_file():
            return False, f"缺少 {manifest.name}，未接入 com.gp.publish-sdk", None
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception as exc:
            return False, f"解析 manifest.json 失败: {exc}", None
        deps = data.get("dependencies") or {}
        spec = deps.get("com.gp.publish-sdk")
        if not spec:
            return False, "Packages/manifest.json 未声明统一包依赖 com.gp.publish-sdk", None

        pkg_root: Path | None = None
        if isinstance(spec, str) and spec.startswith("file:"):
            pkg_root = (manifest.parent / spec[len("file:"):]).resolve()
            if not (pkg_root / "package.json").is_file() or not (pkg_root / "Runtime" / "Gp.PublishSdk.asmdef").is_file():
                return False, f"com.gp.publish-sdk 指向路径无效或缺少 Gp.PublishSdk.asmdef: {pkg_root}", None

        # 若工程下存在自定义引擎 Runtime asmdef（排除 Editor / Test / 纯逻辑 noEngineReferences），要求显式引用 Gp.PublishSdk
        asmdefs: list[Path] = []
        for runtime_dir in unity_script_dirs(base_dir):
            for p in runtime_dir.rglob("*.asmdef"):
                if "Editor" in p.parts or "Test" in p.name:
                    continue
                try:
                    ad = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if ad.get("noEngineReferences") is True:
                    continue
                if ad.get("includePlatforms") == ["Editor"]:
                    continue
                asmdefs.append(p)
        if asmdefs:
            has_ref = False
            for a in asmdefs:
                try:
                    ad = json.loads(a.read_text(encoding="utf-8"))
                    if "Gp.PublishSdk" in (ad.get("references") or []):
                        has_ref = True
                        break
                except Exception:
                    continue
            if not has_ref:
                return False, "业务 Runtime .asmdef 未在 references 中引用 Gp.PublishSdk", pkg_root

        return True, f"Packages/manifest.json 已接入 com.gp.publish-sdk ({spec})", pkg_root

    # PixiJS / TypeScript
    pkg_json = base_dir / "package.json"
    if not pkg_json.is_file():
        return False, "缺少 package.json，未接入 @gp/publish-sdk", None
    try:
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"解析 package.json 失败: {exc}", None
    deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
    spec = deps.get("@gp/publish-sdk")
    if not spec:
        return False, "package.json 未声明统一包依赖 @gp/publish-sdk", None
    pkg_root = None
    if isinstance(spec, str) and spec.startswith("file:"):
        pkg_root = (base_dir / spec[len("file:"):]).resolve()
        if not (pkg_root / "package.json").is_file():
            return False, f"@gp/publish-sdk 指向路径无效: {pkg_root}", None
    return True, f"package.json 已接入 @gp/publish-sdk ({spec})", pkg_root


def check_no_handrolled_base_kit(engine: str, code_corpus: dict[str, str]) -> tuple[bool, list[str]]:
    violations: list[str] = []
    if engine == "unity":
        forbidden_files = {
            "PublishAuthClient.cs",
            "PublishAuthTypes.cs",
            "WxPrivacyGate.cs",
            "GameManageClient.cs",
            "PublishAnalyticsClient.cs",
            "LocalDualSlotStore.cs",
            "CloudBaseHttpClient.cs",
            "WxRuntimeDriver.cs",
        }
        forbidden_patterns = [
            ("硬编码 CloudBase 域名(应引用 PublishSdkConfig)", r"tcloudbase\.com"),
            ("手写 GameOS 埋点上报路径(应走 PublishAnalyticsClient)", r"/analytics-ingest/track"),
            ("手写 GameManage 配置路径(应走 GameManageClient)", r"/game-analysis/api/client/v1/game-config"),
            ("手写 GameManage 认领码路径(应走 GameManageClient)", r"/game-analysis/api/client/v1/identity/claim-code"),
            ("业务层直调微信隐私 API(应走 Gp.PublishSdk.WxPrivacyGate)", r"WX\.(RequirePrivacyAuthorize|GetPrivacySetting)\b"),
            ("业务层直调微信剪贴板(应走 Gp.PublishSdk.WxClipboard)", r"WX\.SetClipboardData\b"),
            ("业务层直调微信隐藏封面(应走 Gp.PublishSdk.WxLoadingPage)", r"WX\.HideLoadingPage\b"),
            ("业务层直调微信账号版本 API(应走 Gp.PublishSdk.AppVersionInfo)", r"WX\.GetAccountInfoSync\b"),
            ("业务层手写用户信息原生按钮(应走 WxPlatformBridge.Driver)", r"WX\.CreateUserInfoButton\b"),
            ("UI 硬编码静态版本号(应走 Gp.PublishSdk.AppVersionInfo)", r"""["'][^"'\n]*\bv\d+\.\d+(?:\.\d+)?\s*[·\-]"""),
        ]
    else:
        forbidden_files = {
            "PublishAuth.ts",
            "PublishAuthClient.ts",
            "WxPrivacyGate.ts",
            "GameManageClient.ts",
            "PublishAnalytics.ts",
            "DualSlotStorage.ts",
        }
        forbidden_patterns = [
            ("手写 publish-auth 登录路径(应走 @gp/publish-sdk)", r"/publish-auth/v1/auth/login"),
            ("手写 GameManage 配置路径(应走 @gp/publish-sdk)", r"/game-analysis/api/client/v1/game-config"),
            ("手写 GameManage 认领码路径(应走 @gp/publish-sdk)", r"/game-analysis/api/client/v1/identity/claim-code"),
            ("手写 GameOS 埋点上报路径(应走 @gp/publish-sdk)", r"/analytics-ingest/track"),
            ("业务层直调 wx.requirePrivacyAuthorize(应走 @gp/publish-sdk)", r"\bwx\.requirePrivacyAuthorize\b"),
            ("业务层直调 wx.setClipboardData(应走 @gp/publish-sdk)", r"\bwx\.setClipboardData\b"),
            ("业务层直调 wx.getAccountInfoSync(应走 @gp/publish-sdk resolveAppVersion)", r"\bwx\.getAccountInfoSync\b"),
        ]

    for path_str, code in code_corpus.items():
        fname = Path(path_str).name
        if fname in forbidden_files:
            violations.append(f"禁止拷贝统一包源码进业务目录: {fname}")
        for label, pat in forbidden_patterns:
            m = re.search(pat, code)
            if m:
                lineno = code[: m.start()].count("\n") + 1
                violations.append(f"{label} @ {fname}:{lineno}")
    return len(violations) == 0, violations


def check_primary_domain(game_code: dict[str, str], sdk_code: dict[str, str]) -> tuple[bool, str]:
    combined = {**sdk_code, **game_code}
    service_hits = match_any(combined, [r"service\.tcloudbase\.com"])
    if not service_hits:
        return False, "统一包及工程内均未发现 *.service.tcloudbase.com 主域名配置"
    bad: list[str] = []
    for path, text in combined.items():
        for idx, line in enumerate(text.splitlines(), 1):
            if "ap-shanghai.app.tcloudbase.com" in line:
                low = line.lower()
                if any(k in low for k in ("alt", "fallback", "backup")):
                    continue
                if any(k in low for k in ("baseurl", "backend_base_url", "default_base", "default_cloudbase", "endpoint")):
                    bad.append(f"{Path(path).name}:{idx}")
    if bad:
        return False, f"疑似将未加白默认域名 app.tcloudbase.com 设为主域名: {', '.join(bad[:3])}"
    return True, f"主域名 *.service.tcloudbase.com 由统一包承载且兜底隔离正常 ({', '.join(service_hits[:2])})"


def check_anti_rollback_guard(
    root: Path,
    game_code: dict[str, str],
    sdk_code: dict[str, str],
) -> tuple[bool, list[str], list[str]]:
    """检视客户端重启竞态冻结、进度防回退与云函数历史快照/防降级熔断（防老玩家回档至 1 级）。"""
    combined = {**sdk_code, **game_code}
    found: list[str] = []
    missing: list[str] = []

    # 1. 若客户端调用 restartMiniProgram，必须配套重启冻结锁（防止安卓微信重启触发 onHide 把旧内存空档反写覆盖云端）
    restart_hits = match_any(combined, [r"\brestartMiniProgram\b|\bRestartMiniProgram\b"])
    if restart_hits:
        freeze_hits = match_any(
            combined,
            [r"cloudReloading|freezeForReload|freezeWritesForReload|_frozenForReload|isFrozenForReload"],
        )
        if freeze_hits:
            found.append(f"重启冻结锁({freeze_hits[0]})")
        else:
            missing.append(
                f"调用 restartMiniProgram({restart_hits[0]}) 但缺少重启冻结锁(cloudReloading/freezeForReload)，安卓微信重启触发 onHide 会将旧内存空档反写覆盖云端"
            )

    # 2. 客户端须具备单调进度防回退 / 高进度优先合并保护（严禁仅凭时间戳覆盖高进度存档）
    prog_hits = match_any(
        combined,
        [
            r"detectSaveRegression|detectProgressRegression|PROGRESS_REGRESSION",
            r"MergeCloudSave|SoftMergeFromCloud|CompareProgress|progressScore|isBetterProgress",
        ],
    )
    if prog_hits:
        found.append(f"客户端进度防回退({prog_hits[0]})")
    else:
        missing.append("客户端缺少单调进度防回退或高进度优先合并(detectSaveRegression/MergeCloudSave)")

    # 3. 若仓库内含云函数 cloudfunctions/*-api，须同时校验服务端防进度回退熔断与覆写前历史快照表
    cf_dir = root / "cloudfunctions"
    cf_sources: dict[str, str] = {}
    if cf_dir.is_dir():
        for p in sorted(cf_dir.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in {".js", ".mjs", ".ts"}:
                continue
            if "node_modules" in p.parts:
                continue
            try:
                cf_sources[str(p)] = strip_comments(p.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue

    save_push_cf = match_any(cf_sources, [r"handlePush|/save/push"])
    if save_push_cf:
        srv_reg = match_any(
            cf_sources,
            [r"PROGRESS_REGRESSION|detectProgressRegression|detectSaveRegression|progressRegression"],
        )
        if srv_reg:
            found.append(f"服务端防回退熔断({srv_reg[0]})")
        else:
            missing.append(
                f"云函数 {save_push_cf[0]} 缺少服务端单调进度防回退熔断(PROGRESS_REGRESSION -> 409 STALE_UPDATE)"
            )

        srv_hist = match_any(
            cf_sources,
            [r"playerData_history|maybeWriteSnapshot|lastSnapshotAt|save_history|backupSnapshot"],
        )
        if srv_hist:
            found.append(f"服务端历史快照({srv_hist[0]})")
        else:
            missing.append(
                f"云函数 {save_push_cf[0]} 缺少覆写前历史快照集合(*_playerData_history)，单文档原地 update 一旦被覆盖无法原样恢复"
            )

    return len(missing) == 0, found, missing


def run_audit(root: Path, forced_engine: str) -> dict[str, Any]:
    engine, base_dir, dirs = detect_project(root, forced_engine)
    game_raw = collect_sources(dirs, engine, include_comments=True)
    game_code = collect_sources(dirs, engine, include_comments=False)

    pkg_ok, pkg_msg, pkg_root = check_unified_package_installed(engine, base_dir)
    sdk_code: dict[str, str] = {}
    if pkg_ok and pkg_root is not None:
        sdk_dir = pkg_root / ("Runtime" if engine == "unity" else "src")
        sdk_code = collect_sources([sdk_dir], engine, include_comments=False)

    no_dup_ok, dup_violations = check_no_handrolled_base_kit(engine, game_code)

    checks: list[dict[str, Any]] = [
        {
            "id": "unified_package_installed",
            "title": "0a. 统一包唯一接入校验 (com.gp.publish-sdk / @gp/publish-sdk)",
            "severity": "P0",
            "passed": pkg_ok,
            "evidence": pkg_msg if pkg_ok else "-",
            "missing": [] if pkg_ok else [pkg_msg],
        },
        {
            "id": "no_handrolled_base_kit",
            "title": "0b. 严禁业务目录拷贝统一包源码或手写重复底座协议",
            "severity": "P0",
            "passed": no_dup_ok,
            "evidence": f"业务源码 {len(game_code)} 文件均零重复实现" if no_dup_ok else "-",
            "missing": [] if no_dup_ok else dup_violations[:6],
        },
    ]

    def add_check(cid: str, title: str, groups: list[tuple[str, list[str]]], severity: str = "P0", corpus: dict[str, str] | None = None) -> None:
        target = game_code if corpus is None else corpus
        ok, found, missing = match_all_groups(target, groups)
        checks.append({
            "id": cid,
            "title": title,
            "severity": severity,
            "passed": ok,
            "evidence": ", ".join(found) if found else "-",
            "missing": missing,
        })

    # 1. 统一登录主路径 & [Identity] 日志（业务层必须接入统一包登录 API）
    add_check(
        "auth_identity",
        "1. 统一登录主路径 (PublishAuthClient / PublishAuth) + [Identity] 日志",
        [
            ("统一登录接入", [r"PublishAuthClient|PublishAuth\.init|PublishSdk\.Init"]),
            ("[Identity]日志输出", [r"LogIdentity|\[Identity\]|PublishAuth\.login"]),
            ("UnionID透传", [r"union_?id", r"UnionId"]),
        ],
    )

    # 1b. CloudBase 合法主域名体检（统一包提供主备域名，业务层不反向覆盖）
    dom_ok, dom_msg = check_primary_domain(game_code, sdk_code)
    checks.append({
        "id": "cloudbase_domain",
        "title": "1b. CloudBase 合法主域名 (*.service.tcloudbase.com) 与兜底隔离",
        "severity": "P0",
        "passed": dom_ok,
        "evidence": dom_msg if dom_ok else "-",
        "missing": [] if dom_ok else [dom_msg],
    })

    # 2. 云存档主备双槽（统一包 LocalDualSlotStore/DualSlotStorage）+ 409 冲突保护
    add_check(
        "cloud_save",
        "2. 本地主备双槽 (统一包) + CloudBase 云存档 (pull/push/409/onHide)",
        [
            ("拉取/推送", [r"/save/pull", r"PullSave", r"pullSave"]),
            ("统一双槽防坏档", [r"LocalDualSlotStore|DualSlotStorage"]),
            ("冲突控制", [r"baseRemoteUpdatedAt", r"409", r"STALE_UPDATE"]),
            ("切后台冲刷", [r"FlushNow", r"flushNow", r"OnHide", r"onHide"]),
        ],
    )

    # 2b. 云存档四层防回档与重启竞态检视（防老玩家清缓存后回档至 1 级）
    rb_ok, rb_found, rb_missing = check_anti_rollback_guard(root, game_code, sdk_code)
    checks.append({
        "id": "anti_rollback_guard",
        "title": "2b. 云存档防回档检视 (重启冻结锁 + 双端单调进度防回退 + 服务端历史快照)",
        "severity": "P0",
        "passed": rb_ok,
        "evidence": ", ".join(rb_found) if rb_found else "-",
        "missing": rb_missing,
    })

    # 3. GameOS 埋点与时序（业务层接入统一包 PublishAnalyticsClient）
    add_check(
        "analytics",
        "3. GameOS 埋点 (统一包 PublishAnalyticsClient + SetUserId → session_start)",
        [
            ("统一埋点接入", [r"PublishAnalyticsClient|PublishSdk\.Analytics|@gp/publish-sdk"]),
            ("身份绑定", [r"SetUserId", r"setAnalyticsUserId", r"setUserId"]),
            ("会话事件", [r"TrackSessionStart", r"trackSessionStart", r"session_start"]),
        ],
    )

    # 4. 旁路通用游戏管理（业务层接入统一包 GameManageClient）+ GM 标配一键清档
    add_check(
        "game_manage_remote_gm",
        "4. 旁路 GameManage + 双轨GM与标配清档 (GameManageClient + 认领码 + 一键清档)",
        [
            ("统一GameManage接入", [r"GameManageClient|PublishSdk\.Manage"]),
            ("认领码调用", [r"RequestClaimCodeAsync|requestClaimCode"]),
            ("双轨GM门控(开发||远程)", [r"RemoteGmEnabled|isGmAllowed|GmAllowed"]),
            (
                "GM标配清档能力(本地双槽重置)",
                [r"gmWipeSave|WipeSave|WipeAll|ResetFreshSave|wipeSave|clearAllSave|一键清档|清档重置|\"清档\"|'清档'"],
            ),
            (
                "GM云端清档同步(远端删档/强覆写)",
                [r"WipeRemote|/save/wipe|forceOverwrite|forceWipe|wipeCloud"],
            ),
        ],
    )

    # 5. 微信官方隐私门 + 原生按钮防穿透 + 剪贴板（必须经统一包调用）
    if engine == "unity":
        add_check(
            "wx_privacy_and_native",
            "5. 微信官方隐私门 + 原生按钮防穿透 + 剪贴板 (统一包)",
            [
                ("统一隐私门调用", [r"WxPrivacyGate\.EnsurePrivacy"]),
                ("PrivacyAgreed共享态", [r"WxPrivacyGate\.PrivacyAgreed"]),
                ("统一剪贴板调用", [r"WxClipboard\.Copy"]),
                ("原生按钮驱动与防穿透", [r"WxPlatformBridge\.Driver", r"SetVisible\("]),
            ],
        )
    else:
        add_check(
            "wx_privacy_and_native",
            "5. 微信隐私/剪贴板与封面收口 (统一包)",
            [
                ("统一隐私门", [r"WxPrivacyGate|defaultWxPrivacyGate"]),
                ("统一剪贴板", [r"copyToClipboard"]),
            ],
            severity="P1",
        )

    # 6. 头像个人中心与合规设置（含统一包 FiveTapTrigger 与动态真实版本号；云存档后台静默同步，不向玩家展示手动同步/Debug按钮）
    add_check(
        "settings_compliance",
        "6. 头像个人中心与合规设置 (玩家ID复制 + 音量/手感 + 统一动态版本号 + FiveTapTrigger 5连点诊断窗)",
        [
            ("玩家ID与复制", [r"复制\s*ID|玩家\s*ID"]),
            ("统一动态版本号", [r"AppVersionInfo|resolveAppVersion|formatVersionFooter"]),
            ("5连点触发器", [r"FiveTapTrigger"]),
            ("账号诊断/认领码弹窗", [r"账号诊断|一次性认领码|RequestClaimCode|PublishDiagnosticDialog"]),
        ],
    )

    # 7. 广告与启动转发
    add_check(
        "ads_and_share",
        "7. 激励广告防重入/multiton + 启动即开转发",
        [
            ("激励广告互斥与完播校验", [r"isAdShowing|IsAdShowing", r"isEnded"]),
            ("微信多广告位multiton", [r"multiton\s*[:=]\s*true"]),
            ("启动转发菜单", [r"ShowShareMenu|showShareMenu"]),
            ("转发/朋友圈回调", [r"OnShareAppMessage|onShareAppMessage", r"OnShareTimeline|onShareTimeline"]),
        ],
    )

    # 8. 合规启动 Loading 页（必须接入工作室统一 loading-cover.json 完整配置 + 项目资产 + 统一包 PublishLoadingView/常量 + 动态版本号 + 隐藏封面）
    add_check(
        "loading_compliance",
        "8. 合规启动 Loading 页 (loading-cover.json 完整配置与产物 + PublishLoadingView/统一常量 + 动态版本号 + 著作权人 + WxLoadingPage.Hide)",
        [
            ("统一健康游戏忠告", [r"ComplianceConstants\.HealthGameNotice|HEALTH_GAME_NOTICE|PublishLoadingView"]),
            ("著作权人/软著", [r"著作权人|软著|CopyrightOwner"]),
            ("CADPA适龄标", [r"ComplianceConstants\.CadpaAge|CADPA_AGE_LABELS|适龄提示|AgeRatingLabel|PublishLoadingView"]),
            ("启动页动态版本号", [r"AppVersionInfo|resolveAppVersion|formatVersionFooter|PublishLoadingView"]),
            ("隐藏微信启动封面", [r"WxLoadingPage\.Hide|hideWxLoadingPage|PublishLoadingView"]),
        ],
    )
    # 追加深度校验工作室统一 Loading v2.0 配置文件（loading-cover.json）及生成产物，彻底拦截 10 行空壳占位配置与老旧手绘 PIL 脚本
    lc_check = checks[-1]
    lc_candidates = [root / "loading-cover.json", root / "unity" / "loading-cover.json"]
    lc_file = next((p for p in lc_candidates if p.exists()), None)
    if lc_file is None:
        lc_check["missing"].append("工作室统一配置 loading-cover.json (须完整配置官方适龄标识与项目资源，支持 custom 主题)")
        lc_check["passed"] = False
    else:
        try:
            lc_base = lc_file.parent
            lc_data = json.loads(lc_file.read_text(encoding="utf-8"))
            age = str(lc_data.get("ageRating") or "").strip()
            owner = str((lc_data.get("compliance") or {}).get("copyrightOwner") or "").strip()
            theme = str(lc_data.get("theme") or "gold").strip()
            kv_path = str(lc_data.get("kvPath") or "").strip()
            ver_src = str(lc_data.get("versionSource") or "").strip()
            outputs = lc_data.get("outputs") if isinstance(lc_data.get("outputs"), dict) else {}

            if age not in ("8+", "12+", "16+"):
                lc_check["missing"].append(f"loading-cover.json ageRating 无效({age})")
                lc_check["passed"] = False
            if not owner:
                lc_check["missing"].append("loading-cover.json compliance.copyrightOwner 缺失")
                lc_check["passed"] = False
            if not kv_path:
                lc_check["missing"].append("loading-cover.json 缺少 kvPath（空壳占位配置会被发版流水线跳过统一合成器，导致启动封面缺版本号与官方 CADPA 徽章）")
                lc_check["passed"] = False
            elif not (lc_base / kv_path).exists():
                lc_check["missing"].append(f"loading-cover.json kvPath 指向文件不存在({kv_path})")
                lc_check["passed"] = False
            if not ver_src:
                lc_check["missing"].append("loading-cover.json 缺少 versionSource（无法自动同步印刻 vX.Y.Z 版本号）")
                lc_check["passed"] = False
            if engine == "unity":
                for key in ("unityCover", "unityBarFill", "unityBarHead", "wechatCover", "gameJs"):
                    rel = str(outputs.get(key) or "").strip()
                    if not rel:
                        lc_check["missing"].append(f"loading-cover.json outputs.{key} 缺失")
                        lc_check["passed"] = False
                    elif key in ("unityCover", "unityBarFill", "unityBarHead") and not (lc_base / rel).exists():
                        lc_check["missing"].append(f"尚未跑 compose_loading_cover.py 生成套件产物({rel})")
                        lc_check["passed"] = False
            else:
                if not outputs:
                    lc_check["missing"].append("loading-cover.json outputs 缺失")
                    lc_check["passed"] = False

            if lc_check["passed"]:
                ev = f"{lc_file.relative_to(root)}(v2.0 full, age={age}, theme={theme}, verSrc={ver_src})"
                lc_check["evidence"] = (lc_check["evidence"] + ", " + ev) if lc_check["evidence"] else ev
        except Exception as exc:
            lc_check["missing"].append(f"loading-cover.json 解析失败({exc})")
            lc_check["passed"] = False

    passed = sum(1 for c in checks if c["passed"])
    p0_failed = [c for c in checks if not c["passed"] and c["severity"] == "P0"]
    return {
        "project": str(root.resolve()),
        "engine": engine,
        "scanned_files": len(game_raw),
        "unified_sdk_files": len(sdk_code),
        "passed": passed,
        "total": len(checks),
        "p0_failed_count": len(p0_failed),
        "checks": checks,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="审计小游戏统一基础底座包接入规范与八件套完整度")
    ap.add_argument("project", nargs="?", default=".", help="游戏工程根目录路径")
    ap.add_argument("--engine", choices=("auto", "unity", "pixi"), default="auto")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    ap.add_argument("--strict", action="store_true", help="有任何缺项则返回非 0 退出码")
    args = ap.parse_args()

    root = Path(args.project).resolve()
    if not root.exists():
        print(f"[audit_base_kit] 路径不存在: {root}", file=sys.stderr)
        return 1

    res = run_audit(root, args.engine)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"=== Minigame Base Kit Audit v2.0 ({res['engine']}, game={res['scanned_files']} files, sdk={res['unified_sdk_files']} files) ===")
        print(f"Project: {res['project']}")
        for c in res["checks"]:
            tag = "PASS" if c["passed"] else f"FAIL[{c['severity']}]"
            print(f"  [{tag:8s}] {c['title']}")
            if c["passed"]:
                print(f"             证据: {c['evidence']}")
            else:
                print(f"             缺失/违规: {', '.join(c['missing'])}")
        print(f"Summary: {res['passed']}/{res['total']} passed (P0 failed={res['p0_failed_count']})")

    if args.strict and res["passed"] < res["total"]:
        return 2
    return 0 if res["p0_failed_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
