#!/usr/bin/env python3
"""Generate the chibi whale-maid face decal texture (RGBA, alpha = feature mask).

Mapping (shared with the Blender decal mesh):
    u = (az - AZ0) / (AZ1 - AZ0)      az in degrees, 0 = front, + = character's left
    v = (EL1 - el) / (EL1 - EL0)      el in degrees, image row 0 at the top
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

AZ0, AZ1 = -62.0, 62.0
EL0, EL1 = -52.0, 44.0

SS = 3
W0, H0 = 1240, 960
W, H = W0 * SS, H0 * SS
OUT = "/Users/wz/Documents/whale-maid-3d/tex"

LASH = (26, 24, 46, 255)
LASH2 = (48, 46, 82, 255)
IRIS_TOP = (30, 32, 88)
IRIS_MID = (52, 112, 190)
IRIS_LOW = (120, 198, 236)
IRIS_DEEP = (18, 22, 62)
WHITE = (255, 255, 255, 255)


def spline(pts, closed=True, n=400):
    p = list(pts)
    if closed:
        p = [p[-1]] + p + [p[0], p[1]]
    else:
        p = [p[0]] + p + [p[-1]]
    out = []
    segs = len(p) - 3
    for i in range(n):
        u = i / max(1, n) * segs
        k = min(int(u), segs - 1)
        t = u - k
        p0, p1, p2, p3 = p[k], p[k + 1], p[k + 2], p[k + 3]
        t2, t3 = t * t, t * t * t
        def cr(a, b, c, d):
            return 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 +
                          (-a + 3 * b - 3 * c + d) * t3)
        out.append((cr(p0[0], p1[0], p2[0], p3[0]), cr(p0[1], p1[1], p2[1], p3[1])))
    return out


def vgrad(w, h, stops):
    im = Image.new("RGB", (1, h))
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t <= t1:
                k = (t - t0) / max(1e-6, t1 - t0)
                c = tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3))
                break
        px[0, y] = c
    return im.resize((max(1, w), max(1, h)), Image.BILINEAR)


def tapered(img, pts, w0, w1, color, power=1.0):
    d = ImageDraw.Draw(img)
    n = len(pts)
    for i in range(n - 1):
        t = i / max(1, n - 2)
        w = w0 + (w1 - w0) * (t ** power)
        d.line([pts[i], pts[i + 1]], fill=color, width=max(1, int(round(w))))
        r = w * 0.5
        d.ellipse([pts[i][0] - r, pts[i][1] - r, pts[i][0] + r, pts[i][1] + r], fill=color)


TOP = [(-1.00, -0.16), (-0.76, 0.56), (-0.40, 0.90), (0.02, 0.98),
       (0.48, 0.86), (0.84, 0.50), (1.02, 0.02)]
BOT = [(0.90, -0.44), (0.52, -0.84), (0.04, -0.96), (-0.46, -0.90),
       (-0.82, -0.62), (-1.00, -0.16)]


def draw_eye(size_px, flip=1.0):
    """size_px: (w,h) of the eye opening. Returns RGBA canvas with margin."""
    ew, eh = size_px
    cw = int(ew * 1.75)
    ch = int(eh * 1.75)
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ox, oy = cw / 2, ch / 2

    def L(x, y):
        return (ox + x * ew * 0.5 * flip, oy - y * eh * 0.5)

    top = spline([L(x, y) for x, y in TOP], closed=False, n=200)
    bot = spline([L(x, y) for x, y in BOT], closed=False, n=160)
    outline = top + bot
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).polygon(outline, fill=255)

    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(outline, fill=(253, 251, 255, 255))

    # ---- iris
    icx, icy = L(0.02, 0.045)
    irx, iry = ew * 0.455, eh * 0.510
    ibox = [icx - irx, icy - iry, icx + irx, icy + iry]
    ig = vgrad(int(irx * 2), int(iry * 2),
               [(0.0, IRIS_TOP), (0.30, (44, 88, 168)), (0.58, IRIS_MID),
                (0.84, IRIS_LOW), (1.0, (188, 236, 250))])
    imask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(imask).ellipse(ibox, fill=255)
    iris = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    iris.paste(ig, (int(ibox[0]), int(ibox[1])))
    iris = Image.composite(iris, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), imask)
    layer = Image.alpha_composite(layer, iris)
    d = ImageDraw.Draw(layer)

    # bottom reflected light (behind pupil)
    sp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(sp).ellipse([ibox[0] + irx * 0.10, ibox[1] + iry * 0.62,
                                ibox[2] - irx * 0.10, ibox[3] - iry * 0.02],
                               fill=(178, 234, 252, 95))
    sp = sp.filter(ImageFilter.GaussianBlur(irx * 0.10))
    spm = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(spm).ellipse(ibox, fill=255)
    layer = Image.alpha_composite(layer, Image.composite(sp, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), spm))
    d = ImageDraw.Draw(layer)

    # dark limbal rim
    d.ellipse(ibox, outline=IRIS_DEEP, width=max(2, int(irx * 0.15)))
    # pupil
    prx, pry = irx * 0.30, iry * 0.33
    d.ellipse([icx - prx, icy - pry, icx + prx, icy + pry], fill=(9, 11, 34, 255))
    ring = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([icx - prx * 1.9, icy - pry * 1.95, icx + prx * 1.9, icy + pry * 2.1],
                                 outline=(44, 94, 178, 110), width=max(2, int(irx * 0.06)))
    ring = ring.filter(ImageFilter.GaussianBlur(irx * 0.055))
    layer = Image.alpha_composite(layer, ring)
    d = ImageDraw.Draw(layer)

    # highlights
    hl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hl)
    hx, hy = L(-0.30, 0.46)
    rx, ry = ew * 0.115, eh * 0.145
    dh.ellipse([hx - rx, hy - ry, hx + rx, hy + ry], fill=WHITE)
    hx2, hy2 = L(0.36, -0.56)
    r2 = ew * 0.058
    dh.ellipse([hx2 - r2, hy2 - r2 * 1.1, hx2 + r2, hy2 + r2 * 1.1], fill=(250, 254, 255, 240))
    hx3, hy3 = L(0.54, 0.34)
    r3 = ew * 0.024
    dh.ellipse([hx3 - r3, hy3 - r3, hx3 + r3, hy3 + r3], fill=(255, 255, 255, 190))
    hl = hl.filter(ImageFilter.GaussianBlur(ew * 0.004))
    layer = Image.alpha_composite(layer, hl)

    layer = Image.composite(layer, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), mask)
    canvas.alpha_composite(layer)

    # ---- lashes
    lash = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    tapered(lash, top, ew * 0.022, ew * 0.080, LASH, power=0.85)
    op = spline([L(1.02, 0.02), L(1.12, -0.06), L(1.20, -0.18)], closed=False, n=24)
    tapered(lash, op, ew * 0.064, ew * 0.008, LASH)
    tapered(lash, spline([L(-1.00, -0.16), L(-1.05, -0.28)], closed=False, n=10),
            ew * 0.020, ew * 0.004, LASH)
    ll = spline([L(0.62, -0.70), L(0.30, -0.90), L(-0.05, -0.96)], closed=False, n=60)
    tapered(lash, ll, ew * 0.014, ew * 0.026, LASH2)
    canvas.alpha_composite(lash)

    # eyelid crease
    cr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cp = spline([L(-0.58, 0.96), L(-0.12, 1.14), L(0.40, 1.06), L(0.78, 0.82)], closed=False, n=80)
    tapered(cr, cp, ew * 0.006, ew * 0.016, (126, 96, 120, 105))
    cr = cr.filter(ImageFilter.GaussianBlur(ew * 0.014))
    canvas.alpha_composite(cr)
    return canvas


def brow(face, cx, cy, wid, hei, flip=1.0):
    pts = [(-1.0, -0.12), (-0.45, 0.60), (0.08, 0.78), (0.62, 0.56), (1.0, 0.08)]
    pp = [(cx + x * wid * 0.5 * flip, cy - y * hei * 0.5) for x, y in pts]
    tapered(face, spline(pp, closed=False, n=160), wid * 0.032, wid * 0.050, (66, 56, 104, 160))


def blush(face, cx, cy, rw, rh):
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    for k in range(8):
        d.ellipse([cx - rw * (1 - k * 0.09), cy - rh * (1 - k * 0.09),
                   cx + rw * (1 - k * 0.09), cy + rh * (1 - k * 0.09)],
                  fill=(255, 122, 146, max(0, 40 - k * 4)))
    b = b.filter(ImageFilter.GaussianBlur(W * 0.010))
    face.alpha_composite(b)


def mouth(face, cx, cy, w, h):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ctrl = [(-1.0, 0.50), (-0.52, 0.02), (0.0, -0.14), (0.52, 0.02), (1.0, 0.50),
            (0.48, -0.52), (0.0, -0.96), (-0.48, -0.52)]
    poly = [(cx + x * w * 0.5, cy - y * h * 0.5) for x, y in ctrl]
    d.polygon(spline(poly, closed=True, n=320), fill=(120, 52, 70, 255))
    d.ellipse([cx - w * 0.24, cy + h * 0.02, cx + w * 0.24, cy + h * 0.40], fill=(224, 120, 136, 255))
    d.line([(cx - w * 0.50, cy - h * 0.14), (cx, cy - h * 0.30), (cx + w * 0.50, cy - h * 0.14)],
           fill=(92, 38, 54, 255), width=max(2, int(w * 0.05)), joint="curve")
    face.alpha_composite(layer)


def P(az, el):
    return ((az - AZ0) / (AZ1 - AZ0) * W, (EL1 - el) / (EL1 - EL0) * H)


def S(deg, axis="az"):
    return deg / (AZ1 - AZ0) * W if axis == "az" else deg / (EL1 - EL0) * H


def build():
    face = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ew, eh = S(27), S(31, "el")
    for sgn in (-1, 1):
        cx, cy = P(sgn * 19.0, -9.5)
        e = draw_eye((int(ew), int(eh)), flip=sgn)
        face.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
        bx, by = P(sgn * 19.2, 7.5)
        brow(face, bx, by, S(19), S(5.5, "el"), flip=sgn)
        px, py = P(sgn * 31.0, -21.5)
        blush(face, px, py, S(8.0), S(5.5, "el"))
    mx, my = P(0.0, -27.0)
    mouth(face, mx, my, S(9.6), S(6.8, "el"))
    small = face.resize((W0, H0), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    small.save(os.path.join(OUT, "face.png"))
    print("wrote", os.path.join(OUT, "face.png"), small.size)


if __name__ == "__main__":
    build()
