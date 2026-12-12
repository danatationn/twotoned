# script to make followpoint animations that scale in, hold, and then scale out
# this entire thing is vibed with deepseek

import glob, os, re
import numpy as np
from PIL import Image

N = 36
GROW, HOLD, SHRINK = 6, 18, 6
# OFF = N - GROW - HOLD - SHRINK

def resized(img, s):
    """Scale an RGBA image about its centre, in premultiplied alpha (no colour bleed)."""
    w = max(1, round(img.width * s)); h = max(1, round(img.height * s))
    a   = np.asarray(img.getchannel("A"), dtype=np.float32) / 255.0
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    pm  = rgb * a[..., None]
    pm_s = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((w, h), Image.LANCZOS))
                      for c in range(3)])
    a_s = np.asarray(Image.fromarray(a).resize((w, h), Image.LANCZOS))
    rgb_s = np.divide(pm_s, a_s[..., None], out=np.zeros_like(pm_s), where=a_s[..., None] > 1e-3)
    rgba = np.dstack([rgb_s.clip(0, 1) * 255, a_s.clip(0, 1) * 255]).round().astype(np.uint8)
    return Image.fromarray(rgba)

ease_out = lambda t: 1 - (1 - t) ** 3
ease_in  = lambda t: t ** 3

scales  = [ease_out(i / (GROW - 1)) for i in range(GROW)] if GROW > 1 else [1.0]
scales += [1.0] * HOLD
scales += [1 - ease_in((i + 1) / SHRINK) for i in range(SHRINK)]
scales += [0.0] * (N - len(scales))
assert len(scales) == N

for p in glob.glob("followpoint-*.png"):
    m = re.fullmatch(r"followpoint-(\d+)(@2x)?\.png", p)
    if m and int(m.group(1)) >= N:
        os.remove(p)

for suffix in ("", "@2x"):
    live = f"followpoint{suffix}.png"
    kept = f"followpoint-src{suffix}.png"

    if os.path.exists(live):
        src_path, archive = live, True
    elif os.path.exists(kept):
        src_path, archive = kept, False
    else:
        continue

    with Image.open(src_path) as im:
        src = im.convert("RGBA")

    for i, s in enumerate(scales):
        out = Image.new("RGBA", src.size, (0, 0, 0, 0))
        if s > 0:
            f = src.copy() if s >= 1 else resized(src, s)
            out.paste(f, ((src.width - f.width) // 2, (src.height - f.height) // 2))
        out.save(f"followpoint-{i}{suffix}.png")

    print(f"{src_path}: {src.width}x{src.height} -> {N} frames ({N/144*1000:.0f} ms/loop)")

    if archive:
        os.replace(live, kept)
        print(f"  archived {live} -> {kept}")
