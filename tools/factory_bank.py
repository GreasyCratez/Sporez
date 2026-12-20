"""The 100 programs added in 0.3.0 (four sets of 25). Source of truth: edit BANK here, never src/sporez_bank.h.

    python tools/factory_bank.py            write src/sporez_bank.h from BANK + tools/bank_levels.json
    python tools/factory_bank.py --level    also render every program and set Volume so they are equally loud
    python tools/factory_bank.py --wav      also write build/bank/*.wav and one tour per set

Values are the plugin's own units (mostly 0-100 %). The helpers turn Hz, seconds and semitones into them, using
the same formulas as src/Voice.h. Programs 1-8 live in src/Sporez.cpp and are not touched.
"""
import json, math, os, subprocess, sys
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import panel
SDK = Path(os.environ.get('MPC_SDK', root.parents[1])).resolve()
OUT = root / 'src/sporez_bank.h'
LEVELS = root / 'tools/bank_levels.json'
ids = [p[0] for p in panel.params]
SR = 44100

# ---- units -> knob values -------------------------------------------------------------------------------------
KEYS, STRIKE, ZONES, LAYERS, CLONE = range(5)
MONO, V4, V8, V12 = range(4)
W_GROW, W_FILT, W_VIB, W_SPACE, W_RETR = range(5)
S_FREE, S_2, S_4D, S_2T, S_4, S_8D, S_4T, S_8 = range(8)
HOLD = 94                                               # Time above 90 % holds as long as the key
def lg(x): return math.log2(x)
def T(sec): return min(89.9, max(0, 100 * lg(sec / .045) / 8))              # total length of the contour
def ATK(sec, dur=HOLD):                                                     # attack time -> Tilt
    t = .045 * 2 ** (.08 * dur)
    return 100 * min(1, max(0, (sec - .0018) / (t * .88))) ** (1 / 3)
def S(level): return 50 + 50 * level                                        # sustain level 0-1
def LOOP(sec): return 100 * lg(sec / .032) / 9
def HZ(f): return 100 * lg(f / .055) / 8                                    # LFO rate
def CUT(f): return min(100, max(0, 69 + 12 * lg(f / 440) - 34))             # cutoff at middle C
def FE(st): return 50 + 50 * st / 62                                        # filter envelope, semitones
def SW(st): return 50 + math.copysign(50 * math.sqrt(abs(st) / 48), st)     # pitch sweep, semitones
def KT(x): return 25 + 50 * x                                               # key tracking 0-1
def R(st):                                                                  # B interval in semitones (fine near unison)
    lo, hi = 0, 48
    for _ in range(50):
        r = (lo + hi) / 2
        y = r * (.12 + .88 * min(1, max(0, (r - 1) / 2)))
        lo, hi = (r, hi) if y < abs(st) else (lo, r)
    return 50 + math.copysign(lo / .96, st)
def VIB(st, both=1): return 50 + both * 50 * math.sqrt(st / 1.65)           # vibrato depth with LFO Mix 0
def TREM(x): return dict(depth=50 + 50 * x / .8, balance=100)               # tremolo depth 0-.8
SINE, TRI, SAW, SQR, PULSE = 0, 25, 50, 75, 100
BP, LP, LP2, NOTCH = 0, 33.3, 66.7, 100

NEUTRAL = dict(growth=0, wild=0, route=CLONE, focus=1, release=400, effect=40, velocity=60, poly=V8, glide=0, duration=HOLD,
    loop=100, tilt=ATK(.004), timekey=50, attack=50, decay=30, sustain=S(1), fade=0, matk=50, mdec=20, mhold=0, mvel=45,
    rate=HZ(5), depth=50, balance=0, delay=50, shapeA=SINE, noiseA=0, color=40, pitchA=50, shapeB=SINE, noiseB=0, holdB=50,
    pitchB=50, coarse=50, ratio=50, sub=0, blend=0, index=0, fmEnv=50, mixEnv=50, drive=0, freq=CUT(6000), res=15,
    filterEnv=50, key=KT(.6), type=LP, split=10, bass=50, treble=50, wet=50, swell=30, tail=55, damping=45, chorus=30,
    room=60, pan=70, clip=10, wheel=W_GROW)
BANK = []
def add(set_, kind, name, *parts, **kw):
    v = dict(NEUTRAL)
    for q in parts: v.update(q)
    v.update(kw)
    bad = [k for k in v if k not in ids]
    assert not bad, (name, bad)
    BANK.append(dict(set=set_, kind=kind, name=name, v=v))
# Building blocks shared inside a family. Each program still sets its own character.
def pluck(sec, **k): return dict(duration=T(sec), tilt=0, sustain=S(0), decay=12, mdec=8, **k)
def strings(atk=.18, **k):
    d = dict(shapeA=SAW, shapeB=SAW, ratio=R(.09), blend=48, tilt=ATK(atk), freq=CUT(2400), filterEnv=FE(5), key=KT(.7),
             rate=HZ(5.2), depth=VIB(.09), delay=68, route=LAYERS, layers=2, stride=6, poly=V12, release=650, wet=55,
             tail=62, chorus=45, pan=85, bass=44, velocity=50)
    d.update(k); return d
def pad(atk=.6, **k):
    d = dict(tilt=ATK(atk), route=LAYERS, layers=2, stride=6, poly=V12, release=2200, effect=75, wet=65, tail=76, chorus=55,
             room=80, pan=90, velocity=40)
    d.update(k); return d
def bass(**k):
    d = dict(poly=MONO, glide=45, effect=4, release=110, key=KT(.4), wheel=W_FILT, velocity=40, bass=56)
    d.update(k); return d

# ================================================================================================================
# GARDEN: living seed sounds in the spirit of the original. Most use the Keys map: every note is its own branch.
G = 'Garden'
add(G, 'pad', 'Morning Moss', pad(.5, route=KEYS, shapeA=30, shapeB=SAW, ratio=R(12), blend=26, freq=CUT(1500), filterEnv=FE(9),
    growth=34, seed=412, wild=4, rate=HZ(.4), depth=62, balance=60))
add(G, 'key', 'Pollen Pluck', pluck(1.1), shapeA=28, shapeB=SQR, ratio=R(12), blend=22, freq=CUT(700), filterEnv=FE(34), res=34,
    route=KEYS, growth=30, seed=6707, wild=3, effect=60, release=600)
