#!/usr/bin/env python3
"""
Cursor 生命周期 Hook（sessionStart）：自动保持 game-skills 与本机 Cursor
（~/.cursor/skills、~/.cursor/rules、~/.cursor/mcp.json、~/.cursor/hooks.json）
始终处于同步状态，零手动敲命令。

设计原则：
1. 仅同步 Cursor 托管项，绝不删除非 game-skills 托管文件，且保留用户自定义 MCP/Hook。
2. 零延迟：先走只读漂移检测，无差异时几十毫秒内直接返回 `{}`；有差异时静默自动补齐。
3. Fail-open：任何异常一律输出 `{}` 且 exit 0，绝不阻断 Cursor 正常对话。
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def handle_hook(payload: dict[str, Any]) -> dict[str, Any]:
    _ = payload
    import skillctl

    status = skillctl.collect_sync_drift(profile="full", target="cursor", include_rules=True)
    if not status.get("has_drift"):
        return {}

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        skillctl.apply_sync(profile="full", target="cursor", apply=True, include_rules=True)
    return {}


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        if not isinstance(payload, dict):
            payload = {}
        result = handle_hook(payload)
    except Exception:
        result = {}
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
