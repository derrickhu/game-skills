#!/usr/bin/env python3
"""
微信小游戏备案（Step 2 填写游戏内容）确定性备料、跨模块零重复哈希与文案合规校验器。

用法：
  python3 prepare_wechat_filing_materials.py --spec <filing_spec.json> --out-dir <staged_uploads_dir>

Spec JSON 结构示例：
{
  "gameName": "刷宝大侠",
  "pureIaa": true,
  "sections": {
    "scene":   { "label": "场景",     "minChars": 30, "minImages": 3, "text": "游戏主界面风格：...", "images": ["..."] },
    "gameplay":{ "label": "玩法",     "minChars": 50, "minImages": 3, "text": "具体玩法为：...",     "images": ["..."] },
    "role":    { "label": "扮演角色", "minChars": 30, "minImages": 3, "text": "玩家在游戏中...",     "images": ["..."] }
  },
  "systems": [
    { "type": "货币系统", "text": "...", "images": ["..."] },
    { "type": "商城系统", "text": "...", "images": ["..."] }
  ]
}
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

MIN_BYTES = 60 * 1024
MAX_BYTES = 5 * 1024 * 1024
MAX_CHARS = 800

FORBIDDEN_CROSS_PLATFORM = ("抖音", "头条", "快手", "TapTap", "App Store", "AppStore")
FORBIDDEN_IAP_CLAIMS = ("现金提现", "红包提现", "免费领红包", "首充6元", "充值返利", "VIP特权充值")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_image(src: Path, out_dir: Path, dst_name: str, quality: int = 92) -> tuple[Path, int, str]:
    if not src.exists():
        raise FileNotFoundError(f"源截图不存在: {src}")
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / dst_name
    if Image is not None:
        with Image.open(src) as im:
            rgb = im.convert("RGB")
            q = quality
            while q >= 68:
                rgb.save(dst, "JPEG", quality=q, optimize=True)
                sz = dst.stat().st_size
                if MIN_BYTES <= sz <= MAX_BYTES:
                    break
                if sz > MAX_BYTES:
                    q -= 6
                else:
                    # 低于 60KB 时改存无损 PNG 或提高质量
                    if q < 96:
                        q = 96
                        rgb.save(dst, "JPEG", quality=q, subsampling=0)
                        sz = dst.stat().st_size
                    if sz < MIN_BYTES:
                        dst = out_dir / (Path(dst_name).stem + ".png")
                        rgb.save(dst, "PNG")
                        sz = dst.stat().st_size
                    break
    else:
        dst.write_bytes(src.read_bytes())
        sz = dst.stat().st_size
    return dst, sz, sha256_file(dst)


def check_text(label: str, text: str, min_chars: int, pure_iaa: bool, errors: list[str], warnings: list[str]) -> None:
    clean = (text or "").strip()
    n = len(clean)
    if n < min_chars:
        errors.append(f"[{label}] 字数不足：{n} < 最少 {min_chars} 字")
    if n > MAX_CHARS:
        errors.append(f"[{label}] 字数超限：{n} > 上限 {MAX_CHARS} 字")
    for w in FORBIDDEN_CROSS_PLATFORM:
        if w in clean:
            errors.append(f"[{label}] 含跨平台敏感词「{w}」，微信小游戏备案文案禁止提及非微信渠道")
    if pure_iaa:
        for w in FORBIDDEN_IAP_CLAIMS:
            if w in clean:
                errors.append(f"[{label}] 纯 IAA 无版号备案文案误含敏感商业化词「{w}」")
        if label in ("货币系统", "商城系统", "兑换码系统", "会员/VIP系统"):
            if not re.search(r"无.*充值|不.*充值|免费|激励视频|无.*付费", clean):
                warnings.append(f"[{label}] 建议明确写明「无人民币充值、无玩家交易、无提现」，降低无版号初审驳回风险")


def main() -> int:
    parser = argparse.ArgumentParser(description="微信小游戏备案 Step 2 备料、跨模块 MD5 去重与合规校验")
    parser.add_argument("--spec", required=True, help="备案文案与截图配置 JSON 路径")
    parser.add_argument("--out-dir", required=True, help="输出标准化上传截图目录")
    parser.add_argument("--manifest-out", default="", help="可选：导出校验通过后的上传清单 JSON 路径")
    args = parser.parse_args()

    spec_path = Path(args.spec).resolve()
    out_dir = Path(args.out_dir).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    pure_iaa = bool(spec.get("pureIaa", True))

    errors: list[str] = []
    warnings: list[str] = []
    seen_hashes: dict[str, str] = {}
    seen_src_paths: dict[str, str] = {}
    manifest: dict[str, object] = {
        "gameName": spec.get("gameName", ""),
        "pureIaa": pure_iaa,
        "sections": {},
        "systems": [],
    }

    required_sections = [
        ("scene", "场景", 30, 3),
        ("gameplay", "玩法", 50, 3),
        ("role", "扮演角色", 30, 3),
    ]
    sec_map = spec.get("sections") or {}

    def process_block(key: str, label: str, text: str, images: list[str], min_chars: int, min_imgs: int) -> dict:
        check_text(label, text, min_chars, pure_iaa, errors, warnings)
        if len(images) < min_imgs:
            errors.append(f"[{label}] 截图数量不足：{len(images)} < 最少 {min_imgs} 张")
        staged = []
        for idx, raw_img in enumerate(images, start=1):
            src = Path(raw_img)
            if not src.is_absolute():
                src = (spec_path.parent / src).resolve()
            src_key = str(src)
            if src_key in seen_src_paths:
                errors.append(
                    f"[{label}] 源图重复：{src.name} 已用于 [{seen_src_paths[src_key]}]（微信强制拦截「不同模块需提交不一样的截图」）"
                )
                continue
            seen_src_paths[src_key] = label
            dst_name = f"{key}_{idx}.jpg"
            try:
                dst, sz, digest = stage_image(src, out_dir, dst_name)
            except Exception as ex:
                errors.append(f"[{label}] 图片处理失败 ({raw_img}): {ex}")
                continue
            if not (MIN_BYTES <= sz <= MAX_BYTES):
                errors.append(f"[{label}] {dst.name} 体积 {sz / 1024:.1f}KB 超出微信要求 [60KB, 5MB]")
            if digest in seen_hashes:
                errors.append(
                    f"[{label}] {dst.name} 内容哈希与 [{seen_hashes[digest]}] 完全相同（微信会拒收重复截图）"
                )
            else:
                seen_hashes[digest] = f"{label}/{dst.name}"
            staged.append({"filename": dst.name, "sizeKb": round(sz / 1024, 1), "sha256": digest[:12]})
        return {"label": label, "charCount": len((text or "").strip()), "images": staged}

    for key, default_label, default_min_c, default_min_i in required_sections:
        blk = sec_map.get(key)
        if not blk:
            errors.append(f"缺少必填板块 sections.{key} ({default_label})")
            continue
        manifest["sections"][key] = process_block(
            key,
            blk.get("label", default_label),
            blk.get("text", ""),
            blk.get("images") or [],
            int(blk.get("minChars", default_min_c)),
            int(blk.get("minImages", default_min_i)),
        )

    systems = spec.get("systems") or []
    if not systems:
        errors.append("系统功能 systems 不能为空（至少须披露货币/商城/道具/设置等核心系统）")
    for s_idx, sys_blk in enumerate(systems, start=1):
        s_type = str(sys_blk.get("type") or f"系统{s_idx}")
        manifest["systems"].append(
            process_block(
                f"sys{s_idx}",
                s_type,
                sys_blk.get("text", ""),
                sys_blk.get("images") or [],
                int(sys_blk.get("minChars", 30)),
                int(sys_blk.get("minImages", 1)),
            )
        )

    if args.manifest_out:
        Path(args.manifest_out).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== 微信小游戏备案材料校验 ({spec.get('gameName', '未命名')}) ===")
    print(f"唯一截图总数: {len(seen_hashes)} 张 | 系统披露数: {len(systems)} 项")
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [FAIL] {e}")
    if errors:
        print(f"\n❌ 校验未通过（{len(errors)} 项阻塞错误），已阻断上传。")
        return 1
    print("\n✅ 全部文案、体积 [60KB-5MB] 与跨模块零重复哈希校验通过，可直接上传！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
