#!/usr/bin/env python3
"""Single image background removal using rembg + BiRefNet."""
import argparse
import os
import sys
import time

os.environ["OMP_NUM_THREADS"] = "8"

from PIL import Image
from rembg import new_session, remove


def clean_alpha_dust(img: Image.Image, cutoff: int) -> Image.Image:
    """Zero out faint semi-transparent dust below cutoff to eliminate white halo specks."""
    if cutoff <= 0:
        return img
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    a = a.point(lambda v: 0 if v < cutoff else v)
    return Image.merge("RGBA", (r, g, b, a))


def main():
    parser = argparse.ArgumentParser(description="Remove background from an image (BiRefNet default)")
    parser.add_argument("input", help="Input image path")
    parser.add_argument("-o", "--output", help="Output PNG path (default: <input>_nobg.png)")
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

    if not os.path.isfile(args.input):
        print(f"Error: file not found: {args.input}", flush=True)
        sys.exit(1)

    if args.output is None:
        base, _ = os.path.splitext(args.input)
        args.output = f"{base}_nobg.png"

    providers = ["CPUExecutionProvider"]

    print(f"Model: {args.model} | alpha_cutoff={args.alpha_cutoff}", flush=True)
    t0 = time.time()
    session = new_session(args.model, providers=providers)
    t1 = time.time()
    print(f"Loaded in {t1 - t0:.1f}s", flush=True)

    inp = Image.open(args.input)
    print(f"Input: {inp.size} — removing background...", flush=True)
    out = remove(inp, session=session)
    out = clean_alpha_dust(out, args.alpha_cutoff)
    t2 = time.time()
    print(f"Inference: {t2 - t1:.1f}s | Total: {t2 - t0:.1f}s", flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    out.save(args.output, "PNG")
    print(f"Saved: {args.output} ({os.path.getsize(args.output) / 1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
