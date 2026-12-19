#!/usr/bin/env python3
"""Check byte-preserved TTFs in local Tuanjie webgl.data (macOS, UnityFS v8)."""
import argparse
import ctypes
import struct
from pathlib import Path

from fontTools.ttLib import TTFont


def decode(block, size, flags):
    mode = flags & 63
    if mode == 0 and size == len(block):
        return block
    if mode not in (2, 3) or not 0 < size <= 32 * 1024 * 1024:
        raise ValueError("Unsupported block size or codec")
    buffer = ctypes.create_string_buffer(size)
    unpack = ctypes.CDLL("/usr/lib/libcompression.dylib").compression_decode_buffer
    unpack.restype = ctypes.c_size_t
    # COMPRESSION_LZ4_RAW, with no dictionary.
    if unpack(buffer, size, block, len(block), None, 0x101) != size:
        raise ValueError("Incomplete LZ4 block")
    return buffer.raw


def unpack_first_bundle(data):
    start = data.index(b"UnityFS\0")
    if struct.unpack_from(">I", data, start + 8)[0] != 8:
        raise ValueError("Expected UnityFS v8")
    pos = data.index(b"\0", data.index(b"\0", start + 12) + 1) + 1
    total, packed, raw, flags = struct.unpack_from(">QIII", data, pos)
    if flags & 0x80 or start + total > len(data):
        raise ValueError("Expected a complete bundle with block info at the front")
    pos = start + ((pos - start + 20 + 15) & ~15)
    info = decode(data[pos:pos + packed], raw, flags)
    pos += packed
    if flags & 0x200:
        pos = start + ((pos - start + 15) & ~15)
    result = bytearray()
    for i in range(struct.unpack_from(">I", info, 16)[0]):
        raw, packed, flags = struct.unpack_from(">IIH", info, 20 + 10 * i)
        if pos + packed > start + total or len(result) + raw > 512 * 1024 * 1024:
            raise ValueError("Truncated or oversized bundle")
        result.extend(decode(data[pos:pos + packed], raw, flags))
        pos += packed
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--font", type=Path, action="append", required=True)
    parser.add_argument("--text", required=True)
    args = parser.parse_args()
    if not args.text.strip():
        parser.error("Supply visible text to test")
    assets = unpack_first_bundle(args.data.read_bytes())
    failed = False
    for path in args.font:
        with TTFont(path) as font:
            cmap = font.getBestCmap() or {}
            missing = sorted({ch for ch in args.text if not ch.isspace()
                              and cmap.get(ord(ch)) in (None, ".notdef")})
        embedded = path.read_bytes() in assets
        print(f"{args.data.name} {path.name} embedded={embedded} missing={missing}")
        failed |= not embedded or bool(missing)
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