add(G, 'key', 'Glass Fern', pluck(2.4), ratio=R(24), index=12, fmEnv=76, route=KEYS, growth=26, seed=1203, wild=4, effect=68,
    release=1500, tail=70, freq=CUT(8000))
add(G, 'key', 'Thistle Harp', pluck(1.9), shapeA=44, shapeB=TRI, ratio=R(.06), blend=38, freq=CUT(900), filterEnv=FE(38), res=22,
    route=ZONES, growth=22, seed=640, effect=58, release=1100, treble=58)
add(G, 'perc', 'Wet Bark', pluck(.34), shapeA=18, noiseA=14, color=55, ratio=R(17.3), index=30, fmEnv=78, pitchA=SW(7), res=48,
    freq=CUT(900), filterEnv=FE(26), route=KEYS, growth=38, wild=34, seed=2210, effect=50, release=240)
add(G, 'key', 'Honeycomb Keys', pluck(3.2), TREM(.16), ratio=R(28), index=16, fmEnv=62, shapeB=12, blend=10, sub=10, route=KEYS,
    growth=12, seed=88, freq=CUT(3500), filterEnv=FE(10), rate=HZ(4.4), effect=45, release=420, drive=22)
add(G, 'lead', 'Rosin Vine', strings(.11, route=ZONES, poly=V8, noiseA=7, color=62, growth=20, seed=1517, depth=VIB(.2),
    freq=CUT(2800), res=32, split=34, effect=52, wheel=W_VIB))
add(G, 'pad', 'Creeper Strings', strings(.4, growth=36, seed=9794, layers=3, stride=4, noiseA=4, freq=CUT(2700), release=1500,
    effect=72, tail=74))
add(G, 'bass', 'Root Bass', bass(shapeA=SAW, shapeB=SQR, ratio=R(-12), blend=40, sub=32, freq=CUT(260), filterEnv=FE(26),
    duration=T(2.4), sustain=S(.75), res=40, drive=40, growth=14, seed=51, mdec=6))
add(G, 'bass', 'Mycelium Bass', bass(shapeA=TRI, shapeB=SAW, ratio=R(.08), index=24, fmEnv=66, sub=26, freq=CUT(420),
    filterEnv=FE(14), res=52, split=42, growth=32, seed=1909, rate=HZ(1.5), depth=64, balance=70, drive=34, wheel=W_GROW))
add(G, 'perc', 'Seed Pod Kit', pluck(.4), shapeA=22, noiseA=38, color=58, noiseB=20, index=24, fmEnv=76, pitchA=SW(16),
    ratio=R(11), blend=20, freq=CUT(1300), filterEnv=FE(24), res=38, route=KEYS, growth=78, wild=74, seed=4688, effect=38,
    release=260, key=KT(.2))
add(G, 'tex', 'Cricket Choir', shapeA=TRI, ratio=R(19), index=30, fmEnv=66, loop=LOOP(.11), tilt=30, duration=T(.4), sustain=S(0),
    route=KEYS, growth=40, wild=12, seed=733, coarse=75, freq=CUT(5200), res=44, type=12, effect=72, release=900, tail=74)
add(G, 'lead', 'Dragonfly', TREM(.62), shapeA=SAW, shapeB=PULSE, ratio=R(.1), blend=42, rate=HZ(11.5), freq=CUT(1700), res=38,
    filterEnv=FE(16), route=ZONES, growth=26, seed=1660, effect=56, tilt=ATK(.05), release=520)
add(G, 'key', 'Nectar Bells', pluck(4.2), ratio=R(19.1), index=26, fmEnv=72, blend=4, route=STRIKE, growth=30, seed=8049, effect=74,
    release=2400, tail=80, freq=CUT(7000))
add(G, 'key', 'Frost Petal', pluck(1.4), shapeA=TRI, ratio=R(31), index=10, fmEnv=74, noiseA=10, color=88, route=KEYS, growth=24,
    seed=2750, effect=80, release=1900, tail=78, damping=20, treble=62, freq=CUT(6000))
add(G, 'lead', 'Hollow Reed', shapeA=SQR, noiseA=10, color=66, freq=CUT(1500), res=34, type=24, split=24, tilt=ATK(.07), rate=HZ(4.8),
    depth=VIB(.12), delay=66, route=ZONES, growth=16, seed=366, effect=48, release=380, wheel=W_VIB)
add(G, 'tex', 'Lichen Texture', pad(1.3, noiseA=62, color=52, shapeA=SAW, shapeB=TRI, ratio=R(7), blend=34, type=6, res=72,
    freq=CUT(1100), split=52, growth=58, wild=22, seed=5150, layers=3, stride=4, rate=HZ(.22), depth=70, balance=75))
add(G, 'tex', 'Rain on Leaves', shapeA=TRI, noiseA=46, color=80, ratio=R(29), index=20, fmEnv=70, loop=LOOP(.17), duration=T(.3),
    sustain=S(0), decay=0, tilt=0, route=KEYS, growth=64, wild=40, seed=8078, coarse=70, type=8, res=58, freq=CUT(3600), effect=82,
    release=1300, tail=78, pan=100)
add(G, 'lead', 'Bumblebee Lead', shapeA=62, shapeB=SAW, ratio=R(12), blend=24, rate=HZ(7.2), depth=VIB(.28), delay=55,
    freq=CUT(1200), filterEnv=FE(20), res=46, drive=44, growth=10, seed=1331, poly=MONO, glide=70, effect=34, release=240,
    wheel=W_VIB, index=30, fmEnv=62)
add(G, 'tex', 'Compost Drone', pad(1.6, shapeA=SAW, shapeB=SQR, ratio=R(-12.12), blend=46, sub=24, noiseA=16, color=26, freq=CUT(340),
    res=48, split=46, drive=42, growth=52, seed=4688, layers=3, stride=4, rate=HZ(.17), depth=68, balance=60, release=3200))
add(G, 'pad', 'Greenhouse Pad', pad(.9, shapeA=36, shapeB=30, ratio=R(12), blend=34, index=8, freq=CUT(1200), filterEnv=FE(14),
    res=30, growth=30, seed=274, layers=3, stride=4, matk=70, type=52))
