"""Sporez artwork, drawn from code (Pillow + NumPy). Everything here is original: a glass bulb with a ceramic note
ring, a twelve-branch plant that grows frame by frame, bead sliders, paper knobs and a helix. make_skin.py lays it out.

Angles are screen angles in degrees: 0 = right, 90 = down, 180 = left, 270 = up (clockwise on screen).
"""
import math, random
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = Path(__file__).resolve().parent
SS = 3                                   # supersampling for line art

# ---- palette -------------------------------------------------------------------------------------------------
ALU = (176, 178, 181)                    # brushed aluminium, mid tone
INK = (34, 36, 40)                       # print on aluminium and paper
SOFT = (74, 78, 84)                      # second-level print (names), 4.5:1 on ALU
CREAM = (236, 235, 214)                  # display windows
PAPER = (247, 246, 241)
LEAF = (88, 226, 74)
LED = (96, 240, 96)
NOTES = "C C# D D# E F F# G G# A A# B".split()

# ---- bulb geometry (shared by GROW and BRANCH) ------------------------------------------------------------------
GLASS = 180                              # glass radius
RING0, RING1 = 185, 227                  # ceramic ring, inner and outer radius
TRACK = 257                              # radius of the arc sliders
HALF = 240                               # half size of the bulb tile (ring + shadow)
PLANT_FRAMES, PULSE_FRAMES, ARC_FRAMES = 16, 12, 25     # PLANT and PULSE match Sporez.cpp


def branch_angle(b):
    """Branch 1 (C) points down, then clockwise on screen: C# lower left, D# left, F# up, A right."""
    return 90 + 30 * b


