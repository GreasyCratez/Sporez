"""Measures the 0.3.0 bank with the real instrument. Run from Sporez/: python tests/bank_audit.py
Per program: loudness, peak, left/right balance, brightness, tuning over twelve notes, time to half level, level that is
left 1.5 s after the last key, how evenly the twelve notes play, and its nearest neighbour in the bank."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import json
import numpy as np
import factory_bank as fb
SR = fb.SR
lv = json.loads(fb.LEVELS.read_text())
db = lambda x: 20 * np.log10(x + 1e-9)
def cents(x, hz):
    """Offset of the strongest period within 120 cents of the expected one, and how periodic the sound is."""
    n = 1 << 15; x = x[:n] * np.hanning(min(n, len(x)))
    a = np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2); a /= a[0] + 1e-12
    k = 4                                                   # four periods: finer, and it ignores an octave-up partial
    lags = SR / hz * k * 2 ** (np.arange(-120, 121, 2) / 1200)
    v = np.interp(lags, np.arange(n), a[:n]); i = int(v.argmax())
    return 120 - 2 * i, v[i]
def bands(x):
    out = []
    for part in np.array_split(x[:6 * SR].mean(1), 12):
        s = np.abs(np.fft.rfft(part * np.hanning(len(part)))) ** 2; f = np.fft.rfftfreq(len(part), 1 / SR)
        out += [s[(f >= a) & (f < a * 2)].sum() for a in (40, 80, 160, 320, 640, 1280, 2560, 5120, 10240)]
    v = np.log10(np.array(out) + 1e-3 * max(out)); return (v - v.mean()) / (v.std() + 1e-9)
main = fb.render([(b['kind'], fb.full(b, lv)) for b in fb.BANK])
base = {'bass': 33, 'perc': 48, 'fx': 48}
def dry(b):
    """The scale test without room, long release or slow attack, so one note cannot smear into the next."""
    v = dict(b['v'], effect=0, release=40, glide=0)
    if b['kind'] in ('pad', 'tex'): v['tilt'] = 0
    return fb.full(dict(b, v=v), lv)
notes = [([(base.get(b['kind'], 57) + i, .6 * i, .5, 96) for i in range(12)], dry(b)) for b in fb.BANK]
scale = fb.render(notes)
sig = np.array([bands(x) for x in main]); sig -= sig.mean(0); sig /= sig.std(1, keepdims=True); sim = sig @ sig.T / sig.shape[1]; np.fill_diagonal(sim, 0)
flags = 0
for n, (b, x, s) in enumerate(zip(fb.BANK, main, scale)):
    L = fb.loud(x); m = x.mean(1); rms = np.sqrt((x ** 2).mean(0)); lean = db(rms[0]) - db(rms[1])
    sp = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); cen = (sp * f).sum() / sp.sum()
    segs = [s[int((.6 * i + .08) * SR):int((.6 * i + .5) * SR)].mean(1) for i in range(12)]
    c = [cents(q, 440 * 2 ** ((base.get(b['kind'], 57) + i - 69) / 12)) for i, q in enumerate(segs)]
    good = [q[0] for q in c if q[1] > .3]; off = np.median(good) if good else 0; wide = np.ptp(good) if good else 0
    e = np.array([db(np.abs(s[int(.6 * i * SR):int((.6 * i + .5) * SR)]).max()) for i in range(12)]); even = np.ptp(e)
    air = 10 * np.log10(sp[f > 2500].sum() / sp.sum())
    env = np.sqrt(np.convolve(m[:2 * SR] ** 2, np.ones(441) / 441, 'same')); att = np.argmax(env > .5 * env[:SR * 2].max()) / SR
    end = max(q[1] + q[2] for q in fb.PHRASES[b['kind']]); tail = db(np.abs(x[int(min(7.5, end + 1) * SR):]).max())
    w = []
    melodic = b['kind'] in ('pad', 'key', 'lead', 'bass')
    if L < fb.TARGET - 1.5: w.append('QUIET')
    if abs(lean) > 1: w.append('LEAN')
    if melodic and (abs(off) > 15 or wide > 50): w.append('TUNE')
    if melodic and np.median([q[1] for q in c]) < .3: w.append('UNPITCHED')
    if even > (12 if melodic else 18): w.append('UNEVEN')
    if sim[n].max() > .9: w.append('LIKE')
    flags += bool(w)
    print('%3d %-20s %-4s L%6.1f pk%6.1f vol%6.1f lean%5.1f cen%6.0f air%4.0f cents%4.0f/%3.0f per%.2f even%5.1f att%.2f tail%4.0f  %.2f %-18s %s' % (
        n + 9, b['name'], b['kind'], L, db(np.abs(x).max()), lv[b['name']], lean, cen, air, off, wide, np.median([q[1] for q in c]), even,
        att, tail, sim[n].max(), fb.BANK[int(sim[n].argmax())]['name'], ' '.join(w)))
print(flags, 'programs flagged')