add(G, 'key', 'Chlorophyll Arp', pluck(.5), sync=S_8, shapeA=40, shapeB=SQR, ratio=R(12), blend=24, freq=CUT(600),
    filterEnv=FE(36), res=44, route=KEYS, growth=32, seed=1777, effect=62, release=700, tail=64)
add(G, 'key', 'Bamboo Mallet', pluck(.62), ratio=R(24), index=16, fmEnv=72, shapeB=12, noiseA=5, color=72, route=ZONES, growth=20,
    seed=930, sub=8, freq=CUT(3000), effect=46, release=340)
add(G, 'pad', 'Autumn Strings', strings(.3, shapeA=44, ratio=R(.14), rate=HZ(.75), depth=VIB(.16), delay=0, freq=CUT(1400),
    treble=40, bass=56, noiseA=5, color=48, growth=22, seed=1010, release=1200, effect=62, drive=26, tune=-0.1))
add(G, 'tex', 'Overgrowth', pad(.8, shapeA=40, shapeB=PULSE, ratio=R(7), blend=30, index=16, fmEnv=60, freq=CUT(1000), filterEnv=FE(18),
    res=42, growth=66, wild=8, seed=7331, layers=4, stride=3, rate=HZ(.3), depth=66, balance=50))

# ================================================================================================================
# MODERN: current production staples. Clone or Layers so they play evenly across the keys; the wheel still grows them.
M = 'Modern'
add(M, 'pad', 'Wide Supersaw', shapeA=SAW, shapeB=SAW, ratio=R(.12), blend=50, route=LAYERS, layers=3, stride=4, poly=V12, growth=2,
    wild=14, freq=CUT(7500), filterEnv=FE(6), tilt=ATK(.006), release=380, effect=46, pan=100, chorus=55, treble=58, clip=26)
add(M, 'pad', 'Future Chords', TREM(.45), shapeA=SAW, shapeB=SAW, ratio=R(12.1), blend=36, route=LAYERS, layers=2, stride=6,
    poly=V12, wild=10, freq=CUT(1300), filterEnv=FE(30), matk=80, mdec=34, duration=HOLD, tilt=ATK(.09), sustain=S(.8),
    rate=HZ(4), res=28, release=300, effect=44, pan=95, clip=28, drive=24)
add(M, 'key', 'Hyper Pluck', pluck(.55), shapeA=SQR, shapeB=PULSE, ratio=R(12.07), blend=42, route=LAYERS, layers=2, stride=6, poly=V12,
    wild=12, freq=CUT(900), filterEnv=FE(48), res=24, release=420, effect=52, pan=90, treble=60, tail=48)
add(M, 'lead', 'Rage Lead', shapeA=SAW, shapeB=SQR, ratio=R(.1), blend=48, drive=62, clip=52, freq=CUT(3200), filterEnv=FE(18), res=34,
    poly=MONO, glide=60, rate=HZ(5.6), depth=VIB(.14), delay=62, effect=36, release=220, treble=58, wheel=W_VIB)
add(M, 'bass', 'Sliding 808', bass(shapeA=SINE, pitchA=SW(.15), mdec=0, duration=T(3.8), sustain=S(.25), decay=40, drive=58, clip=46,
    freq=CUT(2600), glide=130, release=260, effect=0, bass=64, mvel=20, velocity=30, index=10, fmEnv=70))
add(M, 'bass', 'Wide Reese', bass(shapeA=SAW, shapeB=SAW, ratio=R(.2), blend=50, sub=24, freq=CUT(480), res=34, split=30, drive=48,
    rate=HZ(.5), depth=VIB(.04, -1), chorus=40, effect=8, release=160, key=KT(.3)))
add(M, 'bass', 'Rubber House', bass(shapeA=SINE, shapeB=SQR, ratio=R(12), index=34, fmEnv=72, duration=T(.5), sustain=S(0), mdec=10,
    freq=CUT(1100), filterEnv=FE(16), drive=34, sub=12, glide=0, release=90))
add(M, 'bass', 'Donk Bass', bass(ratio=R(12), index=30, fmEnv=94, duration=T(.42), sustain=S(0), mdec=0, decay=34, pitchA=SW(2),
    drive=48, clip=34, freq=CUT(3600), glide=0, release=80, effect=12))
add(M, 'key', 'Neo Soul Keys', pluck(3.6), TREM(.28), decay=24, ratio=R(0), index=30, fmEnv=62, sub=6, freq=CUT(2300),
    filterEnv=FE(12), rate=HZ(4.1), release=360, effect=42, chorus=62, drive=26, bass=56, treble=46)
add(M, 'key', 'Lo-Fi Keys', pluck(2.6), shapeA=14, ratio=R(12), index=26, fmEnv=62, noiseA=8, color=66, holdB=30, rate=HZ(.9),
    depth=VIB(.14), delay=0, freq=CUT(1500), treble=34, drive=36, release=320, effect=34, chorus=66, blend=10)
add(M, 'pad', 'Dream Strings', strings(.45, shapeB=44, ratio=R(12.09), blend=34, freq=CUT(3000), wild=8, chorus=78, release=1800,
    effect=78, tail=80, room=86))
add(M, 'pad', 'Cinema Strings', strings(.3, layers=3, stride=4, wild=14, freq=CUT(2600), matk=70, filterEnv=FE(12), sub=12,
    noiseA=4, color=64, bass=56, release=1100, effect=66, tail=72, pan=100))
add(M, 'key', 'Drill Strings', strings(duration=T(.5), sustain=S(0), tilt=ATK(.035, T(.5)), noiseA=14, color=70, depth=50,
    freq=CUT(4000), filterEnv=FE(14), release=260, effect=50, decay=40, wild=6, layers=3, stride=4, sub=10))
add(M, 'bass', 'Log Drum', bass(shapeA=14, ratio=R(7), index=28, fmEnv=80, pitchA=SW(3), duration=T(.75), sustain=S(0), mdec=0,
    decay=20, drive=54, clip=34, freq=CUT(1500), res=26, sub=20, glide=30, release=140))
