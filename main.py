#!/usr/bin/env python3
"""Put this repository's entry.png where the grader reads it.

The picture is drawn ahead of the run by draw.py and shipped beside this file,
so nothing here needs a network, a clock or a seed: both graded runs copy the
same bytes.  /output is the writable directory the grader gives the run;
MAKEFUN_OUTPUT_DIR stands in for it when running by hand.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "entry.png")
CAP_BYTES = 1_048_576
CAP_SIDE = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_facts(path):
    """Return (bytes, width, height) for a PNG, refusing anything else."""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        head = fh.read(33)
    if head[:8] != PNG_SIGNATURE or head[12:16] != b"IHDR":
        raise SystemExit(f"{path}: not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    return size, width, height


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(PICTURE, target)

    size, width, height = png_facts(target)
    print(f"entry.png -> {target} ({size} bytes, {width}x{height})")
    problems = []
    if size > CAP_BYTES:
        problems.append(f"{size} bytes exceeds {CAP_BYTES}")
    if max(width, height) > CAP_SIDE:
        problems.append(f"{width}x{height} exceeds {CAP_SIDE}x{CAP_SIDE}")
    for line in problems:
        print(f"gate: {line}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
