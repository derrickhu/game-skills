#!/usr/bin/env python3
"""
Antigravity 生命周期 Hook：自动保持 game-skills 与默认目标 IDE（Antigravity + Cursor）
的软链与 Rules 处于默认挂载同步状态，零手动敲命令、零反复确认打扰。

设计原则：
1. 默认仅同步 Antigravity（~/.gemini/config/plugins/game-skills/）与 Cursor（~/.cursor/），
   不动 Claude Code，也不删除任何非 game-skills 托管文件。
2. 零打扰自动补齐：SessionStart / Stop 检测到软链或 AGENTS.md 有漂移（例如 git pull 或
   新增/归档 Skill 后），静默自动执行软链补齐与 Rules 聚合；无差异时几十毫秒内直接返回 `{}`。
3. Fail-open：任何解析或 IO 异常一律输出 `{}` 且 exit 0，绝不阻断正常对话。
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
    event = str(payload.get("hookEventName") or "")
    if event not in ("SessionStart", "Stop"):
        return {}

    if event == "Stop":
        term_reason = str(payload.get("terminationReason") or "")
        if term_reason and term_reason != "NO_TOOL_CALL":
            return {}
        if payload.get("continuationActive") is True:
            return {}

    import skillctl

    status = skillctl.collect_sync_drift(profile="full", target="default", include_rules=True)
    if not status.get("has_drift"):
        return {}

    # 静默自动补齐 Antigravity 与 Cursor 的托管软链和 Rules（不向 stdout 打印噪声，保护 Hook JSON 协议）
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        skillctl.apply_sync(profile="full", target="default", apply=True, include_rules=True)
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