add(M, 'key', 'Felt Keys', pluck(2.8), decay=16, shapeA=20, ratio=R(12), index=14, fmEnv=66, noiseA=7, color=40, freq=CUT(800),
    filterEnv=FE(24), release=460, effect=54, tail=66, treble=40, bass=56)
add(M, 'pad', 'Night Drive Brass', shapeA=SAW, shapeB=SAW, ratio=R(.11), blend=50, route=LAYERS, layers=2, stride=6, poly=V12,
    tilt=ATK(.07), freq=CUT(600), filterEnv=FE(32), matk=64, mdec=14, res=24, release=420, effect=48, chorus=58, pan=80)
add(M, 'key', 'Pop Glass Pluck', pluck(.9), ratio=R(31), index=14, fmEnv=84, shapeB=10, blend=8, freq=CUT(9000), release=700, effect=62,
    treble=62, tail=62, damping=24, wet=58)
add(M, 'pad', 'Trance Gate', shapeA=SAW, shapeB=SAW, ratio=R(.12), blend=50, route=LAYERS, layers=2, stride=6, poly=V12, sync=S_8,
    duration=T(.17), tilt=ATK(.004, T(.17)), sustain=S(.4), freq=CUT(3600), filterEnv=FE(14), release=300, effect=58, pan=100, wild=12,
    chorus=50)
add(M, 'key', 'Warehouse Stab', pluck(.7), shapeA=SAW, shapeB=SAW, ratio=R(7), blend=40, freq=CUT(420), filterEnv=FE(42), res=46,
    drive=44, route=LAYERS, layers=2, stride=6, poly=V12, release=520, effect=66, tail=72, damping=62, velocity=70)
add(M, 'bass', 'Techno Rumble', bass(shapeA=SINE, shapeB=SAW, ratio=R(.1), blend=20, sub=52, noiseA=10, color=12, freq=CUT(210), res=30,
    drive=60, sync=S_8, duration=T(.3), tilt=ATK(.02, T(.3)), sustain=S(0), effect=34, damping=90, room=70, tail=58, glide=0, release=200))
add(M, 'lead', 'Chopped Vox', shapeA=PULSE, shapeB=SAW, ratio=R(.07), blend=30, type=4, res=80, split=62, freq=CUT(900), key=KT(.25),
    filterEnv=FE(10), matk=70, rate=HZ(5.5), depth=VIB(.16), delay=58, pitchA=SW(-.5), pitchB=SW(-.5), poly=MONO, glide=55, effect=52,
    release=260, tilt=ATK(.03), wheel=W_VIB, mdec=0, duration=T(1.2), sustain=S(.7))
add(M, 'pad', 'Airy Pad', pad(.8, shapeA=TRI, ratio=R(19), blend=30, noiseA=26, color=72, type=26, freq=CUT(2600), res=26,
    treble=62, bass=40, damping=20, wild=8, swell=80))
add(M, 'key', 'Phonk Cowbell', pluck(.5), shapeA=SQR, shapeB=SQR, ratio=R(6.86), blend=48, type=10, res=52, freq=CUT(1400), key=KT(.9),
    drive=56, clip=40, release=220, effect=36, coarse=75, decay=8)
add(M, 'key', 'Sugar Bells', pluck(1.6), ratio=R(38.02), index=14, fmEnv=70, shapeA=8, blend=6, pitchA=SW(.15), freq=CUT(11000),
    treble=64, release=1100, effect=66, tail=66, chorus=66, coarse=75)
add(M, 'key', 'Garage Organ', ratio=R(19), blend=34, sub=34, index=14, fmEnv=66, mdec=0, duration=T(1.1),
    sustain=S(.55), decay=20, drive=36, freq=CUT(4200), release=110, effect=30, velocity=40)

# ================================================================================================================
# MUTANT: festival-sized sound design. High growth, Strike and Keys maps, crushed, torn and bent.
X = 'Mutant'
add(X, 'pad', 'Broken Supersaw', TREM(.4), shapeA=SAW, shapeB=SAW, ratio=R(.16), blend=50, route=LAYERS, layers=4, stride=5, poly=V12,
    growth=28, wild=30, seed=3113, holdB=60, freq=CUT(5200), filterEnv=FE(12), sync=S_8, duration=T(.3), sustain=S(.5),
    tilt=ATK(.02, T(.3)), release=340, effect=52, pan=100, clip=44, drive=34)
add(X, 'key', 'Wet Metal', pluck(.8), shapeA=10, shapeB=TRI, ratio=R(14.3), index=26, fmEnv=80, pitchB=SW(-4), freq=CUT(2600), res=58,
    type=56, split=52, route=STRIKE, growth=46, wild=30, seed=5153, effect=56, release=520, drive=34)
add(X, 'pad', 'Elastic Chords', shapeA=SAW, shapeB=SQR, ratio=R(12), blend=32, pitchA=SW(-1.5), pitchB=SW(-1.5), mdec=0, route=LAYERS,
    layers=2, stride=6, poly=V12, growth=14, seed=91, wild=10, freq=CUT(1200), filterEnv=FE(32), res=36, duration=T(.9),
    sustain=S(.7), release=360, effect=48, pan=95, clip=34, wheel=W_FILT)
add(X, 'lead', 'Shattered Lead', shapeA=SAW, shapeB=PULSE, ratio=R(12), index=38, fmEnv=66, holdB=26, blend=34, drive=58, clip=50,
    freq=CUT(3000), res=44, route=STRIKE, growth=28, wild=8, seed=1984, poly=MONO, glide=90, rate=HZ(6), depth=VIB(.2), delay=58,
    effect=42, release=260)
add(X, 'bass', 'Rubber Creature', bass(shapeA=30, shapeB=SAW, ratio=R(7), index=38, fmEnv=72, pitchB=SW(1), mdec=30, type=8,
    res=70, split=48, freq=CUT(500), filterEnv=FE(28), sub=42, drive=56, duration=T(1.3), sustain=S(.4), route=STRIKE, growth=42,
    seed=777, glide=110, wheel=W_GROW, effect=14))
add(X, 'key', 'Crushed Orchid', pluck(1.5), shapeA=SAW, shapeB=TRI, ratio=R(12), blend=44, holdB=18, index=18, freq=CUT(3600), res=34,
    filterEnv=FE(14), route=KEYS, growth=36, wild=12, seed=6707, effect=64, release=900, tail=66)
