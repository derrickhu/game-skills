#!/usr/bin/env python3
"""Single image background removal using rembg + BiRefNet."""
import argparse
import os
import sys
import time

os.environ["OMP_NUM_THREADS"] = "8"

from PIL import Image
from rembg import new_session, remove


def main():
    parser = argparse.ArgumentParser(description="Remove background from an image")
    parser.add_argument("input", help="Input image path")
    parser.add_argument("-o", "--output", help="Output PNG path (default: <input>_nobg.png)")
    parser.add_argument(
        "-m", "--model", default="birefnet-general",
        choices=["birefnet-general", "birefnet-general-lite", "u2net", "isnet-anime"],
        help="Model to use (default: birefnet-general)",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: file not found: {args.input}", flush=True)
        sys.exit(1)

    if args.output is None:
        base, _ = os.path.splitext(args.input)
        args.output = f"{base}_nobg.png"

    providers = ["CPUExecutionProvider"]

    print(f"Model: {args.model}", flush=True)
    t0 = time.time()
    session = new_session(args.model, providers=providers)
    t1 = time.time()
    print(f"Loaded in {t1 - t0:.1f}s", flush=True)

    inp = Image.open(args.input)
    print(f"Input: {inp.size} — removing background...", flush=True)
    out = remove(inp, session=session)
    t2 = time.time()
    print(f"Inference: {t2 - t1:.1f}s | Total: {t2 - t0:.1f}s", flush=True)

    out.save(args.output)
    print(f"Saved: {args.output} ({os.path.getsize(args.output) / 1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
