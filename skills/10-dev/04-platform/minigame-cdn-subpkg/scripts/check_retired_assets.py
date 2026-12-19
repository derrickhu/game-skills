#!/usr/bin/env python3
"""Compare normalized resource IDs in real build, manifest and request evidence.

All inputs are JSON arrays of strings. Resolve GUIDs, sprite names, content
hashes and URLs to comparable IDs before calling. Never deletes resources.
"""
import argparse
import json
from pathlib import Path


def read_ids(path):
    entries = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list) or not all(isinstance(x, str) and x.strip() for x in entries):
        raise ValueError(f"{path} 需要 JSON 字符串数组")
    return {x.strip().replace("\\", "/").removeprefix("./") for x in entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("retired", "packed", "manifest", "requested", "required"):
        parser.add_argument("--" + name, type=Path, required=name in ("retired", "packed"))
    args = parser.parse_args()
    try:
        groups = {k: read_ids(v) for k, v in vars(args).items() if v is not None}
        if not groups["retired"] or not groups["packed"]:
            raise ValueError("退役清单与实际构建清单均不能为空")
    except (OSError, ValueError) as err:
        parser.error(str(err))
    issues = {}
    for stage in ("packed", "manifest", "requested"):
        if stage in groups:
            issues[stage] = sorted(groups["retired"] & groups[stage])
    if "required" in groups:
        issues["missing"] = sorted(groups["required"] - groups["packed"] - groups.get("manifest", set()))
    print(json.dumps({"counts": {k: len(v) for k, v in groups.items()},
                      "unchecked": [k for k in ("manifest", "requested", "required") if k not in groups],
                      "issues": issues}, ensure_ascii=False, indent=2))
    return int(any(issues.values()))


if __name__ == "__main__":
    raise SystemExit(main())
