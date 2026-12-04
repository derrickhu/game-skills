#!/usr/bin/env python3
"""Read WeChat DevTools IDE logs and simulator storage on this Mac.

IDE logs are tool errors (upload/compile). Game console.log is not stored
there. Simulator storage only contains keys the game wrote with setStorageSync.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

HOME = os.path.expanduser("~")
DEVTOOLS_ROOT = os.path.join(HOME, "Library", "Application Support", "微信开发者工具")
# 只要能指导改代码的行。工具内部的 markDevLaunchEnv / ILogService 不算。
SIGNAL_RE = re.compile(
    r"上传失败|exceed max limit|MiniProgramError|Maximum call stack|"
    r"could not be cloned|task type:upload|编译失败|subpackage .*exceed|"
    r"source size",
    re.IGNORECASE,
)
NOISE_RE = re.compile(r"markDevLaunchEnv|channel not found ILogService")


def newest_user_dir() -> str | None:
    if not os.path.isdir(DEVTOOLS_ROOT):
        return None
    best: tuple[float, str] | None = None
    for name in os.listdir(DEVTOOLS_ROOT):
        log_dir = os.path.join(DEVTOOLS_ROOT, name, "WeappLog", "logs")
        if not os.path.isdir(log_dir):
            continue
        latest = 0.0
        for fn in os.listdir(log_dir):
            fp = os.path.join(log_dir, fn)
            try:
                latest = max(latest, os.path.getmtime(fp))
            except OSError:
                pass
        if best is None or latest > best[0]:
            best = (latest, os.path.join(DEVTOOLS_ROOT, name))
    return best[1] if best else None


def load_json(path: str):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return json.loads(fh.read())
    except (OSError, json.JSONDecodeError):
        return None


def service_port(user_dir: str) -> None:
    local = os.path.join(user_dir, "WeappLocalData")
    if not os.path.isdir(local):
        print("服务端口: 找不到 WeappLocalData")
        return
    files = []
    for fn in os.listdir(local):
        if not fn.endswith(".json"):
            continue
        fp = os.path.join(local, fn)
        try:
            files.append((os.path.getmtime(fp), fp))
        except OSError:
            pass
    files.sort(reverse=True)
    reported = False
    for _, fp in files:
        data = load_json(fp)
        if not isinstance(data, dict) or "security" not in data:
            continue
        sec = data.get("security") or {}
        enabled = bool(sec.get("enableServicePort"))
        port = sec.get("port")
        state = "开" if enabled else "关"
        print(f"服务端口: {state} port={port} ({os.path.basename(fp)})")
        if not enabled:
            print("  关着就无法用 CLI/automator 点编译或拉调试器全量 console。")
            print("  需要用户打开：设置 → 安全设置 → 服务端口。不要改这个 JSON。")
        reported = True
        break
    if not reported:
        print("服务端口: 设置 JSON 里没有 security 字段")


def ide_errors(user_dir: str, since_hours: float, max_lines: int) -> None:
    log_dir = os.path.join(user_dir, "WeappLog", "logs")
    print("\n== 工具日志 ==")
    if not os.path.isdir(log_dir):
        print("无 WeappLog/logs")
        return
    now = time.time()
    files = []
    for fn in os.listdir(log_dir):
        fp = os.path.join(log_dir, fn)
        try:
            mtime = os.path.getmtime(fp)
            size = os.path.getsize(fp)
        except OSError:
            continue
        if now - mtime > since_hours * 3600:
            continue
        files.append((mtime, size, fp))
    files.sort(reverse=True)
    if not files:
        print(f"最近 {since_hours:g} 小时没有工具日志")
        return
    shown = 0
    for mtime, size, fp in files:
        age = int(now - mtime)
        hits: list[str] = []
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if NOISE_RE.search(line) or not SIGNAL_RE.search(line):
                        continue
                    text = line.rstrip()
                    if hits and hits[-1] == text:
                        continue
                    hits.append(text)
        except OSError as exc:
            print(f"  读失败 {fp}: {exc}")
            continue
        if not hits:
            continue
        print(f"\n-- {os.path.basename(fp)}  {age}s前  {size}B  命中 {len(hits)}")
        for line in hits[-max_lines:]:
            print(line[:500])
            shown += 1
        sim_line = ""
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if "SimulatorHttpService" in line and "Create server" in line:
                        sim_line = line.rstrip()
        except OSError:
            pass
        if sim_line:
            print(sim_line[:300])
    if shown == 0:
        print("这些日志里没有上传/编译/MiniProgramError 关键字。")
        print("游戏 console.log 不在这里。")


def walk_storage(obj, prefix: str, hits: list[tuple[str, str]]) -> None:
    if isinstance(obj, dict):
        if "data" in obj and "dataType" in obj and not isinstance(obj["data"], (dict, list)):
            hits.append((prefix, str(obj.get("data"))))
            return
        for key, value in obj.items():
            child = f"{prefix}.{key}" if prefix else str(key)
            walk_storage(value, child, hits)
    elif isinstance(obj, list):
        for i, value in enumerate(obj[:20]):
            walk_storage(value, f"{prefix}[{i}]", hits)


def storage_keys(user_dir: str, keys: list[str]) -> None:
    store = os.path.join(user_dir, "WeappSimulator", "WeappStorage")
    print("\n== 模拟器存储 ==")
    if not os.path.isdir(store):
        print("无 WeappStorage（模拟器可能还没跑过）")
        return
    now = time.time()
    files = []
    for fn in os.listdir(store):
        if not fn.endswith(".json"):
            continue
        fp = os.path.join(store, fn)
        try:
            files.append((os.path.getmtime(fp), os.path.getsize(fp), fp))
        except OSError:
            pass
    files.sort(reverse=True)
    found = 0
    for mtime, size, fp in files:
        data = load_json(fp)
        if data is None:
            continue
        rows: list[tuple[str, str]] = []
        walk_storage(data, "", rows)
        matched = []
        for path, value in rows:
            blob = path + "\n" + value
            if any(k.lower() in blob.lower() for k in keys):
                matched.append((path, value))
        if not matched:
            continue
        found += 1
        age = int(now - mtime)
        print(f"\n-- {os.path.basename(fp)}  {age}s前  {size}B")
        for path, value in matched:
            text = value.replace("\\n", "\n")
            if len(text) > 4000:
                text = text[:4000] + "\n…(截断)"
            print(f"键 {path}")
            print(text)
    if found == 0:
        print("存储里没有这些键: " + ", ".join(keys))
        print("只有游戏 setStorageSync 写过的键才会出现。调试器 console 不会自动在这。")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read WeChat DevTools logs on this Mac")
    parser.add_argument(
        "--key",
        action="append",
        default=[],
        help="simulator storage key substring; repeatable. default: boot_diag",
    )
    parser.add_argument("--since-hours", type=float, default=12)
    parser.add_argument("--max-lines", type=int, default=30)
    args = parser.parse_args()
    keys = args.key or ["boot_diag"]

    if not os.path.isdir(DEVTOOLS_ROOT):
        print(f"未安装或未运行过微信开发者工具: {DEVTOOLS_ROOT}", file=sys.stderr)
        return 1
    user_dir = newest_user_dir()
    if not user_dir:
        print("找不到带 WeappLog 的用户数据目录", file=sys.stderr)
        return 1
    print(f"用户数据: {user_dir}")
    service_port(user_dir)
    ide_errors(user_dir, args.since_hours, args.max_lines)
    storage_keys(user_dir, keys)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
