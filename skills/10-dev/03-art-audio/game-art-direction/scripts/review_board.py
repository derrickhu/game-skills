#!/usr/bin/env python3
"""Prepare a local, non-overwriting comparison board. Keep stdout with the coordinator."""
import argparse
import hashlib
import html
from pathlib import Path
import secrets
import shutil
import tempfile


def describe(path):
    if not path.is_file():
        raise ValueError(f"图片不可读 {path}")
    with path.open("rb") as src:
        head = src.read(24)
        if head.startswith(b"\x89PNG\r\n\x1a\n") and head[12:16] == b'IHDR':
            suffix = '.png'
        elif head.startswith(b'\xff\xd8\xff'):
            suffix = '.jpg'
        else:
            raise ValueError(f"需要 PNG 或 JPEG 文件 {path}")
        src.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: src.read(65536), b''):
            digest.update(block)
    return suffix, digest.hexdigest()


def build(args):
    paths = args.images[:]
    if args.blind and (args.label or len(paths) < 2):
        raise ValueError("盲评需要多张候选图，不能自定标签")
    if args.label and len(args.label) != len(paths):
        raise ValueError("每张候选图需要对应一个标签")
    if not args.task.strip():
        raise ValueError('需要说明玩家任务')
    if not 1 <= len(paths) <= 26 or not 120 <= args.width <= 7680:
        raise ValueError("单页支持 1 至 26 张候选图，显示宽度范围 120 至 7680")
    if args.out.exists() or args.out.is_symlink():
        raise ValueError("输出目录已存在，请指定新目录")
    if args.blind:
        secrets.SystemRandom().shuffle(paths)
    labels = args.label or [chr(65 + i) for i in range(len(paths))]
    if any(not t.strip() for t in labels) or len(set(labels)) != len(labels):
        raise ValueError("标签应非空且互异")
    specs = [(chr(65+i), t, p) for i, (t, p) in enumerate(zip(labels, paths))]
    if args.reference:
        specs.insert(0, ('ref', '主参考', args.reference))
    cards, choices, mapping, seen = [], [], [], set()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # A partial board must never appear as a completed handoff.
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        folder = Path(tmp) / 'board'
        folder.mkdir()
        for code, label, path in specs:
            suffix, digest = describe(path)
            if args.blind and digest in seen:
                raise ValueError("盲评图片重复，请重新检查输入")
            seen.add(digest)
            target = folder / (code + suffix)
            shutil.copyfile(path, target)
            mapping.append((code, str(path), digest))
            safe = html.escape(label)
            selected = " checked" if (args.blind or args.single) and code == "A" else ""
            choices.append(f'<label><input type="radio" name="view" id="view-{code}"{selected}>{safe}</label>')
            cards.append(f'<figure id="item-{code}"><figcaption>{safe}</figcaption><div class="image"><a href="{target.name}"><img alt="{safe}" src="{target.name}"></a></div></figure>')
        # CSS controls work offline without scripts or a server. Blind mode starts with A.
        rules = ''.join('body:has(#view-' + c + ':checked) figure:not(#item-' + c + '){display:none}' for c, _, _ in specs)
        all_checked = '' if args.blind or args.single else ' checked'
        choices.append(f'<label><input type="radio" id="together" name="view"{all_checked}>并排</label>')
        from string import Template
        document = Template(PAGE).substitute(width=args.width, task=html.escape(args.task),
                    cards=''.join(cards), choices=''.join(choices), rules=rules)
        (folder / 'index.html').write_text(document, encoding='utf-8')
        (folder / 'review.md').write_text(
            '# 视觉评审记录\n\n' + args.task + '\n\n'
            '评审身份与已知信息／证据类型／展示宽度／不可比条件\n\n' +
            ''.join(f'## {label}\n\n第一眼、可辨的操作、具体位置与现象、可能影响、反证、保留点\n\n' for label in labels) +
            '## 综合判断\n\n优先差距、最小试改、验证与回退条件、未测项目\n', encoding='utf-8')
        folder.rename(args.out)
    return mapping


PAGE = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>游戏美术对照</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#202225;color:#eee;font:16px/1.6 system-ui,sans-serif}
header{padding:18px 3%;background:#2c3033}h1{font-size:19px;margin:0 0 10px;overflow-wrap:anywhere}
nav{display:flex;gap:12px;flex-wrap:wrap;align-items:center}label{display:inline-flex;align-items:center;gap:5px;cursor:pointer;min-height:40px}
input{width:17px;height:17px;accent-color:#9fddd3}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:18px;padding:0 3% 24px}
figure{margin:0;min-width:0}figcaption{padding:12px 0;text-align:center;overflow-wrap:anywhere}
.image{position:relative;overflow:hidden}img{width:100%;display:block}a{display:block}a:focus-visible{outline-offset:-3px}
body:has(#actual:checked) main{display:flex;flex-wrap:wrap;justify-content:center}
body:has(#actual:checked) figure{flex:0 0 ${width}px}
body:has(#mono:checked){--mono:1}body:has(#blur:checked){--radius:5px}
img{filter:grayscale(var(--mono,0)) blur(var(--radius,0px))}
body:has(#grid:checked) .image::after{content:"";position:absolute;inset:0;pointer-events:none;mix-blend-mode:difference;
background:linear-gradient(to right,#fff9 1px,transparent 1px),linear-gradient(to bottom,#fff9 1px,transparent 1px);background-size:33.333333% 33.333333%}
footer{font-size:14px;color:#ccc;padding:8px 3% 18px}
body:not(:has(#together:checked)) main{display:flex;justify-content:safe center}
body:not(:has(#together:checked)) figure{width:min(100%,${width}px)}
body:has(#actual:checked) main{justify-content:safe center}
$rules
</style>
<header><h1>$task</h1><nav aria-label="对照内容">$choices</nav><nav aria-label="查看方式">
<label><input type="checkbox" id="mono">灰度</label>
<label><input type="checkbox" id="blur">模糊</label>
<label><input type="checkbox" id="grid">三分线</label>
<label><input type="checkbox" id="actual">固定宽度 $width CSS 像素</label></nav></header>
<main>$cards</main><footer>点击画面查看原图　·　固定宽度用于比较比例，不能替代不同设备实测</footer></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--task', required=True, help='不含版本结论的玩家任务')
    parser.add_argument('--width', type=int, default=390)
    parser.add_argument('--blind', action='store_true')
    parser.add_argument('--single', action='store_true', help='按输入顺序复看，默认仅显示第一张候选')
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--label', action='append')
    parser.add_argument('images', type=Path, nargs='+')
    args = parser.parse_args()
    try:
        mapping = build(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print('仅供组织者保存，盲评时请勿交给评审人')
    for item in mapping:
        print(*item, sep='\t')


if __name__ == '__main__':
    main()
