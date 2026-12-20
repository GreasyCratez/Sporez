"""Sporez skin: writes skins/ (TUI.json, Q-Links.json, PNGs) and a preview of every page.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview

The look: a brushed aluminium panel with a black glass bulb in a ceramic note ring, bead sliders on arcs round
it, and three notebook pages (I. II. III.) beside a helix for the deep settings. The plant in the bulb is live:
twelve film strips bound to the engine's Sprout parameters and the seed's light to Pulse (Sporez.cpp, plant()).
All artwork is drawn in tools/art.py. The page lists and parameter order come from tools/panel.py.
"""
import argparse, json, os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import Obj, obj, entry, component_definition as comp, action, button_data, knob_filmstrip_data, \
    overlay_component, knob_overlay_data, dump_json
import art, panel, gc_mark

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)
P = json.loads(args.params.read_text())["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), "panel.py and the build disagree"
ID = {q[0]: i for i, q in enumerate(panel.params)}
VIZ, PULSE = ID["viz1"], ID["pulse"]

# What the previews show (the engine sets these while it plays; their defaults are 0 = a bare seed).
SHOW = {VIZ + b: v / 15 for b, v in enumerate([12, 10, 11, 15, 10, 9, 11, 13, 10, 14, 10, 11])}
SHOW[PULSE] = .55


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])
def shown(i): return (P[i]["display"] + " " + P[i]["label"]).strip()


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff17191c")}
tabs, links = [], []
ACTS = [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "knob overlay"),
        action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]
TAP = [action("Mouse Down", "Q-Link", "Data", ""), action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return assets[name]


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h))


def value_label(col, size, just="left"):
    return obj(("version", 1), ("textStyle", obj(("version", 1), ("font", obj(("version", 1), ("name", "Titillium Web"),
               ("style", "SemiBold"), ("height", float(size)))), ("colour", argb(col)),
               ("justification", just + " verticallyCentred"), ("case", "Original"))), ("type", "Value"), ("handleName", "Data"))


def focus(w, h, col=(52, 130, 60)):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "16ffffff"), ("outlineColour", argb(col)),
                 ("backgroundInset", 1.), ("outlineThickness", 2.)), rect(0, 0, w, h), "No", "Show", "WhenFocussed")


@__import__("functools").lru_cache(None)
def live_font(size):
    return ImageFont.truetype(str(sdk / "tools" / "fonts" / "TitilliumWeb-Bold.ttf"), int(round(size * .72)))


def live_text(x, y, w, h, s, size, col, just="left"):
    """Preview only: roughly what the MPC's own value label will show."""
    d = ImageDraw.Draw(fg)
    if just == "right":
        d.text((x + w, y + h / 2), s, font=live_font(size), fill=col, anchor="rm")
    else:
        d.text((x, y + h / 2), s, font=live_font(size), fill=col, anchor="lm")


def picture(name, file, frames, i, x, y):
    """A film strip that shows a parameter (no touch)."""
    im = assets[file]
    w, h = im.width, im.height // frames
    data = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", frames),
               ("handleName", "Data"))
    kids.append(entry(name, "Image", data, rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
    fg.alpha_composite(frame_of(file, frames, norm(i)), (int(x), int(y)))


def still(name, file, x, y):
    im = assets[file]
    data = obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", file))
    kids.append(entry(name, "Image", data, rect(x, y, im.width, im.height), "No", "Show", "Always"))
    fg.alpha_composite(im, (int(x), int(y)))


def control(i, key, x, y, w, h, children, acts=ACTS):
    """One touch control: a local component (made once per shape) placed on the page and bound to parameter i."""
    if key not in defs:
        defs[key] = comp(acts, children, "00000000")
    kids.append(entry(P[i]["name"] + " " + key, key, obj(("version", 1), ("handleName", "Data")), rect(x, y, w, h),
                      "Yes", "Hide", "Always", remap=[("Data", handle(i))]))


# ---- page plumbing -------------------------------------------------------------------------------------------
def begin(kind):
    global bg, fg, kids
    bg = art.paper() if kind == "paper" else art.aluminium()
    fg = Image.new("RGBA", bg.size)
    kids = []


def header(title, light=True, x=24):
    art.text(bg, (x, 31), title, 28, art.INK, "lm", "serif")
    wm = art.wordmark(30, light)
    bg.alpha_composite(wm, (1030, 2))
    gc_mark.stamp(bg, 1166, 32 - 46 / gc_mark.ASPECT, 92, art.INK if not light else (48, 50, 54))


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, num, groups, boxes, colour):
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", num), ("fnKeySubIndex", 0),
                    ("componentDefinition", comp([], kids, argb(colour), bg_image=file)), ("qlinkBoundsData", boxes)))
    links.append(obj(("Tab", num + 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy(); im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    if num == 0:        # the Sounds mode tile is cut from the middle of the bulb (tools/build_all.py, make_tile.py)
        im.crop((500 - 282, 318 - 115, 500 + 282, 318 + 115)).convert("RGB").save(args.params.parent / "tile_art.png")
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=(52, 130, 60), width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, name)))