@lru_cache(None)
def font(size, kind="sans"):
    name = {"sans": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "serif": "DejaVuSerif.ttf", "serifb": "DejaVuSerif-Bold.ttf"}[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def text(im, xy, s, size=24, col=INK, anchor="lm", kind="sans"):
    ImageDraw.Draw(im).text(xy, s, font=font(size, kind), fill=col, anchor=anchor)


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def grid(w, h, cx=None, cy=None):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - (w / 2 if cx is None else cx) + .5, yy - (h / 2 if cy is None else cy) + .5
    return dx, dy, np.sqrt(dx * dx + dy * dy)


def rgba(rgb, alpha):
    """rgb: (h, w, 3) or a colour; alpha: (h, w) 0..1."""
    h, w = alpha.shape
    out = np.empty((h, w, 4), np.float32)
    out[..., :3] = rgb
    out[..., 3] = alpha * 255
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def shadow(size, draw, blur, alpha=150, offset=(0, 0)):
    """A blurred black shape; draw(d) paints it in white on an L image."""
    m = Image.new("L", size)
    draw(ImageDraw.Draw(m))
    m = ImageChops.offset(m.filter(ImageFilter.GaussianBlur(blur)), *offset)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    im.putalpha(m.point(lambda v: v * alpha // 255))
    return im


# ---- surfaces ------------------------------------------------------------------------------------------------
def aluminium(w=1280, h=628, seed=7):
    """Calm brushed plate: a soft light from above, a little vignette, fine horizontal grain."""
    dx, dy, _ = grid(w, h)
    v = 1.0 + .075 * (-dy / h) - .10 * ((dx / w) ** 2 + (dy / h) ** 2)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 1, (h, w // 48 + 3)).astype(np.float32)
    grain = np.asarray(Image.fromarray(((grain * 26) + 128).clip(0, 255).astype(np.uint8)).resize(
        (w + 96, h), Image.Resampling.BICUBIC).crop((48, 0, w + 48, h)), np.float32) - 128
    v = v + grain * .0009
    arr = np.array(ALU, np.float32)[None, None] * v[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def paper(w=1280, h=628):
    dx, dy, _ = grid(w, h)
    v = 1.0 - .035 * ((dx / w) ** 2 + (dy / h) ** 2) * 4
    arr = np.array(PAPER, np.float32)[None, None] * v[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def plate(im, box, radius=14, depth=1.0):
    """A shallow recess milled into the aluminium (groups a column without a hard outline)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    m = Image.new("L", (w, h))
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius, 255)
    dark = Image.new("RGBA", (w, h), (0, 0, 0, int(16 * depth)))
    im.paste(Image.alpha_composite(im.crop(box), dark), (x0, y0), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius, outline=(120, 122, 126), width=1)
    d.arc((x0, y0 + 1, x0 + 2 * radius, y0 + 2 * radius + 1), 180, 270, (100, 102, 106))
    d.line((x0 + radius, y1, x1 - radius, y1), (206, 208, 210))


# ---- the bulb ------------------------------------------------------------------------------------------------
@lru_cache(None)
def bulb_tile():
    """Ceramic ring with twelve segments round a black glass, on a transparent square (2 * HALF)."""
    n = 2 * HALF * SS
    dx, dy, rr = grid(n, n)
    dx, dy, rr = dx / SS, dy / SS, rr / SS
    ang = np.degrees(np.arctan2(dy, dx)) % 360
    im = shadow((n, n), lambda d: d.ellipse([SS * (HALF - RING1 - 1), SS * (HALF - RING1 + 3),
                                             SS * (HALF + RING1 + 1), SS * (HALF + RING1 + 7)], fill=255), 7 * SS, 150)
    # dark seat the ring sits in
    seat = np.clip((RING1 + 3.5 - rr) * SS, 0, 1)
    im = Image.alpha_composite(im, rgba(np.array((52, 54, 58), np.float32), seat))
    # ceramic: lit from the top left, rounded across its width
    t = (rr - RING0) / (RING1 - RING0)                    # 0 inner .. 1 outer
    dome = np.clip(1 - (2 * t - 1) ** 2, 0, 1) ** .5
    lit = .5 + .5 * np.cos(np.radians(ang - 235))
    val = 196 + 42 * dome + 16 * lit * dome - 26 * (1 - lit) * (1 - dome)
    seam = np.abs(((ang - 105) % 30) - 15)                # 15 at a seam (seams sit between branches)
    seam_px = (15 - seam) * np.pi / 180 * rr
    val = val - 70 * np.clip(1.3 - seam_px, 0, 1)
    a = np.clip((RING1 - rr) * SS, 0, 1) * np.clip((rr - RING0) * SS, 0, 1)
    col = np.stack([val, val, val * .985], -1)
    im = Image.alpha_composite(im, rgba(col, a))
    # glass: black with a faint cool body light, a rim and nothing shiny (the gloss is a separate overlay)
    g = np.clip((RING0 + .5 - rr) * SS, 0, 1)
    body = 6 + 16 * np.clip(1 - np.sqrt((dx + 60) ** 2 + (dy + 70) ** 2) / 210, 0, 1) ** 2
    rim = 30 * np.clip((rr - (GLASS - 14)) / 14, 0, 1) ** 2 * (.35 + .65 * (.5 + .5 * np.cos(np.radians(ang - 55))))
    gv = body + rim
    im = Image.alpha_composite(im, rgba(np.stack([gv * .95, gv, gv * 1.05], -1), g))
    return im.resize((2 * HALF, 2 * HALF), Image.Resampling.LANCZOS)


@lru_cache(None)
def gloss():
    """The glass's reflections, laid over the plant so it sits inside the bulb."""
    n = 2 * GLASS
    dx, dy, rr = grid(n, n)
    inside = np.clip(GLASS - 2 - rr, 0, 1)
    a = .20 * np.clip(1 - np.sqrt(((dx + 78) / 78) ** 2 + ((dy + 92) / 46) ** 2), 0, 1) ** 1.4
    a += .10 * np.clip(1 - np.sqrt(((dx + 108) / 26) ** 2 + ((dy + 40) / 60) ** 2), 0, 1) ** 1.6
    ring = np.clip(1 - np.abs(rr - (GLASS - 9)) / 7, 0, 1)
    a += .09 * ring * np.clip((dx + dy) / 150, 0, 1)
    return rgba(np.array((235, 244, 255), np.float32), a * inside)


def note_label(name, deg, size=54, col=(38, 40, 44)):
    """A note name whose top points away from the centre of the ring, on a transparent tile."""
    big = Image.new("RGBA", (size * SS, size * SS))
    d = ImageDraw.Draw(big)
    c = size * SS / 2
    if len(name) == 2:
        d.text((c - 5 * SS, c), name[0], font=font(27 * SS), fill=col, anchor="mm")
        d.text((c + 9 * SS, c - 7 * SS), "#", font=font(17 * SS), fill=col, anchor="mm")
    else:
        d.text((c, c), name, font=font(27 * SS), fill=col, anchor="mm")
    return big.rotate(-(deg + 90), Image.Resampling.BICUBIC).resize((size, size), Image.Resampling.LANCZOS)


def led(lit, size=22):
    n = size * SS
    im = Image.new("RGBA", (n, n))
    c = n / 2
    if lit:
        g = Image.new("RGBA", (n, n))
        ImageDraw.Draw(g).ellipse((c - 7 * SS, c - 7 * SS, c + 7 * SS, c + 7 * SS), LED + (210,))
        im = g.filter(ImageFilter.GaussianBlur(2.6 * SS))
    d = ImageDraw.Draw(im)
    d.ellipse((c - 5 * SS, c - 5 * SS, c + 5 * SS, c + 5 * SS), (20, 22, 24, 255))
    d.ellipse((c - 3.6 * SS, c - 3.6 * SS, c + 3.6 * SS, c + 3.6 * SS), LED + (255,) if lit else (44, 60, 46, 255))
    if lit:
        d.ellipse((c - 2.4 * SS, c - 2.8 * SS, c + .4 * SS, c), (226, 255, 222, 255))
    return im.resize((size, size), Image.Resampling.LANCZOS)


# ---- the plant ------------------------------------------------------------------------------------------------
HUES = [(88, 226, 74), (120, 232, 70), (70, 220, 120), (176, 222, 60), (96, 230, 84), (232, 168, 60),
        (84, 224, 100), (140, 230, 66), (72, 214, 150), (104, 228, 72), (214, 196, 62), (92, 226, 90)]


def _tree(b):
    """One branch as line pieces (x0, y0, x1, y1, t0, t1, width, depth) growing along +x from the origin,
    t = distance from the root as a fraction of the stem's length, plus its tips for the spores."""
    rng = random.Random(4100 + b * 37)
    stem = 150.0
    pieces, tips = [], []

    def shoot(x, y, ang, length, t0, depth, width, curl):
        n = max(3, int(length / 6.5))
        seg = length / n
        side = rng.choice((-1, 1))
        for i in range(n):
            ang += curl + rng.uniform(-.09, .09)
            nx, ny = x + math.cos(ang) * seg, y + math.sin(ang) * seg
            t1 = t0 + seg / stem
            w = width * (1 - .62 * i / n)
            pieces.append((x, y, nx, ny, t0, t1, w, depth))
            left = length - (i + 1) * seg
            if depth < 3 and i >= (1 if depth else 2) and left > 9 and rng.random() < (.86, .62, .5)[depth]:
                side = -side
                shoot(nx, ny, ang + side * rng.uniform(.5, .86), left * rng.uniform(.5, .82) * (.9, .74, .7)[depth],
                      t1, depth + 1, w * .62, side * rng.uniform(-.03, .05))
            x, y, t0 = nx, ny, t1
        tips.append((x, y, ang, t0, depth))

    shoot(11, 0, rng.uniform(-.05, .05), stem, 0, 0, 3.3, rng.uniform(-.02, .02))
    tmax = max(p[5] for p in pieces)
    return [(a, c, d, e, t0 / tmax, t1 / tmax, w, dp) for a, c, d, e, t0, t1, w, dp in pieces], \
           [(x, y, a, t / tmax, dp) for x, y, a, t, dp in tips]


def _mix(a, b, t):
    return tuple(int(round(u + (v - u) * t)) for u, v in zip(a, b))


@lru_cache(None)
def branch_frames(b):
    """PLANT_FRAMES pictures of branch b, cropped to one box: (frames, (x, y) of the box from the bulb centre).
    The first 74% of the strip is length; the rest is bloom: the branch brightens and its tips let spores go."""
    pieces, tips = _tree(b)
    rot = math.radians(branch_angle(b))
    ca, sa = math.cos(rot), math.sin(rot)
    n = 2 * GLASS * SS
    c = n / 2

    def pt(x, y):
        return c + (x * ca - y * sa) * SS, c + (x * sa + y * ca) * SS

    base = HUES[b]
    rng = random.Random(900 + b)
    drift = [(rng.uniform(-.5, .5), rng.uniform(6, 20), rng.uniform(.8, 1.35), rng.random() < .42) for _ in tips]
    frames = []
    for f in range(PLANT_FRAMES):
        v = f / (PLANT_FRAMES - 1)
        grown = min(1.0, v / .74)
        bloom = max(0.0, (v - .74) / .26)
        im = Image.new("RGBA", (n, n))
        d = ImageDraw.Draw(im)
        if f:
            for x0, y0, x1, y1, t0, t1, w, depth in pieces:
                if t0 >= grown:
                    continue
                k = min(1.0, (grown - t0) / max(1e-6, t1 - t0))
                x1, y1 = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
                tone = _mix(_mix(base, (26, 120, 44), .42 * (1 - t0)), (236, 250, 160), .30 * t0 + .34 * bloom * t0)
                tone = _mix(tone, (255, 255, 235), .22 * bloom)
                d.line((pt(x0, y0), pt(x1, y1)), tone + (255,), max(SS, int(round(w * SS * (1 + .18 * bloom)))))
            if bloom > 0:           # spores: a few tips let one go, warm and soft, further out the louder it gets
                for (x, y, a, t, depth), (da, far, size, has) in zip(tips, drift):
                    if not has or depth == 0:
                        continue
                    r = 2.2 + far * bloom
                    px, py = x + math.cos(a + da) * r, y + math.sin(a + da) * r
                    s = size * (.6 + .5 * bloom) * SS
                    X, Y = pt(px, py)
                    d.ellipse((X - s, Y - s, X + s, Y + s), _mix((255, 214, 96), (255, 244, 190), bloom) +
                              (int(235 * min(1, .3 + bloom)),))
        halo = im.filter(ImageFilter.GaussianBlur(2.2 * SS * (1 + bloom)))
        halo.putalpha(halo.getchannel("A").point(lambda a: int(a * (.55 + .35 * bloom))))
        im = Image.alpha_composite(halo, im)
        # keep the plant inside the glass
        dx, dy, rr = grid(n, n)
        m = Image.fromarray((np.clip((GLASS - 5) * SS - rr, 0, 4 * SS) / (4 * SS) * 255).astype(np.uint8))
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
        frames.append(im.resize((2 * GLASS, 2 * GLASS), Image.Resampling.LANCZOS))
    box = None
    for im in frames:
        bb = im.getchannel("A").point(lambda a: 255 if a > 2 else 0).getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    box = (max(0, box[0] - 1), max(0, box[1] - 1), min(2 * GLASS, box[2] + 1), min(2 * GLASS, box[3] + 1))
    return [im.crop(box) for im in frames], (box[0] - GLASS, box[1] - GLASS)


SEED_BOX = 132


@lru_cache(None)
def seed_frames():
    """The seed in the middle of the bulb; its light follows the sound (PULSE_FRAMES pictures)."""
    n = SEED_BOX * SS
    dx, dy, rr = grid(n, n)
    dx, dy, rr = dx / SS, dy / SS, rr / SS
    out = []
    for f in range(PULSE_FRAMES):
        v = f / (PULSE_FRAMES - 1)
        reach = 20 + 44 * v
        a = (.10 + .62 * v) * np.clip(1 - rr / reach, 0, 1) ** 1.7
        im = rgba(np.array(_mix((150, 236, 110), (255, 246, 190), v), np.float32), a)
        r = 12.5
        body = np.clip((r - rr) * SS, 0, 1)
        lit = np.clip(1 - np.sqrt((dx + 4.5) ** 2 + (dy + 5) ** 2) / (r * 1.5), 0, 1)
        col = np.stack([78 + 120 * lit + 40 * v, 46 + 78 * lit + 44 * v, 30 + 52 * lit + 22 * v], -1)
        im = Image.alpha_composite(im, rgba(col, body))
        out.append(im.resize((SEED_BOX, SEED_BOX), Image.Resampling.LANCZOS))
    return out


def strip(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * h))
    return im


# ---- bead sliders ----------------------------------------------------------------------------------------------
@lru_cache(None)
def bead(r=17, lit=True):
    """White glossy bead with a green lamp in the middle, on a (2r + 14) tile with its shadow."""
    size = 2 * r + 14
    n = size * SS
    dx, dy, rr = grid(n, n)
    dx, dy, rr = dx / SS, dy / SS, rr / SS
    im = shadow((n, n), lambda d: d.ellipse([SS * (7 - 1), SS * (7 + 2), SS * (7 + 2 * r + 1), SS * (7 + 2 * r + 4)],
                                            fill=255), 2.6 * SS, 170)
    a = np.clip((r - rr) * SS, 0, 1)
    lit_ = np.clip(1 - np.sqrt((dx + r * .35) ** 2 + (dy + r * .42) ** 2) / (r * 1.7), 0, 1)
    edge = np.clip((rr - r * .72) / (r * .28), 0, 1)
    val = 214 + 40 * lit_ - 46 * edge * (1 - lit_)
    im = Image.alpha_composite(im, rgba(np.stack([val, val, val * .99], -1), a))
    lamp = led(lit, int(r * 1.3)).resize((int(r * 1.3) * SS, int(r * 1.3) * SS))
    im.alpha_composite(lamp, ((n - lamp.width) // 2, (n - lamp.height) // 2))
    return im.resize((size, size), Image.Resampling.LANCZOS)


def arc_track(im, cx, cy, a0, a1, width=6):
    """The black groove an arc slider's bead rides in (drawn into the page)."""
    big = Image.new("RGBA", (im.width * 2, im.height * 2))
    d = ImageDraw.Draw(big)
    R = TRACK * 2
    box = (cx * 2 - R, cy * 2 - R, cx * 2 + R, cy * 2 + R)
    d.arc((box[0], box[1] + 2, box[2], box[3] + 2), a0, a1, (222, 224, 226, 255), width * 2 + 2)
    d.arc(box, a0, a1, (22, 23, 25, 255), width * 2)
    for a in (a0, a1):
        x, y = polar(cx * 2, cy * 2, R, a)
        d.ellipse((x - width, y - width, x + width, y + width), (22, 23, 25, 255))
    im.alpha_composite(big.resize(im.size, Image.Resampling.LANCZOS))


def arc_box(a0, a1, pad=18):      # 18: room for the bead (r 17); neighbouring arcs' boxes do not overlap
    """Bounding box (relative to the bulb centre) of a bead travelling from a0 to a1."""
    pts = [polar(0, 0, TRACK, a0 + (a1 - a0) * i / 40) for i in range(41)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return int(math.floor(min(xs) - pad)), int(math.floor(min(ys) - pad)), int(math.ceil(max(xs) + pad)), int(math.ceil(max(ys) + pad))


@lru_cache(None)
def arc_strip(a_min, a_max):
    """Film strip of the bead moving from a_min (value 0) to a_max (value 1)."""
    x0, y0, x1, y1 = arc_box(min(a_min, a_max), max(a_min, a_max))
    b = bead()
    frames = []
    for f in range(ARC_FRAMES):
        im = Image.new("RGBA", (x1 - x0, y1 - y0))
        x, y = polar(-x0, -y0, TRACK, a_min + (a_max - a_min) * f / (ARC_FRAMES - 1))
        im.alpha_composite(b, (int(round(x - b.width / 2)), int(round(y - b.height / 2))))
        frames.append(im)
    return strip(frames), (x0, y0, x1 - x0, y1 - y0)


SLIDER_H = 48


@lru_cache(None)
def slider_strip(width, frames, steps=0):
    """Horizontal slider: a black groove and a white oval cap with a dark line (frames positions).
    steps > 0 draws that many detent dots in the groove."""
    n = (width * SS, SLIDER_H * SS)
    cap_w, cap_h = 34, 24
    y = SLIDER_H / 2
    track = Image.new("RGBA", n)
    d = ImageDraw.Draw(track)
    x0, x1 = cap_w / 2 + 3, width - cap_w / 2 - 3
    d.rounded_rectangle((SS * (x0 - 3), SS * (y - 2), SS * (x1 + 3), SS * (y + 5)), 4 * SS, (226, 228, 230, 255))
    d.rounded_rectangle((SS * (x0 - 3), SS * (y - 3), SS * (x1 + 3), SS * (y + 3)), 3 * SS, (22, 23, 25, 255))
    for k in range(steps):
        x = x0 + (x1 - x0) * k / (steps - 1)
        d.ellipse((SS * (x - 1.4), SS * (y - 1.4), SS * (x + 1.4), SS * (y + 1.4)), (96, 100, 104, 255))
    cn = ((cap_w + 12) * SS, (cap_h + 14) * SS)
    cap = shadow(cn, lambda q: q.ellipse([SS * 5, SS * 9, SS * (cap_w + 7), SS * (cap_h + 11)], fill=255), 2.4 * SS, 170)
    dx, dy, _ = grid(cn[0], cn[1])
    dx, dy = dx / SS, dy / SS
    e = np.sqrt((dx / (cap_w / 2)) ** 2 + (dy / (cap_h / 2)) ** 2)
    a = np.clip((1 - e) * cap_h / 2 * SS, 0, 1)
    lit_ = np.clip(1 - np.sqrt((dx + 6) ** 2 + (dy + 7) ** 2) / 30, 0, 1)
    val = 208 + 46 * lit_ - 40 * np.clip((e - .7) / .3, 0, 1) * (1 - lit_)
    cap = Image.alpha_composite(cap, rgba(np.stack([val, val, val], -1), a))
    ImageDraw.Draw(cap).rounded_rectangle((cn[0] / 2 - 1.3 * SS, cn[1] / 2 - 9 * SS, cn[0] / 2 + 1.3 * SS, cn[1] / 2 + 9 * SS),
                                          SS, (40, 42, 46, 255))
    out = []
    for f in range(frames):
        im = track.copy()
        x = x0 + (x1 - x0) * f / (frames - 1)
        im.alpha_composite(cap, (int(round(SS * x - cn[0] / 2)), int(round(SS * y - cn[1] / 2))))
        out.append(im.resize((width, SLIDER_H), Image.Resampling.LANCZOS))
    return strip(out)


def window(w, h, lit=False):
    """A cream display window: where a choice or a value is read."""
    n = (w * SS, h * SS)
    im = Image.new("RGBA", n)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, SS, n[0] - 1, n[1] - 1), 7 * SS, (226, 228, 230, 255))
    d.rounded_rectangle((0, 0, n[0] - 1, n[1] - 1 - SS), 7 * SS, (70, 72, 76, 255))
    d.rounded_rectangle((SS * 1.5, SS * 1.5, n[0] - 1 - SS * 1.5, n[1] - 1 - SS * 2.5), 6 * SS,
                        _mix(CREAM, (214, 244, 190), .55) if lit else CREAM)
    d.line((SS * 7, SS * 2.5, n[0] - SS * 7, SS * 2.5), (196, 195, 176, 255), SS)
    return im.resize((w, h), Image.Resampling.LANCZOS)


@lru_cache(None)
def choice_strip(w, h, names):
    """One frame per choice: its name in a display window, with a row of dots showing which of them it is."""
    frames = []
    for i, s in enumerate(names):
        im = window(w, h)
        text(im, (16, h / 2 - 1), s, 28, INK)
        d = ImageDraw.Draw(im)
        gap = 13 if len(names) <= 5 else 10
        for k in range(len(names)):
            x = w - 18 - (len(names) - 1 - k) * gap
            r = 4 if k == i else 2.5
            d.ellipse((x - r, h / 2 - r, x + r, h / 2 + r), (44, 110, 50) if k == i else (176, 175, 156))
        frames.append(im)
    return strip(frames)


@lru_cache(None)
def toggle(on, w=92, h=48):
    """A bead in a short groove: right and lit = on."""
    im = Image.new("RGBA", (w * SS, h * SS))
    d = ImageDraw.Draw(im)
    y = h / 2
    d.rounded_rectangle((SS * 12, SS * (y - 9), SS * (w - 12), SS * (y + 11)), 10 * SS, (226, 228, 230, 255))
    d.rounded_rectangle((SS * 12, SS * (y - 10), SS * (w - 12), SS * (y + 10)), 10 * SS,
                        (30, 54, 34, 255) if on else (22, 23, 25, 255))
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    b = bead(17, on)
    im.alpha_composite(b, ((w - 24 - b.width // 2) if on else (24 - b.width // 2), int(y - b.height / 2)))
    return im


@lru_cache(None)
def seed_button(on, w=238, h=64):
    im = window(w, h, on)
    cx, cy = 34, h // 2 - 1
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), (104, 66, 42), outline=(60, 38, 24), width=2)
    d.ellipse((cx - 6, cy - 7, cx - 1, cy - 2), (176, 124, 88))
    for s in (-1, 1):
        d.arc((cx - 4 + s * 9 - 9, cy - 26, cx - 4 + s * 9 + 9, cy - 4), 20 if s > 0 else 100, 80 if s > 0 else 160,
              (44, 110, 50), 3)
    text(im, (60, h / 2 - 1), "planted" if on else "replant", 28, INK)
    return im


@lru_cache(None)
def action_button(kind, on, w=202, h=48):
    """Shuffle (crossed arrows) or Back (a return arrow): an icon and a word, centred in a cream window."""
    im = window(w, h, on)
    word, f = kind, font(28)
    tw = ImageDraw.Draw(im).textlength(word, font=f)
    iw, gap, ss = 34, 12, 4
    x0 = (w - iw - gap - tw) / 2
    icon = Image.new("RGBA", (iw * ss, 26 * ss))
    d = ImageDraw.Draw(icon)
    green = (44, 110, 50, 255)
    def line(*pts):
        d.line([(x * ss, y * ss) for x, y in pts], green, 3 * ss, joint="curve")
    def head(x, y, s):
        d.polygon([(x * ss, y * ss), ((x - 9 * s) * ss, (y - 6) * ss), ((x - 9 * s) * ss, (y + 6) * ss)], green)
    if kind == "shuffle":
        line((1, 6), (9, 6), (21, 20), (27, 20))
        line((1, 20), (9, 20), (21, 6), (27, 6))
        head(34, 6, 1), head(34, 20, 1)
    else:
        line((8, 8), (24, 8), (29, 11), (30, 16), (27, 20), (13, 21))
        head(1, 8, -1)
    im.alpha_composite(icon.resize((iw, 26), Image.Resampling.LANCZOS), (round(x0), (h - 26) // 2 - 1))
    text(im, (x0 + iw + gap, h / 2 - 1), word, 28, INK)
    return im


# ---- paper knobs (CONTOUR, TONE, FILTER) -------------------------------------------------------------------------
KNOB_FRAMES, KNOB = 41, 72


@lru_cache(None)
def paper_knob(col, bipolar=False):
    """An open grey ring whose coloured part shows the value, with a dark tick: read like a figure in a notebook."""
    n = KNOB * SS
    c = n / 2
    R, w = .40 * n, .15 * n
    box = (c - R, c - R, c + R, c + R)
    start, sweep = 135, 270
    out = []
    for f in range(KNOB_FRAMES):
        v = f / (KNOB_FRAMES - 1)
        im = Image.new("RGBA", (n, n))
        d = ImageDraw.Draw(im)
        d.arc(box, start, start + sweep, (208, 208, 204, 255), int(w))
        an = start + sweep * v
        a0, a1 = ((270, an) if an >= 270 else (an, 270)) if bipolar else (start, an)
        if a1 - a0 > .8:
            d.arc(box, a0, a1, col + (255,), int(w))
        x0, y0 = polar(c, c, R - w * .95, an)
        x1, y1 = polar(c, c, R + w * .25, an)
        d.line((x0, y0, x1, y1), (44, 48, 54, 255), int(2.6 * SS))
        out.append(im.resize((KNOB, KNOB), Image.Resampling.LANCZOS))
    return strip(out)


def helix(h=560, w=150, active=0):
    """A double helix down the page edge, in three numbered thirds; the active third is boxed."""
    n = (w * SS, h * SS)
    im = Image.new("RGBA", n)
    d = ImageDraw.Draw(im)
    red, blue = (196, 72, 96), (96, 148, 206)
    turns, amp, cx = 1.55, .33 * w, w / 2
    rng = random.Random(5)
    ys = np.linspace(8, h - 8, 400)

    def xa(y, s):
        return cx + s * amp * math.sin(2 * math.pi * turns * (y - 8) / (h - 16) + .5)

    marks = [(202, 120, 60), (86, 140, 110), (80, 128, 130), (226, 96, 80), (232, 150, 40)]
    for k in range(46):
        y = 14 + (h - 28) * k / 45
        xl, xr = sorted((xa(y, 1), xa(y, -1)))
        if xr - xl < 10:
            continue
        third = min(2, int(3 * y / h))
        fade = 255 if third == active else 120
        d.line((SS * xl, SS * y, SS * xr, SS * y), (150, 160, 170, fade), max(1, SS // 2 + 1))
        x = xl + (xr - xl) * rng.uniform(.2, .8)
        col = rng.choice(marks)
        d.line((SS * (x - 9), SS * y, SS * (x + 9), SS * y), col + (fade,), int(1.6 * SS))
        d.ellipse((SS * (x - 4), SS * (y - 4), SS * (x + 4), SS * (y + 4)), (255, 255, 255, 255), col + (fade,), SS)
    for s, col in ((1, red), (-1, blue)):
        for phase in (0, 1):            # the strand behind first, then the one in front
            pts = []
            for y in ys:
                front = math.cos(2 * math.pi * turns * (y - 8) / (h - 16) + .5) * s > 0
                if front == bool(phase):
                    pts.append((SS * xa(y, s), SS * y))
                else:
                    if len(pts) > 1:
                        d.line(pts, col + (255,), int((7 if phase else 5) * SS), joint="curve")
                    pts = []
            if len(pts) > 1:
                d.line(pts, col + (255,), int((7 if phase else 5) * SS), joint="curve")
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(im)
    y0, y1 = h * active / 3 + 2, h * (active + 1) / 3 - 2
    for x in range(2, w - 2, 9):
        d.line((x, y0, x + 4, y0), (120, 124, 130)); d.line((x, y1, x + 4, y1), (120, 124, 130))
    for y in range(int(y0), int(y1), 9):
        d.line((2, y, 2, min(y1, y + 4)), (120, 124, 130)); d.line((w - 3, y, w - 3, min(y1, y + 4)), (120, 124, 130))
    for i, s in enumerate(("I.", "II.", "III.")):
        text(im, (9, h * i / 3 + 20), s, 20, INK if i == active else (150, 152, 158), "lm", "serif")
    return im


# ---- wordmark ------------------------------------------------------------------------------------------------
@lru_cache(None)
def wordmark(height=64, light=True):
    """"sporez" lettered over three spore colonies: soft green bodies in a pale halo, fine white threads fanning
    out of each and ending in dark spore heads (owner's direction, 2026-12-18: spores, not grass). Our own drawing."""
    w, h = int(height * 4.3), int(height * 1.9)
    n = (w * SS, h * SS)
    art_ = Image.new("RGBA", n)
    d = ImageDraw.Draw(art_)
    rng = random.Random(31)
    u = height * SS / 64.0                       # everything below is drawn for a 64 px wordmark

    def blob(cx, cy, r, wob, phase):
        pts = []
        for k in range(120):
            a = 2 * math.pi * k / 120
            rr = r * (1 + sum(amp * math.sin(f * a + phase * (j + 1)) for j, (f, amp) in enumerate(wob)))
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * .93))
        return pts

    colonies = [(.27, .50, 45, 2.1), (.70, .48, 39, 4.4), (.49, .71, 24, 0.7)]       # x, y, radius, phase
    shapes = []
    for fx, fy, r, ph in colonies:
        cx, cy, r = n[0] * fx, n[1] * fy, r * u
        shapes.append((cx, cy, r, ph))
    for cx, cy, r, ph in shapes:                 # the halo of every colony first, so they merge like one growth
        d.polygon(blob(cx, cy, r * 1.27, ((3, .045), (5, .03), (2, .04)), ph), (176, 196, 138, 255))
    for cx, cy, r, ph in shapes:
        d.polygon(blob(cx, cy, r * 1.19, ((3, .045), (5, .03), (2, .04)), ph), (214, 228, 184, 255))
    for cx, cy, r, ph in shapes:
        d.polygon(blob(cx, cy, r, ((4, .035), (7, .02), (2, .03)), ph + 1), (86, 150, 128, 255))
        d.polygon(blob(cx, cy, r * .90, ((4, .035), (7, .02), (2, .03)), ph + 1), (112, 178, 154, 255))
    heads = []
    for cx, cy, r, ph in shapes:                 # threads: from low in the body, fanning up and out past its edge
        count = max(7, int(r / u / 2.6))
        for k in range(count):
            t = (k + rng.uniform(-.3, .3)) / (count - 1)
            a = math.radians(-200 + 220 * t)
            far = r * rng.uniform(.62, 1.22)
            x0, y0 = cx + r * .28 * (2 * t - 1), cy + r * .50
            x1, y1 = cx + far * math.cos(a), cy + far * math.sin(a) * .95
            mx, my = (x0 + x1) / 2 + (y1 - y0) * .16 * (1 if t < .5 else -1), (y0 + y1) / 2 - r * .08
            pts = [((1 - q) ** 2 * x0 + 2 * q * (1 - q) * mx + q * q * x1,
                    (1 - q) ** 2 * y0 + 2 * q * (1 - q) * my + q * q * y1) for q in [j / 14 for j in range(15)]]
            d.line(pts, (246, 250, 242, 255), max(1, int(round(1.5 * u))), joint="curve")
            heads.append((x1, y1, rng.uniform(2.0, 2.9) * u))
    for x, y, r in heads:
        d.ellipse((x - r, y - r, x + r, y + r), (34, 44, 40, 255))
    for _ in range(7):                           # a few loose spores drifting off
        x, y = n[0] * rng.uniform(.06, .94), n[1] * rng.uniform(.06, .40)
        r = rng.uniform(1.4, 2.0) * u
        d.ellipse((x - r, y - r, x + r, y + r), (34, 44, 40, 255))
    im = art_.resize((w, h), Image.Resampling.LANCZOS)
    if light:                                    # a soft contact shadow so the growth sits on the metal
        sh = Image.new("RGBA", (w, h))
        sh.putalpha(ImageChops.offset(im.getchannel("A"), 0, 2).filter(ImageFilter.GaussianBlur(max(1.5, height / 24))).point(lambda v: v * 90 // 255))
        im = Image.alpha_composite(sh, im)
    f = font(height, "serif")
    base = h * .72
    sh = Image.new("RGBA", (w, h))
    ImageDraw.Draw(sh).text((w / 2 + 1, base + 2), "sporez", font=f, fill=(10, 30, 24, 190), anchor="ms")
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(max(1.2, height / 28))))
    ImageDraw.Draw(im).text((w / 2, base), "sporez", font=f, fill=(250, 248, 236), anchor="ms",
                            stroke_width=max(1, height // 26), stroke_fill=(26, 58, 48))
    return im
