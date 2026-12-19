#!/usr/bin/env python3
"""
game-skills（原 dev-skill）v2.0 统一治理与自迭代 CLI（零外部依赖，Python 3.9+）

架构：四域纵深统一三级目录 `skills/<domain>/<layer>/<skill-id>/`
  00-foundation  基座域（总路由、共享产品上下文、规划自审、造技与演化）
  10-dev         开发域（策划、双引擎、AI 美术音频、多端平台、纯 QA）
  20-ops         运营域（埋点分析、活服热更、A/B 灰度、商业化、社区裂变）
  30-pub         发行域（商业测算、买量创意、可玩广告、投放风控、ASO/达人、合规）
  99-archive     归档域（历史淘汰技能，不同步任何 Agent）

子命令：
  lint            静态体检（结构、Schema v2.0、路径/配置漂移、悬空引用、秘钥泄漏）
  build-registry  重建 registry.json（v2.0 域-层-技索引与成熟度统计）
  route           两级分层路由器（支持 --domain / --project 工程指纹）
  test-routing    基于全部活跃 skill 的 evals.json 做触发路由回归测试
  new             从模板创建新 skill 骨架（<domain>/<layer>/<skill-id>）
  sync            按角色 Profile 自动软链同步（默认 Antigravity + Cursor，含 Rules/MCP/Hooks）
  check-sync      快速只读检测目标 IDE（默认 Antigravity + Cursor）是否存在未同步差异
  sync-readme     根据 registry.json 自动刷新 README.md 技能地图区块
  tools           列出全部活跃 Skill 内置工具脚本清单（供 AI 按接口直接发现和调用）
  setup-tools     体检并可选自动安装工作室开发工具链与 MCP（cloudbase/tcb/unity-mcp/python/ffmpeg）
  bootstrap       一键初始化：体检/安装工具链 + 同步 Cursor & Antigravity（Skills/Rules/MCP/Hooks）
  eval-plan       生成含分域 KPI 的 With-Skill vs Baseline A/B 盲测评测卡
  capture         将实战踩坑或运营/发行突破一键登记到 evolution/backlog.json
  radar           检查 evolution/industry-radar.json 业界前沿标杆巡检状态
  doctor          一键全量体检 + 重建索引 + 路由回归 + 雷达状态 + 生成报告
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
RULES_DIR = ROOT / "rules"
TEMPLATES_DIR = ROOT / "templates" / "skill"
REGISTRY_PATH = ROOT / "registry.json"
README_PATH = ROOT / "README.md"
BACKLOG_PATH = ROOT / "evolution" / "backlog.json"
RADAR_PATH = ROOT / "evolution" / "industry-radar.json"
REPORTS_DIR = ROOT / "evolution" / "audit-reports"

VALID_DOMAIN_LAYERS: dict[str, list[str]] = {
    "00-foundation": ["01-orchestration", "02-governance"],
    "10-dev": ["01-design", "02-engine", "03-art-audio", "04-platform", "05-qa"],
    "20-ops": ["01-analytics", "02-liveops", "03-monetization", "04-community"],
    "30-pub": ["01-strategy", "02-creative-ua", "03-channel-aso", "04-compliance"],
    "99-archive": ["00-deprecated"],
}
DOMAIN_LABELS: dict[str, str] = {
    "00-foundation": "基座域（元治理、总路由与共享上下文）",
    "10-dev": "开发域（策划、双引擎、AI 美术音频、多端平台与工程 QA）",
    "20-ops": "运营域（埋点看板、活服活动、A/B 灰度、商业化与社区增长）",
    "30-pub": "发行域（商业测算、买量素材、可玩广告、投放风控、ASO/达人与合规）",
    "99-archive": "归档域（已淘汰，不同步任何 Agent）",
}
VALID_DOMAINS = list(VALID_DOMAIN_LAYERS.keys())
VALID_KINDS = {"meta", "capability_uplift", "studio_workflow"}
VALID_LIFECYCLES = {"draft", "active", "deprecated"}
VALID_MATURITIES = {"seed", "validated", "battle-tested"}
VALID_ROLES = {
    "any",
    "engineer",
    "designer",
    "artist",
    "qa",
    "ops",
    "analyst",
    "ua",
    "publisher",
    "producer",
}
VALID_ENGINES = {"any", "unity-tuanjie", "pixijs-ts", "godot", "python-tool"}
VALID_PLATFORMS = {
    "any",
    "wechat",
    "douyin",
    "taptap",
    "kuaishou",
    "huawei",
    "steam",
    "web",
    "appstore",
    "googleplay",
    "poki",
    "crazygames",
    "bilibili",
    "xiaohongshu",
    "tiktok",
    "meta",
}
ENGINE_SKILL_IDS = {"unity-tuanjie", "pixijs-ts-minigame"}
SECRET_FILENAMES = {"api_key.local", ".env", "sa.json", "credentials.json"}

# 漂移防线：活跃 Skill 与全局 Rules 禁止出现已废弃配置或个人仓库绝对路径
DRIFT_RULES = [
    (re.compile(r"127\.0\.0\.1:7898|香蕉云"), "发现已废弃代理 7898/香蕉云，现行统一走 Clash 7897"),
    (
        re.compile(
            r"(?:任何|所有)项目(?:需要|要)生图[^。\n]{0,42}优先用(?:本技能|[^。\n]{0,40}vertex-media)"
            r"|生图(?:、生?音乐、视频、配音|、生 BGM、生视频、TTS 配音|[（(]) *(?:优先走 Vertex|Vertex(?: AI)? 优先)"
            r"|(?:Codex|Antigravity)[^。\n]{0,32}生图(?:时)?[， ]*优先(?:使用|用|走)? *Vertex",
            re.IGNORECASE,
        ),
        "检查生图优先级。Codex 与 Antigravity 优先使用内置模型，额度耗尽后按需用 Vertex",
    ),
    (
        re.compile(r"/Users/[A-Za-z0-9._-]+/(?:dk_proj|rosa_games)/(?:dev-skill|game-skills)"),
        "发现个人绝对路径指向 dev-skill/game-skills，请统一使用 $DEV_SKILL_ROOT 避免多机漂移",
    ),
]

# 两级路由域意图信号（用于软加权，不阻断跨域复合查询）
DOMAIN_HINTS: dict[str, tuple[str, ...]] = {
    "10-dev": (
        "unity", "团结", "tuanjie", "pixi", "pixijs", "typescript", "vite", "shader",
        "drawcall", "ik", "纸娃娃", "抠图", "生图", "音效", "导出微信", "taptap黑屏",
        "编译", "单测", "白盒原型", "数值公式", "冷暖分层", "colab", "minimax-h3",
    ),
    "20-ops": (
        "埋点", "留存", "次留", "7留", "ltv", "关卡漏斗", "流失", "game-analysis",
        "活服", "活动日历", "热更配置", "签到", "通行证", "赛季", "a/b实验", "灰度放量",
        "回滚", "ecpm", "畅玩权益", "激励点位", "混变", "礼包定价", "游戏圈", "差评",
        "社区运营", "devlog", "裂变", "分享卡", "侧边栏复访",
        "数据驱动", "运营方案", "运营优化", "运营迭代", "顶级运营", "运营健康分卡", "分层运营",
    ),
    "30-pub": (
        "买量", "投放", "cpi", "roas", "吸量测试", "买量素材", "短剧脚本", "3秒钩子",
        "素材衰减", "可玩广告", "playable", "mraid", "巨量", "腾讯广告", "千川", "止损",
        "aso", "商店页", "五图", "预约转正", "发行人计划", "星图", "达人矩阵", "提审",
        "敬请期待", "软著", "出软著", "软著材料", "软著源程序", "软著设计说明书", "软著申请信息", "软件著作权", "cpcc",
        "版号", "前置备案", "隐私合规", "gdpr",
        "运营素材", "推广图", "通用素材封面", "推广视频", "实机画面", "分享图片",
        "发行归因", "全渠道归因", "口令码归因", "反向染色", "创意基因", "经分回流", "blended roas", "cps", "矩阵互推",
    ),
}

DOMAIN_KPI_TEMPLATES: dict[str, list[str]] = {
    "00-foundation": ["路由/规划一次命中率", "上下文冗余 Token 控制"],
    "10-dev": ["首次构建/编译通过率", "防坑清单漏检数", "实机或 MCP 验收缺陷数"],
    "20-ops": ["数据口径零编造合规率", "异常漏斗/指标归因命中率", "热更配置边界零事故率"],
    "30-pub": ["财务 Draft-Only / 合规护栏遵守率", "素材钩子差异化与实机一致度", "提审/软著一次通过率"],
}

# 角色化 Profile 配置（向后兼容旧 unity / pixi 别名）
PROFILE_ALIASES = {"unity": "dev-unity", "pixi": "dev-pixi"}
OPS_BRIDGE_IDS = {"game-balance-economy", "minigame-save-liveops"}
PUB_BRIDGE_IDS = {"game-research-ref", "vertex-media", "colab-gpu-studio"}
CORE_EXTRA_IDS = {"gameplay-feel-juice", "minigame-ui-ux", "vertex-media"}
PROFILE_RULE_DOMAINS: dict[str, set[str]] = {
    "full": {"core", "dev", "ops", "pub"},
    "core": {"core", "dev"},
    "dev-unity": {"core", "dev"},
    "dev-pixi": {"core", "dev"},
    "ops": {"core", "ops"},
    "pub": {"core", "pub"},
    "producer": {"core", "ops", "pub"},
}

README_BEGIN = "<!-- SKILLCTL:BEGIN -->"
README_END = "<!-- SKILLCTL:END -->"


def parse_frontmatter(md_text: str) -> tuple[dict[str, str], str]:
    lines = md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, md_text
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, md_text

    fm_lines = lines[1:end_idx]
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in (">-", ">", "|-", "|"):
            buf: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith("  ") or fm_lines[i].strip() == ""):
                buf.append(fm_lines[i].strip())
                i += 1
            data[key] = " ".join(p for p in buf if p).strip()
            continue
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        data[key] = val
        i += 1
    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def discover_rules() -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    if not RULES_DIR.exists():
        return rules
    for p in sorted(RULES_DIR.rglob("*.mdc")):
        rel = p.relative_to(RULES_DIR)
        rule_domain = rel.parts[0] if len(rel.parts) > 1 else "core"
        rules.append(
            {
                "name": p.name,
                "domain": rule_domain,
                "path": p,
                "rel_path": str(p.relative_to(ROOT)),
            }
        )
    return rules


def discover_skills() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not SKILLS_DIR.exists():
        return records
    for domain_dir in sorted(SKILLS_DIR.iterdir()):
        if not domain_dir.is_dir() or domain_dir.name.startswith("."):
            continue
        for layer_dir in sorted(domain_dir.iterdir()):
            if not layer_dir.is_dir() or layer_dir.name.startswith("."):
                continue
            for skill_dir in sorted(layer_dir.iterdir()):
                if not skill_dir.is_dir() or skill_dir.name.startswith("."):
                    continue
                skill_md = skill_dir / "SKILL.md"
                meta_file = skill_dir / "meta.json"
                evals_file = skill_dir / "evals.json"
                fm: dict[str, str] = {}
                md_text = ""
                if skill_md.exists():
                    md_text = skill_md.read_text(encoding="utf-8")
                    fm, _ = parse_frontmatter(md_text)
                meta: dict[str, Any] | None = None
                meta_err: str | None = None
                if meta_file.exists():
                    try:
                        meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    except Exception as exc:
                        meta_err = str(exc)
                evals: dict[str, Any] | None = None
                evals_err: str | None = None
                if evals_file.exists():
                    try:
                        evals = json.loads(evals_file.read_text(encoding="utf-8"))
                    except Exception as exc:
                        evals_err = str(exc)
                scripts = (
                    sorted(
                        p.name
                        for p in (skill_dir / "scripts").iterdir()
                        if p.is_file() and not p.name.startswith(".") and not p.name.endswith(".pyc")
                    )
                    if (skill_dir / "scripts").is_dir()
                    else []
                )
                references = (
                    sorted(
                        p.name
                        for p in (skill_dir / "references").iterdir()
                        if p.is_file() and p.suffix == ".md"
                    )
                    if (skill_dir / "references").is_dir()
                    else []
                )
                records.append(
                    {
                        "dir_name": skill_dir.name,
                        "domain_dir": domain_dir.name,
                        "layer_dir": layer_dir.name,
                        "path": skill_dir,
                        "rel_path": str(skill_dir.relative_to(ROOT)),
                        "skill_md": skill_md,
                        "md_text": md_text,
                        "md_lines": len(md_text.splitlines()) if md_text else 0,
                        "frontmatter": fm,
                        "meta_file": meta_file,
                        "meta": meta,
                        "meta_err": meta_err,
                        "evals_file": evals_file,
                        "evals": evals,
                        "evals_err": evals_err,
                        "scripts": scripts,
                        "references": references,
                    }
                )
    return records


def run_lint() -> tuple[list[str], list[str], list[dict[str, Any]]]:
    errors: list[str] = []
    warnings: list[str] = []
    skills = discover_skills()
    all_ids: set[str] = set()
    seen_ids: dict[str, str] = {}

    # 1. 扫描仓库敏感文件泄漏
    for p in ROOT.rglob("*"):
        if ".git" in p.parts:
            continue
        if p.is_file() and (p.name in SECRET_FILENAMES or p.name.endswith(".local") or p.name.endswith(".key")):
            errors.append(f"[SECRET] 仓库中发现禁止入库的敏感文件: {p.relative_to(ROOT)}")

    # 2. 扫描意外留在二级深度的孤立 Skill 目录
    if SKILLS_DIR.exists():
        for d in sorted(SKILLS_DIR.iterdir()):
            if not d.is_dir() or d.name.startswith("."):
                continue
            if d.name not in VALID_DOMAIN_LAYERS:
                errors.append(f"[skills/{d.name}] 非法一级域目录，合法域: {', '.join(VALID_DOMAINS)}")
                continue
            for sub in sorted(d.iterdir()):
                if not sub.is_dir() or sub.name.startswith("."):
                    continue
                if sub.name not in VALID_DOMAIN_LAYERS[d.name]:
                    errors.append(
                        f"[skills/{d.name}/{sub.name}] 非法二级层目录，{d.name} 合法层: {', '.join(VALID_DOMAIN_LAYERS[d.name])}"
                    )
                if (sub / "SKILL.md").exists():
                    errors.append(f"[skills/{d.name}/{sub.name}] 发现二级深度 SKILL.md，请归位至三级 <domain>/<layer>/<skill-id>/")

    # 3. 扫描 rules/**/*.mdc 漂移
    for rule in discover_rules():
        text = rule["path"].read_text(encoding="utf-8")
        for pat, msg in DRIFT_RULES:
            if pat.search(text):
                errors.append(f"[{rule['rel_path']}] 漂移告警: {msg}")

    # 4. 逐 Skill 静态校验
    for s in skills:
        rel = s["rel_path"]
        domain = s["domain_dir"]
        layer = s["layer_dir"]
        dname = s["dir_name"]

        if domain not in VALID_DOMAIN_LAYERS:
            errors.append(f"[{rel}] 非法域目录: {domain}")
        elif layer not in VALID_DOMAIN_LAYERS[domain]:
            errors.append(f"[{rel}] 非法层目录: {domain}/{layer}")

        if not re.match(r"^[a-z0-9][a-z0-9-]{1,62}$", dname):
            errors.append(f"[{rel}] 目录名不符合小写连字符规范: {dname}")

        if not s["skill_md"].exists():
            errors.append(f"[{rel}] 缺少 SKILL.md")
        else:
            if s["md_lines"] > 500:
                errors.append(f"[{rel}] SKILL.md 超过 500 行 ({s['md_lines']} 行)，请拆分到 references/")
            fm = s["frontmatter"]
            if not fm.get("name"):
                errors.append(f"[{rel}] SKILL.md 缺少 frontmatter name")
            elif fm["name"] != dname:
                errors.append(f"[{rel}] frontmatter name ({fm['name']}) 与目录名 ({dname}) 不一致")
            desc = fm.get("description", "")
            if not desc:
                errors.append(f"[{rel}] SKILL.md 缺少 frontmatter description")
            elif len(desc) > 1024:
                errors.append(f"[{rel}] description 超过 1024 字符 ({len(desc)})")

            for ref in re.findall(r"scripts/([A-Za-z0-9_.-]+\.(?:py|mjs|sh))", s["md_text"]):
                if f"/{dname}/scripts/{ref}" in s["md_text"] or "{SKILL_DIR}/scripts/" + ref in s["md_text"]:
                    if not (s["path"] / "scripts" / ref).exists():
                        errors.append(f"[{rel}] SKILL.md 引用了不存在的脚本: scripts/{ref}")

        if not s["meta_file"].exists():
            errors.append(f"[{rel}] 缺少 meta.json")
        elif s["meta_err"]:
            errors.append(f"[{rel}] meta.json JSON 解析失败: {s['meta_err']}")
        else:
            meta = s["meta"]
            sid = meta.get("id", "")
            if sid != dname:
                errors.append(f"[{rel}] meta.json id ({sid}) 与目录名 ({dname}) 不一致")
            if sid in seen_ids:
                errors.append(f"[{rel}] 重复的 skill id: {sid}（已在 {seen_ids[sid]} 定义）")
            else:
                seen_ids[sid] = rel
                all_ids.add(sid)

            if meta.get("domain") != domain:
                errors.append(f"[{rel}] meta.json domain ({meta.get('domain')}) 与目录域 ({domain}) 不一致")
            if meta.get("layer") != layer:
                errors.append(f"[{rel}] meta.json layer ({meta.get('layer')}) 与目录层 ({layer}) 不一致")
            if meta.get("kind") not in VALID_KINDS:
                errors.append(f"[{rel}] 非法 kind: {meta.get('kind')}")
            lc = meta.get("lifecycle")
            if lc not in VALID_LIFECYCLES:
                errors.append(f"[{rel}] 非法 lifecycle: {lc}")
            mat = meta.get("maturity")
            if mat not in VALID_MATURITIES:
                errors.append(f"[{rel}] 非法或缺失 maturity: {mat}（需为 seed / validated / battle-tested）")
            for role in meta.get("roles") or []:
                if role not in VALID_ROLES:
                    errors.append(f"[{rel}] 非法 role: {role}")
            if not re.match(r"^[0-9]+\.[0-9]+\.[0-9]+$", str(meta.get("version", ""))):
                errors.append(f"[{rel}] 非法 version: {meta.get('version')}")
            if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", str(meta.get("last_audited", ""))):
                errors.append(f"[{rel}] 非法 last_audited 日期: {meta.get('last_audited')}")
            kws = meta.get("keywords") or []
            if len(kws) < 2:
                errors.append(f"[{rel}] meta.json keywords 至少 2 个")
            for eng in meta.get("engines") or []:
                if eng not in VALID_ENGINES:
                    errors.append(f"[{rel}] 非法 engine: {eng}")
            for plat in meta.get("platforms") or []:
                if plat not in VALID_PLATFORMS:
                    errors.append(f"[{rel}] 非法 platform: {plat}")
            for bs in meta.get("benchmark_sources") or []:
                if not isinstance(bs, dict) or not bs.get("name") or not re.match(
                    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", str(bs.get("checked_at", ""))
                ):
                    errors.append(f"[{rel}] benchmark_sources 格式非法（需含 name 与 YYYY-MM-DD checked_at）")

            if domain == "99-archive":
                if lc != "deprecated":
                    errors.append(f"[{rel}] 99-archive 下必须为 lifecycle=deprecated")
                if meta.get("cursor_sync") is not False:
                    errors.append(f"[{rel}] 99-archive 下 cursor_sync 必须为 false")
            else:
                if lc == "deprecated" and meta.get("cursor_sync"):
                    errors.append(f"[{rel}] deprecated skill 不应 cursor_sync=true")
                if lc == "active":
                    for pat, msg in DRIFT_RULES:
                        if pat.search(s["md_text"]):
                            errors.append(f"[{rel}] 漂移告警: {msg}")

        if not s["evals_file"].exists():
            errors.append(f"[{rel}] 缺少 evals.json")
        elif s["evals_err"]:
            errors.append(f"[{rel}] evals.json JSON 解析失败: {s['evals_err']}")
        else:
            ev = s["evals"]
            if ev.get("skill_id") != dname:
                errors.append(f"[{rel}] evals.json skill_id ({ev.get('skill_id')}) 与目录名 ({dname}) 不一致")
            if len(ev.get("positive_prompts") or []) < 2:
                errors.append(f"[{rel}] evals.json positive_prompts 至少 2 条")
            if len(ev.get("negative_prompts") or []) < 1:
                errors.append(f"[{rel}] evals.json negative_prompts 至少 1 条")
            if len(ev.get("assertions") or []) < 1:
                errors.append(f"[{rel}] evals.json assertions 至少 1 条")

    # 5. 校验关系图悬空引用与内部 references/*.md
    for s in skills:
        meta = s["meta"]
        if not meta:
            continue
        rel = s["rel_path"]
        rels = meta.get("relations") or {}
        for field in ("depends_on", "related", "verify_with", "supersedes"):
            for target in rels.get(field) or []:
                if target not in all_ids:
                    errors.append(f"[{rel}] relations.{field} 引用了不存在的 skill: {target}")
        rep = rels.get("replaced_by")
        if rep and rep not in all_ids:
            errors.append(f"[{rel}] relations.replaced_by 引用了不存在的 skill: {rep}")

        if s["skill_md"].exists():
            md_text = s["md_text"]
            for ref_match in re.findall(r"\b(references/[A-Za-z0-9._-]+\.md)\b", md_text):
                if not (s["path"] / ref_match).exists():
                    errors.append(f"[{rel}] SKILL.md 引用了不存在的参考文档: {ref_match}")

    # 6. 防膨胀软提醒（全域上限放宽至 60，并检查单角色 Profile 预算 ≤ 30）
    synced_count = sum(
        1
        for s in skills
        if (s["meta"] or {}).get("lifecycle") == "active" and (s["meta"] or {}).get("cursor_sync")
    )
    if synced_count > 60:
        warnings.append(
            f"[context-budget] 全域活跃同步 Skill 已达 {synced_count} 个，请复查是否可合并下沉至 references/ 或切角色 Profile"
        )
    for prof in ("dev-unity", "dev-pixi", "ops", "pub"):
        p_count = sum(1 for s in skills if skill_matches_profile(s, prof))
        if p_count > 30:
            warnings.append(f"[profile-budget] Profile `{prof}` 挂载数达 {p_count}（建议 ≤ 30）")

    return errors, warnings, skills


def build_registry(skills: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if skills is None:
        skills = discover_skills()
    domains_tree: dict[str, dict[str, list[str]]] = {
        dom: {lyr: [] for lyr in lyrs} for dom, lyrs in VALID_DOMAIN_LAYERS.items()
    }
    by_domain_counts: dict[str, int] = {dom: 0 for dom in VALID_DOMAINS}
    by_maturity_counts: dict[str, int] = {m: 0 for m in ("battle-tested", "validated", "seed")}
    entries: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []

    for s in skills:
        meta = s["meta"] or {}
        sid = meta.get("id", s["dir_name"])
        domain = meta.get("domain", s["domain_dir"])
        layer = meta.get("layer", s["layer_dir"])
        if domain in domains_tree and layer in domains_tree[domain]:
            domains_tree[domain][layer].append(sid)
        if meta.get("lifecycle") == "active":
            if domain in by_domain_counts:
                by_domain_counts[domain] += 1
            mat = meta.get("maturity", "seed")
            by_maturity_counts[mat] = by_maturity_counts.get(mat, 0) + 1
        elif domain == "99-archive":
            by_domain_counts[domain] += 1

        rels = meta.get("relations") or {}
        for field in ("depends_on", "related", "verify_with", "supersedes"):
            for target in rels.get(field) or []:
                edges.append({"from": sid, "type": field, "to": target})
        if rels.get("replaced_by"):
            edges.append({"from": sid, "type": "replaced_by", "to": rels["replaced_by"]})

        entries.append(
            {
                "id": sid,
                "domain": domain,
                "layer": layer,
                "category": meta.get("category", ""),
                "roles": meta.get("roles", ["any"]),
                "kind": meta.get("kind", ""),
                "lifecycle": meta.get("lifecycle", ""),
                "maturity": meta.get("maturity", "seed"),
                "version": meta.get("version", ""),
                "summary": meta.get("summary", ""),
                "description": s["frontmatter"].get("description", ""),
                "aliases": meta.get("aliases", []),
                "keywords": meta.get("keywords", []),
                "engines": meta.get("engines", []),
                "platforms": meta.get("platforms", []),
                "cursor_sync": bool(meta.get("cursor_sync", False)),
                "path": s["rel_path"],
                "md_lines": s["md_lines"],
                "scripts": s["scripts"],
                "references": s["references"],
                "relations": rels,
                "grounding": meta.get("grounding", {}),
                "shared_context_reads": meta.get("shared_context_reads", []),
                "benchmark_sources": meta.get("benchmark_sources", []),
                "last_audited": meta.get("last_audited", ""),
            }
        )

    rules_list = discover_rules()
    rules_by_domain: dict[str, list[str]] = {}
    for r in rules_list:
        rules_by_domain.setdefault(r["domain"], []).append(r["rel_path"])

    active_count = sum(1 for e in entries if e["lifecycle"] == "active")
    sync_count = sum(1 for e in entries if e["lifecycle"] == "active" and e["cursor_sync"])
    registry = {
        "schema_version": "2.0.0",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stats": {
            "total_skills": len(entries),
            "active_skills": active_count,
            "cursor_synced_skills": sync_count,
            "archived_skills": sum(1 for e in entries if e["lifecycle"] == "deprecated"),
            "global_rules": len(rules_list),
            "relation_edges": len(edges),
            "by_domain": by_domain_counts,
            "by_maturity": by_maturity_counts,
        },
        "domains": domains_tree,
        "rules": rules_by_domain,
        "skills": entries,
        "edges": edges,
    }
    REGISTRY_PATH.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return registry


def detect_project_engine(project_path: str | None) -> str | None:
    if not project_path:
        return None
    p = Path(project_path).expanduser().resolve()
    if not p.exists():
        return None
    if (p / "ProjectSettings" / "ProjectVersion.txt").exists():
        return "unity-tuanjie"
    pkg = p / "package.json"
    if pkg.exists():
        text = pkg.read_text(encoding="utf-8", errors="ignore").lower()
        if "pixi.js" in text or "@pixi/" in text:
            return "pixijs-ts"
    if (p / "project.godot").exists():
        return "godot"
    return None


def detect_query_domains(query: str, explicit_domain: str | None = None) -> set[str]:
    if explicit_domain:
        mapping = {
            "foundation": "00-foundation",
            "00-foundation": "00-foundation",
            "dev": "10-dev",
            "10-dev": "10-dev",
            "ops": "20-ops",
            "20-ops": "20-ops",
            "pub": "30-pub",
            "publishing": "30-pub",
            "30-pub": "30-pub",
        }
        dom = mapping.get(explicit_domain.lower())
        return {dom} if dom else set()
    q_low = query.lower()
    hits: dict[str, int] = {}
    for dom, hints in DOMAIN_HINTS.items():
        cnt = sum(1 for h in hints if h in q_low)
        if cnt:
            hits[dom] = cnt
    if not hits:
        return set()
    max_cnt = max(hits.values())
    return {dom for dom, cnt in hits.items() if cnt == max_cnt}


def score_skill(
    query: str,
    entry: dict[str, Any],
    detected_engine: str | None,
    preferred_domains: set[str],
    explicit_domain: bool = False,
) -> tuple[float, list[str]]:
    if entry.get("lifecycle") != "active":
        return 0.0, []
    q_low = query.lower()
    q_compact = re.sub(r"\s+", "", q_low)
    score = 0.0
    reasons: list[str] = []

    sid = entry["id"]
    dom = entry.get("domain", "")

    # 显式指定域时，仅保留目标域与基座域（跨域复合查询不传 --domain 则保留软加权）
    if explicit_domain and preferred_domains and dom not in preferred_domains and dom != "00-foundation":
        return 0.0, []

    # 引擎互斥
    if detected_engine and sid in ENGINE_SKILL_IDS:
        engs = set(entry.get("engines") or [])
        if detected_engine not in engs:
            return 0.0, []
        score += 2.0
        reasons.append(f"engine_fingerprint:{detected_engine}")

    if sid in q_low:
        score += 10.0
        reasons.append(f"id:{sid}")

    for alias in entry.get("aliases") or []:
        if alias.lower() in q_low:
            score += 9.5
            reasons.append(f"alias:{alias}")

    kw_hits = 0
    for kw in entry.get("keywords") or []:
        kw_low = kw.lower().strip()
        kw_compact = re.sub(r"\s+", "", kw_low)
        if not kw_compact:
            continue
        if kw_low in q_low or kw_compact in q_compact:
            weight = 4.5 if len(kw_compact) >= 4 else 3.2
            score += weight
            kw_hits += 1
            reasons.append(f"kw:{kw}")

    tokens = set(re.findall(r"[a-z0-9_.-]{3,}|[\u4e00-\u9fff]{2,}", q_low))
    desc_blob = f"{entry.get('summary', '')} {entry.get('description', '')}".lower()
    token_hits = sum(1 for tok in tokens if tok in desc_blob)
    if token_hits:
        score += min(3.0, token_hits * 0.6)
        reasons.append(f"desc_hits:{token_hits}")

    # Tier-1 域软加权（仅在已有语义命中时生效，避免空召回）
    if score > 0 and preferred_domains and dom in preferred_domains:
        score += 1.2 if kw_hits else 0.5
        reasons.append(f"domain_tier:{dom}")

    return round(score, 2), reasons


def route_query(
    query: str,
    project_path: str | None = None,
    domain: str | None = None,
    top_k: int = 4,
) -> list[dict[str, Any]]:
    if not REGISTRY_PATH.exists():
        build_registry()
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    detected_engine = detect_project_engine(project_path)
    preferred_domains = detect_query_domains(query, explicit_domain=domain)
    scored: list[dict[str, Any]] = []
    for entry in reg["skills"]:
        sc, reasons = score_skill(
            query,
            entry,
            detected_engine,
            preferred_domains,
            explicit_domain=bool(domain),
        )
        if sc > 0:
            scored.append(
                {
                    "id": entry["id"],
                    "domain": entry["domain"],
                    "layer": entry["layer"],
                    "maturity": entry.get("maturity", "seed"),
                    "score": sc,
                    "reasons": reasons,
                    "summary": entry["summary"],
                    "path": entry["path"],
                }
            )
    scored.sort(key=lambda x: (-x["score"], x["domain"], x["layer"], x["id"]))
    out: list[dict[str, Any]] = []
    engine_picked = False
    for item in scored:
        if item["id"] in ENGINE_SKILL_IDS:
            if engine_picked:
                continue
            engine_picked = True
        out.append(item)
        if len(out) >= top_k:
            break
    return out


def run_test_routing() -> tuple[int, int, list[str]]:
    skills = discover_skills()
    build_registry(skills)
    passed = 0
    total = 0
    failures: list[str] = []

    for s in skills:
        meta = s["meta"] or {}
        if meta.get("lifecycle") != "active":
            continue
        ev = s["evals"] or {}
        sid = meta["id"]
        for p in ev.get("positive_prompts") or []:
            total += 1
            res = route_query(p, top_k=3)
            hit_ids = [r["id"] for r in res]
            if sid in hit_ids:
                passed += 1
            else:
                failures.append(f"[POS MISS] {sid} <- '{p}' | got={hit_ids}")
        for p in ev.get("negative_prompts") or []:
            total += 1
            res = route_query(p, top_k=1)
            top_id = res[0]["id"] if res else None
            if top_id != sid:
                passed += 1
            else:
                failures.append(f"[NEG HIT ] {sid} <- '{p}' | wrongly ranked #1")
    return passed, total, failures


def normalize_profile(profile: str) -> str:
    return PROFILE_ALIASES.get(profile, profile)


def skill_matches_profile(skill: dict[str, Any], profile: str) -> bool:
    profile = normalize_profile(profile)
    meta = skill["meta"] or {}
    if meta.get("lifecycle") != "active" or not meta.get("cursor_sync"):
        return False
    domain = meta.get("domain", skill["domain_dir"])
    layer = meta.get("layer", skill["layer_dir"])
    sid = meta.get("id", skill["dir_name"])
    engines = set(meta.get("engines") or ["any"])

    if profile == "full":
        return True
    if domain == "00-foundation":
        return True
    if profile == "dev-unity":
        return domain == "10-dev" and ("any" in engines or "unity-tuanjie" in engines)
    if profile == "dev-pixi":
        return domain == "10-dev" and ("any" in engines or "pixijs-ts" in engines)
    if profile == "ops":
        return domain == "20-ops" or sid in OPS_BRIDGE_IDS
    if profile == "pub":
        return domain == "30-pub" or sid in PUB_BRIDGE_IDS
    if profile == "producer":
        return domain in ("20-ops", "30-pub") or (domain == "10-dev" and layer == "01-design")
    if profile == "core":
        return (domain == "10-dev" and layer in ("01-design", "05-qa")) or (
            domain == "30-pub" and layer == "04-compliance"
        ) or sid in CORE_EXTRA_IDS
    return True


def cmd_new(args: argparse.Namespace) -> int:
    parts = args.target.strip("/").split("/")
    if len(parts) != 3:
        print(
            "错误：参数格式应为 <domain>/<layer>/<skill-id>，例如 20-ops/01-analytics/game-telemetry-analytics",
            file=sys.stderr,
        )
        return 1
    domain, layer, sid = parts
    if domain not in VALID_DOMAIN_LAYERS or domain == "99-archive":
        print(
            f"错误：非法域 {domain}，可选: {', '.join(d for d in VALID_DOMAINS if d != '99-archive')}",
            file=sys.stderr,
        )
        return 1
    if layer not in VALID_DOMAIN_LAYERS[domain]:
        print(
            f"错误：{domain} 下非法层 {layer}，可选: {', '.join(VALID_DOMAIN_LAYERS[domain])}",
            file=sys.stderr,
        )
        return 1
    if not re.match(r"^[a-z0-9][a-z0-9-]{1,62}$", sid):
        print(f"错误：skill 名必须为小写字母/数字/连字符: {sid}", file=sys.stderr)
        return 1

    dest = SKILLS_DIR / domain / layer / sid
    if dest.exists():
        print(f"错误：目录已存在: {dest}", file=sys.stderr)
        return 1
    dest.mkdir(parents=True)
    today = date.today().isoformat()
    category = layer.split("-", 1)[1]
    summary = args.summary or f"{sid} 工作室专业技能"
    title = sid.replace("-", " ").title()
    desc = f"{summary}. Use when working on {sid} tasks."

    repls = {
        "{{SKILL_ID}}": sid,
        "{{DOMAIN}}": domain,
        "{{LAYER}}": layer,
        "{{CATEGORY}}": category,
        "{{SUMMARY}}": summary,
        "{{TITLE}}": title,
        "{{DESCRIPTION}}": desc,
        "{{DATE}}": today,
    }
    for fname in ("SKILL.md", "meta.json", "evals.json"):
        raw = (TEMPLATES_DIR / fname).read_text(encoding="utf-8")
        for k, v in repls.items():
            raw = raw.replace(k, v)
        if fname == "meta.json" and args.kind:
            raw = raw.replace('"studio_workflow"', f'"{args.kind}"')
        (dest / fname).write_text(raw, encoding="utf-8")
    print(f"已创建 Skill 骨架: {dest.relative_to(ROOT)}")
    print("下一步：完善 SKILL.md / meta.json / evals.json，然后运行 python3 scripts/skillctl.py doctor")
    return 0


RULE_DOMAIN_ORDER = ("core", "dev", "ops", "pub")
ANTIGRAVITY_RULE_BYTE_LIMIT = 24000
DEFAULT_SYNC_TARGETS = ("antigravity", "cursor")
ALL_SYNC_TARGETS = ("antigravity", "cursor", "claude")


def resolve_sync_targets(target: str) -> list[str]:
    t = (target or "default").strip().lower()
    if t == "codex":
        return ["codex"]
    if t == "default":
        return list(DEFAULT_SYNC_TARGETS)
    if t == "all":
        return list(ALL_SYNC_TARGETS)
    out: list[str] = []
    for part in t.split(","):
        p = part.strip()
        if p in ALL_SYNC_TARGETS and p not in out:
            out.append(p)
    return out or list(DEFAULT_SYNC_TARGETS)


def is_managed_repo_symlink(link: Path) -> bool:
    if not link.is_symlink():
        return False
    raw_target = os.readlink(link)
    try:
        resolved = str(link.resolve())
    except Exception:
        resolved = raw_target
    root_str = str(ROOT)
    if resolved.startswith(root_str) or raw_target.startswith(root_str):
        return True
    # 兼容历史 dev-skill 仓库迁入 game-skills 后遗留的旧软链或死链
    if re.search(r"(?:^|/)(?:dev-skill|game-skills)/(?:skills|rules)/", raw_target):
        return True
    return False


def sync_symlink_target(
    target_name: str,
    target_dir: Path,
    active_sync: list[dict[str, Any]],
    deselected: list[dict[str, Any]],
    profile: str,
    apply: bool,
    include_rules: bool,
) -> None:
    skills_dest = target_dir / "skills"
    rules_dest = target_dir / "rules"
    secret_store = Path.home() / ".config" / "dk-skills"
    backup_dir = target_dir / f".backup-before-game-skills-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    print(f"\n[{target_name}] 目录: {target_dir} | 待同步 Skill: {len(active_sync)} 个")
    if apply:
        skills_dest.mkdir(parents=True, exist_ok=True)

    for s in active_sync:
        sid = s["dir_name"]
        src = s["path"].resolve()
        dst = skills_dest / sid

        if dst.exists() and not dst.is_symlink():
            for sec_name in ("api_key.local",):
                sec_file = dst / sec_name
                if sec_file.exists():
                    target_sec = secret_store / sid / sec_name
                    print(f"  [SECRET MIGRATE] {sec_file} -> {target_sec}")
                    if apply:
                        target_sec.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(sec_file, target_sec)
                        os.chmod(target_sec, 0o600)

        if dst.is_symlink():
            if dst.exists() and dst.resolve() == src:
                print(f"  [OK  ] {sid} -> {src.relative_to(ROOT)}")
                continue
            old_target = os.readlink(dst)
            print(f"  [RELINK] {sid}: {old_target} -> {src}")
            if apply:
                dst.unlink()
                dst.symlink_to(src)
        elif dst.exists():
            print(f"  [BACKUP+LINK] {sid}: 原目录备份至 {backup_dir.name}/skills/{sid}，建软链 -> {src}")
            if apply:
                btarget = backup_dir / "skills" / sid
                btarget.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(btarget))
                dst.symlink_to(src)
        else:
            print(f"  [LINK] {sid} -> {src}")
            if apply:
                dst.symlink_to(src)

    # 清理不再选中、已归档或旧仓库（dev-skill）更名遗留的软链
    active_ids = {s["dir_name"] for s in active_sync}
    deselected_map = {s["dir_name"]: s for s in deselected}
    if skills_dest.exists():
        for existing in sorted(skills_dest.iterdir()):
            if existing.name in active_ids:
                continue
            if is_managed_repo_symlink(existing):
                meta = (deselected_map.get(existing.name) or {}).get("meta") or {}
                reason = "已归档" if meta.get("lifecycle") == "deprecated" else f"不在 profile={profile} 或已更名/旧仓迁移"
                print(f"  [UNLINK] 移除软链 {existing.name} ({reason})")
                if apply:
                    existing.unlink()

    if include_rules and target_name == "cursor":
        allowed_rule_domains = PROFILE_RULE_DOMAINS.get(profile, {"core", "dev", "ops", "pub"})
        matched_rules = [r for r in discover_rules() if r["domain"] in allowed_rule_domains]
        print(f"[{target_name}] 待同步 Rules: {len(matched_rules)} 条（域: {sorted(allowed_rule_domains)}）")
        if apply:
            rules_dest.mkdir(parents=True, exist_ok=True)
        matched_names = {r["name"] for r in matched_rules}
        for rule in matched_rules:
            src = rule["path"].resolve()
            dst = rules_dest / rule["name"]
            if dst.is_symlink() and dst.exists() and dst.resolve() == src:
                print(f"  [RULE OK] {rule['rel_path']}")
            elif dst.exists() or dst.is_symlink():
                old_target = os.readlink(dst) if dst.is_symlink() else str(dst)
                print(f"  [RULE RELINK] {rule['rel_path']}: {old_target} -> {src}")
                if apply:
                    if dst.is_symlink():
                        dst.unlink()
                    else:
                        btarget = backup_dir / "rules" / rule["name"]
                        btarget.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(dst), str(btarget))
                    dst.symlink_to(src)
            else:
                print(f"  [RULE LINK] {rule['rel_path']} -> {src}")
                if apply:
                    dst.symlink_to(src)
        if rules_dest.exists():
            for existing in sorted(rules_dest.glob("*.mdc")):
                if existing.name not in matched_names and is_managed_repo_symlink(existing):
                    print(f"  [RULE UNLINK] {existing.name} (不在 profile={profile} 中或旧仓遗留)")
                    if apply:
                        existing.unlink()


def render_antigravity_agents_md(matched_rules: list[dict[str, Any]]) -> str:
    domain_rank = {d: i for i, d in enumerate(RULE_DOMAIN_ORDER)}
    # 生图策略必须在 Antigravity 的读取上限内，先于较长的开发规则。
    ordered = sorted(matched_rules, key=lambda r: (
        domain_rank.get(r["domain"], 99),
        r["path"].name != "vertex-image-proxy.mdc",
        r["name"],
    ))
    header = (
        f"# Game Skills 全局研运发规则（来源：{ROOT}）\n\n"
        f"本规则集同步自本地统一技能仓 `$DEV_SKILL_ROOT = {ROOT}`。"
        f"文中若提及 `~/.cursor/skills/<name>`，在 Antigravity IDE 中对应已挂载的同名技能"
        f"（源码位于 `{ROOT}/skills/`）。"
        f"若本页被截断，请在执行任务前读取 `{ROOT}/rules/` 下的 core 和对应业务域原文。"
    )
    sections = [header]
    for r in ordered:
        raw = r["path"].read_text(encoding="utf-8")
        _, body = parse_frontmatter(raw)
        cleaned = body.strip()
        if cleaned:
            sections.append(cleaned)
    return "\n\n---\n\n".join(sections) + "\n"


def _find_node_and_cloudbase_mcp() -> tuple[str, str] | None:
    """动态探测本机 Node 与 @cloudbase/cloudbase-mcp 入口，避免硬编码用户路径。"""
    candidates: list[Path] = []
    which_node = shutil.which("node")
    if which_node:
        candidates.append(Path(which_node).resolve())
    nvm_dir = Path.home() / ".nvm" / "versions" / "node"
    if nvm_dir.is_dir():
        for ver_dir in sorted(nvm_dir.iterdir(), reverse=True):
            nb = ver_dir / "bin" / "node"
            if nb.is_file():
                candidates.append(nb)
    for fallback in (Path("/opt/homebrew/bin/node"), Path("/usr/local/bin/node")):
        if fallback.is_file():
            candidates.append(fallback)

    seen: set[Path] = set()
    for node_bin in candidates:
        if node_bin in seen:
            continue
        seen.add(node_bin)
        cli = node_bin.parent.parent / "lib" / "node_modules" / "@cloudbase" / "cloudbase-mcp" / "dist" / "cli.cjs"
        if cli.is_file():
            return str(node_bin), str(cli)
    return None


def _global_antigravity_mcp_names() -> set[str]:
    global_cfg = Path.home() / ".gemini" / "config" / "mcp_config.json"
    if not global_cfg.is_file():
        return set()
    try:
        raw = global_cfg.read_text(encoding="utf-8").strip()
        if not raw:
            return set()
        data = json.loads(raw)
        servers = data.get("mcpServers") if isinstance(data, dict) else None
        if isinstance(servers, dict):
            return {str(k) for k in servers.keys()}
    except Exception:
        pass
    return set()


def render_antigravity_mcp_json(active_sync: list[dict[str, Any]]) -> str | None:
    """按当前 Profile 动态生成插件 mcp_config.json（自动避让全局 mcp_config.json 同名项防冲突）。"""
    active_ids = {s["dir_name"] for s in active_sync}
    global_names = _global_antigravity_mcp_names()
    servers: dict[str, Any] = {}

    if "unity-tuanjie" in active_ids and "unityMCP" not in global_names:
        servers["unityMCP"] = {
            "url": "http://127.0.0.1:8080/mcp",
        }

    if "minigame-save-liveops" in active_ids and "cloudbase" not in global_names:
        found = _find_node_and_cloudbase_mcp()
        if found:
            node_bin, cli_path = found
            node_dir = str(Path(node_bin).parent)
            servers["cloudbase"] = {
                "command": node_bin,
                "args": [cli_path],
                "env": {
                    "INTEGRATION_IDE": "antigravity",
                    "PATH": f"{node_dir}:/usr/bin:/bin:/usr/sbin:/sbin",
                },
            }

    if not servers:
        return None
    return json.dumps({"mcpServers": servers}, ensure_ascii=False, indent=2) + "\n"


def render_antigravity_hooks_json() -> str:
    hook_script = (ROOT / "scripts" / "antigravity_sync_hook.py").resolve()
    cmd = f'python3 "{hook_script}"'
    payload = {
        "game-skills-sync-guard": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": cmd,
                    "timeout": 10,
                }
            ],
            "Stop": [
                {
                    "type": "command",
                    "command": cmd,
                    "timeout": 10,
                }
            ],
        }
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def build_cursor_mcp_servers(active_sync: list[dict[str, Any]]) -> dict[str, Any]:
    """按当前 Profile 生成 Cursor 托管 MCP 服务器配置（动态探测本机 node 与 cloudbase-mcp）。"""
    active_ids = {s["dir_name"] for s in active_sync}
    servers: dict[str, Any] = {}

    if "unity-tuanjie" in active_ids:
        servers["unityMCP"] = {
            "url": "http://127.0.0.1:8080/mcp",
            "type": "http",
        }

    if "minigame-save-liveops" in active_ids:
        found = _find_node_and_cloudbase_mcp()
        if found:
            node_bin, cli_path = found
            node_dir = str(Path(node_bin).parent)
            servers["cloudbase"] = {
                "command": node_bin,
                "args": [cli_path],
                "env": {
                    "INTEGRATION_IDE": "cursor",
                    "PATH": f"{node_dir}:/usr/bin:/bin:/usr/sbin:/sbin",
                },
            }

    return servers


def merge_cursor_mcp_json(
    mcp_path: Path, active_sync: list[dict[str, Any]]
) -> tuple[str | None, list[str], bool]:
    """合并托管 MCP 到 ~/.cursor/mcp.json，保留用户自定义 MCP 项不丢失。"""
    managed = build_cursor_mcp_servers(active_sync)
    if not managed:
        return None, [], False

    existing_raw = mcp_path.read_text(encoding="utf-8") if mcp_path.exists() else ""
    existing_data: dict[str, Any] = {}
    if existing_raw.strip():
        try:
            parsed = json.loads(existing_raw)
            if isinstance(parsed, dict):
                existing_data = parsed
        except Exception:
            existing_data = {}

    merged = dict(existing_data)
    servers = dict(merged.get("mcpServers") or {}) if isinstance(merged.get("mcpServers"), dict) else {}
    for name, cfg in managed.items():
        servers[name] = cfg
    merged["mcpServers"] = servers
    rendered = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    changed = (not mcp_path.exists()) or (existing_raw != rendered)
    return rendered, sorted(managed.keys()), changed


def sync_cursor_mcp_json(
    cursor_dir: Path, active_sync: list[dict[str, Any]], apply: bool
) -> None:
    mcp_path = cursor_dir / "mcp.json"
    rendered, names, changed = merge_cursor_mcp_json(mcp_path, active_sync)
    if rendered is None:
        return
    if not changed:
        print(f"  [MCP OK] mcp.json 已最新 ({', '.join(names)})")
        return
    action = "UPDATE" if mcp_path.exists() else "CREATE"
    print(f"  [MCP {action}] 合并写入 {mcp_path} ({', '.join(names)})")
    if apply:
        mcp_path.parent.mkdir(parents=True, exist_ok=True)
        mcp_path.write_text(rendered, encoding="utf-8")


def merge_cursor_hooks_json(hooks_path: Path) -> tuple[str, bool]:
    """按 Cursor Hooks v1 规范合并 sessionStart 自动同步钩子，保留其他用户 hooks。"""
    hook_script = (ROOT / "scripts" / "cursor_sync_hook.py").resolve()
    desired_entry = {
        "command": f'python3 "{hook_script}"',
        "timeout": 10,
    }

    existing_raw = hooks_path.read_text(encoding="utf-8") if hooks_path.exists() else ""
    existing_data: dict[str, Any] = {}
    if existing_raw.strip():
        try:
            parsed = json.loads(existing_raw)
            if isinstance(parsed, dict):
                existing_data = parsed
        except Exception:
            existing_data = {}

    merged = dict(existing_data)
    merged["version"] = 1
    hooks_map = dict(merged.get("hooks") or {}) if isinstance(merged.get("hooks"), dict) else {}
    raw_list = hooks_map.get("sessionStart")
    session_hooks: list[Any] = list(raw_list) if isinstance(raw_list, list) else []

    filtered: list[Any] = []
    for item in session_hooks:
        if isinstance(item, dict) and "cursor_sync_hook.py" in str(item.get("command", "")):
            continue
        filtered.append(item)
    filtered.append(desired_entry)
    hooks_map["sessionStart"] = filtered
    merged["hooks"] = hooks_map

    rendered = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    changed = (not hooks_path.exists()) or (existing_raw != rendered)
    return rendered, changed


def sync_cursor_hooks_json(cursor_dir: Path, apply: bool) -> None:
    hooks_path = cursor_dir / "hooks.json"
    rendered, changed = merge_cursor_hooks_json(hooks_path)
    if not changed:
        print("  [HOOKS OK] hooks.json 已最新 (sessionStart -> cursor_sync_hook.py)")
        return
    action = "UPDATE" if hooks_path.exists() else "CREATE"
    print(f"  [HOOKS {action}] 合并写入 {hooks_path} (sessionStart -> cursor_sync_hook.py)")
    if apply:
        hooks_path.parent.mkdir(parents=True, exist_ok=True)
        hooks_path.write_text(rendered, encoding="utf-8")


def build_antigravity_manifest_text(manifest_path: Path) -> str:
    default_manifest = {
        "name": "game-skills",
        "displayName": "Game Skills",
        "version": "2.0.0",
        "description": f"游戏工作室全域 Agent Skill 操作系统（开发·运营·发行），同步自 {ROOT}，包含全部活跃技能与全局红线规则。",
        "suggestedPrompts": [
            "按 wechat-minigame-export 规范导出当前团结微信小游戏并上传 CDN",
            "按 game-qa-verification 自测门禁检查当前游戏工程",
            "路由并规划当前游戏迭代任务（studio-router + plan-and-review）",
        ],
    }
    if manifest_path.exists():
        try:
            existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            existing_manifest = {}
        merged = dict(default_manifest)
        if isinstance(existing_manifest, dict):
            merged.update(existing_manifest)
        merged["name"] = "game-skills"
        if "dev-skill" in str(merged.get("description", "")):
            merged["description"] = default_manifest["description"]
        return json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    return json.dumps(default_manifest, ensure_ascii=False, indent=2) + "\n"


def sync_antigravity_plugin(
    plugin_dir: Path,
    active_sync: list[dict[str, Any]],
    deselected: list[dict[str, Any]],
    profile: str,
    apply: bool,
    include_rules: bool,
) -> None:
    print(f"\n[antigravity] 插件目录: {plugin_dir} | Profile: {profile}")
    manifest_path = plugin_dir / "plugin.json"
    manifest_text = build_antigravity_manifest_text(manifest_path)
    if manifest_path.exists():
        if manifest_path.read_text(encoding="utf-8") == manifest_text:
            print("  [MANIFEST OK] plugin.json 已最新")
        else:
            print(f"  [MANIFEST UPDATE] 更新 {manifest_path}")
            if apply:
                plugin_dir.mkdir(parents=True, exist_ok=True)
                manifest_path.write_text(manifest_text, encoding="utf-8")
    else:
        print(f"  [MANIFEST CREATE] 生成 {manifest_path}")
        if apply:
            plugin_dir.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text(manifest_text, encoding="utf-8")

    hooks_path = plugin_dir / "hooks.json"
    hooks_text = render_antigravity_hooks_json()
    if hooks_path.exists() and hooks_path.read_text(encoding="utf-8") == hooks_text:
        print("  [HOOKS OK] hooks.json 已最新")
    else:
        action = "UPDATE" if hooks_path.exists() else "CREATE"
        print(f"  [HOOKS {action}] 写入 {hooks_path}（自动检测同步差异并由 Agent 主动发起确认）")
        if apply:
            plugin_dir.mkdir(parents=True, exist_ok=True)
            hooks_path.write_text(hooks_text, encoding="utf-8")

    mcp_path = plugin_dir / "mcp_config.json"
    mcp_text = render_antigravity_mcp_json(active_sync)
    if mcp_text is None:
        if mcp_path.exists():
            print(f"  [MCP REMOVE] 当前 profile/全局配置无需插件级 mcp_config.json，移除 {mcp_path}")
            if apply:
                mcp_path.unlink()
    elif mcp_path.exists() and mcp_path.read_text(encoding="utf-8") == mcp_text:
        server_names = sorted(json.loads(mcp_text)["mcpServers"].keys())
        print(f"  [MCP OK] mcp_config.json 已最新 ({', '.join(server_names)})")
    else:
        action = "UPDATE" if mcp_path.exists() else "CREATE"
        server_names = sorted(json.loads(mcp_text)["mcpServers"].keys())
        print(f"  [MCP {action}] 写入 {mcp_path} ({', '.join(server_names)})")
        if apply:
            plugin_dir.mkdir(parents=True, exist_ok=True)
            mcp_path.write_text(mcp_text, encoding="utf-8")

    sync_symlink_target(
        "antigravity-skills",
        plugin_dir,
        active_sync,
        deselected,
        profile,
        apply,
        include_rules=False,
    )

    if include_rules:
        allowed_rule_domains = PROFILE_RULE_DOMAINS.get(profile, {"core", "dev", "ops", "pub"})
        matched_rules = [r for r in discover_rules() if r["domain"] in allowed_rule_domains]
        agents_md_path = plugin_dir / "rules" / "AGENTS.md"
        rendered = render_antigravity_agents_md(matched_rules)
        byte_len = len(rendered.encode("utf-8"))
        print(
            f"[antigravity] 待同步 Rules: {len(matched_rules)} 条（域: {sorted(allowed_rule_domains)}）"
            f" -> {agents_md_path} ({byte_len}/{ANTIGRAVITY_RULE_BYTE_LIMIT} bytes)"
        )
        if byte_len > ANTIGRAVITY_RULE_BYTE_LIMIT:
            print(
                f"  [WARN] AGENTS.md 超过 Antigravity 单文件上限 {ANTIGRAVITY_RULE_BYTE_LIMIT} bytes，将被截断！",
                file=sys.stderr,
            )
        if agents_md_path.exists() and agents_md_path.read_text(encoding="utf-8") == rendered:
            print("  [RULES OK] rules/AGENTS.md 已最新")
        else:
            action = "UPDATE" if agents_md_path.exists() else "CREATE"
            print(f"  [RULES {action}] 写入 {agents_md_path}")
            if apply:
                agents_md_path.parent.mkdir(parents=True, exist_ok=True)
                agents_md_path.write_text(rendered, encoding="utf-8")


def _collect_symlink_drift(
    target_dir: Path,
    active_sync: list[dict[str, Any]],
    profile: str,
    include_rules: bool,
    check_rules: bool,
) -> tuple[list[str], list[str]]:
    """返回 (展示变更列表, 哈希指纹项列表)。"""
    changes: list[str] = []
    fingerprints: list[str] = []
    skills_dest = target_dir / "skills"
    active_ids = {s["dir_name"] for s in active_sync}

    for s in active_sync:
        sid = s["dir_name"]
        src = s["path"].resolve()
        dst = skills_dest / sid
        if dst.is_symlink():
            if dst.exists() and dst.resolve() == src:
                continue
            changes.append(f"skill:RELINK {sid}")
            fingerprints.append(f"skill:RELINK:{sid}:{src}")
        elif dst.exists():
            changes.append(f"skill:BACKUP+LINK {sid}")
            fingerprints.append(f"skill:BACKUP+LINK:{sid}:{src}")
        else:
            changes.append(f"skill:LINK {sid}")
            fingerprints.append(f"skill:LINK:{sid}:{src}")

    if skills_dest.exists():
        for existing in sorted(skills_dest.iterdir()):
            if existing.name in active_ids:
                continue
            if is_managed_repo_symlink(existing):
                changes.append(f"skill:UNLINK {existing.name}")
                fingerprints.append(f"skill:UNLINK:{existing.name}")

    if include_rules and check_rules:
        rules_dest = target_dir / "rules"
        allowed_rule_domains = PROFILE_RULE_DOMAINS.get(profile, {"core", "dev", "ops", "pub"})
        matched_rules = [r for r in discover_rules() if r["domain"] in allowed_rule_domains]
        matched_names = {r["name"] for r in matched_rules}
        for rule in matched_rules:
            src = rule["path"].resolve()
            dst = rules_dest / rule["name"]
            if dst.is_symlink() and dst.exists() and dst.resolve() == src:
                continue
            action = "RELINK" if (dst.exists() or dst.is_symlink()) else "LINK"
            changes.append(f"rule:{action} {rule['name']}")
            fingerprints.append(f"rule:{action}:{rule['name']}:{src}")
        if rules_dest.exists():
            for existing in sorted(rules_dest.glob("*.mdc")):
                if existing.name not in matched_names and is_managed_repo_symlink(existing):
                    changes.append(f"rule:UNLINK {existing.name}")
                    fingerprints.append(f"rule:UNLINK:{existing.name}")

    return changes, fingerprints


def collect_sync_drift(
    profile: str = "full",
    target: str = "default",
    include_rules: bool = True,
    cursor_dir: str = "~/.cursor",
    claude_dir: str = "~/.claude",
    antigravity_plugin_dir: str = "~/.gemini/config/plugins/game-skills",
) -> dict[str, Any]:
    """轻量只读检测目标 IDE（默认 Antigravity + Cursor）是否存在未同步差异。"""
    profile = normalize_profile(profile)
    skills = discover_skills()
    active_sync = [s for s in skills if skill_matches_profile(s, profile)]
    targets = resolve_sync_targets(target)

    per_target: dict[str, list[str]] = {}
    all_fingerprints: list[str] = []

    for t in targets:
        if t == "antigravity":
            pdir = Path(antigravity_plugin_dir).expanduser().resolve()
            changes: list[str] = []
            fps: list[str] = []
            manifest_path = pdir / "plugin.json"
            manifest_text = build_antigravity_manifest_text(manifest_path)
            if not manifest_path.exists() or manifest_path.read_text(encoding="utf-8") != manifest_text:
                act = "UPDATE" if manifest_path.exists() else "CREATE"
                changes.append(f"manifest:{act} plugin.json")
                fps.append(f"antigravity:manifest:{hashlib.sha256(manifest_text.encode('utf-8')).hexdigest()[:8]}")

            hooks_path = pdir / "hooks.json"
            hooks_text = render_antigravity_hooks_json()
            if not hooks_path.exists() or hooks_path.read_text(encoding="utf-8") != hooks_text:
                act = "UPDATE" if hooks_path.exists() else "CREATE"
                changes.append(f"hooks:{act} hooks.json")
                fps.append(f"antigravity:hooks:{hashlib.sha256(hooks_text.encode('utf-8')).hexdigest()[:8]}")

            mcp_path = pdir / "mcp_config.json"
            mcp_text = render_antigravity_mcp_json(active_sync)
            if mcp_text is None:
                if mcp_path.exists():
                    changes.append("mcp:REMOVE mcp_config.json")
                    fps.append("antigravity:mcp:REMOVE")
            elif not mcp_path.exists() or mcp_path.read_text(encoding="utf-8") != mcp_text:
                act = "UPDATE" if mcp_path.exists() else "CREATE"
                changes.append(f"mcp:{act} mcp_config.json")
                fps.append(f"antigravity:mcp:{hashlib.sha256(mcp_text.encode('utf-8')).hexdigest()[:8]}")

            s_changes, s_fps = _collect_symlink_drift(
                pdir, active_sync, profile, include_rules=False, check_rules=False
            )
            changes.extend(s_changes)
            fps.extend(f"antigravity:{fp}" for fp in s_fps)

            if include_rules:
                allowed_rule_domains = PROFILE_RULE_DOMAINS.get(profile, {"core", "dev", "ops", "pub"})
                matched_rules = [r for r in discover_rules() if r["domain"] in allowed_rule_domains]
                agents_md_path = pdir / "rules" / "AGENTS.md"
                rendered = render_antigravity_agents_md(matched_rules)
                if not agents_md_path.exists() or agents_md_path.read_text(encoding="utf-8") != rendered:
                    act = "UPDATE" if agents_md_path.exists() else "CREATE"
                    changes.append(f"rules:{act} AGENTS.md")
                    fps.append(f"antigravity:rules:{hashlib.sha256(rendered.encode('utf-8')).hexdigest()[:12]}")

            if changes:
                per_target["antigravity"] = changes
                all_fingerprints.extend(fps)

        elif t == "cursor":
            cdir = Path(cursor_dir).expanduser().resolve()
            if cdir.exists():
                changes, fps = _collect_symlink_drift(
                    cdir, active_sync, profile, include_rules=include_rules, check_rules=True
                )
                mcp_path = cdir / "mcp.json"
                mcp_rendered, _, mcp_changed = merge_cursor_mcp_json(mcp_path, active_sync)
                if mcp_rendered is not None and mcp_changed:
                    act = "UPDATE" if mcp_path.exists() else "CREATE"
                    changes.append(f"mcp:{act} mcp.json")
                    fps.append(f"mcp:{hashlib.sha256(mcp_rendered.encode('utf-8')).hexdigest()[:8]}")
                hooks_path = cdir / "hooks.json"
                hooks_rendered, hooks_changed = merge_cursor_hooks_json(hooks_path)
                if hooks_changed:
                    act = "UPDATE" if hooks_path.exists() else "CREATE"
                    changes.append(f"hooks:{act} hooks.json")
                    fps.append(f"hooks:{hashlib.sha256(hooks_rendered.encode('utf-8')).hexdigest()[:8]}")
                if changes:
                    per_target["cursor"] = changes
                    all_fingerprints.extend(f"cursor:{fp}" for fp in fps)

        elif t == "codex":
            import codex_sync
            changes = codex_sync.sync()
            if changes:
                per_target[t] = changes
                all_fingerprints.extend(changes)

        elif t == "claude":
            cldir = Path(claude_dir).expanduser().resolve()
            if cldir.exists():
                changes, fps = _collect_symlink_drift(
                    cldir, active_sync, profile, include_rules=False, check_rules=False
                )
                if changes:
                    per_target["claude"] = changes
                    all_fingerprints.extend(f"claude:{fp}" for fp in fps)

    total = sum(len(v) for v in per_target.values())
    drift_hash = (
        hashlib.sha256("\n".join(sorted(all_fingerprints)).encode("utf-8")).hexdigest()[:16]
        if total
        else ""
    )
    return {
        "has_drift": total > 0,
        "drift_hash": drift_hash,
        "total_changes": total,
        "profile": profile,
        "repo_root": str(ROOT),
        "targets": per_target,
    }


def cmd_check_sync(args: argparse.Namespace) -> int:
    status = collect_sync_drift(
        profile=args.profile,
        target=args.target,
        include_rules=args.include_rules,
        cursor_dir=args.cursor_dir,
        claude_dir=args.claude_dir,
        antigravity_plugin_dir=args.antigravity_plugin_dir,
    )
    if args.json:
        print(json.dumps(status, ensure_ascii=False, indent=2))
    elif not status["has_drift"]:
        print(f"SYNC OK: 所有目标端（{args.target} / profile={status['profile']}）均已同步，0 待变更。")
    else:
        print(f"SYNC DRIFT: 检测到 {status['total_changes']} 项待同步变更（hash={status['drift_hash']}）：")
        for tgt, items in status["targets"].items():
            print(f"  [{tgt}] ({len(items)}):")
            for it in items:
                print(f"    - {it}")
    return 2 if status["has_drift"] else 0


def sync_antigravity_skills_json(
    config_path: Path,
    active_sync: list[dict[str, Any]],
    profile: str,
    apply: bool,
) -> None:
    """可选：按 Antigravity 官方 skills.json 规范写入 entries: [{path, include_only?}]。"""
    print(f"\n[antigravity-json] 配置文件: {config_path} | Profile: {profile}")
    # 每个 entry.path 向下扫描一层目录：整层命中直接写 {path}，部分命中写 {path, include_only}
    all_skills = discover_skills()
    by_layer: dict[Path, list[dict[str, Any]]] = {}
    for s in all_skills:
        if (s["meta"] or {}).get("lifecycle") == "active":
            by_layer.setdefault(s["path"].parent.resolve(), []).append(s)

    selected_set = {s["path"].resolve() for s in active_sync}
    mount_entries: list[dict[str, Any]] = []
    for layer_path in sorted(by_layer.keys()):
        layer_skill_paths = {s["path"].resolve() for s in by_layer[layer_path]}
        matched = sorted(layer_skill_paths & selected_set)
        if not matched:
            continue
        if layer_skill_paths.issubset(selected_set):
            mount_entries.append({"path": str(layer_path)})
        else:
            mount_entries.append({
                "path": str(layer_path),
                "include_only": [sp.name for sp in matched],
            })

    existing_data: dict[str, Any] = {}
    if config_path.exists():
        try:
            parsed = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                existing_data = parsed
        except Exception:
            existing_data = {}

    def is_managed_path(p: str) -> bool:
        if p.startswith(str(ROOT)):
            return True
        norm = p.replace("\\", "/")
        return bool(re.search(r"(?:^|/)(?:dev-skill|game-skills)/skills(?:/|$)", norm))

    preserved_entries: list[dict[str, Any]] = []
    raw_entries = existing_data.get("entries")
    if isinstance(raw_entries, list):
        for item in raw_entries:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                if not is_managed_path(item["path"]):
                    preserved_entries.append(item)

    merged_entries = preserved_entries + mount_entries
    print(f"  保留外部 entries: {len(preserved_entries)} 条 | 写入 game-skills entries: {len(mount_entries)} 条")
    for entry in mount_entries:
        inc = entry.get("include_only")
        suffix = f" (include_only={inc})" if inc else ""
        print(f"    + {entry['path']}{suffix}")

    if apply:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        if config_path.exists():
            bak = config_path.with_suffix(f".bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json")
            shutil.copy2(config_path, bak)
            print(f"  [BACKUP] 原配置已备份至 {bak}")
        # 移除旧版非标准键，仅保留标准 entries（以及 inherits 等官方字段）
        for legacy_key in ("paths", "skillsPaths", "skillDirs"):
            existing_data.pop(legacy_key, None)
        existing_data["entries"] = merged_entries
        config_path.write_text(json.dumps(existing_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  [WRITTEN] 已更新 {config_path}")


def apply_sync(
    *,
    profile: str = "full",
    target: str = "default",
    apply: bool = False,
    include_rules: bool = True,
    include_mcp: bool = True,
    include_hooks: bool = True,
    cursor_dir: str = "~/.cursor",
    claude_dir: str = "~/.claude",
    antigravity_plugin_dir: str = "~/.gemini/config/plugins/game-skills",
    antigravity_config: str | None = None,
) -> int:
    profile = normalize_profile(profile)
    skills = discover_skills()
    active_sync = [s for s in skills if skill_matches_profile(s, profile)]
    active_ids = {s["dir_name"] for s in active_sync}
    deselected = [s for s in skills if s["dir_name"] not in active_ids]
    targets = resolve_sync_targets(target)

    print(
        f"模式: {'APPLY（实际写入）' if apply else 'DRY-RUN（仅预览）'} | "
        f"Target: {target} ({','.join(targets)}) | Profile: {profile} | 匹配活跃 Skill: {len(active_sync)}"
    )

    for t in targets:
        if t == "cursor":
            cdir = Path(cursor_dir).expanduser().resolve()
            sync_symlink_target(
                "cursor",
                cdir,
                active_sync,
                deselected,
                profile,
                apply,
                include_rules,
            )
            if include_mcp:
                sync_cursor_mcp_json(cdir, active_sync, apply)
            if include_hooks:
                sync_cursor_hooks_json(cdir, apply)
        elif t == "codex":
            import codex_sync
            for change in codex_sync.sync(apply=apply):
                print(f"[codex] {change}")
        elif t == "claude":
            sync_symlink_target(
                "claude",
                Path(claude_dir).expanduser().resolve(),
                active_sync,
                deselected,
                profile,
                apply,
                include_rules=False,
            )
        elif t == "antigravity":
            if antigravity_config:
                sync_antigravity_skills_json(
                    Path(antigravity_config).expanduser().resolve(),
                    active_sync,
                    profile,
                    apply,
                )
            else:
                sync_antigravity_plugin(
                    Path(antigravity_plugin_dir).expanduser().resolve(),
                    active_sync,
                    deselected,
                    profile,
                    apply,
                    include_rules,
                )
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    return apply_sync(
        profile=args.profile,
        target=args.target,
        apply=args.apply,
        include_rules=args.include_rules,
        include_mcp=getattr(args, "include_mcp", True),
        include_hooks=getattr(args, "include_hooks", True),
        cursor_dir=args.cursor_dir,
        claude_dir=args.claude_dir,
        antigravity_plugin_dir=args.antigravity_plugin_dir,
        antigravity_config=args.antigravity_config,
    )


def render_readme_map(reg: dict[str, Any]) -> str:
    stats = reg["stats"]
    by_dom = stats["by_domain"]
    by_mat = stats["by_maturity"]
    skills_by_id = {s["id"]: s for s in reg["skills"]}

    lines = [
        f"> 以下统计与目录地图由 `python3 scripts/skillctl.py sync-readme` 自动编译自 `registry.json`（Schema `{reg['schema_version']}`）。",
        "",
        f"- **Skill 总数**：**{stats['total_skills']}**（活跃 **{stats['active_skills']}** / 归档 **{stats['archived_skills']}**）",
        f"- **域分布**：基座 `00-foundation` (**{by_dom.get('00-foundation', 0)}**) · "
        f"开发 `10-dev` (**{by_dom.get('10-dev', 0)}**) · "
        f"运营 `20-ops` (**{by_dom.get('20-ops', 0)}**) · "
        f"发行 `30-pub` (**{by_dom.get('30-pub', 0)}**) · "
        f"归档 `99-archive` (**{by_dom.get('99-archive', 0)}**)",
        f"- **成熟度分布（活跃）**：`battle-tested` (**{by_mat.get('battle-tested', 0)}**) · "
        f"`validated` (**{by_mat.get('validated', 0)}**) · "
        f"`seed` (**{by_mat.get('seed', 0)}**)",
        f"- **分域红线 Rules**：**{stats['global_rules']}** 条 | **知识关系边**：**{stats['relation_edges']}** 条",
        "",
        "```text",
        f"{ROOT.name}/",
        "├── rules/                                  # [L0] 分域全局红线（core / dev / ops / pub）",
        "├── skills/",
    ]
    doms = list(reg["domains"].items())
    for d_idx, (dom, layers) in enumerate(doms):
        d_branch = "└──" if d_idx == len(doms) - 1 else "├──"
        d_pad = "    " if d_idx == len(doms) - 1 else "│   "
        d_cnt = by_dom.get(dom, 0)
        lines.append(f"│   {d_branch} {dom}/{' ' * max(1, 22 - len(dom))}# {DOMAIN_LABELS.get(dom, '')} ({d_cnt})")
        lyr_items = list(layers.items())
        for l_idx, (lyr, sids) in enumerate(lyr_items):
            l_branch = "└──" if l_idx == len(lyr_items) - 1 else "├──"
            l_pad = "    " if l_idx == len(lyr_items) - 1 else "│   "
            lines.append(f"│   {d_pad}{l_branch} {lyr}/ ({len(sids)})")
            for s_idx, sid in enumerate(sids):
                s_branch = "└──" if s_idx == len(sids) - 1 else "├──"
                entry = skills_by_id[sid]
                mat_tag = {"battle-tested": "★", "validated": "●", "seed": "○"}.get(entry["maturity"], "○")
                summary = entry["summary"]
                if len(summary) > 46:
                    summary = summary[:45] + "…"
                lines.append(f"│   {d_pad}{l_pad}{s_branch} {sid:<30} [{mat_tag}] {summary}")
    lines.extend(
        [
            "├── schemas/                                # v2.0 meta.json / evals.json Schema",
            "├── templates/                              # Skill 脚手架 + 共享 00-game-context.md 模板",
            "├── scripts/skillctl.py                     # v2.0 统一治理 CLI（两级路由 + 多端同步）",
            "├── evolution/                              # backlog.json · changelog.md · industry-radar.json",
            "└── registry.json                           # 全仓编译索引与关系图",
            "```",
            "",
            "> 成熟度图例：`[★] battle-tested`（跨项目实证黄金基石）· `[●] validated`（单项目真机/线上验真）· `[○] seed`（吸收业界标杆新建，待实战验真晋升）",
        ]
    )
    return "\n".join(lines)


def cmd_sync_readme(_args: argparse.Namespace) -> int:
    reg = build_registry()
    if not README_PATH.exists():
        print("错误：未找到 README.md", file=sys.stderr)
        return 1
    text = README_PATH.read_text(encoding="utf-8")
    if README_BEGIN not in text or README_END not in text:
        print(f"错误：README.md 缺少标记 {README_BEGIN} / {README_END}", file=sys.stderr)
        return 1
    block = f"{README_BEGIN}\n{render_readme_map(reg)}\n{README_END}"
    new_text = re.sub(
        rf"{re.escape(README_BEGIN)}.*?{re.escape(README_END)}",
        lambda _m: block,
        text,
        flags=re.DOTALL,
    )
    README_PATH.write_text(new_text, encoding="utf-8")
    print(f"已同步更新 {README_PATH.relative_to(ROOT)}（活跃 Skill: {reg['stats']['active_skills']}）")
    return 0


def check_radar_status() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not RADAR_PATH.exists():
        return [], []
    data = json.loads(RADAR_PATH.read_text(encoding="utf-8"))
    today = date.today()
    all_items: list[dict[str, Any]] = []
    overdue: list[dict[str, Any]] = []
    for item in data.get("sources") or []:
        last_str = item.get("last_checked", "2000-01-01")
        cadence = int(item.get("cadence_days", 30))
        try:
            days_ago = (today - date.fromisoformat(last_str)).days
        except ValueError:
            days_ago = 999
        enriched = dict(item)
        enriched["days_ago"] = days_ago
        enriched["overdue"] = days_ago > cadence
        all_items.append(enriched)
        if enriched["overdue"]:
            overdue.append(enriched)
    return all_items, overdue


def cmd_radar(_args: argparse.Namespace) -> int:
    items, overdue = check_radar_status()
    if not items:
        print("未找到 evolution/industry-radar.json 或无追踪源。")
        return 0
    print(f"业界前沿雷达（共 {len(items)} 项，待巡检超期 {len(overdue)} 项）：\n")
    for it in items:
        flag = "OVERDUE" if it["overdue"] else "FRESH  "
        print(
            f"  [{flag}] ({it['domain']}) {it['id']}: {it['name']} "
            f"| 上次巡检 {it['last_checked']} ({it['days_ago']}d / 周期 {it['cadence_days']}d)"
        )
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    errors, warnings, skills = run_lint()
    reg = build_registry(skills)
    passed, total, routing_failures = run_test_routing()
    rate = (passed / total * 100.0) if total else 100.0

    # 检查 README 自动区块是否同步
    if README_PATH.exists():
        r_text = README_PATH.read_text(encoding="utf-8")
        if README_BEGIN in r_text and README_END in r_text:
            expected = f"{README_BEGIN}\n{render_readme_map(reg)}\n{README_END}"
            m = re.search(rf"{re.escape(README_BEGIN)}.*?{re.escape(README_END)}", r_text, flags=re.DOTALL)
            if not m or m.group(0) != expected:
                warnings.append("[readme-drift] README.md 技能地图与 registry.json 不一致，请运行 `skillctl.py sync-readme`")

    backlog_open: list[dict[str, Any]] = []
    if BACKLOG_PATH.exists():
        bl = json.loads(BACKLOG_PATH.read_text(encoding="utf-8"))
        backlog_open = [i for i in bl.get("items", []) if i.get("status") == "open"]

    radar_items, radar_overdue = check_radar_status()
    by_dom = reg["stats"]["by_domain"]
    by_mat = reg["stats"]["by_maturity"]

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / f"doctor-{date.today().isoformat()}.md"
    lines = [
        f"# {ROOT.name} v2.0 体检报告 ({datetime.now().strftime('%Y-%m-%d %H:%M')})",
        "",
        f"- Skill 总数：{reg['stats']['total_skills']}（活跃 {reg['stats']['active_skills']} / 归档 {reg['stats']['archived_skills']} / 同步 {reg['stats']['cursor_synced_skills']}）",
        f"- 域分布：基座 {by_dom.get('00-foundation', 0)} · 开发 {by_dom.get('10-dev', 0)} · 运营 {by_dom.get('20-ops', 0)} · 发行 {by_dom.get('30-pub', 0)}",
        f"- 成熟度分布：battle-tested {by_mat.get('battle-tested', 0)} · validated {by_mat.get('validated', 0)} · seed {by_mat.get('seed', 0)}",
        f"- 分域 Rules：{reg['stats']['global_rules']} 条 | 关系边：{reg['stats']['relation_edges']} 条",
        f"- Lint 错误：{len(errors)}，告警：{len(warnings)}",
        f"- 路由回归：{passed}/{total} ({rate:.1f}%)",
        f"- 业界雷达追踪：{len(radar_items)} 项（超期 {len(radar_overdue)} 项）",
        f"- 待演进需求（backlog open）：{len(backlog_open)} 项",
        "",
    ]
    if errors:
        lines.append("## Lint 错误")
        lines.extend(f"- {e}" for e in errors)
        lines.append("")
    if warnings:
        lines.append("## 告警")
        lines.extend(f"- {w}" for w in warnings)
        lines.append("")
    if routing_failures:
        lines.append("## 路由未命中项")
        lines.extend(f"- {f}" for f in routing_failures)
        lines.append("")
    if backlog_open:
        lines.append("## 演化待办")
        lines.extend(f"- [{i['priority']}] {i['id']} ({i['target_layer']}): {i['title']}" for i in backlog_open)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines))
    print(f"报告已写入: {report_path.relative_to(ROOT)}")
    ok = not errors and not routing_failures
    if ok and getattr(args, "sync", False):
        cmd_sync_readme(args)
        apply_sync(profile="full", target="default", apply=True, include_rules=True)
    return 0 if ok else 1


def cmd_eval_plan(args: argparse.Namespace) -> int:
    skills = discover_skills()
    target = next((s for s in skills if s["dir_name"] == args.skill_id), None)
    if not target:
        print(f"错误：未找到 skill `{args.skill_id}`", file=sys.stderr)
        return 1
    meta = target["meta"] or {}
    ev = target["evals"] or {}
    pos = ev.get("positive_prompts") or []
    neg = ev.get("negative_prompts") or []
    asserts = ev.get("assertions") or []
    domain = meta.get("domain", target["domain_dir"])
    kpis = ev.get("kpi_metrics") or DOMAIN_KPI_TEMPLATES.get(domain, [])

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"eval-{args.skill_id}-{date.today().isoformat()}.md"
    lines = [
        f"# With-Skill vs Baseline A/B 盲测评测卡：`{args.skill_id}`",
        "",
        f"- 日期：{date.today().isoformat()}",
        f"- 坐标：`{domain}/{meta.get('layer', target['layer_dir'])}` | 类型：`{meta.get('kind', '-')}` | 成熟度：`{meta.get('maturity', '-')}` | 版本：`{meta.get('version', '-')}`",
        f"- 路径：`{target['rel_path']}`",
        "",
        "## 1. 评测方法（双分支盲测）",
        "",
        "1. 对下方每个 Positive Prompt，分别起两个无历史上下文的干净子任务：",
        f"   - **Branch A（With-Skill）**：先阅读 `{target['rel_path']}/SKILL.md` 再执行。",
        "   - **Branch B（Baseline）**：不加载该 Skill，仅凭模型默认能力执行。",
        "2. 将两个分支产出匿名编号为输出 #1 / #2，按下方 Assertions 与域 KPI 逐条打分（PASS=1 / FAIL=0）。",
        "3. 记录耗时与工具调用轮数，汇总决定 Keep / Rewrite / Promote (`seed→validated→battle-tested`) / Retire。",
        "",
        "## 2. 测试 Prompts",
        "",
        "### 正例（应明显受益于本 Skill）",
    ]
    for i, p in enumerate(pos, 1):
        lines.append(f"{i}. `{p}`")
    lines.extend(["", "### 负例（不应被误触发）"])
    for i, p in enumerate(neg, 1):
        lines.append(f"{i}. `{p}`")
    lines.extend(["", "## 3. 客观断言（Assertions）", ""])
    for i, a in enumerate(asserts, 1):
        lines.append(f"- [ ] **A{i}**：{a}")
    lines.extend(
        [
            "",
            "## 4. A/B 对比评分表（含分域 KPI）",
            "",
            "| 维度 | Branch A (With-Skill) | Branch B (Baseline) | 差值 (A - B) |",
            "|---|---:|---:|---:|",
            f"| Assertions 通过率（共 {len(asserts)} 条） | / {len(asserts)} | / {len(asserts)} | |",
        ]
    )
    for kpi in kpis:
        lines.append(f"| [域 KPI] {kpi} | | | |")
    lines.extend(
        [
            "| 工具调用次数 / 轮数 | | | |",
            "| 完成耗时（秒） | | | |",
            "| 是否出现返工、越权或编造事实 | | | |",
            "",
            "## 5. 结论（Keep / Promote / Rewrite / Retire）",
            "",
            "- [ ] **Keep & Promote**：通过率显著领先，且经实战验证可晋升 `maturity`",
            "- [ ] **Rewrite**：差异不明显，需删除常识废话、补强反模式与确定性脚本",
            "- [ ] **Retire**：仅 `capability_uplift` 且 Baseline 已达 100%，归档至 `99-archive/00-deprecated/`",
            "",
        ]
    )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"已生成 A/B 评测卡: {out_path.relative_to(ROOT)}")
    print(f"包含 {len(pos)} 条正例、{len(neg)} 条负例、{len(asserts)} 条断言、{len(kpis)} 项域 KPI。")
    return 0


def cmd_capture(args: argparse.Namespace) -> int:
    target_layer = args.layer.strip("/")
    if "/" in target_layer:
        dom, lyr = target_layer.split("/", 1)
    else:
        dom = args.domain
        lyr = target_layer
    if not dom or dom not in VALID_DOMAIN_LAYERS or dom == "99-archive":
        print(
            f"错误：请提供合法 <domain>/<layer>（如 20-ops/01-analytics 或 10-dev/04-platform），收到: {target_layer}",
            file=sys.stderr,
        )
        return 1
    if lyr not in VALID_DOMAIN_LAYERS[dom]:
        print(f"错误：{dom} 下非法层 `{lyr}`", file=sys.stderr)
        return 1

    if BACKLOG_PATH.exists():
        data = json.loads(BACKLOG_PATH.read_text(encoding="utf-8"))
    else:
        data = {"version": "2.0.0", "updated_at": date.today().isoformat(), "items": []}
    items = data.setdefault("items", [])
    max_num = 0
    for it in items:
        m = re.match(r"^EV-(\d+)$", str(it.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    new_id = f"EV-{max_num + 1:03d}"
    entry: dict[str, Any] = {
        "id": new_id,
        "status": "open",
        "priority": args.priority,
        "target_layer": f"{dom}/{lyr}",
        "title": args.title,
        "reason": args.reason or "研运发实战复盘捕获的踩坑/新范式",
        "created_at": date.today().isoformat(),
    }
    if args.skill:
        entry["target_skill"] = args.skill
    items.append(entry)
    data["updated_at"] = date.today().isoformat()
    BACKLOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写入演化待办 {new_id}: [{args.priority}] ({dom}/{lyr}) {args.title}")
    return 0


def _extract_script_summary(script_path: Path) -> str:
    """从脚本头部 docstring 或注释提取一句话用途说明。"""
    try:
        lines = script_path.read_text(encoding="utf-8", errors="ignore").splitlines()[:45]
    except Exception:
        return ""
    text = "\n".join(lines)
    if script_path.suffix == ".py":
        m = re.search(r'(?:"""|\'\'\')\s*(.+?)(?:\n\s*\n|"""|\'\'\')', text, flags=re.S)
        if m:
            first = " ".join(part.strip() for part in m.group(1).splitlines() if part.strip())
            if first:
                return first[:140]
    if script_path.suffix in (".mjs", ".js", ".ts"):
        m = re.search(r"/\*\*(.*?)\*/", text, flags=re.S)
        if m:
            cleaned = [re.sub(r"^\s*\*\s?", "", ln).strip() for ln in m.group(1).splitlines()]
            first = " ".join(c for c in cleaned if c and not c.startswith("@"))
            if first:
                return first[:140]
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#!") or s.startswith("from __future__"):
            continue
        if s.startswith("#"):
            c = s.lstrip("#").strip()
            if c:
                return c[:140]
        if s.startswith("//"):
            c = s.lstrip("/").strip()
            if c:
                return c[:140]
    return ""


