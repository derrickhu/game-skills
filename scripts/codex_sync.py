"""Manage one live skill link and a bounded section of the user's global instructions."""
import os
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- game-skills:codex begin -->"
END = "<!-- game-skills:codex end -->"


def sync(apply=False):
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").expanduser()
    agents = home / "AGENTS.md"
    override = home / "AGENTS.override.md"
    if override.is_file() and override.read_text().strip():
        raise ValueError(f"全局指令被 {override} 覆盖，请先合并")
    source = ROOT / "integrations/codex/game-studio"
    link = Path.home() / ".agents/skills/game-studio"
    if not (source / "SKILL.md").is_file():
        raise ValueError(f"缺少 {source}/SKILL.md")
    if agents.is_symlink() or (link.exists() or link.is_symlink()) and link.resolve() != source:
        raise ValueError(f"存在非托管入口，请保留并先检查 {agents} 和 {link}")
    old = agents.read_text() if agents.exists() else ""
    block = f"""{START}
## 游戏工作室标准
仅对游戏及其工具链、运营、发行、game-skills 任务生效，覆盖新项目和已有项目。即使用户只说改 UI、修问题或继续，也按当前游戏上下文使用 $game-studio。
先设置 DEV_SKILL_ROOT={shlex.quote(str(ROOT))} 并读取 {source}/SKILL.md，再运行 scripts/codex_game.py 按工程与意图路由。每次从原库读最新规则。开发先查防坑、留基线，完成后实际 Build 和 QA。符合条件时默认打包上传微信体验版并验证回执，遵守用户指定范围。不默认发抖音、提审或上线。收尾检查实证并回流唯一归属 Skill。仅咨询、文档、技能治理不发布游戏。
{END}"""
    if START in old or END in old:
        if old.count(START) != 1 or old.count(END) != 1 or old.index(END) < old.index(START):
            raise ValueError("AGENTS.md 托管区标记异常，保留原文")
        new = old[:old.index(START)] + block + old[old.index(END)+len(END):]
    else:
        new = old + ("\n\n" if old else "") + block + "\n"
    changes = []
    if not link.is_symlink():
        changes.append(f"LINK {link} -> {source}")
        if apply:
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(source, target_is_directory=True)
    if old != new:
        changes.append(f"UPDATE {agents} [game-skills]")
        if apply:
            home.mkdir(parents=True, exist_ok=True)
            agents.write_text(new)
    return changes