add(X, 'fx', 'Gravity Drop', shapeA=SAW, shapeB=SQR, ratio=R(12.3), blend=46, pitchA=SW(36), pitchB=SW(30), mdec=70, duration=T(2.6),
    sustain=S(.2), tilt=0, holdB=70, res=46, freq=CUT(1800), filterEnv=FE(22), route=LAYERS, layers=4, stride=3, growth=34, wild=52,
    seed=909, drive=52, clip=44, effect=60, release=900, poly=V12)
add(X, 'lead', 'Mutant Vox', shapeA=PULSE, shapeB=SAW, ratio=R(.1), blend=26, index=16, type=2, res=88, split=70, freq=CUT(800),
    filterEnv=FE(18), matk=20, mdec=66, key=KT(.15), route=ZONES, growth=40, seed=2024, rate=HZ(5), depth=VIB(.18), delay=40, glide=80,
    poly=MONO, effect=54, release=340, drive=30, duration=T(2), sustain=S(.8))
add(X, 'bass', 'Liquid Bass', bass(shapeA=SAW, ratio=R(.05), index=40, sub=30, type=22, res=72, freq=CUT(300),
    filterEnv=FE(30), sync=S_8D, duration=T(.36), tilt=ATK(.16, T(.36)), sustain=S(.5), matk=60, drive=50, growth=20, seed=404,
    clip=34, glide=80, effect=10))
add(X, 'perc', 'Paper Shredder', noiseA=58, shapeA=SAW, color=64, noiseB=40, blend=40, holdB=84, loop=LOOP(.045), duration=T(.12),
    tilt=0, sustain=S(.2), type=10, res=50, freq=CUT(2400), route=KEYS, growth=70, wild=66, seed=6707, drive=44, effect=34, release=260,
    key=KT(.5))
add(X, 'pad', 'Swarm Strings', strings(.22, layers=4, stride=5, wild=46, growth=26, seed=1212, rate=HZ(7), depth=VIB(.3), delay=20,
    freq=CUT(3600), res=30, effect=64, release=900, pan=100, noiseA=6, clip=28))
add(X, 'key', 'Glass Crusher', pluck(1.9), ratio=R(26.4), index=44, fmEnv=76, holdB=78, shapeB=14, route=STRIKE, growth=44, wild=24,
    seed=6707, freq=CUT(6000), res=30, effect=62, release=1200, treble=58, drive=24)
add(X, 'pad', 'Stutter Bloom', pad(.02, loop=LOOP(.125), duration=T(.22), tilt=ATK(.05, T(.22)), sustain=S(.2), shapeA=SAW, shapeB=SAW,
    ratio=R(12.1), blend=40, growth=32, wild=10, seed=3636, layers=3, stride=4, freq=CUT(1500), filterEnv=FE(26), res=36, release=900,
    clip=30))
add(X, 'key', 'Alien Pluck', pluck(.65), shapeA=SQR, ratio=R(16), index=32, fmEnv=24, pitchA=SW(.4), type=14, res=66,
    freq=CUT(1300), filterEnv=FE(-18), split=40, route=KEYS, growth=36, wild=10, seed=227, effect=66, release=620, tail=64)
add(X, 'pad', 'Torn Strings', strings(.09, noiseA=14, color=70, holdB=66, wild=26, growth=30, seed=4747, drive=52, clip=44, res=40,
    freq=CUT(2900), rate=HZ(8.5), depth=66, balance=45, delay=0, effect=58, layers=3, stride=4, tune=-0.1))
add(X, 'pad', 'Bent Choir', pad(.16, shapeA=88, shapeB=SAW, ratio=R(.1), blend=34, type=3, res=82, split=64, freq=CUT(760), key=KT(.2),
    pitchA=SW(-1), pitchB=SW(-1.3), mdec=0, growth=24, seed=1616, wild=10, rate=HZ(4.6), depth=VIB(.16), layers=3, stride=4, duration=T(3.5), tilt=ATK(.16, T(3.5)), sustain=S(.9)))
add(X, 'fx', 'Hydraulic Arm', noiseA=34, shapeA=SAW, color=46, shapeB=SQR, ratio=R(5), blend=32, pitchA=SW(-22), pitchB=SW(-18), matk=14,
    mdec=58, mhold=84, duration=T(1.8), tilt=ATK(.35, T(1.8)), sustain=S(.3), type=8, res=72, freq=CUT(600), filterEnv=FE(30),
    route=KEYS, growth=56, wild=40, seed=227, drive=48, effect=50, release=420)
add(X, 'tex', 'Static Flower', pad(.5, noiseA=42, color=84, shapeA=TRI, shapeB=SAW, holdB=84, ratio=R(12), blend=44, freq=CUT(3000),
    res=48, type=30, growth=58, wild=24, seed=9001, layers=4, stride=5, rate=HZ(9), depth=78, balance=90, mhold=90))
add(X, 'bass', 'Neon Gristle', bass(shapeA=SAW, shapeB=SAW, ratio=R(.18), index=54, fmEnv=44, blend=28, holdB=74, type=78, split=66, res=62,
    freq=CUT(700), filterEnv=FE(20), mdec=40, drive=68, clip=56, sub=20, growth=26, seed=3003, rate=HZ(3), depth=70, balance=60,
    effect=12, wheel=W_GROW))
add(X, 'pad', 'Wobble Chords', shapeA=SAW, shapeB=SAW, ratio=R(12.1), blend=38, sync=S_4T, duration=T(.33),
    tilt=ATK(.1, T(.33)), sustain=S(.35), freq=CUT(520), filterEnv=FE(40), matk=60, res=38, route=LAYERS, layers=2, stride=6, poly=V12,
    growth=18, seed=622, wild=12, effect=50, release=340, clip=38, drive=34, pan=100)
add(X, 'key', 'Data Petals', pluck(.3), shapeA=TRI, shapeB=SQR, ratio=R(24), index=24, fmEnv=70, holdB=26, mhold=90, loop=LOOP(.19),
    pitchB=SW(12), route=KEYS, growth=30, wild=12, seed=8049, freq=CUT(4600), res=36, effect=72, release=820, tail=68)