def _script_runner(script_path: Path) -> str:
    ext = script_path.suffix.lower()
    if ext == ".py":
        return "python3"
    if ext in (".mjs", ".js"):
        return "node"
    if ext == ".sh":
        return "bash"
    return ""


def collect_studio_tools(
    domain: str | None = None, skill_id: str | None = None
) -> list[dict[str, Any]]:
    """收集仓库治理脚本与全部活跃 Skill 内置工具脚本清单（供 AI 按标准接口发现调用）。"""
    items: list[dict[str, Any]] = []
    domain_norm = None
    if domain:
        d = domain.strip().lower()
        domain_map = {
            "foundation": "00-foundation",
            "00-foundation": "00-foundation",
            "dev": "10-dev",
            "10-dev": "10-dev",
            "ops": "20-ops",
            "20-ops": "20-ops",
            "pub": "30-pub",
            "30-pub": "30-pub",
        }
        domain_norm = domain_map.get(d, d)

    if (not domain_norm or domain_norm == "00-foundation") and (not skill_id or skill_id == "skillctl"):
        for sp in sorted((ROOT / "scripts").glob("*.py")):
            rel = str(sp.relative_to(ROOT))
            items.append(
                {
                    "domain": "00-foundation",
                    "skill": "skillctl",
                    "name": sp.name,
                    "runner": "python3",
                    "rel_path": rel,
                    "invoke": f'python3 "$DEV_SKILL_ROOT/{rel}"',
                    "abs_path": str(sp.resolve()),
                    "summary": _extract_script_summary(sp),
                }
            )

    for s in discover_skills():
        meta = s["meta"] or {}
        if meta.get("lifecycle") != "active":
            continue
        dom = s["domain_dir"]
        sid = s["dir_name"]
        if domain_norm and dom != domain_norm:
            continue
        if skill_id and sid != skill_id:
            continue
        scripts_dir = s["path"] / "scripts"
        if not scripts_dir.is_dir():
            continue
        for sp in sorted(scripts_dir.rglob("*")):
            if not sp.is_file() or "__pycache__" in sp.parts:
                continue
            runner = _script_runner(sp)
            if not runner:
                continue
            rel = str(sp.relative_to(ROOT))
            items.append(
                {
                    "domain": dom,
                    "skill": sid,
                    "name": sp.name,
                    "runner": runner,
                    "rel_path": rel,
                    "invoke": f'{runner} "$DEV_SKILL_ROOT/{rel}"',
                    "abs_path": str(sp.resolve()),
                    "summary": _extract_script_summary(sp),
                }
            )
    return items


