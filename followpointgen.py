#!/usr/bin/env python3

# THIS IS VIBED WITH DEEPSEEK !!

"""followpointgen.py -- grow / hold / shrink / hold followpoint for osu!lazer.

Run from the skin folder:

    python3 followpointgen.py

Reads   followpoint-src.png / followpoint-src@2x.png   (archived originals)
        followpoint.png     / followpoint@2x.png       (archived on first run)
Writes  followpoint-<i>.png / followpoint-<i>@2x.png

osu! builds the name as "<base>-<i>" and only then appends "@2x", so the
@2x frames must be followpoint-0@2x.png -- never followpoint@2x-0.png.
"""

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# ------------------------------------------------------------------ knobs
N      = 36   # frames in one loop
GROW   = 6    # 0 -> full size
HOLD   = 18   # full size
SHRINK = 6    # full size -> 0
# OFF = N - GROW - HOLD - SHRINK  (the final invisible hold)

MIN_SCALE = 0.0   # size of the off frames
# -------------------------------------------------------------------------

FOLDER = Path(__file__).resolve().parent
MAX_SIZE = {1: (128, 64), 2: (256, 128)}   # osu! crops followpoints to this


def resize_premultiplied(img, scale, canvas):
    """Scale `img` about the canvas centre, keeping its colour intact."""
    w, h = img.size
    tw = max(1, int(round(w * scale)))
    th = max(1, int(round(h * scale)))

    # premultiply, so resampling never pulls transparent black into the edges
    a = np.asarray(img, dtype=np.float64) / 255.0
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    small = Image.fromarray((pm * 255.0).round().astype(np.uint8))
    small = small.resize((tw, th), Image.LANCZOS)

    # unpremultiply
    b = np.asarray(small, dtype=np.float64) / 255.0
    alpha = b[..., 3:4]
    rgb = np.clip(b[..., :3] / np.where(alpha > 0, alpha, 1.0), 0.0, 1.0)
    sprite = Image.fromarray((np.dstack([rgb, alpha]) * 255.0).round().astype(np.uint8))

    frame = Image.new("RGBA", canvas, (0, 0, 0, 0))
    frame.paste(sprite, ((canvas[0] - tw) // 2, (canvas[1] - th) // 2))
    return frame


def scale_sequence(n, grow, hold, shrink, lo):
    off = n - grow - hold - shrink
    if grow < 1 or hold < 1 or shrink < 1 or off < 0:
        sys.exit(f"bad phases: N={n} GROW={grow} HOLD={hold} SHRINK={shrink}")

    ease_out = lambda t: 1.0 - (1.0 - t) ** 3
    ease_in = lambda t: t ** 3

    grow_ts = [i / (grow - 1) for i in range(grow)] if grow > 1 else [1.0]

    seq  = [lo + (1.0 - lo) * ease_out(t) for t in grow_ts]
    seq += [1.0] * hold
    seq += [lo + (1.0 - lo) * (1.0 - ease_in((i + 1) / shrink)) for i in range(shrink)]
    seq += [lo] * off
    return seq


def source_for(scale):
    suffix = "@2x" if scale == 2 else ""
    archived = FOLDER / f"followpoint-src{suffix}.png"
    original = FOLDER / f"followpoint{suffix}.png"
    if original.is_file():
        original.replace(archived)      # keep the original out of osu!'s way
        return archived
    return archived if archived.is_file() else None


def cleanup(n):
    removed = []
    for p in sorted(FOLDER.glob("followpoint*.png")):
        name = p.name
        if re.fullmatch(r"followpoint-src(@2x)?\.png", name):
            continue
        m = re.fullmatch(r"followpoint-(\d+)(@2x)?\.png", name)
        if m:
            if int(m.group(1)) >= n:
                p.unlink()
                removed.append(name)
        elif re.fullmatch(r"followpoint@2x-\d+\.png", name):
            p.unlink()                  # files from the broken naming
            removed.append(name)
    return removed


def main():
    seq = scale_sequence(N, GROW, HOLD, SHRINK, MIN_SCALE)

    sources = []
    for scale in (1, 2):
        src = source_for(scale)
        if src is not None:
            sources.append((scale, src))
    if not sources:
        sys.exit(f"no followpoint.png or followpoint@2x.png in {FOLDER}")

    for name in cleanup(N):
        print(f"removed stale {name}")

    for scale, src in sources:
        img = Image.open(src).convert("RGBA")
        canvas = img.size
        cap = MAX_SIZE[scale]
        if canvas[0] > cap[0] or canvas[1] > cap[1]:
            print(f"warning: {src.name} is {canvas[0]}x{canvas[1]}, "
                  f"osu! will crop it to {cap[0]}x{cap[1]}")

        suffix = "@2x" if scale == 2 else ""
        blank = Image.new("RGBA", canvas, (0, 0, 0, 0))
        for i, s in enumerate(seq):
            frame = blank.copy() if s <= 0 else resize_premultiplied(img, s, canvas)
            frame.save(FOLDER / f"followpoint-{i}{suffix}.png")

        print(f"{src.name}: {N} frames, {canvas[0]}x{canvas[1]} canvas")

    print(f"\n{N} frames, {GROW}+{HOLD}+{SHRINK}+{N - GROW - HOLD - SHRINK} "
          f"(grow/hold/shrink/off)")
    print(f"  no AnimationFramerate   -> {1000 / N:.1f} ms/frame, 1000 ms loop")
    for r in (30, 60, 144):
        print(f"  AnimationFramerate: {r:<4} -> {1000 / r:.1f} ms/frame, {N * 1000 / r:.0f} ms loop")


if __name__ == "__main__":
    main()
