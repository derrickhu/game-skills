"""Read-only lower contour check for assets with intentionally dark or saturated feet."""
import argparse
import json
from pathlib import Path

from PIL import Image


def measure(path):
    with Image.open(path) as source:
        image = source.convert("RGBA")
    pixels = image.load()
    sampled = pale = longest = current = 0
    for x in range(image.width):
        for y in range(image.height - 1, -1, -1):
            r, g, b, alpha = pixels[x, y]
            if alpha < 128:
                continue
            sampled += 1
            low, high = min(r, g, b), max(r, g, b)
            if low > 165 and high - low < 40:
                pale += 1
                current += 1
                longest = max(longest, current)
            else:
                current = 0
            break
        else:
            current = 0
    if not sampled:
        raise ValueError(f"No lower edge with alpha >= 128 in {path.name}")
    return dict(file=path.name, columns=sampled, pale=pale, longest_run=longest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+")
    for item in parser.parse_args().images:
        print(json.dumps(measure(item), ensure_ascii=False))
