#!/usr/bin/env python3
"""Composite renders into a contact sheet on a light background."""
import sys, os
from PIL import Image, ImageDraw

OUT = "/Users/wz/Documents/whale-maid-3d/renders"


def sheet(names, dest, bg=(0.93, 0.94, 0.96), cols=None, pad=8, label=True):
    ims = []
    for n in names:
        p = os.path.join(OUT, n)
        if not os.path.exists(p):
            print("missing", p)
            continue
        ims.append((n, Image.open(p).convert("RGBA")))
    if not ims:
        return
    cols = cols or len(ims)
    rows = (len(ims) + cols - 1) // cols
    w = max(i.width for _, i in ims)
    h = max(i.height for _, i in ims)
    W = cols * w + pad * (cols + 1)
    H = rows * h + pad * (rows + 1)
    canvas = Image.new("RGB", (W, H), tuple(int(c * 255) for c in bg))
    d = ImageDraw.Draw(canvas)
    for k, (n, im) in enumerate(ims):
        r, c = divmod(k, cols)
        x = pad + c * (w + pad)
        y = pad + r * (h + pad)
        bgim = Image.new("RGBA", im.size, (0, 0, 0, 0))
        canvas.paste(im, (x, y), im)
        if label:
            d.text((x + 6, y + 6), n.replace(".png", ""), fill=(60, 60, 70))
    canvas.save(dest)
    print("->", dest, canvas.size)


if __name__ == "__main__":
    args = sys.argv[1:]
    dest = args[0]
    sheet(args[1:], dest, cols=len(args) - 1)
