#!/usr/bin/env python3
"""
Crop transparent margins from RGBA PNG images.

Usage:
    python3 crop_trim.py <input> [-o output] [--padding N]
    python3 crop_trim.py <input_dir> [-o output_dir] [--padding N]

Single file:
    python3 crop_trim.py hero.png -o hero_trimmed.png
    python3 crop_trim.py hero.png --padding 8

Batch (directory):
    python3 crop_trim.py ./nobg/ -o ./final/
    python3 crop_trim.py ./nobg/ -o ./final/ --padding 4
"""
import argparse
import os
import sys
from PIL import Image


def trim_image(img: Image.Image, padding: int = 4) -> Image.Image:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    bbox = img.getbbox()
    if not bbox:
        return img
    x1 = max(0, bbox[0] - padding)
    y1 = max(0, bbox[1] - padding)
    x2 = min(img.width, bbox[2] + padding)
    y2 = min(img.height, bbox[3] + padding)
    return img.crop((x1, y1, x2, y2))


def process_file(input_path: str, output_path: str, padding: int):
    img = Image.open(input_path)
    cropped = trim_image(img, padding)
    cropped.save(output_path, "PNG")
    print(f"{os.path.basename(input_path)}: {img.size} -> {cropped.size}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Crop transparent margins from RGBA PNGs")
    parser.add_argument("input", help="Input file or directory")
    parser.add_argument("-o", "--output", help="Output file or directory (default: overwrite input)")
    parser.add_argument("--padding", type=int, default=4, help="Padding pixels around content (default: 4)")
    args = parser.parse_args()

    if os.path.isdir(args.input):
        out_dir = args.output or args.input
        os.makedirs(out_dir, exist_ok=True)
        files = sorted(f for f in os.listdir(args.input) if f.lower().endswith(".png"))
        for i, fname in enumerate(files):
            in_path = os.path.join(args.input, fname)
            out_path = os.path.join(out_dir, fname)
            process_file(in_path, out_path, args.padding)
        print(f"\nDone! {len(files)} files processed -> {out_dir}", flush=True)
    elif os.path.isfile(args.input):
        out_path = args.output or args.input
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        process_file(args.input, out_path, args.padding)
    else:
        print(f"Error: {args.input} not found", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
