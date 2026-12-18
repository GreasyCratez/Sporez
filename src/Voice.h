#pragma once
#include "Genome.h"
#include "dsp/svf.h"

namespace sp {
struct Controls {
    float wheel = 0, bend = 0, pressure = 0;
    bool pedal = false;
};
inline float curve(float x, float shape) {
    x = sat(x);
    return shape < .5f ? lerp(x * x * x, x, 2 * shape) : lerp(x, 1 - (1 - x) * (1 - x) * (1 - x), bi(shape));
}
struct Ramp {
    float x = 0, step = 0;
    void target(float y, bool snap) {
        if (snap)
            x = y;
        step = (y - x) / 32;
    }
    float next() {
        x += step;
        return x;
    }
};
struct Voice {
    int note = -1, ch = 0, path = 0, countdown = 0;
    bool down = false, release = false;
    unsigned stamp = 0, rng = 1;
    float pitch = 0, vel = 0, age = 0, clock = 0, lfo = 0, pa = 0, pb = 0, ps = 0, randomPitch = 0;
    float hold = 1, hB = 0, col = 0, mPhase = 1, mod = 0, polyPress = 0;
    float gate = 1, amp = 0, postL = 0, postR = 0, carryL = 0, carryR = 0;
    float gain = 1, layerOffset = 0, panL = 1, panR = 1, send = 0;
    float holdInc = 1, holdMix = 0, noiseCoef = 0, drive = 1, mode = 0;
    int bandA = 0, bandB = 0, oldA = 0, oldB = 0;
    Ramp a, b, fm, mix, env;
    Patch g{};
    mpc::dsp::SVF first, second;

