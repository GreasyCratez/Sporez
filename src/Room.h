#pragma once
#include "Genome.h"
namespace sp {
// Four modulated delay paths mixed by an energy-preserving Hadamard matrix.
// An age bound invalidates old cells on reset without clearing large buffers.
struct Room {
    static constexpr int N = 16384, mask = N - 1;
    float buf[4][N]{};
    int pos = 0, valid = 0;
    float damp[4]{}, dc[2]{}, low[2]{}, mid[2]{};
    float phase = 0, depth = 0, size = 0, fb = 0, lp = 0, vol = 0, boost = 0, hi = 0, lo = 0, wet = 0;
    float goal = 0, goalSize = 0, wetGoal = 0;
    void reset() {
        pos = valid = 0;
        phase = 0;
        for (float &x : damp)
            x = 0;
        for (int i = 0; i < 2; i++)
            dc[i] = low[i] = mid[i] = 0;
    }
    void setup(const Patch &p, float sr) {
        goal = std::exp2(p[kvolume] / 6.0206f) * .72f;
        goalSize = sr * (.34f + .008f * p[kroom]);
        depth = p[kchorus] * .000007f * sr;
        fb = .36f + .006f * p[ktail];
        lp = std::min(1.f, (.065f + .83f * sq(1 - p[kdamping] * .01f)) * 48000 / sr);
        boost = 1 + 3 * sq(p[kclip] * .01f);
        hi = bi(p[ktreble] * .01f) * .76f;
        lo = bi(p[kbass] * .01f) * .76f;
        wetGoal = std::min(1.f, p[krelease] / 170);
        if (!valid) {
            vol = goal;
            size = goalSize;
            wet = wetGoal;
        }
    }
    float tap(int j, float lag) const {
        int n = int(lag);
        if (n + 1 >= valid)
            return 0;
        return lerp(buf[j][(pos - n) & mask], buf[j][(pos - n - 1) & mask], lag - n);
    }
    float master(float x, int j, float sr) {
        dc[j] += (98 / sr) * (x - dc[j]);
        x -= dc[j];
        low[j] += (960 / sr) * (x - low[j]);
        mid[j] += (15100 / sr) * (x - mid[j]);
        x += low[j] * lo + (x - mid[j]) * hi;
        if (std::abs(x) < 1.e-18f)
            return 0;
        float y = vol * x;
        float over = std::max(0.f, std::abs(y) - .72f);
        float clean = std::copysign(std::min(.72f, std::abs(y)) + .28f * over / (.28f + over), y);
        float warm = squash(boost * y) / (1 + .18f * (boost - 1));
        return .935f * lerp(clean, warm, sat(7.f * (boost - 1)));
    }
    void process(const Tables &t, float sr, float &l, float &r, float sl, float srIn, bool held) {
        vol += .003f * (goal - vol);
        size += .00065f * (goalSize - size);
        wet += .001f * ((held ? 1.f : wetGoal) - wet);
        phase = wrap(phase + .31f / sr);
        float a = t.sin(phase) * depth, b = t.sin(wrap(phase + .25f)) * depth;
        float u = tap(0, .0317f * size + a), v = tap(1, .0379f * size - b), w = tap(2, .0433f * size - a),
              x = tap(3, .0531f * size + b);
        float in[] = {sl + .38f * srIn, srIn - .38f * sl, -srIn + .38f * sl, sl - .38f * srIn};
        float f[] = {u + v + w + x, u - v + w - x, u + v - w - x, u - v - w + x};
        for (int j = 0; j < 4; j++) {
            damp[j] += lp * (.5f * f[j] - damp[j]);
            buf[j][pos] = squash(.52f * in[j] + fb * damp[j]);
        }
        pos = (pos + 1) & mask;
        valid = std::min(N, valid + 1);
        l = master(l + wet * (.81f * (u + w - v) + .44f * x), 0, sr);
        r = master(r + wet * (.81f * (v + x + w) - .44f * u), 1, sr);
    }
};
} // namespace sp
