#!/usr/bin/env python3
"""Night Shift Operator — retro-futuristic mission patch entry.

Writes the finished 1024x1024 mission-patch illustration card to
/output/entry.png. The artwork (patch.png, shipped beside this file)
is an original circular embroidered patch: a robot operator in a
rounded helmet visor with one glowing orange eye, a cream crescent
moon and bold stars behind it, a tilted orange orbit ring, and a
small steaming coffee cup — flat deep navy / cream / orange / teal
screen-print palette, thick outlines, lettering that stays readable
at sleeve-patch size: "NIGHT SHIFT OPERATOR" around the top rim and
"EST. 03:00" along the bottom.

Standard library only, no network, fully deterministic: the same
bytes are written on every run.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate limit
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def find_artwork() -> Path:
    """Locate patch.png next to this script, else in the cwd."""
    here = Path(__file__).resolve().parent
    for candidate in (here / "patch.png", Path.cwd() / "patch.png"):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("patch.png not found beside main.py or in cwd")


def validate_png(data: bytes) -> None:
    """Fail loudly unless data is a 1024x1024 PNG within the size cap."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry is {len(data)} bytes, over the 1 MiB cap")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("artwork is not a PNG file")
    # IHDR is the first chunk: width and height are big-endian uint32
    # at byte offsets 16 and 20.
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(f"expected 1024x1024, got {width}x{height}")


def destination() -> Path:
    override = os.environ.get("ENTRY_OUTPUT")
    if override:
        return Path(override)
    return Path("/output/entry.png")


def main() -> int:
    data = find_artwork().read_bytes()
    validate_png(data)

    out = destination()
    try:
        write_atomically(out, data)
    except OSError:
        # Local runs without a writable /output fall back to ./output.
        out = Path("output/entry.png")
        write_atomically(out, data)

    # Read back and confirm the bytes on disk are exactly the artwork,
    # so a truncated or corrupted write can never pass silently.
    written = out.read_bytes()
    if written != data:
        raise IOError(f"{out} does not match the source artwork")
    digest = hashlib.sha256(written).hexdigest()
    print(f"wrote {out} ({len(written)} bytes, 1024x1024, sha256={digest})")
    return 0


def write_atomically(out: Path, data: bytes) -> None:
    """Write via a sibling temp file, then rename over the target."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(out)


if __name__ == "__main__":
    sys.exit(main())
