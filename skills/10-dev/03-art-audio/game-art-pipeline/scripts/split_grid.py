#!/usr/bin/env python3
"""
Split a grid image into individual cells.

Usage:
    python3 split_grid.py <input_image> <cols> <rows> -o <output_dir> [--names name1,name2,...] [--margin N]

Examples:
    python3 split_grid.py sheet.png 3 2 -o ./split/
    python3 split_grid.py sheet.png 3 2 -o ./split/ --names hero_idle,hero_run,hero_jump,hero_fall,hero_attack,hero_die
    python3 split_grid.py sheet.png 4 2 -o ./split/ --pick 0,1,2,4,6,7 --names a,b,c,d,e,f
"""
import argparse
import os
import sys
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Split grid image into cells")
    parser.add_argument("input", help="Input grid image path")
    parser.add_argument("cols", type=int, help="Number of columns")
    parser.add_argument("rows", type=int, help="Number of rows")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("--names", help="Comma-separated output names (without extension)")
    parser.add_argument("--pick", help="Comma-separated cell indices to extract (0-based, left-to-right top-to-bottom)")
    parser.add_argument("--margin", type=int, default=4, help="Pixels to trim from each cell edge (default: 4)")
    args = parser.parse_args()

    img = Image.open(args.input)
    w, h = img.size
    cell_w, cell_h = w // args.cols, h // args.rows
    total = args.cols * args.rows

    indices = list(range(total))
    if args.pick:
        indices = [int(i) for i in args.pick.split(",")]

    names = None
    if args.names:
        names = [n.strip() for n in args.names.split(",")]
        if len(names) != len(indices):
            print(f"Error: {len(names)} names but {len(indices)} cells to extract", file=sys.stderr)
            sys.exit(1)

    os.makedirs(args.output, exist_ok=True)
    m = args.margin

    for out_idx, cell_idx in enumerate(indices):
        col = cell_idx % args.cols
        row = cell_idx // args.cols
        x1 = col * cell_w + m
        y1 = row * cell_h + m
        x2 = (col + 1) * cell_w - m
        y2 = (row + 1) * cell_h - m
        crop = img.crop((x1, y1, x2, y2))

        name = names[out_idx] if names else f"cell_{cell_idx}"
        out_path = os.path.join(args.output, f"{name}.png")
        crop.save(out_path)
        print(f"[{out_idx+1}/{len(indices)}] {name}.png ({crop.size[0]}x{crop.size[1]})", flush=True)

    print(f"\nDone! {len(indices)} cells saved to {args.output}", flush=True)


if __name__ == "__main__":
    main()