# ---- the bulb (GROW and BRANCH) --------------------------------------------------------------------------------
def bulb(cx, cy):
    bg.alpha_composite(art.bulb_tile(), (cx - art.HALF, cy - art.HALF))
    focus_i, rot_i = ID["focus"], ID["rotate"]
    for b in range(12):          # the chosen branch: its piece of the ring's inner rim lights up
        file = "rim_%02d.png" % (b + 1)
        if file not in assets:
            n = 2 * art.HALF * 3
            lit = Image.new("RGBA", (n, n)); d = ImageDraw.Draw(lit)
            r = (art.RING0 + 3.5) * 3; a = art.branch_angle(b)
            d.arc((n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r), a - 11.5, a + 11.5, art.LED + (255,), 12)
            from PIL import ImageFilter
            glow = lit.filter(ImageFilter.GaussianBlur(9))
            lit = Image.alpha_composite(glow, lit).resize((2 * art.HALF, 2 * art.HALF), Image.Resampling.LANCZOS)
            box = lit.getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox()
            tile = lit.crop(box)
            assets[file] = art.strip([tile if f == b else Image.new("RGBA", tile.size) for f in range(12)])
            assets[file].info["at"] = (box[0] - art.HALF, box[1] - art.HALF)
        ox, oy = assets[file].info["at"]
        picture("branch lamp %d" % (b + 1), file, 12, focus_i, cx + ox, cy + oy)
    for b in range(12):          # the plant
        file = "sprout_%02d.png" % (b + 1)
        if file not in assets:
            frames, at = art.branch_frames(b)
            assets[file] = art.strip(frames); assets[file].info["at"] = at
        ox, oy = assets[file].info["at"]
        picture("sprout %d" % (b + 1), file, art.PLANT_FRAMES, VIZ + b, cx + ox, cy + oy)
    asset("seed.png", lambda: art.strip(art.seed_frames()))
    picture("seed", "seed.png", art.PULSE_FRAMES, PULSE, cx - art.SEED_BOX // 2, cy - art.SEED_BOX // 2)
    asset("gloss.png", art.gloss)
    still("glass", "gloss.png", cx - art.GLASS, cy - art.GLASS)
    for b in range(12):          # note names: Rotate turns them round the ring
        file = "note_%02d.png" % (b + 1)
        a = art.branch_angle(b)
        asset(file, lambda: art.strip([art.note_label(art.NOTES[(b - r) % 12], a) for r in range(12)]))
        x, y = art.polar(cx, cy, (art.RING0 + art.RING1) / 2 + 1, a)
        picture("note %d" % (b + 1), file, 12, rot_i, round(x) - 27, round(y) - 27)


# ---- controls ------------------------------------------------------------------------------------------------
def arc_control(i, cx, cy, centre, side, cell):
    """A bead on an arc round the bulb, with its name and value in a cell of the column beside it."""
    a_min, a_max = (centre - 15, centre + 15) if side < 0 else (centre + 15, centre - 15)
    art.arc_track(bg, cx, cy, min(a_min, a_max), max(a_min, a_max))
    file = "arc_%d.png" % (centre % 360)
    if file not in assets:
        assets[file], box = art.arc_strip(a_min, a_max); assets[file].info["box"] = box
    x, y, w, h = assets[file].info["box"]
    control(i, "arc%d" % (centre % 360), cx + x, cy + y, w, h,
            [entry("bead", "Knob", knob_filmstrip_data(file, art.ARC_FRAMES), rect(0, 0, w, h), "No", "Show", "Always")])
    fg.alpha_composite(frame_of(file, art.ARC_FRAMES, norm(i)), (cx + x, cy + y))
    X, Y, W, H = cell
    control(i, "readout", X, Y, W, H, [focus(W, H), entry("value", "Label", value_label(art.INK, 34), rect(14, 52, W - 20, 46),
                                                           "No", "Show", "Always")])
    art.text(bg, (X + 14, Y + 32), P[i]["name"].lower(), 26, art.SOFT)
    live_text(X + 14, Y + 52, W - 20, 46, shown(i), 34, art.INK)
    # a hairline from the cell to its arc
    mx, my = art.polar(cx, cy, art.TRACK + 26, centre)
    ex = X + W + 4 if side < 0 else X - 4
    d = ImageDraw.Draw(bg)
    d.line((ex, Y + H / 2, mx, my), (112, 114, 118), 1)
    d.ellipse((mx - 2.5, my - 2.5, mx + 2.5, my + 2.5), (84, 86, 90))


def slider(i, x, y, w, h=124, title=None):
    kind, lo, hi = panel.params[i][6], panel.params[i][3], panel.params[i][4]
    stepped = kind == "choice" or (kind == "int" and hi - lo < 30)      # one frame and one detent per value
    frames = int(hi - lo + 1) if stepped else 49
    steps = frames if stepped else 0
    sw = w - 12
    file = "slide_%d_%d.png" % (sw, frames)
    asset(file, lambda: art.slider_strip(sw, frames, steps))
    control(i, "slider%d_%d_%d" % (w, h, frames), x, y, w, h,
            [focus(w, h), entry("value", "Label", value_label(art.INK, 30, "right"), rect(w - 120, 14, 110, 40), "No", "Show", "Always"),
             entry("cap", "Knob", knob_filmstrip_data(file, frames, "Horizontal"), rect(6, h - 60, sw, art.SLIDER_H), "No", "Show", "Always")])
    art.text(bg, (x + 12, y + 34), title or P[i]["name"].lower(), 26, art.SOFT)
    live_text(x + w - 120, y + 14, 110, 40, shown(i), 30, art.INK, "right")
    fg.alpha_composite(frame_of(file, frames, norm(i)), (x + 6, y + h - 60))


def chooser(i, x, y, w, h=124):
    names = tuple(P[i]["choices"])
    file = "choose_%s_%d.png" % (panel.params[i][0], w - 16)
    asset(file, lambda: art.choice_strip(w - 16, 58, names))
    control(i, "chooser %s %d" % (panel.params[i][0], w), x, y, w, h,
            [focus(w, h), entry("window", "Knob", knob_filmstrip_data(file, len(names)), rect(8, h - 66, w - 16, 58), "No", "Show", "Always")])
    art.text(bg, (x + 12, y + 34), P[i]["name"].lower(), 26, art.SOFT)
    fg.alpha_composite(frame_of(file, len(names), norm(i)), (x + 8, y + h - 66))


def press(i, x, y, w, h, on, off, bx, by, title=None):
    """A bool: a Button picture inside a focus cell."""
    bw, bh = assets[on].size
    control(i, "press %s %d %d" % (on, w, h), x, y, w, h,
            [focus(w, h), entry("button", "Button", button_data(on, off, 1, 1), rect(bx, by, bw, bh), "No", "Show", "Always")], TAP)
    if title:
        art.text(bg, (x + 12, y + h / 2 if by < 40 else y + 34), title, 26, art.SOFT)
    fg.alpha_composite(assets[on if norm(i) > .5 else off], (x + bx, y + by))


def paper_knob(i, x, y, w, h, col, bipolar):
    file = "ring_%02x%02x%02x_%s.png" % (col + ("bi" if bipolar else "uni",))
    asset(file, lambda: art.paper_knob(col, bipolar))
    k = art.KNOB
    control(i, "ring %s %d" % (file, w), x, y, w, h,
            [focus(w, h, col), entry("knob", "Knob", knob_filmstrip_data(file, art.KNOB_FRAMES), rect(8, (h - k) // 2, k, k), "No", "Show", "Always"),
             entry("value", "Label", value_label(art.INK, 32), rect(k + 22, h // 2 + 2, w - k - 28, 42), "No", "Show", "Always")])
    art.text(bg, (x + k + 22, y + h // 2 - 20), P[i]["name"].lower(), 26, art.SOFT)
    live_text(x + k + 22, y + h // 2 + 2, w - k - 28, 42, shown(i), 32, art.INK)
    fg.alpha_composite(frame_of(file, art.KNOB_FRAMES, norm(i)), (x + 8, y + (h - k) // 2))


# ---- pages ------------------------------------------------------------------------------------------------
def grow():
    begin("alu")
    ids = panel.pages["GROW"]
    left, mid, right = ids[0:4], ids[4:8], ids[8:12]      # Volume..Seed | Map..Replant | Release..Velocity
    cx, cy = 500, 318
    ys = [28, 166, 304, 442]
    art.plate(bg, (16, 20, 218, 568)); art.plate(bg, (782, 20, 984, 568)); art.plate(bg, (1002, 104, 1262, 612))
    bulb(cx, cy)
    for k, c in enumerate((243, 201, 159, 117)):
        arc_control(left[k], cx, cy, c, -1, (22, ys[k], 190, 124))
    for k, c in enumerate((297, 339, 21, 63)):
        arc_control(right[k], cx, cy, c, 1, (788, ys[k], 190, 124))
    wm = art.wordmark(50)
    bg.alpha_composite(wm, (1132 - wm.width // 2, 4))
    gc_mark.stamp(bg, cx - 40, 590, 80, (48, 50, 54))        # centred under the bulb, between the two buttons
    for key, x0 in (("back", 16), ("shuffle", 782)):           # one under each side plate, mirrored round the bulb
        for on in (True, False):
            asset("%s_%s.png" % (key, "on" if on else "off"), lambda: art.action_button(key, on))
        press(ID[key], x0, 576, 202, 48, key + "_on.png", key + "_off.png", 0, 0)
    x, w = 1008, 248
    chooser(mid[0], x, 110, w, 120)
    slider(mid[1], x, 236, w, 120)
    slider(mid[2], x, 362, w, 120)
    asset("replant_on.png", lambda: art.seed_button(True, w - 16)); asset("replant_off.png", lambda: art.seed_button(False, w - 16))
    press(mid[3], x, 488, w, 118, "replant_on.png", "replant_off.png", 8, 27)
    art.text(bg, (x + 12, 488 + 15), "keep branch as new seed", 22, art.SOFT, "lm", "medium")
    # Banks left to right as they sit on the screen: left arcs, right arcs, then the branch column.
    finish("GROW", 0, [left, right, mid], [rect(16, 20, 202, 554), rect(782, 20, 202, 554), rect(1002, 104, 260, 508)], art.ALU)


def branch():
    begin("alu")
    ids = panel.pages["BRANCH"]
    header("Branch lengths", x=506)
    bulb(250, 336)
    groups, boxes = [], []
    for c in range(4):
        x = 506 + 190 * c
        art.plate(bg, (x - 6, 58, x + 184, 612))
        g = ids[4 * c:4 * c + 4]; groups.append(g); boxes.append(rect(x - 6, 58, 190, 554))
        for r, i in enumerate(g):
            y = 64 + 137 * r
            if c < 3:
                n = 4 * c + r
                slider(i, x, y, 178, 130, title="%02d" % (n + 1))
                art.text(bg, (x + 46, y + 34), art.NOTES[n], 26, art.INK)
            else:
                slider(i, x, y, 178, 130)
    finish("BRANCH", 1, groups, boxes, art.ALU)


GREEN, ORANGE, RED, TEAL, BLUE, PLUM = (74, 138, 100), (222, 138, 30), (212, 84, 70), (62, 124, 132), (64, 112, 186), (140, 92, 160)
BIPOLAR = {"timekey", "depth", "pitchA", "pitchB", "holdB", "coarse", "fmEnv", "mixEnv", "filterEnv", "bass", "treble"}


def notebook(name, num, numeral, title, columns):
    begin("paper")
    ids = panel.pages[name]
    header(numeral + "   " + title, False, x=192)
    bg.alpha_composite(art.helix(596, 150, num - 2), (18, 16))
    groups, boxes = [], []
    d = ImageDraw.Draw(bg)
    for c, (caption, col) in enumerate(columns):
        x = 192 + 270 * c
        g = ids[4 * c:4 * c + 4]; groups.append(g); boxes.append(rect(x - 6, 100, 266, 513))
        art.text(bg, (x + 2, 78), caption, 23, col)
        d.line((x, 93, x + 254, 93), col, 2)
        for r, i in enumerate(g):
            paper_knob(i, x, 106 + 127 * r, 254, 120, col, panel.params[i][0] in BIPOLAR)
    finish(name, num, groups, boxes, art.PAPER)


def perform():
    begin("alu")
    ids = panel.pages["PERFORM"]
    header("Performance")
    groups, boxes = [], []
    asset("layer_on.png", lambda: art.toggle(True)); asset("layer_off.png", lambda: art.toggle(False))
    for c in range(4):
        x = 24 + 312 * c
        art.plate(bg, (x - 6, 58, x + 302, 612))
        g = ids[4 * c:4 * c + 4]; groups.append(g); boxes.append(rect(x - 6, 58, 308, 554))
        for r, i in enumerate(g):
            y = 64 + 137 * r
            if P[i]["choices"] and len(P[i]["choices"]) > 2:
                chooser(i, x, y, 296, 130)
            elif c == 0:
                slider(i, x, y, 296, 130)
            else:
                n = 4 * (c - 1) + r
                press(i, x, y, 296, 130, "layer_on.png", "layer_off.png", 192, 41)
                art.text(bg, (x + 14, y + 65), "layer", 26, art.SOFT)
                art.text(bg, (x + 76, y + 65), "%02d" % (n + 1), 26, art.INK)
                art.text(bg, (x + 112, y + 65), art.NOTES[n], 26, art.SOFT)
    finish("PERFORM", 5, groups, boxes, art.ALU)


grow()
branch()
notebook("CONTOUR", 2, "I.", "Contour: envelopes and LFO",
         [("time", GREEN), ("volume envelope", ORANGE), ("modulation envelope", RED), ("oscillation", TEAL)])
notebook("TONE", 3, "II.", "Tone: two oscillators",
         [("oscillator A", BLUE), ("oscillator B", PLUM), ("pitch and blend", GREEN), ("modulation and drive", RED)])
notebook("FILTER", 4, "III.", "Filter and space",
         [("filter", ORANGE), ("shape and tone", GREEN), ("reverb", TEAL), ("room and output", BLUE)])
perform()

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, film strips and pictures unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, 6 * 1280 * 628 * 4 / 1e6))
strings = [obj(("key", handle(p["index"])), ("value", p["choices"])) for p in P if p["choices"]]
info = obj(("version", 1), ("type", "CompleteDescription"))
page = obj(("version", 1), ("componentDefinitions", obj(("version", 2), ("importFiles", []), ("localComponentDefinitions",
           [obj(("key", k), ("value", v)) for k, v in defs.items()]))), ("replacementStrings", strings), ("info", info), ("tabs", tabs))
q = obj(("version", 4), ("info", info), ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
        ("Program Mode Q-Links", Obj(("Q-Link %d" % n, n - 1) for n in range(1, 17))))
for fn, data in (("TUI", obj(("pageData", page))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf8")
