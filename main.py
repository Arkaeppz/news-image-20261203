"""make.fun news-image entry: Thursday 3 December 2026 in one image.

The picture itself is entry.png beside this file; draw.py in this repository
is the program that drew it. This entrypoint's whole job is to place those
exact bytes at /output/entry.png, unchanged, every run: the grader runs the
program twice and both runs must write the same bytes.

Outside the grader's container, MAKEFUN_OUTPUT_DIR stands in for /output:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def picture_warnings(data: bytes) -> list[str]:
    """One line per gate limit the picture is past; none when it is within them.

    The gate checks the whole file besides, so passing here is no promise;
    it only names, on stderr, a picture that is already too big, too wide,
    too tall, or not a PNG or JPEG at all.
    """
    out = []
    if len(data) > MAX_BYTES:
        out.append(f"picture cap: {len(data):,} bytes is past {MAX_BYTES:,}")
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", data[16:24])
    elif data[:2] == b"\xff\xd8":
        width = height = None
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                height, width = struct.unpack(">HH", data[i + 5 : i + 9])
                break
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
            else:
                i += 2 + struct.unpack(">H", data[i + 2 : i + 4])[0]
        if width is None:
            return out + ["picture: no JPEG frame header found"]
    else:
        return out + ["picture: not a PNG or a JPEG"]
    if width > MAX_SIDE or height > MAX_SIDE:
        out.append(f"picture cap: {width}x{height} is past {MAX_SIDE}x{MAX_SIDE}")
    return out


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "entry.png"), "rb") as fh:
        data = fh.read()
    for line in picture_warnings(data):
        print(line, file=sys.stderr)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
