#pragma once
#include "Voice.h"
#include "dsp/wav.h"
namespace sp {
// Constructor-only one-shot analysis. The fitter uses the same dry voice as playback.
struct Trace {
    static constexpr int rate = 16000, N = 6144;
    using Audio = std::array<float, N>;
    using Features = std::array<float, 36>;
    float hz = 220, periodicity = 0, peak = 0, initial = 0, best = 0;
    int note = 57;
    static float similarity(const Audio &a, int start, int lag, int size) {
        float xy = 0, xx = 1e-10f, yy = 1e-10f;
        for (int j = start; j < start + size; j++) {
            float x = a[j], y = a[j + lag];
            xy += x * y;
            xx += x * x;
            yy += y * y;
        }
        return xy / std::sqrt(xx * yy);
    }
    Features features(const Audio &a) const {
        Features f{};
        float maxRms = .00001f;
        for (int n = 0; n < 6; n++) {
            int start = n * 1024;
            float e = 0;
            for (int j = start; j < start + 1024; j++)
                e += sq(a[j]);
            f[n * 6] = std::sqrt(e / 1024);
            maxRms = std::max(maxRms, f[n * 6]);
            for (int k = 1; k < 6; k++) {
                const float periods[] = {0, 0, .125f, .25f, .5f, 1.f};
                int lag = k == 1 ? 1 : std::max(1, int(.5f + rate * periods[k] / hz));
                f[n * 6 + k] = similarity(a, start, lag, 1024 - lag);
            }
        }
        for (int j = 0; j < 36; j += 6)
            f[j] /= maxRms;
        return f;
    }
    float loss(const Features &f, const Features &expected) const {
        float s = 0;
        for (int j = 0; j < 36; j++)
            s += sq(f[j] - expected[j]) * (j % 6 ? expected[j / 6 * 6] : 3.f);
        return s;
    }
    bool fit(const dsp::WavData &w, const Tables &tbl, Patch &p) {
        if (!w.numChannels() || w.sampleRate < 8000 || w.sampleRate > 192000 || w.numFrames() < 128)
            return false;
        auto &y = w.channels[0];
        int end = std::min(int(y.size()), int(w.sampleRate * 2));
        peak = 0;
        for (int i = 0; i < end; i++) {
            if (!std::isfinite(y[i]) || std::abs(y[i]) > 8)
                return false;
            peak = std::max(peak, std::abs(y[i]));
        }
        if (peak < .0001f)
            return false;
        int start = 0;
        while (start < end && std::abs(y[start]) < peak * .018f)
            start++;
        Audio ref{};
        int top = 0, last = 0;
        for (int j = 0; j < N; j++) {
            int a = start + int(j * w.sampleRate / rate), b = start + int((j + 1) * w.sampleRate / rate);
            if (a >= end)
                break;
            b = std::min(end, std::max(a + 1, b));
            for (int i = a; i < b; i++)
                ref[j] += y[i];
            ref[j] /= (b - a) * peak;
            if (std::abs(ref[j]) > std::abs(ref[top]))
                top = j;
            if (std::abs(ref[j]) > .065f)
                last = j;
        }
        if (last < 90)
            return false;
        int pos = mpc::clamp(top - 256, 0, N - 1536);
        float cor[390]{};
        for (int k = 1; k <= 380; k++)
            cor[k] = similarity(ref, pos, k, 1140);
        int k0 = 73;
        periodicity = 0;
        for (int k = 9; k < 380; k++)
            if (cor[k] > cor[k - 1] && cor[k] >= cor[k + 1] && cor[k] > periodicity + .035f) {
                periodicity = cor[k];
                k0 = k;
            }
        hz = rate / float(k0);
        note = mpc::clamp(int(69.5f + 12 * std::log2(hz / 440)), 24, 105);
        auto target = features(ref);
        p[kgrowth] = 0;
        p[kroute] = 4;
        p[kwild] = 0;
        p[keffect] = 14;
        p[kvelocity] = 42;
        p[kduration] = last > N - 120 ? 94 : mpc::clamp(12.5f * std::log2(last / (rate * .045f)), 0.f, 88.f);
        float time = .045f * std::exp2(.08f * p[kduration]);
        p[ktilt] = 100 * std::cbrt(sat(top / (rate * time * .88f)));
        p[ksustain] = 50 + 46 * target[30];
        p[kdecay] = 34;
        p[krelease] = 180 + target[30] * 600;
        p[kshapeA] = sat((1 - target[1]) * 2) * 62;
        p[knoiseA] = (1 - periodicity) * 75;
        p[kratio] = 62.5f;
        p[kindex] = 8;
        p[kfmEnv] = 55;
        p[kfilterEnv] = 58;
        p[kfreq] = 70;
        p[ksub] = 0;
        p[kblend] = 8;
        p[kwet] = 18;
        p[kdepth] = 50;
        auto score = [&](const Patch &test) {
            Audio trial{};
            Genome genome;
            genome.update(test);
            Voice v;
            v.start(rate, note, 0, 116, 0, 1, 0, 1, float(note));
            for (int j = 0; j < N && v.note >= 0; j++) {
                float r = 0, a = 0, b = 0;
                v.tick(tbl, genome, {}, rate, 120, trial[j], r, a, b);
            }
            return loss(features(trial), target);
        };
        initial = best = score(p);
        constexpr int ids[] = {kshapeA, kblend, kfreq,      kindex, knoiseA,   kfmEnv,
                               kratio,  kdecay, kfilterEnv, ktilt,  kduration, ktype};
        for (int pass = 0; pass < 2; pass++)
            for (int id : ids) {
                float original = p[id];
                for (float sign : {-1.f, 1.f}) {
                    Patch q = p;
                    q[id] = mpc::clamp(original + sign * (id == kratio ? 12.5f : pass ? 9.f : 26.f), 0.f, 100.f);
                    if (q[id] == p[id])
                        continue;
                    float e = score(q);
                    if (e < best) {
                        p = q;
                        best = e;
                    }
                }
            }
        return true;
    }
    bool load(const Tables &tbl, Patch &p) {
        auto path = mpc::contentPath("Reference.wav");
        auto dir = mpc::pluginFolder();
        auto marker = dir.rfind("/VST2 Plugins/");
        std::FILE *f = nullptr;
        if (marker != std::string::npos) {
            auto sample = dir.substr(0, marker) + "/Sporez Samples/Reference.wav";
            f = std::fopen(sample.c_str(), "rb");
        }
        if (!f)
            f = std::fopen(path.c_str(), "rb");
        if (!f)
            return false;
        std::fseek(f, 0, SEEK_END);
        long size = std::ftell(f);
        std::rewind(f);
        if (size < 44 || size > 2097152) {
            std::fclose(f);
            return false;
        }
        std::vector<uint8_t> data(size);
        bool ok = std::fread(data.data(), 1, data.size(), f) == data.size();
        std::fclose(f);
        // Reject overflowing chunks before entering the SDK parser on arm32.
        for (size_t j = 12; j + 8 <= data.size();) {
            uint32_t n = 0;
            for (int k = 0; k < 4; k++)
                n |= uint32_t(data[j + 4 + k]) << (k * 8);
            if (n > data.size() - j - 8)
                return false;
            j += 8 + n + (n & 1);
        }
        dsp::WavData w;
        return ok && dsp::parseWav(data, w) && fit(w, tbl, p);
    }
};
} // namespace sp
