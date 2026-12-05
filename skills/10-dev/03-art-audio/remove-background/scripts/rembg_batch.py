#!/usr/bin/env python3
"""Batch background removal using rembg + BiRefNet."""
import argparse
import glob
import os
import sys
import time

os.environ["OMP_NUM_THREADS"] = "8"

from PIL import Image
from rembg import new_session, remove

EXTENSIONS = ("*.png", "*.jpg", "*.jpeg", "*.webp")


def clean_alpha_dust(img: Image.Image, cutoff: int) -> Image.Image:
    """Zero out faint semi-transparent dust below cutoff to eliminate white halo specks."""
    if cutoff <= 0:
        return img
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    a = a.point(lambda v: 0 if v < cutoff else v)
    return Image.merge("RGBA", (r, g, b, a))


def main():
    parser = argparse.ArgumentParser(description="Batch remove background from images (BiRefNet default)")
    parser.add_argument("input_dir", help="Input directory containing images")
    parser.add_argument("-o", "--output-dir", help="Output directory (default: <input_dir>_nobg)")
    parser.add_argument(
        "-m", "--model", default="birefnet-general",
        choices=["birefnet-general", "birefnet-general-lite", "isnet-anime", "u2net"],
        help="Model to use (default: birefnet-general)",
    )
    parser.add_argument(
        "--alpha-cutoff", type=int, default=12,
        help="Zero out alpha pixels below this threshold (0-255, default: 12; 0 disables)",
    )
    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"Error: directory not found: {args.input_dir}", flush=True)
        sys.exit(1)

    if args.output_dir is None:
        args.output_dir = args.input_dir.rstrip("/") + "_nobg"
    os.makedirs(args.output_dir, exist_ok=True)

    files = []
    for ext in EXTENSIONS:
        files.extend(glob.glob(os.path.join(args.input_dir, ext)))
    files.sort()

    if not files:
        print(f"No images found in {args.input_dir}", flush=True)
        sys.exit(0)

    providers = ["CPUExecutionProvider"]

    print(f"Model: {args.model} | Images: {len(files)} | alpha_cutoff={args.alpha_cutoff}", flush=True)
    t0 = time.time()
    session = new_session(args.model, providers=providers)
    print(f"Model loaded in {time.time() - t0:.1f}s", flush=True)

    for i, fpath in enumerate(files):
        fname = os.path.splitext(os.path.basename(fpath))[0] + ".png"
        out_path = os.path.join(args.output_dir, fname)
        t = time.time()
        inp = Image.open(fpath)
        out = remove(inp, session=session)
        out = clean_alpha_dust(out, args.alpha_cutoff)
        out.save(out_path, "PNG")
        elapsed = time.time() - t
        size_kb = os.path.getsize(out_path) / 1024
        print(f"[{i + 1}/{len(files)}] {os.path.basename(fpath)} -> {fname} ({elapsed:.1f}s, {size_kb:.0f} KB)", flush=True)

    total = time.time() - t0
    print(f"\nDone! {len(files)} images processed in {total:.1f}s", flush=True)
    print(f"Output: {args.output_dir}", flush=True)


if __name__ == "__main__":
    main()
