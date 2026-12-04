#!/usr/bin/env python3
"""
Antigravity 生命周期 Hook：自动检测 game-skills 与本机各 IDE（Antigravity / Cursor / Claude Code）
之间的未同步差异，并在需要时唤醒/提示 Agent 主动向用户发起同步确认。

设计红线：
1. 绝不自动静默修改 IDE 配置——只负责发现差异并让 Agent 主动询问用户，由用户拍板是否同步。
2. 零打扰：无差异时几十毫秒内直接输出 `{}`；同一份差异指纹（drift_hash）在单会话内最多触发一次，
   避免用户选择“暂不同步”或 Agent 已主动询问后陷入循环或反复打断。
3. Fail-open：任何解析或 IO 异常一律输出 `{}` 且 exit 0，绝不阻断正常对话。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _state_file() -> Path:
    base = os.environ.get("PLUGIN_DATA")
    if base:
        return Path(base) / "sync_hook_state.json"
    return Path("/tmp/game-skills-sync-hook-state.json")


def _load_state() -> dict[str, str]:
    p = _state_file()
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items()}
    except Exception:
        pass
    return {}


def _save_state(state: dict[str, str]) -> None:
    p = _state_file()
    try:
        # 仅保留最近 60 个会话，防止状态文件无限增长
        if len(state) > 60:
            keys = list(state.keys())[-60:]
            state = {k: state[k] for k in keys}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


def _agent_already_asked_in_last_reply(transcript_path: str | None) -> bool:
    """检查当前轮次 Agent 最后一条可见回复是否已经主动提及并询问用户同步，避免重复续轮。"""
    if not transcript_path:
        return False
    p = Path(transcript_path)
    if not p.exists():
        return False
    try:
        # 只读尾部最多 64KB，保证毫秒级耗时
        size = p.stat().st_size
        with p.open("rb") as f:
            if size > 65536:
                f.seek(size - 65536)
            tail = f.read().decode("utf-8", errors="ignore")
        lines = tail.splitlines()
        if size > 65536 and lines:
            lines = lines[1:]
        for ln in reversed(lines):
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except Exception:
                continue
            if obj.get("type") == "PLANNER_RESPONSE" and not obj.get("tool_calls"):
                content = str(obj.get("content") or "")
                low = content.lower()
                mentions_sync = ("同步" in content) or ("skillctl.py sync" in low) or ("check-sync" in low)
                asks_user = any(tok in content for tok in ("？", "?", "是否", "需要我", "要不要", "要现在"))
                return mentions_sync and asks_user
    except Exception:
        return False
    return False


def _format_drift_summary(status: dict[str, Any]) -> str:
    parts: list[str] = []
    for tgt, items in (status.get("targets") or {}).items():
        preview = ", ".join(items[:4])
        if len(items) > 4:
            preview += f" 等共 {len(items)} 项"
        parts.append(f"{tgt}({len(items)}): {preview}")
    return "；".join(parts)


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

    status = skillctl.collect_sync_drift(profile="full", target="all", include_rules=True)
    conv_id = str(payload.get("conversationId") or "default")
    state = _load_state()

    if not status.get("has_drift"):
        if conv_id in state:
            state.pop(conv_id, None)
            _save_state(state)
        return {}

    drift_hash = str(status.get("drift_hash") or "")
    if drift_hash and state.get(conv_id) == drift_hash:
        return {}

    if event == "Stop" and _agent_already_asked_in_last_reply(payload.get("transcriptPath")):
        if drift_hash:
            state[conv_id] = drift_hash
            _save_state(state)
        return {}

    if drift_hash:
        state[conv_id] = drift_hash
        _save_state(state)

    summary = _format_drift_summary(status)
    total = int(status.get("total_changes") or 0)
    repo_root = status.get("repo_root") or "$DEV_SKILL_ROOT"
    sync_cmd = f'python3 "{repo_root}/scripts/skillctl.py" sync --target all --profile full --include-rules --apply'

    if event == "SessionStart":
        msg = (
            f"[game-skills 自动同步检测] 检测到本地 game-skills 与已挂载 IDE（Antigravity / Cursor / Claude Code）"
            f"存在 {total} 项未同步差异（{summary}）。"
            f"请在本轮首次回复中主动提醒用户该差异，并直接询问用户是否现在由你执行多端同步（`{sync_cmd}`）——"
            f"不要等用户主动发问，也不要让用户自己手动敲命令。"
        )
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": msg,
                    }
                }
            ]
        }

    # Stop event: Agent 修改了 game-skills 或存在未同步差异且结束前忘了主动发起同步确认
    reason = (
        f"[game-skills 自动同步检测] 检测到本地 game-skills 与各 IDE 配置存在 {total} 项未同步差异（{summary}），"
        f"而你在结束前尚未主动发起同步确认。"
        f"请不要让用户手动执行命令或主动追问：请先确认改动已通过 `skillctl.py doctor`，"
        f"然后主动向用户简明列出上述待同步变更，并直接询问用户是否现在由你执行多端同步（`{sync_cmd}`）。"
    )
    return {
        "decision": "continue",
        "reason": reason,
    }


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
