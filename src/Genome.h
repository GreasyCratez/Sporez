#pragma once
#include "Params.h"
#include <array>
#include <algorithm>
namespace sp {
using Patch = std::array<float, Count>;
inline float sat(float x) { return mpc::clamp(x, 0.f, 1.f); }
inline float lerp(float a, float b, float f) { return a + (b - a) * f; }
inline float bi(float f) { return 2 * f - 1; }
inline float sq(float a) { return a * a; }
inline float squash(float x) {
    x = mpc::clamp(x, -3.f, 3.f);
    return x * (27 + x * x) / (27 + 9 * x * x);
}
inline unsigned hash(unsigned n) {
    n ^= n >> 16;
    n *= 0x7feb352dU;
    n ^= n >> 15;
    n *= 0x846ca68bU;
    return n ^ (n >> 16);
}
inline float signedUnit(unsigned n) { return (int(n >> 8) - 8388608) * (1.f / 8388608); }
inline int branch(const Patch &p, int note, int vel) {
    int r = int(p[kroute]), b = note % 12;
    if (r == 1)
        b = (vel - 1) * 12 / 127;
    if (r == 2)
        b = mpc::clamp((note - 24) / 6, 0, 11);
    if (r >= 3)
        return int(p[kfocus]) - 1;
    return (b + int(p[krotate])) % 12;
}
// A curved path through seed space. Shared components keep related changes coherent.
// Root pitch and bus gain stay fixed. Each branch can be regenerated from host state.
struct Genome {
    Patch base{}, delta[12]{}, curve[12]{};
    int number = 0;
    void update(const Patch &p) {
        base = p;
        if (number == int(p[kseed]))
            return;
        number = int(p[kseed]);
        for (int b = 0; b < 12; b++) {
            unsigned root = hash(unsigned(number) * 113 + b);
            for (int j = G0; j < G1; j++) {
                float u = signedUnit(hash(root + j)), v = signedUnit(hash(root + 100 + j / 4));
                delta[b][j] = .78f * u + .42f * v;
                curve[b][j] = .21f * signedUnit(hash(root + 500 + j));
            }
        }
    }
    float length(int b, float mod = 0) const {
        float t = base[kpath1 + b] * .01f;
        return sat(t + (1 - t) * base[kgrowth] * .01f + mod);
    }
    void grow(Patch &g, int b, float t) const {
        float w = base[kwild] * .01f;
        for (int j = G0; j < G1; j++) {
            float span = .42f + .32f * w;
            switch (j) {
            case kcoarse:
            case kbass:
            case ktreble:
            case kclip:
            case kroom:
            case kdamping:
            case ktail:
            case kchorus:
                span = 0;
                break;
            case kpitchA:
            case kpitchB:
                span = .36f * w * w;
                break;
            case kratio:
                span = .003f + .48f * w * w;
                break;
            case kdepth:
            case knoiseA:
            case knoiseB:
            case ktilt:
            case kholdB:
                span *= .38f;
                break;
            case kduration:
            case kfreq:
            case kindex:
            case kloop:
                span *= .67f;
                break;
            default:
                break;
            }
            g[j] = sat(base[j] * .01f + span * t * (delta[b][j] + (1 - t) * curve[b][j]));
        }
    }
};
// One table bank per instrument. Harmonic ceilings are powers of two.
// Sine, rounded triangle, saw, hollow square, narrow pulse. Common fundamental phase.
struct Tables {
    static constexpr int N = 1024;
    float bank[8][5][N + 1]{};
    Tables() {
        constexpr double tau = 6.283185307179586;
        for (int i = 0; i < N; i++)
            bank[0][0][i] = float(std::sin(tau * i / N));
        for (int i = 0; i < N; i++) {
            float tri = 0, saw = 0, square = 0, pulse = 0;
            for (int j = 0, h = 1; j < 8; j++) {
                for (; h <= (1 << j); h++) {
                    float x = bank[0][0][(i * h) & 1023] / h;
                    if (h % 2) {
                        tri += x * ((h & 2) ? -1 : 1) / h;
                        square += x;
                    }
                    saw += x;
                    pulse += x * bank[0][0][(h * 103) & 1023];
                }
                auto &a = bank[j];
                a[0][i] = bank[0][0][i];
                a[1][i] = tri * .83f;
                a[2][i] = saw * .68f;
                a[3][i] = square * .91f;
                a[4][i] = pulse * 1.05f;
            }
        }
        for (auto &m : bank)
            for (auto &wave : m)
                wave[N] = wave[0];
    }
    static int band(float inc) {
        int n = 0;
        while (n < 7 && inc < .222f) {
            inc *= 2;
            n++;
        }
        return n;
    }
    static float read(const float *w, float x) {
        float z = mpc::clamp(x, 0.f, .99999994f) * N;
        int i = int(z);
        return lerp(w[i], w[i + 1], z - i);
    }
    float sin(float x) const { return read(bank[0][0], x); }
    float osc(float phase, float shape, int band) const {
        float z = shape * 4;
        int id = std::min(int(z), 3);
        return lerp(read(bank[band][id], phase), read(bank[band][id + 1], phase), z - id);
    }
};
inline float wrap(float x) { return x - std::floor(x); }
} // namespace sp
