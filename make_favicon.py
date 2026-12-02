#!/usr/bin/env python3
"""Generate the History of Haiti favicon set.

Brand (from index.html): the Haiti flag — blue over red with a white centre
panel (here a simplified palm hint stands in for the coat of arms, which is
illegible below ~24px). Palette:
  --haiti-blue #00209f, --haiti-red #d21034, --cream #f5f0e8.

Mark is drawn in a 32-unit design space, supersampled, then LANCZOS-downscaled
per size so each frame gets its own AA.

Usage:
  python3 make_favicon.py            # (re)generate the full set
  python3 make_favicon.py --check    # print metrics, write nothing
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent

HAITI_BLUE = (0, 32, 159)      # #00209f
HAITI_RED = (210, 16, 52)      # #d21034
WHITE = (255, 255, 255)
GREEN = (0, 110, 50)           # palm fronds
BROWN = (96, 60, 32)           # palm trunk

SS = 8  # supersample factor


def _sc(v: float) -> int:
    return round(v * SS)


def draw_mark(size_units: int = 32) -> Image.Image:
    W = size_units * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # rounded tile = the flag itself, full-bleed
    d.rounded_rectangle([_sc(0.5), _sc(0.5), _sc(31.5), _sc(31.5)],
                        radius=_sc(5), fill=WHITE + (255,))
    # blue top band, red bottom band (equal halves; seam at unit 16)
    d.rectangle([_sc(1), _sc(1), _sc(31), _sc(16)], fill=HAITI_BLUE + (255,))
    d.rectangle([_sc(1), _sc(16), _sc(31), _sc(31)], fill=HAITI_RED + (255,))
    # white centre panel (straddles the seam)
    d.rectangle([_sc(11), _sc(11), _sc(21), _sc(21)], fill=WHITE + (255,))

    # simplified palm (coat-of-arms hint): trunk + three fronds
    d.rectangle([_sc(15.6), _sc(14), _sc(16.4), _sc(20)], fill=BROWN + (255,))
    for ex, ey in ((13.5, 14.5), (18.5, 14.5), (16, 12.5)):
        d.ellipse([_sc(ex - 1.8), _sc(ey - 1.4), _sc(ex + 1.8), _sc(ey + 1.4)],
                  fill=GREEN + (255,))

    return img


def _ink_coverage(im: Image.Image) -> float:
    hist = im.getchannel("A").histogram()
    return 1.0 - hist[0] / sum(hist)


def _write_ico(frames: list[tuple[int, Image.Image]], path: Path) -> None:
    import io

    entries = []
    for size, im in frames:
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        entries.append((buf.getvalue(), size, size))
    with path.open("wb") as f:
        f.write(struct.pack("<HHH", 0, 1, len(entries)))
        offset = 6 + 16 * len(entries)
        for png, w, h in entries:
            f.write(struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(png), offset))
            offset += len(png)
        for png, _, _ in entries:
            f.write(png)


def build(check: bool = False) -> None:
    mark = draw_mark(32)
    sizes = {"favicon-16.png": 16, "favicon-32.png": 32, "favicon-48.png": 48,
             "apple-touch-icon.png": 180}
    rendered = {n: mark.resize((s, s), Image.LANCZOS) for n, s in sizes.items()}

    if check:
        for name, size in sizes.items():
            print(f"{name:22s} {size}x{size}  ink={_ink_coverage(rendered[name]):.1%}")
        return

    for name, im in rendered.items():
        im.save(ROOT / name)
    _write_ico(
        [(16, rendered["favicon-16.png"]), (32, rendered["favicon-32.png"]),
         (48, rendered["favicon-48.png"])],
        ROOT / "favicon.ico",
    )
    print("wrote favicon-16/32/48.png, apple-touch-icon.png, favicon.ico")


if __name__ == "__main__":
    build(check="--check" in sys.argv)
