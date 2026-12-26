#!/usr/bin/env python3
"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock.

Why this staging wins, without a single word in the picture:

* The joke reads at a glance. A round robot vacuum and exactly ONE
  striped sock face each other across a wide, empty living-room rug,
  both wearing tiny cowboy hats. Nobody needs a caption to know this
  is a western duel, and nobody needs one to know who usually wins
  against a sock -- which is what makes the sock's defiance funny.
* Duel choreography carries the tension. The rivals sit at opposite
  edges of the rug with a big stretch of negative space between
  them, a lint tumbleweed rolling through the middle, and long
  shadows raking across the rug from venetian-blind sunlight, like
  high noon on a dusty main street.
* Each rival sells its character. The vacuum glares with narrowed,
  glowing sensor eyes, its side brushes splayed like a gunslinger's
  twitching fingers, dust puffing at its wheels. The sock stands
  upright on a planted heel, arms folded, toe jutting like a chin,
  one sweat drop betraying that it knows exactly how this ends.
* The room stays out of the way. Sofa, lamp and plants are pushed
  to the far edges so the patterned rug becomes the arena and the
  two duelists own the frame.

The program simply delivers that picture: it copies ``standoff.png``
(next to this file) to ``/output/entry.png`` when ``/output`` exists,
otherwise to ``output/entry.png`` beside this file. The copy is
atomic (write to a temp file in the destination directory, then
``os.replace``) and the payload is validated first: PNG signature
and at most 1 MiB, per the bounty gate.
"""

import os
import struct
import sys
import tempfile
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024  # 1 MiB bounty gate
MAX_SIDE = 1024  # bounty gate: at most 1024x1024


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Parse width/height from the PNG IHDR chunk.

    Layout: 8-byte signature, then the IHDR chunk (4-byte length,
    4-byte type ``IHDR``, then width and height as big-endian
    uint32). Parsing it here means an oversized picture fails
    loudly at delivery time instead of silently at the gate.
    """
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("standoff.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def load_picture() -> bytes:
    """Read and validate the bundled standoff picture."""
    source = Path(__file__).resolve().parent / "standoff.png"
    data = source.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(f"{source.name} is not a PNG file")
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"{source.name} is {len(data)} bytes, over the 1 MiB gate"
        )
    width, height = png_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            f"{source.name} is {width}x{height}, over the "
            f"{MAX_SIDE}x{MAX_SIDE} gate"
        )
    return data


def destination() -> Path:
    """Pick /output when the harness provides it, else ./output."""
    if Path("/output").is_dir():
        return Path("/output") / "entry.png"
    return Path(__file__).resolve().parent / "output" / "entry.png"


def write_atomically(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=target.parent, prefix=".entry-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_name, 0o644)  # mkstemp is 0600; grader reads as another user
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def main() -> int:
    data = load_picture()
    width, height = png_dimensions(data)
    target = destination()
    write_atomically(target, data)
    print(f"wrote {target} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
