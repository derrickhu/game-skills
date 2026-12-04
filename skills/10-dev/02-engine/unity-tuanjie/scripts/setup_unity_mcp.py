#!/usr/bin/env python3
"""
一键为团结 / Unity 2022.3+ 工程安装或升级 CoplayDev Unity MCP（默认 v10.3.0），
并可选检测本地 MCP HTTP 服务（http://127.0.0.1:8080/mcp）连通性。

用法示例：
  python3 setup_unity_mcp.py --project /path/to/code_2 --dry-run
  python3 setup_unity_mcp.py --project /path/to/code_2 --apply
  python3 setup_unity_mcp.py --scan-dir /path/to/dk_proj --apply
  python3 setup_unity_mcp.py --check-server
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path
from typing import Any

PACKAGE_NAME = "com.coplaydev.unity-mcp"
DEFAULT_VERSION = "v10.3.0"
REPO_URL_BASE = "https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080


def build_package_url(version: str) -> str:
    ver = version.strip()
    if not ver.startswith("v"):
        ver = f"v{ver}"
    return f"{REPO_URL_BASE}{ver}"


def discover_unity_projects(scan_dir: Path) -> list[Path]:
    projects: list[Path] = []
    if not scan_dir.is_dir():
        return projects
    seen: set[Path] = set()
    # 扫描 1~2 层工程目录（覆盖 <root>/<proj> 与 <root>/<proj>/unity）
    candidates = [scan_dir]
    for child in sorted(scan_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        candidates.append(child)
        for sub in sorted(child.iterdir()):
            if sub.is_dir() and not sub.name.startswith(".") and sub.name not in ("Library", "Temp", "Logs", "node_modules", "Assets"):
                candidates.append(sub)
    for c in candidates:
        manifest = c / "Packages" / "manifest.json"
        ver_file = c / "ProjectSettings" / "ProjectVersion.txt"
        if manifest.is_file() and ver_file.is_file():
            resolved = c.resolve()
            if resolved not in seen:
                seen.add(resolved)
                projects.append(resolved)
    return projects


def sync_project_manifest(project_dir: Path, package_url: str, apply: bool) -> str:
    manifest_path = project_dir / "Packages" / "manifest.json"
    if not manifest_path.is_file():
        print(f"  [SKIP] {project_dir}: 缺少 Packages/manifest.json", file=sys.stderr)
        return "skipped"

    raw_text = manifest_path.read_text(encoding="utf-8")
    try:
        data: dict[str, Any] = json.loads(raw_text)
    except Exception as exc:
        print(f"  [ERR ] {manifest_path}: JSON 解析失败 ({exc})", file=sys.stderr)
        return "error"

    deps = data.get("dependencies")
    if not isinstance(deps, dict):
        print(f"  [ERR ] {manifest_path}: 缺少 dependencies 字段", file=sys.stderr)
        return "error"

    current = deps.get(PACKAGE_NAME)
    if current == package_url:
        print(f"  [OK  ] {project_dir.name} ({project_dir}): 已是目标版本 {package_url}")
        return "ok"

    action = "UPGRADE" if current else "INSTALL"
    if current:
        print(f"  [{action}] {project_dir.name} ({project_dir}): {current} -> {package_url}")
    else:
        print(f"  [{action}] {project_dir.name} ({project_dir}): + {PACKAGE_NAME} = {package_url}")

    if apply:
        new_deps: dict[str, Any] = {}
        inserted = False
        for k, v in deps.items():
            if k == PACKAGE_NAME:
                new_deps[k] = package_url
                inserted = True
            else:
                new_deps[k] = v
        if not inserted:
            # 插在依赖列表首位（紧跟平台插件或直接首位），保持 git diff 最小且清晰
            ordered: dict[str, Any] = {PACKAGE_NAME: package_url}
            ordered.update(new_deps)
            new_deps = ordered
        data["dependencies"] = new_deps
        trailing_nl = "\n" if raw_text.endswith("\n") else ""
        manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + trailing_nl, encoding="utf-8")
    return action.lower()


def check_mcp_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.5)
    try:
        sock.connect((host, port))
        print(f"[SERVER OK] Unity MCP 本地服务已在线: http://{host}:{port}/mcp")
        return True
    except OSError:
        print(
            f"[SERVER OFFLINE] 本地 http://{host}:{port}/mcp 暂未监听。\n"
            "  请在团结/Unity 编辑器中打开目标工程后，依次点击：\n"
            "  Window > MCP for Unity > Start Server（默认 HTTP 8080），Antigravity 将自动连上。"
        )
        return False
    finally:
        sock.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="团结/Unity 工程安装/升级 CoplayDev Unity MCP 工具")
    ap.add_argument("--project", action="append", default=[], help="指定单个 Unity 工程目录（可多次传入）")
    ap.add_argument("--scan-dir", help="扫描该父目录下全部团结/Unity 工程")
    ap.add_argument("--version", default=DEFAULT_VERSION, help=f"目标 Git Tag 版本（默认 {DEFAULT_VERSION}）")
    ap.add_argument("--apply", action="store_true", help="实际写入 Packages/manifest.json（默认 dry-run）")
    ap.add_argument("--dry-run", action="store_true", help="仅预览待变更工程")
    ap.add_argument("--check-server", action="store_true", help="检查本地 http://127.0.0.1:8080/mcp 监听状态")
    args = ap.parse_args()

    projects: list[Path] = []
    seen: set[Path] = set()
    for p in args.project:
        rp = Path(p).expanduser().resolve()
        if rp not in seen:
            seen.add(rp)
            projects.append(rp)
    if args.scan_dir:
        for rp in discover_unity_projects(Path(args.scan_dir).expanduser().resolve()):
            if rp not in seen:
                seen.add(rp)
                projects.append(rp)

    if not projects and not args.check_server:
        ap.error("请至少传入 --project、--scan-dir 或 --check-server 之一")

    rc = 0
    if projects:
        pkg_url = build_package_url(args.version)
        mode = "APPLY（实际写入）" if args.apply else "DRY-RUN（仅预览）"
        print(f"模式: {mode} | 目标包: {PACKAGE_NAME} -> {pkg_url} | 工程数: {len(projects)}")
        counts: dict[str, int] = {}
        for proj in projects:
            st = sync_project_manifest(proj, pkg_url, apply=args.apply)
            counts[st] = counts.get(st, 0) + 1
            if st == "error":
                rc = 1
        print(f"汇总: {counts}")

    if args.check_server:
        check_mcp_server()

    return rc


if __name__ == "__main__":
    raise SystemExit(main())