    void start(float sr, int n, int channel, int velocity, int branch, unsigned order, float offset, float level,
               float from) {
        float left = postL, right = postR;
        *this = Voice{};
        carryL = left;
        carryR = right;
        ch = channel;
        note = n;
        path = branch;
        stamp = order;
        down = true;
        gain = level;
        layerOffset = offset;
        pitch = from;
        vel = velocity / 127.f;
        rng = hash(order * 1117u + n + branch * 61u) | 1u;
        randomPitch = signedUnit(rng);
        pb = .04f + .08f * randomPitch;
        ps = .02f;
        first.setSampleRate(sr);
        second.setSampleRate(sr);
    }
    void off(bool pedal) {
        down = false;
        if (!pedal)
            release = true;
    }
    float noise() {
        rng ^= rng << 13;
        rng ^= rng >> 17;
        rng ^= rng << 5;
        return signedUnit(rng);
    }
    void step(const Genome &genome, const Controls &ctl, float sr, float bpm, const Tables &tbl) {
        const auto &p = genome.base;
        float dt = 32 / sr;
        bool fresh = age == 0;
        if (p[kroute] != 3 && !release)
            path = branch(p, note, int(vel * 127.f + .5f));
        int wheel = int(p[kwheel]);
        float change = wheel == 0 ? ctl.wheel : wheel == 4 ? -ctl.wheel : 0;
        Patch target;
        genome.grow(target, path, genome.length(path, change));
        float smooth = fresh ? 1.f : std::min(1.f, dt * 100);
        for (int j = G0; j < G1; j++)
            g[j] += smooth * (target[j] - g[j]);
        float pressure = std::max(polyPress, ctl.pressure) * p[kpress] * .01f;
        pitch += std::min(1.f, dt * 4000 / (.01f + p[kglide])) * (note - pitch);
        float wild = p[kwild] * .01f;
        float key = pitch - 60;
        float time = .045f * std::exp2(8 * g[kduration] - bi(g[ktimekey]) * key / 36);
        float period = .032f * std::exp2(9 * g[kloop]);
        int sync = int(p[ksync]);
        if (sync) {
            constexpr float beats[] = {1, 2, 1.5f, 4.f / 3, 1, .75f, 2.f / 3, .5f};
            period = beats[sync] * 60 / bpm;
        }
        bool looping = (g[kloop] < .995f && period < time) || sync;
        if (looping && clock >= period)
            clock = wrap(clock / period) * period;
        float onset = .0018f + time * .88f * sq(g[ktilt]) * g[ktilt];
        float fall = std::max(.002f, time - onset);
        float sustain = sat(bi(g[ksustain]));
        float life = g[kduration] > .9f ? 1.f : sat(1 - (clock - time) / (.045f + time * .6f));
        float look = clock + dt;
        float x = look / onset, y = sat(1 - (look - onset) / fall);
        float vol = x < 1 ? curve(x, g[kattack]) : lerp(sustain, curve(y, g[kdecay]), 1 - sustain);
        vol *= life * sat(1 - std::max(0.f, clock - onset) * std::max(0.f, g[kfade] - .75f) * 4);
        if (looping)
            vol *= sat((period - clock) / .003f);
        float m = x < 1 ? curve(x, g[kmatk]) : curve(y, g[kmdec]);
        mPhase += dt * (4 + 90 * (1 - g[kmhold]));
        if (g[kmhold] < .78f || mPhase >= 1) {
            mod = m;
            mPhase = wrap(mPhase);
        }
        m = mod * lerp(1, vel, sat((g[kmvel] - .1f) / .9f));
        if (release)
            gate *= std::exp2(-dt * 9000 / p[krelease]);
        if ((release && gate < .00012f) || (!looping && life <= 0 && env.x < .0001f)) {
            note = -1;
            return;
        }
        float speed = sync ? 1 / period : .055f * std::exp2(g[krate] * 8);
        lfo = wrap(lfo + dt * speed);
        float mv = tbl.sin(lfo) * sat(1 + (age - std::max(0.f, bi(g[kdelay])) * 2) * 10);
        float amount = std::abs(bi(g[kdepth]));
        float vib = mv * (sq(amount) * (1 - g[kbalance]) * 1.65f + (wheel == 2 ? ctl.wheel * .8f : 0));
        float trem = mv * amount * g[kbalance] * .8f;
        float detune = randomPitch * sq(std::max(0.f, bi(wild))) * 2.5f + layerOffset * (.046f + wild * .48f);
        float root = pitch + p[ktune] + 24 * bi(g[kcoarse]) + ctl.bend * p[kbend] + detune;
        float pitchA = bi(g[kpitchA]), pitchB = bi(g[kpitchB]);
        float ratio = 48 * bi(g[kratio]);
        // The five central landmarks are octaves. Fine travel next to unison gives slow beating.
        ratio *= lerp(.12f, 1.f, sat((std::abs(ratio) - 1.f) / 2.f));
        float aHz = mpc::noteToHz(root + vib + pitchA * std::abs(pitchA) * 48 * m);
        float bHz =
            mpc::noteToHz(root + ratio + (g[kdepth] < .5f ? -vib : vib) + pitchB * std::abs(pitchB) * 48 * m);
        float da = std::min(.44f, aHz / sr), db = std::min(.44f, bHz / sr);
        float amountFM = sat(g[kindex] + bi(g[kfmEnv]) * m);
        float pm = std::min(.93f * sq(amountFM), (.46f - da) * .14f / (db + .0001f));
        a.target(da, fresh);
        b.target(db, fresh);
        fm.target(pm, fresh);
        oldA = bandA;
        oldB = bandB;
        bandA = Tables::band(da + pm * db * 3);
        bandB = Tables::band(db * (1 + pm * 5));
        if (fresh) {
            oldA = bandA;
            oldB = bandB;
        }
        mix.target(sat(g[kblend] + bi(g[kmixEnv]) * m), fresh);
        env.target(vol * gate * gain * lerp(1, vel, p[kvelocity] * .01f) * (1 + trem), false);
        float hb = bi(g[kholdB]);
        holdMix = sat(std::abs(hb) * 14);
        holdInc = std::min(1.f, hb < 0 ? db * std::exp2(6 + hb * 7) : .48f * std::exp2(-9 * hb));
        noiseCoef = std::min(1.f, 220 / sr * std::exp2(g[kcolor] * 8));
        float cut =
            mpc::noteToHz(60 + 24 * bi(g[kcoarse]) + key * sat((g[kkey] - .25f) * 2) + p[ktune] + g[kfreq] * 100 -
                          26 + bi(g[kfilterEnv]) * m * 62 + pressure * 38 + (wheel == 1 ? ctl.wheel * 46 : 0));
        float spread = std::exp2(2 * g[ksplit]);
        float resonance = .23f + .61f * g[kres];
        first.set(mpc::clamp(cut / spread, 24.f, .43f * sr), resonance);
        second.set(mpc::clamp(cut * spread, 24.f, .43f * sr), resonance);
        mode = g[ktype] * 3;
        drive = 1 + 5 * sq(g[kdrive]);
        float space = sat(p[keffect] * .01f + (wheel == 3 ? ctl.wheel : 0));
        float orbit = tbl.sin(path / 12.f) * genome.length(path, change);
        float pan = space * g[kpan] * (layerOffset == 0 ? .85f * orbit : .56f * layerOffset + .31f * orbit);
        panL += smooth * (std::sqrt(1 - pan) - panL);
        panR += smooth * (std::sqrt(1 + pan) - panR);
        send = space * g[kwet] * (g[kswell] > .66f ? sat(age / (.01f + (g[kswell] - .66f) * 1.9f)) : 1);
        clock += dt;
        age += dt;
    }
    void tick(const Tables &tbl, const Genome &genome, const Controls &ctl, float sr, float bpm, float &left,
              float &right, float &revL, float &revR) {
        if (!countdown) {
            step(genome, ctl, sr, bpm, tbl);
            countdown = 32;
            if (note < 0) {
                postL = postR = 0;
                return;
            }
        }
        --countdown;
        float da = a.next(), db = b.next(), modIndex = fm.next();
        pa = wrap(pa + da);
        pb = wrap(pb + db);
        ps = wrap(ps + .5f * da);
        float oscB = tbl.osc(pb, g[kshapeB], bandB);
        if (oldB != bandB)
            oscB = lerp(oscB, tbl.osc(pb, g[kshapeB], oldB), countdown / 32.f);
        oscB = lerp(oscB, noise(), g[knoiseB]);
        hold += holdInc;
        if (hold >= 1) {
            hold -= 1;
            hB = oscB;
        }
        oscB = lerp(oscB, hB, holdMix);
        float n = noise();
        col += noiseCoef * (n - col);
        float phase = wrap(pa + modIndex * oscB);
        float oscA = tbl.osc(phase, g[kshapeA], bandA);
        if (oldA != bandA)
            oscA = lerp(oscA, tbl.osc(phase, g[kshapeA], oldA), countdown / 32.f);
        oscA = lerp(oscA, g[kcolor] > .77f ? n - col * .82f : col, g[knoiseA]);
        float input = lerp(lerp(oscA, oscB, mix.next()), tbl.sin(ps), g[ksub] * .78f);
        float lp, bp, hp, l2, b2, h2;
        first.processAll(input, lp, bp, hp);
        second.processAll(lerp(lp, input, sat(mode - 1)), l2, b2, h2);
        float v = mode < 1
                      ? lerp(bp, l2, mode)
                      : lerp(lerp(l2, (lp + l2) * .5f, sat(mode - 1)), .5f * (lp + hp + l2 + h2), sat(mode - 2));
        amp = env.next();
        // Keep the bottom of Drive transparent. Fade into the saturator over its first 18%.
        float clean = mpc::clamp(v, -1.8f, 1.8f);
        float z = lerp(clean, squash(v * drive), sat(g[kdrive] * 5.6f)) * amp / (.77f + .23f * drive);
        carryL *= .974f;
        carryR *= .974f;
        postL = z * panL + carryL;
        postR = z * panR + carryR;
        left += postL;
        right += postR;
        revL += postL * send;
        revR += postR * send;
    }
};
} // namespace sp
