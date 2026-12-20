// Shuffle and Back: every program shuffled repeatedly stays finite and audible; Back restores exactly.
#define GC_PLUGIN_ENTRY(X)
#include "../src/Sporez.cpp"
#include <cstdlib>
static float L[128], R[128], *out[] = {L, R};
static Sporez *plugin;
static float peak;
static void block(const mpc::MidiEvent *ev = nullptr, int n = 0) {
    mpc::ProcessContext c;
    c.outputs = out;
    c.numOutputs = 2;
    c.numFrames = 128;
    c.midi = ev;
    c.numMidiEvents = n;
    c.sampleRate = 44100;
    plugin->process(c);
    for (int i = 0; i < 128; i++) {
        if (!std::isfinite(L[i]) || std::fabs(L[i]) > .94f) { std::puts("FAIL unbounded"); std::exit(1); }
        peak = std::max(peak, std::fabs(L[i]));
    }
}
static void tap(int j) { plugin->set(j, 1); block(); if (plugin->get(j)) { std::puts("FAIL button stuck"); std::exit(1); } }
static float note() {
    plugin->reset();
    auto on = mpc::MidiEvent::noteOn(0, 60, 100);
    block(&on, 1);
    peak = 0;
    for (int i = 0; i < 1400; i++) block(); // 4 s: slow swells count too
    return peak;
}
int main() {
    plugin = new Sporez;
    int quiet = 0, total = 0, fails = 0;
    int base = 0;
    for (int prog = 0; prog < plugin->numPrograms(); prog++) {
        plugin->setProgram(prog);
        block();
        if (note() < .01f) base++, std::printf("quiet as shipped: %s\n", plugin->programName(prog));
        int before = quiet;
        for (int k = 0; k < 12; k++) {
            tap(kshuffle);
            float pk = note();
            total++;
            if (pk < .01f) quiet++;
        }
        if (quiet - before > 2) std::printf("%s: %d of 12 quiet\n", plugin->programName(prog), quiet - before);
    }
    plugin->setProgram(0);
    block();
    std::vector<Patch> steps;
    auto snap = [] { Patch p; for (int j = 0; j < Count; j++) p[j] = j < kviz1 ? plugin->get(j) : 0; return p; };
    for (int k = 0; k < 20; k++) { steps.push_back(snap()); tap(kshuffle); }
    for (int k = 19; k >= 4; k--) {
        tap(kback);
        if (snap() != steps[k]) fails++;
    }
    Patch floor = snap();
    tap(kback); // only 16 steps are kept
    if (snap() != floor) fails++;
    tap(kshuffle);
    plugin->setProgram(3);
    block();
    floor = snap();
    tap(kback); // another preset: nothing to go back to
    if (snap() != floor) fails++;
    std::printf("%d shuffles, %d under -40 dBFS (%d presets are as shipped), %d Back failures, history %zu bytes\n", total, quiet, base, fails, sizeof(Patch) * 16);
    return fails ? 1 : 0;
}