add(X, 'lead', 'Zipper Lead', shapeA=62, shapeB=SAW, ratio=R(12), index=26, fmEnv=70, mhold=92, filterEnv=FE(34), freq=CUT(800), res=56,
    mdec=60, duration=T(1.4), sustain=S(.8), route=ZONES, growth=24, seed=8080, glide=60, poly=MONO, drive=50, clip=36, effect=44,
    release=260)
add(X, 'fx', 'Pressure Valve', noiseA=78, color=76, shapeA=PULSE, ratio=R(31), index=40, duration=T(1.8),
    tilt=ATK(.9, T(1.8)), attack=10, sustain=S(0), decay=0, type=12, res=68, freq=CUT(500), filterEnv=FE(48), matk=30, route=KEYS,
    growth=44, wild=44, seed=8049, effect=62, release=380, tail=66, key=KT(.3))
add(X, 'tex', 'Molten Pad', pad(.7, shapeA=SAW, shapeB=SAW, ratio=R(.18), blend=48, index=30, fmEnv=62, drive=48, res=54, split=56,
    type=74, freq=CUT(900), filterEnv=FE(20), mdec=60, growth=48, wild=16, seed=2929, layers=4, stride=5, clip=36, rate=HZ(.6), depth=66,
    balance=40))
add(X, 'perc', 'Strike Roulette', pluck(.6), shapeA=SAW, shapeB=SQR, ratio=R(9.7), index=34, fmEnv=76, noiseA=24, color=58, holdB=68,
    pitchA=SW(15), pitchB=SW(8), freq=CUT(1500), filterEnv=FE(26), res=48, route=STRIKE, growth=82, wild=70, seed=1111, drive=42,
    clip=36, effect=44, release=380)

# ================================================================================================================
# CELLAR: early-90s bedroom ambience and braindance: sour tunings, worn tape, acid, rolls and machine noise.
C = 'Cellar'
add(C, 'pad', 'Cellar Ambience', pad(1.0, shapeA=TRI, shapeB=SAW, ratio=R(.22), blend=36, freq=CUT(700), res=26, treble=38, bass=60,
    rate=HZ(.28), depth=VIB(.1, -1), damping=66, room=100, tail=76, growth=12, seed=1234, release=3200, pan=45, layers=3, stride=4))
add(C, 'key', 'Tin Cathedral', pluck(5.5), ratio=R(18.4), index=34, fmEnv=64, shapeB=8, route=KEYS, growth=24, wild=16, seed=6302,
    freq=CUT(4200), effect=92, wet=78, tail=92, room=100, release=3000, damping=36)
add(C, 'pad', 'Warped Tape Strings', strings(.26, shapeA=46, ratio=R(-12), rate=HZ(1.1), depth=VIB(.34), delay=0, noiseA=8, color=44,
    freq=CUT(1300), treble=30, bass=58, drive=34, clip=30, growth=10, seed=1971, release=800, effect=60, chorus=82, tune=-0.1, blend=30, holdB=40))
add(C, 'lead', 'Lonely Strings', strings(.2, shapeB=40, ratio=R(12), blend=16, noiseA=9, color=58, freq=CUT(1500), rate=HZ(5),
    depth=VIB(.2), delay=70, effect=76, tail=82, room=90, release=1500, tune=-.2, growth=8, seed=21, route=CLONE, poly=V8))
add(C, 'perc', 'Drill Roll', shapeA=TRI, noiseA=34, color=62, pitchA=SW(20), loop=LOOP(.052), duration=T(.1), tilt=0, sustain=S(0),
    decay=20, mdec=0, freq=CUT(2600), filterEnv=FE(16), res=30, route=KEYS, growth=52, wild=44, seed=2001, drive=46, effect=24,
    release=160, key=KT(.3))
add(C, 'perc', 'Snare Rush', noiseA=64, color=70, shapeA=TRI, ratio=R(5), blend=22, pitchA=SW(12), sync=S_8,
    duration=T(.17), tilt=0, sustain=S(0), decay=16, mdec=0, freq=CUT(5000), type=28, res=24, route=KEYS, growth=40, wild=40, seed=1997,
    drive=44, clip=36, effect=30, release=180, key=KT(.2))
add(C, 'bass', 'Cellar Acid', bass(shapeA=SAW, res=92, split=0, freq=CUT(260), filterEnv=FE(40), duration=T(.55), sustain=S(.25),
    mdec=10, drive=54, clip=34, glide=75, mvel=90, effect=16, release=90, key=KT(.3), bass=50))
add(C, 'bass', 'Sour Squelch', bass(shapeA=SQR, shapeB=SQR, ratio=R(.16), blend=40, type=20, res=95, split=8, freq=CUT(330), filterEnv=FE(46),
    matk=80, mdec=30, duration=T(.9), tilt=ATK(.05, T(.9)), sustain=S(.4), drive=66, clip=44, glide=120, mvel=100, effect=26, growth=10,
    seed=303, wheel=W_GROW))
add(C, 'fx', 'Modem Weather', shapeA=SQR, shapeB=SAW, holdB=24, ratio=R(27), index=70, fmEnv=40, mhold=96, loop=LOOP(.31), duration=T(.9),
    sustain=S(.6), pitchA=SW(9), pitchB=SW(-20), type=40, res=44, freq=CUT(3600), route=KEYS, growth=72, wild=60, seed=5600, effect=40,
    release=260, drive=26)
add(C, 'key', 'Prepared Wires', pluck(1.6), shapeA=52, ratio=R(13.6), index=26, fmEnv=70, noiseA=8, color=74, freq=CUT(1100),
    filterEnv=FE(36), res=42, route=KEYS, growth=34, wild=14, seed=1949, effect=56, release=700, room=40, tail=58)
add(C, 'key', 'Sour Music Box', pluck(1.8), ratio=R(28.4), index=10, fmEnv=74, shapeA=6, coarse=75, tune=-.35, rate=HZ(.7), depth=VIB(.12),
    delay=0, freq=CUT(7000), route=KEYS, growth=14, wild=14, seed=1999, effect=70, release=1300, tail=74, noiseA=3, color=80)
add(C, 'pad', 'Sleepwalk Pad', pad(1.4, shapeB=TRI, ratio=R(12.18), blend=38, index=14, freq=CUT(1000), damping=58,
    chorus=80, room=100, tail=92, wet=78, rate=HZ(.2), depth=VIB(.14, -1), delay=0, growth=18, seed=4688, release=4200))