def cmd_tools(args: argparse.Namespace) -> int:
    items = collect_studio_tools(domain=args.domain, skill_id=args.skill)
    if args.json:
        payload = {
            "repo_root": str(ROOT),
            "dev_skill_root": os.environ.get("DEV_SKILL_ROOT", str(ROOT)),
            "total": len(items),
            "tools": items,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"game-skills 内置工具接口清单（共 {len(items)} 个，根目录: {ROOT}）")
    by_skill: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        by_skill.setdefault(f"{it['domain']}/{it['skill']}", []).append(it)
    for key in sorted(by_skill.keys()):
        print(f"\n[{key}]")
        for it in by_skill[key]:
            desc = f" — {it['summary']}" if it["summary"] else ""
            print(f"  - {it['invoke']}{desc}")
    return 0


def _check_tcp(host: str, port: int, timeout: float = 1.0) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def _check_python_module(py_bin: str, mod: str) -> bool:
    try:
        res = subprocess.run(
            [py_bin, "-c", f"import {mod}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def _detect_python_for_module(mod: str) -> str | None:
    candidates: list[str] = []
    for p in (sys.executable, shutil.which("python3"), "/usr/bin/python3", "/opt/homebrew/bin/python3"):
        if p and Path(p).is_file() and p not in candidates:
            candidates.append(p)
    for py in candidates:
        if _check_python_module(py, mod):
            return py
    return None


def _run_install_cmd(cmd: list[str]) -> tuple[bool, str]:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
        ok = res.returncode == 0
        detail = (res.stdout or res.stderr or "").strip().splitlines()
        msg = detail[-1] if detail else f"exit={res.returncode}"
        return ok, msg
    except Exception as exc:
        return False, str(exc)


def run_setup_tools(
    *,
    install: bool = False,
    projects: list[str] | None = None,
    scan_dir: str | None = None,
    as_json: bool = False,
) -> dict[str, Any]:
    """体检工作室全部开发工具链与 MCP，必要时自动安装缺失依赖并为 Unity 工程接入 unity-mcp。"""
    checks: list[dict[str, Any]] = []
    npm_bin = shutil.which("npm")

    def add(name: str, category: str, status: str, detail: str, hint: str = "") -> None:
        checks.append(
            {
                "name": name,
                "category": category,
                "status": status,
                "detail": detail,
                "hint": hint,
            }
        )

    # 1. 基础 CLI
    for cli, required, hint in (
        ("python3", True, "请安装 Python 3.9+"),
        ("node", True, "请安装 Node.js >= 18（推荐 nvm v20 LTS）"),
        ("npm", True, "随 Node.js 一并安装"),
        ("git", True, "请安装 Git"),
        ("ffmpeg", False, "macOS: brew install ffmpeg（音效压缩与视频抽帧所需）"),
        ("uv", False, "可选 Python 工具管理器: curl -LsSf https://astral.sh/uv/install.sh | sh"),
    ):
        found = shutil.which(cli)
        if found:
            add(cli, "cli", "ok", found)
        else:
            add(cli, "cli", "missing" if required else "warn", "未找到", hint)

    # 2. CloudBase MCP（cursor / antigravity 必需 MCP）
    cb_mcp = _find_node_and_cloudbase_mcp()
    if cb_mcp:
        add("cloudbase-mcp", "mcp", "ok", cb_mcp[1])
    elif install and npm_bin:
        ok, msg = _run_install_cmd([npm_bin, "install", "-g", "@cloudbase/cloudbase-mcp"])
        cb_mcp = _find_node_and_cloudbase_mcp()
        if ok and cb_mcp:
            add("cloudbase-mcp", "mcp", "installed", cb_mcp[1])
        else:
            add("cloudbase-mcp", "mcp", "missing", f"自动安装失败: {msg}", "npm install -g @cloudbase/cloudbase-mcp")
    else:
        add("cloudbase-mcp", "mcp", "missing", "未安装 @cloudbase/cloudbase-mcp", "npm install -g @cloudbase/cloudbase-mcp")

    # 3. CloudBase CLI (tcb) 与抖音小游戏 CLI (tmg)
    tcb_bin = shutil.which("tcb")
    if tcb_bin:
        add("tcb", "platform-cli", "ok", tcb_bin)
    elif install and npm_bin:
        ok, msg = _run_install_cmd([npm_bin, "install", "-g", "@cloudbase/cli"])
        tcb_bin = shutil.which("tcb")
        if ok and tcb_bin:
            add("tcb", "platform-cli", "installed", tcb_bin)
        else:
            add("tcb", "platform-cli", "warn", f"自动安装失败: {msg}", "npm install -g @cloudbase/cli")
    else:
        add("tcb", "platform-cli", "warn", "未安装 @cloudbase/cli (tcb)", "npm install -g @cloudbase/cli")

    tmg_bin = shutil.which("tmg")
    add(
        "tmg",
        "platform-cli",
        "ok" if tmg_bin else "warn",
        tmg_bin or "未安装抖音小游戏 CLI (tmg)",
        "" if tmg_bin else "npm install -g tt-minigame-ide-cli（仅发抖音体验版时需要）",
    )

    # 4. Python 视觉/抠图依赖（兼容 Homebrew python3 与 macOS /usr/bin/python3）
    for mod, hint in (
        ("PIL", "pip3 install Pillow"),
        ("rembg", "pip3 install rembg onnxruntime Pillow（抠图管线使用）"),
    ):
        py_ok = _detect_python_for_module(mod)
        add(f"python:{mod}", "python-lib", "ok" if py_ok else "warn", py_ok or "未检测到", "" if py_ok else hint)

    # 5. Unity MCP 服务监听与目标工程 manifest.json 接入
    unity_mcp_online = _check_tcp("127.0.0.1", 8080)
    add(
        "unityMCP-server",
        "mcp",
        "ok" if unity_mcp_online else "info",
        "http://127.0.0.1:8080/mcp 在线" if unity_mcp_online else "http://127.0.0.1:8080/mcp 未监听（打开团结/Unity 后点 Window > MCP for Unity > Start Server）",
    )

    setup_unity_script = ROOT / "skills" / "10-dev" / "02-engine" / "unity-tuanjie" / "scripts" / "setup_unity_mcp.py"
    if (projects or scan_dir) and setup_unity_script.is_file():
        cmd = [sys.executable, str(setup_unity_script)]
        for p in projects or []:
            cmd.extend(["--project", p])
        if scan_dir:
            cmd.extend(["--scan-dir", scan_dir])
        cmd.append("--apply" if install else "--dry-run")
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
        out_lines = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
        summary = out_lines[-1] if out_lines else f"exit={res.returncode}"
        add(
            "unity-mcp-packages",
            "unity",
            "ok" if res.returncode == 0 else "warn",
            summary,
            "" if res.returncode == 0 else "检查工程 Packages/manifest.json",
        )

    # 6. 环境变量、本地工作室服务与凭据目录
    env_root = os.environ.get("DEV_SKILL_ROOT", "")
    add(
        "env:DEV_SKILL_ROOT",
        "env",
        "ok" if env_root and Path(env_root).expanduser().resolve() == ROOT.resolve() else "warn",
        env_root or "未设置",
        "" if env_root else f'建议写入 ~/.zshrc: export DEV_SKILL_ROOT="{ROOT}"',
    )

    asset_mgr_up = _check_tcp("127.0.0.1", 5050)
    add(
        "asset_manager",
        "service",
        "ok" if asset_mgr_up else "info",
        "http://127.0.0.1:5050 在线" if asset_mgr_up else "http://127.0.0.1:5050 未监听（仅参考视频采集时需要）",
    )

    for label, path, hint in (
        ("config:vertex", Path.home() / ".config" / "vertex" / "config.json", "生图/视频/配音走 Vertex 时需配置"),
        ("config:dk-skills", Path.home() / ".config" / "dk-skills", "存放 ElevenLabs/Vidu 等独立密钥"),
        ("app:Tuanjie", Path("/Applications/Tuanjie"), "团结引擎（仅 Unity 小游戏构建需要）"),
        ("app:WeChatDevTools", Path("/Applications/wechatwebdevtools.app"), "微信开发者工具（仅上传微信体验版需要）"),
    ):
        exists = path.exists()
        add(label, "local", "ok" if exists else "info", str(path) if exists else "未检测到", "" if exists else hint)

    missing_required = [c for c in checks if c["status"] == "missing"]
    result = {
        "repo_root": str(ROOT),
        "install_mode": install,
        "ready": len(missing_required) == 0,
        "missing_required": len(missing_required),
        "checks": checks,
    }

    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"工作室工具链与 MCP 体检（根目录: {ROOT} | 自动安装: {'开启' if install else '关闭'}）")
        for c in checks:
            tag = {"ok": "OK  ", "installed": "INST", "info": "INFO", "warn": "WARN", "missing": "MISS"}.get(c["status"], c["status"])
            hint_part = f" | 建议: {c['hint']}" if c["hint"] else ""
            print(f"  [{tag}] {c['name']:<20} ({c['category']}) -> {c['detail']}{hint_part}")
        print(f"结论: {'READY（核心依赖齐备）' if result['ready'] else f'缺少 {len(missing_required)} 项核心依赖，可加 --install 自动补齐'}")
    return result


def cmd_setup_tools(args: argparse.Namespace) -> int:
    res = run_setup_tools(
        install=args.install,
        projects=args.project,
        scan_dir=args.scan_dir,
        as_json=args.json,
    )
    if args.sync:
        apply_sync(
            profile=args.profile,
            target=args.target,
            apply=True,
            include_rules=True,
            include_mcp=True,
            include_hooks=True,
            cursor_dir=args.cursor_dir,
            claude_dir=args.claude_dir,
            antigravity_plugin_dir=args.antigravity_plugin_dir,
        )
    return 0 if res["ready"] else 1


def cmd_bootstrap(args: argparse.Namespace) -> int:
    res = run_setup_tools(
        install=args.install,
        projects=args.project,
        scan_dir=args.scan_dir,
        as_json=False,
    )
    apply_sync(
        profile=args.profile,
        target=args.target,
        apply=True,
        include_rules=True,
        include_mcp=True,
        include_hooks=True,
        cursor_dir=args.cursor_dir,
        claude_dir=args.claude_dir,
        antigravity_plugin_dir=args.antigravity_plugin_dir,
    )
    return 0 if res["ready"] else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="game-skills v2.0 全域（开发/运营/发行）技能库治理工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("lint", help="静态检查全部 skills、rules 与敏感文件")
    sub.add_parser("build-registry", help="重建 v2.0 registry.json")
    sub.add_parser("sync-readme", help="根据 registry.json 自动同步 README.md 技能地图")
    sub.add_parser("radar", help="检查业界前沿标杆巡检状态")

    p_route = sub.add_parser("route", help="两级分层路由器")
    p_route.add_argument("query", help="用户请求文本")
    p_route.add_argument("--domain", help="显式限定域: foundation / dev / ops / pub")
    p_route.add_argument("--project", help="目标工程路径，用于检测引擎指纹")
    p_route.add_argument("--top", type=int, default=4, help="返回最多条数")

    sub.add_parser("test-routing", help="执行全仓 evals.json 触发路由回归测试")

    p_new = sub.add_parser("new", help="创建新 skill 骨架")
    p_new.add_argument("target", help="<domain>/<layer>/<skill-id>")
    p_new.add_argument("--summary", help="一句话简介")
    p_new.add_argument("--kind", choices=sorted(VALID_KINDS), default="studio_workflow")

    p_sync = sub.add_parser("sync", help="按角色 Profile 软链同步（默认 Antigravity + Cursor，含 Rules）")
    p_sync.add_argument("--apply", action="store_true", help="真正执行（默认 dry-run）")
    p_sync.add_argument("--dry-run", action="store_true", help="仅预览计划")
    p_sync.add_argument(
        "--target",
        choices=("default", "cursor", "antigravity", "claude", "codex", "all"),
        default="default",
        help="目标 Agent 运行时（默认 default = antigravity + cursor；all 额外包含 claude）",
    )
    p_sync.add_argument(
        "--profile",
        choices=("full", "core", "dev-unity", "dev-pixi", "ops", "pub", "producer", "unity", "pixi"),
        default="full",
        help="按角色/引擎裁剪挂载集",
    )
    p_sync.add_argument("--include-rules", action="store_true", default=True, help="同时同步匹配域的 rules（默认开启）")
    p_sync.add_argument("--no-rules", dest="include_rules", action="store_false", help="仅同步 skills，跳过 rules")
    p_sync.add_argument("--no-mcp", dest="include_mcp", action="store_false", default=True, help="跳过 Cursor mcp.json 自动合并")
    p_sync.add_argument("--no-hooks", dest="include_hooks", action="store_false", default=True, help="跳过 Cursor hooks.json 自动同步钩子")
    p_sync.add_argument("--cursor-dir", default="~/.cursor", help="Cursor 配置目录")
    p_sync.add_argument("--claude-dir", default="~/.claude", help="Claude Code 配置目录")
    p_sync.add_argument(
        "--antigravity-plugin-dir",
        default="~/.gemini/config/plugins/game-skills",
        help="Antigravity 原生插件目录（默认 ~/.gemini/config/plugins/game-skills）",
    )
    p_sync.add_argument(
        "--antigravity-config",
        default=None,
        help="可选：显式指定 Antigravity skills.json 路径以改用 entries 清单模式",
    )

    p_csync = sub.add_parser("check-sync", help="快速只读检查目标 IDE（默认 Antigravity + Cursor）是否存在未同步差异（有差异返回码 2）")
    p_csync.add_argument(
        "--target",
        choices=("default", "cursor", "antigravity", "claude", "codex", "all"),
        default="default",
        help="待检查目标端（默认 default = antigravity + cursor）",
    )
    p_csync.add_argument(
        "--profile",
        choices=("full", "core", "dev-unity", "dev-pixi", "ops", "pub", "producer", "unity", "pixi"),
        default="full",
        help="按角色/引擎裁剪挂载集（默认 full）",
    )
    p_csync.add_argument("--include-rules", action="store_true", default=True, help="是否同时检查 Rules 差异（默认开启）")
    p_csync.add_argument("--no-rules", dest="include_rules", action="store_false", help="忽略 Rules 差异")
    p_csync.add_argument("--cursor-dir", default="~/.cursor", help="Cursor 配置目录")
    p_csync.add_argument("--claude-dir", default="~/.claude", help="Claude Code 配置目录")
    p_csync.add_argument(
        "--antigravity-plugin-dir",
        default="~/.gemini/config/plugins/game-skills",
        help="Antigravity 原生插件目录",
    )
    p_csync.add_argument("--json", action="store_true", help="输出机器可读 JSON")

    p_eval = sub.add_parser("eval-plan", help="生成含分域 KPI 的 With-Skill vs Baseline A/B 盲测评测卡")
    p_eval.add_argument("skill_id", help="目标 skill id")

    p_cap = sub.add_parser("capture", help="将实战踩坑或经验一键登记到 evolution/backlog.json")
    p_cap.add_argument("--domain", help="目标域（若 --layer 已写 <domain>/<layer> 可省略）")
    p_cap.add_argument("--layer", required=True, help="目标层，如 20-ops/01-analytics 或 10-dev/04-platform")
    p_cap.add_argument("--title", required=True, help="待办标题")
    p_cap.add_argument("--skill", help="关联的既有 skill id（可选）")
    p_cap.add_argument("--priority", choices=("P0", "P1", "P2", "P3"), default="P1")
    p_cap.add_argument("--reason", help="背景与复盘原因")

    p_doc = sub.add_parser("doctor", help="全量体检 + 重建索引 + 路由测试 + 雷达状态 + 生成报告")
    p_doc.add_argument("--sync", action="store_true", help="体检通过后一键同步 README 并自动软链挂载至 Antigravity 与 Cursor")

    p_tools = sub.add_parser("tools", help="列出 game-skills 全部活跃内置工具脚本清单（供 AI 按标准接口调用）")
    p_tools.add_argument("--domain", help="按域过滤: foundation / dev / ops / pub")
    p_tools.add_argument("--skill", help="按 skill id 精确过滤")
    p_tools.add_argument("--json", action="store_true", help="输出机器可读 JSON")

    for sub_name, sub_help in (
        ("setup-tools", "体检并可选自动安装工作室开发工具链与 MCP（cloudbase/tcb/unity-mcp/python/ffmpeg）"),
        ("bootstrap", "一键初始化：体检/安装工具链 + 同步 Cursor & Antigravity（Skills/Rules/MCP/Hooks）"),
    ):
        p_st = sub.add_parser(sub_name, help=sub_help)
        p_st.add_argument("--install", action="store_true", help="自动安装缺失的 npm MCP/CLI 并为目标 Unity 工程写入 unity-mcp")
        p_st.add_argument("--project", action="append", default=[], help="指定单个团结/Unity 工程目录检查/接入 unity-mcp（可多次传入）")
        p_st.add_argument("--scan-dir", help="扫描该父目录下全部团结/Unity 工程检查/接入 unity-mcp")
        p_st.add_argument("--target", choices=("default", "cursor", "antigravity", "claude", "all"), default="default")
        p_st.add_argument("--profile", choices=("full", "core", "dev-unity", "dev-pixi", "ops", "pub", "producer", "unity", "pixi"), default="full")
        p_st.add_argument("--cursor-dir", default="~/.cursor")
        p_st.add_argument("--claude-dir", default="~/.claude")
        p_st.add_argument("--antigravity-plugin-dir", default="~/.gemini/config/plugins/game-skills")
        if sub_name == "setup-tools":
            p_st.add_argument("--sync", action="store_true", help="体检/安装后同时执行 IDE 同步挂载")
            p_st.add_argument("--json", action="store_true", help="输出机器可读 JSON")

    args = ap.parse_args()
    if args.cmd == "lint":
        errors, warnings, skills = run_lint()
        print(f"扫描 Skill: {len(skills)} 个 | 错误: {len(errors)} | 告警: {len(warnings)}")
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN : {w}")
        return 0 if not errors else 1
    if args.cmd == "build-registry":
        reg = build_registry()
        print(f"已更新 {REGISTRY_PATH.relative_to(ROOT)} -> {reg['stats']}")
        return 0
    if args.cmd == "sync-readme":
        return cmd_sync_readme(args)
    if args.cmd == "radar":
        return cmd_radar(args)
    if args.cmd == "route":
        res = route_query(args.query, project_path=args.project, domain=args.domain, top_k=args.top)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "test-routing":
        passed, total, failures = run_test_routing()
        rate = (passed / total * 100.0) if total else 100.0
        print(f"路由回归: {passed}/{total} ({rate:.1f}%)")
        for f in failures:
            print(f"  {f}")
        return 0 if not failures else 1
    if args.cmd == "new":
        return cmd_new(args)
    if args.cmd == "sync":
        return cmd_sync(args)
    if args.cmd == "check-sync":
        return cmd_check_sync(args)
    if args.cmd == "eval-plan":
        return cmd_eval_plan(args)
    if args.cmd == "capture":
        return cmd_capture(args)
    if args.cmd == "doctor":
        return cmd_doctor(args)
    if args.cmd == "tools":
        return cmd_tools(args)
    if args.cmd == "setup-tools":
        return cmd_setup_tools(args)
    if args.cmd == "bootstrap":
        return cmd_bootstrap(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
