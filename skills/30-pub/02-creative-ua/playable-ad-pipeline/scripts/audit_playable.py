#!/usr/bin/env python3
"""
零依赖可玩广告（Playable Ad）合规与体积自动审计脚本（Python 3.9+）
检查：总包体上限、外网 HTTP/HTTPS 资源泄漏、CTA/MRAID 跳转接口、危险 API 与超大内联资源。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

EXTERNAL_URL_RE = re.compile(r"""(?:src|href|url)\s*[=(]\s*['"]?(https?://[^'"\s)]+)""", re.IGNORECASE)
CTA_HINTS = ("mraid.open", "FbPlayableAd.onCTAClick", "ExitApi.exit", "playableSDK", "openAppStore", "playable:click")


def main() -> int:
    ap = argparse.ArgumentParser(description="可玩广告单 HTML / 目录包体与合规审计工具")
    ap.add_argument("target", help="可玩广告 HTML 文件或构建目录")
    ap.add_argument("--max-mb", type=float, default=2.0, help="体积红线（MB，默认 2.0；ZIP 渠道可设 5.0）")
    args = ap.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"错误：路径不存在: {target}", file=sys.stderr)
        return 1

    files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    total_mb = total_bytes / (1024 * 1024)

    errors: list[str] = []
    warnings: list[str] = []

    if total_mb > args.max_mb:
        errors.append(f"包体总大小 {total_mb:.2f} MB 超过阈值 {args.max_mb:.2f} MB")

    text_blob = ""
    ext_urls: set[str] = set()
    for f in files:
        if f.suffix.lower() in (".html", ".htm", ".js", ".css", ".json"):
            content = f.read_text(encoding="utf-8", errors="ignore")
            text_blob += "\n" + content
            for m in EXTERNAL_URL_RE.findall(content):
                # 忽略纯 SVG XML namespace
                if "w3.org/2000/svg" in m or "w3.org/1999/xlink" in m:
                    continue
                ext_urls.add(m)

    if ext_urls:
        errors.append(f"检测到 {len(ext_urls)} 处外部 HTTP(S) 资源引用（可玩广告须断网可运行）：{sorted(ext_urls)[:5]}")

    matched_cta = [h for h in CTA_HINTS if h in text_blob]
    if not matched_cta:
        errors.append(f"未检测到主流广告网络 CTA 跳转接口（期望包含其一：{', '.join(CTA_HINTS)}）")

    if "document.write(" in text_blob:
        warnings.append("检测到 document.write()，部分广告 WebView 禁用此 API")

    b64_chunks = re.findall(r"data:[^;]+;base64,[A-Za-z0-9+/=]{100000,}", text_blob)
    if b64_chunks:
        biggest_kb = max(len(c) for c in b64_chunks) / 1024.0
        warnings.append(f"存在 {len(b64_chunks)} 个超大内联 Base64 资源（最大约 {biggest_kb:.0f} KB），建议转 WebP 或降采样压缩")

    print(f"# 可玩广告合规审计报告（`{target.name}`）\n")
    print(f"- 文件数：`{len(files)}` | 总大小：**`{total_mb:.2f} MB`**（上限 `{args.max_mb:.2f} MB`）")
    print(f"- 检出 CTA 钩子：`{matched_cta or '无'}`")
    print(f"- 错误：`{len(errors)}` | 告警：`{len(warnings)}`\n")
    for e in errors:
        print(f"  ERROR: {e}")
    for w in warnings:
        print(f"  WARN : {w}")
    if not errors and not warnings:
        print("  ✅ 全部体积与合规静态审计项通过！")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
