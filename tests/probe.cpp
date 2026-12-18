#define GC_PLUGIN_ENTRY(X)
#include "../src/Sporez.cpp"
#include <chrono>
#include <cstdlib>
using E = mpc::MidiEvent;
using Time = std::chrono::steady_clock;
static void check(bool ok, const char *label) {
    if (!ok) {
        std::fprintf(stderr, "FAIL %s\n", label);
        std::exit(1);
    }
}
static Sporez *plugin;
static float L[512], R[512], *out[] = {L, R};
static double rate = 44100;
static double maxTime = 0;
static int blocks = 0;
static void block(int n, std::initializer_list<E> events = {}) {
    mpc::ProcessContext c;
    c.outputs = out;
    c.numOutputs = 2;
    c.numFrames = n;
    c.midi = events.begin();
    c.numMidiEvents = int(events.size());
    c.sampleRate = rate;
    c.transport.tempoValid = true;
    c.transport.bpm = 108;
    auto start = Time::now();
    plugin->process(c);
    maxTime = std::max(maxTime, std::chrono::duration<double>(Time::now() - start).count());
    blocks++;
    for (int j = 0; j < n; j++)
        check(std::abs(L[j]) <= .94f && std::abs(R[j]) <= .94f, "finite and bounded");
}
static void preset(int i) {
    plugin->setProgram(i);
    plugin->reset();
}
void render(int index, int note, const char *file, int frames) {
    FILE *f = std::fopen(file, "wb");
    check(f, "raw output");
    preset(index);
    float peak = 0;
    double e = 0, tail = 0;
    for (int s = 0; s < frames; s += 128) {
        if (!s)
            block(128, {E::noteOn(0, note, 108)});
        else if (s == 128 * 345)
            block(128, {E::noteOff(0, note)});
        else
            block(128);
        for (int i = 0; i < 128; i++) {
            float pair[] = {L[i], R[i]};
            std::fwrite(pair, sizeof(float), 2, f);
            peak = std::max(peak, std::abs(L[i]));
            e += sq(L[i]);
            if (s > 47500)
                tail += sq(L[i]);
        }
    }
    std::fclose(f);
    check(peak > .003f && e > .02, "audible");
    std::printf("%s @ %d peak %.2f dBFS RMS %.2f dBFS tail %.6f\n", plugin->programName(index), note,
                20 * std::log10(peak), 10 * std::log10(e / frames), tail);
}
void tests() {
    auto &p = *plugin;
    preset(7);
    block(128, {E::noteOn(0, 69, 127, 63)});
    for (int i = 0; i < 63; i++)
        check(!L[i], "event before MIDI offset");
    check(std::abs(L[120]) > .00001f, "event after MIDI offset");
    block(128, {E::cc(0, 64, 127), E::noteOff(0, 69)});
    for (int j = 0; j < 380; j++)
        block(128);
    check(std::abs(L[120]) > .001f, "pedal sustain");
    block(128, {E::cc(0, 64, 0)});
    for (int j = 0; j < 600; j++)
        block(128);
    std::printf("Release residual %.3g\n", L[88]);
    check(std::abs(L[88]) < 1.e-8f, "pedal release");
    preset(0);
    block(128);
    p.set(kfocus, 7);
    p.set(kroute, 4);
    p.set(kgrowth, 83);
    Patch t{}, g{};
    for (int i = 0; i < Count; i++)
        t[i] = p.get(i);
    Genome gen;
    gen.update(t);
    gen.grow(g, 6, gen.length(6));
    p.set(kkeep, 1);
    block(32);
    for (int j = G0; j < G1; j++)
        check(std::abs(p.get(j) * .01f - g[j]) < .00001f, "replant");
    check(p.get(kgrowth) == 0 && !p.get(kkeep) && p.get(kseed) == 138, "replant action");
    auto saved = p.internalSaveState();
    preset(1);
    check(p.internalLoadState(saved.data(), saved.size()), "restore");
    p.reset();
    block(128);
    check(p.get(kseed) == 138 && p.get(kgrowth) == 0, "no repeat on restore");
    for (int i = 0; i < 12; i++) {
        t[kroute] = 0;
        check(branch(t, 60 + i, 122) == i, "key mode");
        t[kroute] = 2;
        check(branch(t, 24 + i * 6, 12) == i, "zones");
        t[kroute] = 1;
        check(branch(t, 60, 5 + i * 11) == i, "velocity mode");
        gen.grow(g, i, 0);
        for (int j = G0; j < G1; j++)
            check(std::abs(g[j] - .01f * t[j]) < 1.e-5, "seed identity");
    }
    // A re-planted clone must survive a reset as an audible dry patch.
    auto take = [&](int which, float depth, float *dst) {
        preset(0);
        p.set(kroute, 4);
        p.set(kfocus, float(which));
        p.set(kgrowth, depth);
        p.set(keffect, 0);
        for (int j = 0; j < 64; j++) {
            if (j == 0)
                block(128, {E::noteOn(0, 60, 100)});
            else
                block(128);
            std::copy(L, L + 128, dst + 128 * j);
        }
    };
    std::vector<float> a(8192), b(8192);
    take(5, 63, a.data());
    take(5, 63, b.data());
    check(a == b, "deterministic branch render");
    take(6, 63, b.data());
    float diff = 0;
    for (int i = 0; i < 8192; i++)
        diff += sq(a[i] - b[i]);
    check(diff > 1, "distinct branch audio");
    p.set(kkeep, 1);
    block(128);
    p.reset();
    for (int j = 0; j < 64; j++) {
        if (!j)
            block(128, {E::noteOn(0, 60, 100)});
        else
            block(128);
        std::copy(L, L + 128, a.data() + 128 * j);
    }
    float err = 0;
    for (int i = 0; i < 8192; i++)
        err += sq(a[i] - b[i]);
    std::printf("Dry branch difference %.5f RMS, replant residual %.8f RMS\n", std::sqrt(diff / 8192),
                std::sqrt(err / 8192));
    check(err < .001, "replant audio null");
    dsp::WavData w;
    w.sampleRate = 44100;
    w.channels.resize(1);
    for (int j = 0; j < 22050; j++)
        w.channels[0].push_back(.8f * std::sin(6.2831853f * 220 * j / 44100) * std::exp(-j / 12000.f));
    auto table = new Tables();
    Trace trace;
    auto start = Time::now();
    check(trace.fit(w, *table, t), "trace fit");
    std::printf("Trace %.1f Hz note %d loss %.5f to %.5f in %.1f ms\n", trace.hz, trace.note, trace.initial,
                trace.best, 1000 * std::chrono::duration<double>(Time::now() - start).count());
    check(trace.best < trace.initial && trace.note == 57, "fit got closer");
    w.channels[0][88] = NAN;
    check(!trace.fit(w, *table, t), "reject NaN file");
    delete table;
    std::printf("PASS note timing, sustain, state, replant, routing, reference\n");
    for (double sr : {44100., 48000., 96000.}) {
        rate = sr;
        preset(2);
        p.set(kpoly, 3);
        p.set(klayers, 12);
        p.set(kroute, 3);
        block(128, {E::noteOn(0, 54, 123)});
        maxTime = 0;
        auto before = Time::now();
        for (int j = 0; j < 480; j++)
            block(128);
        std::printf("12 voices %.0f Hz mean %.2f%% worst 128-frame block %.3f ms\n", sr,
                    100 * sr * std::chrono::duration<double>(Time::now() - before).count() / (128 * 480),
                    1000 * maxTime);
        unsigned u = 83;
        for (int j = 0; j < 2200; j++) {
            for (int i = 0; i < Count; i++)
                if (i != kkeep) {
                    u = hash(u);
                    p.setNormalised(i, j % 41 == 0 ? 1 : j % 43 == 0 ? 0 : (u >> 8) / 16777215.f);
                }
            int n = 32 << (j % 5);
            block(n, {E::noteOn(1, j % 128, j % 127 + 1), E::noteOff(1, j % 128, n - 1)});
        }
        block(32, {E::cc(0, 120, 0), E::cc(1, 120, 0)});
        check(!L[30], "sound off");
    }
    std::printf("PASS 6600 randomized blocks, 32-512 frames. Engine %zu bytes, voice %zu bytes\n", sizeof(Sporez),
                sizeof(Voice));
}
// The live plant: Sprout 1-12 and Pulse (display parameters the skin's film strips follow).
static void plantTest() {
    Sporez &p = *plugin;
    rate = 44100;
    preset(7); // Bare Seed: Grow 0 and every branch length 0, so the plant rests as a bare seed
    float last[13];
    int changes = 0, worst = 0;
    auto snap = [&] {
        int n = 0;
        for (int j = 0; j < 13; j++) {
            float x = p.get(kviz1 + j);
            n += x != last[j];
            last[j] = x;
            float k = x * (j < 12 ? 15 : 11);
            check(std::abs(k - std::round(k)) < 1e-3f, "display value sits on a film strip frame");
        }
        changes += n;
        worst = std::max(worst, n);
    };
    auto run = [&](double seconds) {
        for (int j = 0; j < int(seconds * rate / 128); j++) {
            block(128);
            snap();
        }
    };
    block(128);
    snap();
    changes = worst = 0;
    block(128, {E::noteOn(0, 60, 112)}); // C: branch 1 in Keys with Rotate 0
    run(1.9);
    check(changes == 0, "no display reports in the two seconds after a load");
    run(.6);
    check(p.get(kviz1) >= 3 / 15.f, "the sounding branch blooms");
    check(p.get(kviz1 + 5) == 0 && p.get(kviz1 + 11) == 0, "silent branches rest");
    check(p.get(kpulse) > 0, "the seed lights with the sound");
    changes = worst = 0;
    p.set(kgrowth, 100); // the Grow knob: every branch reaches full length, a few pictures a tick
    run(1);
    check(worst <= 6 && changes <= 90, "at most six reports a tick, fifteen ticks a second");
    for (int b = 0; b < 12; b++)
        check(p.get(kviz1 + b) >= 11 / 15.f, "Grow draws every branch at length");
    p.set(kgrowth, 0);
    block(128, {E::noteOff(0, 60)});
    run(4);
    for (int j = 0; j < 13; j++)
        check(p.get(kviz1 + j) == 0, "the plant folds back to the seed in silence");
    std::string text = "x";
    check(p.formatValue(kviz1, .5f, text) && text.empty() && !p.param(kpulse).automatable, "pictures: no text, no automation");
    std::printf("PASS live plant: quiet after load, bloom, Grow, bounded reports (worst %d a block)\n", worst);
}
int main() {
    plugin = new Sporez();
    for (int i = 0; i < 8; i++) {
        char name[100];
        std::snprintf(name, sizeof(name), "build/p%d.raw", i);
        render(i, 57, name, 88200);
    }
    render(7, 69, "build/a4.raw", 88200);
    render(7, 114, "build/high.raw", 88200);
    tests();
    plantTest();
    delete plugin;
    return 0;
}