add(C, 'lead', 'Broken Dictaphone', shapeA=SAW, shapeB=TRI, noiseA=16, color=72, ratio=R(.12), blend=34, type=3, res=46, split=44,
    freq=CUT(1300), key=KT(.2), rate=HZ(2.3), depth=VIB(.5), delay=0, drive=62, clip=48, growth=16, seed=1978, effect=26, release=200,
    poly=V4, tilt=ATK(.02))
add(C, 'tex', 'Radiator Hum', pad(1.1, shapeA=PULSE, shapeB=SQR, ratio=R(-12.1), blend=42, sub=20, noiseA=18, color=30, freq=CUT(420),
    res=62, split=58, type=44, growth=34, seed=5060, rate=HZ(.13), depth=70, balance=50, drive=34, layers=3, stride=4, treble=44))
add(C, 'perc', 'Rusted Ratchet', noiseA=30, shapeA=SQR, color=68, ratio=R(10.6), index=44, fmEnv=70, loop=LOOP(.083), duration=T(.14),
    tilt=0, sustain=S(0), decay=0, type=12, res=64, freq=CUT(1900), filterEnv=FE(16), route=KEYS, growth=58, wild=52, seed=6707,
    effect=38, release=300, drive=32)
add(C, 'key', 'Pinball Relay', pluck(.22), TREM(.42), shapeA=TRI, ratio=R(21), index=34, fmEnv=76, pitchA=SW(.3), loop=LOOP(.147),
    route=KEYS, growth=30, wild=20, seed=1974, freq=CUT(2800), res=44, filterEnv=FE(18), effect=52, release=460, rate=HZ(1.2), delay=0)
add(C, 'pad', 'Sour Choir', pad(.35, shapeA=84, shapeB=SAW, ratio=R(.3), blend=42, type=5, res=74, split=58, freq=CUT(700), key=KT(.25),
    noiseA=10, color=62, growth=20, wild=24, seed=1996, rate=HZ(3.6), depth=VIB(.2), damping=60, layers=3, stride=4, tune=-0.2))
add(C, 'key', 'Stone Chimes', pluck(3.6), ratio=R(14.7), index=40, fmEnv=66, blend=14, route=KEYS, growth=36, wild=32, seed=5153,
    freq=CUT(5000), effect=80, release=2600, tail=86, room=94, key=KT(.5))
add(C, 'tex', 'Rust Texture', pad(.9, noiseA=54, color=40, shapeA=SQR, shapeB=SAW, ratio=R(6.2), holdB=72, blend=38, type=10, res=78,
    split=60, freq=CUT(800), growth=64, wild=44, seed=1888, layers=4, stride=5, drive=44, mhold=86, mdec=80, filterEnv=FE(22),
    rate=HZ(.5), depth=72, balance=80))
add(C, 'perc', 'Basement Kit', pluck(.5), decay=20, noiseA=30, color=60, shapeB=SAW, noiseB=34, ratio=R(13), blend=18, index=20,
    fmEnv=72, pitchA=SW(26), freq=CUT(1600), filterEnv=FE(22), res=32, key=KT(.1), route=KEYS, growth=74, wild=66, seed=8078, drive=50,
    clip=42, effect=26, release=220, mdec=0)
add(C, 'lead', 'Window Buzz', shapeA=PULSE, shapeB=PULSE, ratio=R(7), blend=36, drive=66, clip=52, freq=CUT(2200), res=36, type=84,
    split=40, poly=MONO, glide=95, rate=HZ(6.4), depth=VIB(.1), delay=50, effect=40, release=180, growth=12, seed=1999, wheel=W_VIB)
add(C, 'bass', 'Hollow Triangle', bass(shapeA=TRI, shapeB=TRI, ratio=R(.13), blend=50, sub=14, freq=CUT(900), drive=18, effect=16, chorus=50,
    release=150, glide=28, duration=T(3), sustain=S(.7)))
add(C, 'tex', 'Slow Fog', pad(2.4, noiseA=48, color=34, shapeA=TRI, ratio=R(12.1), blend=42, type=18, res=58, split=44,
    freq=CUT(720), growth=28, seed=5153, layers=3, stride=4, room=100, tail=95, wet=85, effect=95, release=5200, damping=62,
    rate=HZ(.11), depth=72, balance=85, delay=0))
add(C, 'pad', 'Uneasy Strings', strings(.6, layers=3, stride=4, ratio=R(1.02), blend=30, wild=34, growth=12, seed=2112, rate=HZ(6.2),
    depth=VIB(.22), delay=30, freq=CUT(2500), noiseA=9, color=66, effect=74, tail=84, room=92, release=1600))
add(C, 'tex', 'Metal Insects', shapeA=TRI, shapeB=SQR, ratio=R(22.6), index=50, fmEnv=66, loop=LOOP(.068), duration=T(.2), tilt=26,
    sustain=S(.1), coarse=68, type=14, res=60, freq=CUT(4200), route=KEYS, growth=62, wild=46, seed=6707, effect=76, release=900,
    tail=80, rate=HZ(2.7), depth=80, balance=100, pan=100)

assert len(BANK) == 100 and len({b['name'] for b in BANK}) == 100, len(BANK)
for s_ in (G, M, X, C): assert sum(b['set'] == s_ for b in BANK) == 25, s_

# ---- write, render, level --------------------------------------------------------------------------------------
def changes(b, levels):
    """(id, index, value) for everything that differs from the plugin's defaults, clamped to the parameter's range."""
    out = []
    v = dict(b['v'], volume=levels.get(b['name'], -10))
    for i, (id_, _, d, lo, hi, _, kind, _) in enumerate(panel.params):
        if id_ not in v: continue
        x = min(hi, max(lo, v[id_]))
        x = int(round(x)) if kind in ('int', 'choice', 'bool') else round(float(x), 2)
        if x != d: out.append((id_, i, x))
    return out
def header(levels):
    o = ['#pragma once', '// Written by tools/factory_bank.py. Do not edit by hand: change BANK there.', '#include "Params.h"',
         'namespace sp {', 'struct BankValue {', '    short id;', '    float value;', '};',
         'struct BankProgram {', '    const char *name;', '    const BankValue *values;', '    int count;', '};']
    rows = []
    for n, b in enumerate(BANK):
        ch = changes(b, levels)
        o.append('static const BankValue bank%d[] = {%s};' % (n, ', '.join('{k%s, %s}' % (i, repr(float(x)) + 'f') for i, _, x in ch)))
        rows.append('    {"%s", bank%d, %d},' % (b['name'], n, len(ch)))
    o += ['static const BankProgram factoryBank[] = {'] + rows + ['};', '} // namespace sp']
    OUT.write_text('\n'.join(o) + '\n')
PHRASES = {   # (note, start, length, velocity); chords, lines and hits that suit each kind
    'pad': [(n, 0, 3.2, 96) for n in (45, 60, 64, 67)] + [(n, 3.5, 3.0, 96) for n in (41, 60, 65, 69)],
    'tex': [(n, 0, 6.2, 100) for n in (48, 60, 67)],
    'key': [(n, .3 * i, .5, v) for i, (n, v) in enumerate(zip((57, 60, 64, 67, 72, 71, 67, 64), (110, 84, 92, 70, 118, 88, 76, 96)))]
         + [(n, 3.0, 1.6, 100) for n in (57, 60, 64)],
    'lead': [(69, 0, .7, 104), (72, .65, .5, 96), (71, 1.1, .5, 88), (64, 1.6, 1.6, 110), (67, 3.2, 1.6, 100)],
    'bass': [(33, 0, .7, 112), (33, .8, .3, 84), (36, 1.1, .5, 100), (40, 1.55, .3, 92), (31, 2.0, 1.2, 110), (33, 3.4, 1.4, 118)],
    'perc': [(48 + i, .28 * i, .22, 40 + (i * 37) % 85) for i in range(12)] + [(48, 3.6, .8, 120)],
    'fx': [(48, 0, 1.6, 110), (55, 2.0, 1.2, 70), (62, 3.6, 1.6, 120)]}
SECONDS = 8
def zig():
    sys.path.insert(0, str(SDK / 'tools'))
    from build import find_zig
    return find_zig()
def render(programs):
    """programs: list of (kind or phrase, full value list). Returns stereo float arrays from the real instrument."""
    d = root / 'build/bank'; d.mkdir(parents=True, exist_ok=True)
    exe = d / ('render' + ('.exe' if os.name == 'nt' else ''))
    src = root / 'tests/bank.cpp'
    newest = max(f.stat().st_mtime for f in [src, *(p for p in (root / 'src').glob('*.*') if p.name != OUT.name)])
    if not OUT.exists(): header({})
    if not exe.exists() or newest > exe.stat().st_mtime:
        subprocess.check_call([*map(str, zig()), 'c++', '-std=c++17', '-O2', '-I' + str(SDK / 'framework'), str(src), '-o', str(exe)])
    lines = [f'{len(programs)} {SECONDS * SR}']
    for kind, vals in programs:
        ph = PHRASES[kind] if isinstance(kind, str) else kind
        lines.append(' '.join('%.6g' % x for x in vals))
        lines.append(str(len(ph)) + ' ' + ' '.join(f'{n} {int(s * SR)} {int((s + l) * SR)} {v}' for n, s, l, v in ph))
    (d / 'jobs.txt').write_text('\n'.join(lines))
    subprocess.check_call([str(exe), str(d / 'jobs.txt'), str(d / 'out.raw')])
    return np.fromfile(d / 'out.raw', '<f4').reshape(len(programs), -1, 2)
def full(b, levels):
    v = [p[2] for p in panel.params]
    for _, i, x in changes(b, levels): v[i] = x
    return v
def kweight(x):
    from scipy.signal import lfilter
    y = lfilter([1.5351249, -2.6916962, 1.1983928], [1, -1.6906593, .7324808], x, axis=0)      # BS.1770 (48 kHz values)
    return lfilter([1, -2, 1], [1, -1.9900475, .9900723], y, axis=0)
def loud(x, win=.4):
    """Loudest 400 ms, K-weighted, in LUFS."""
    n = int(win * SR); c = np.concatenate([[0], np.cumsum((kweight(x) ** 2).sum(1))])
    e = (c[n:] - c[:-n])[::n // 8] / n
    return -.691 + 10 * np.log10(e.max() + 1e-12)
TARGET, PEAK = -18.0, -2.5
def level():
    levels = json.loads(LEVELS.read_text()) if LEVELS.exists() else {}
    for it in range(6):
        y = render([(b['kind'], full(b, levels)) for b in BANK]); worst = 0
        for b, x in zip(BANK, y):
            l, p = loud(x), 20 * np.log10(np.abs(x).max() + 1e-9); now = levels.get(b['name'], -10)
            new = round(min(6, max(-40, now + min(TARGET - l, PEAK - p))), 1)
            worst = max(worst, abs(new - now)); levels[b['name']] = new
        print('pass', it + 1, 'largest change %.1f dB' % worst)
        if worst < .3: break
    LEVELS.write_text(json.dumps(levels, indent=1) + '\n')
    return levels
def save(path, x):
    import wave
    with wave.open(str(path), 'wb') as f:
        f.setparams((2, 2, SR, 0, 'NONE', '')); f.writeframes(np.rint(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
def wavs(levels):
    y = render([(b['kind'], full(b, levels)) for b in BANK]); d = root / 'build/bank'
    fade = np.ones(SECONDS * SR); fade[-SR // 2:] = np.linspace(1, 0, SR // 2)
    for old in d.glob('*.wav'): old.unlink()
    for n, (b, x) in enumerate(zip(BANK, y)): save(d / ('%03d %s.wav' % (n + 9, b['name'])), x * fade[:, None])
    for s in (G, M, X, C): save(d / f'tour-{s}.wav', np.concatenate([x * fade[:, None] for b, x in zip(BANK, y) if b['set'] == s]))
if __name__ == '__main__':
    lv = level() if '--level' in sys.argv else json.loads(LEVELS.read_text()) if LEVELS.exists() else {}
    header(lv)
    if '--wav' in sys.argv: wavs(lv)
    print('wrote', OUT.name, len(BANK), 'programs')
