// GreasyCratez Sporez
//
// Signal flow: MIDI -> up to twelve voices (each plays one of twelve branches grown from the seed: two
// oscillators with FM, two filters, drive) -> shared stereo room -> tone shelves and soft clip -> out.
//
// The plant on the GROW and BRANCH pages: thirteen read-only display parameters appended after the sound
// parameters. Sprout 1-12 hold how far each branch is drawn (its length from Grow, the branch's own length and the
// wheel, plus a bloom that follows the level of the voices playing it). Pulse follows the output level and lights
// the seed. They are worked out once a block on the audio thread and reported to the host about 15 times a second,
// at most six a time and only when a picture frame changes, never in the two seconds after a load. They are not
// automatable, show no value text, and nothing in the sound reads them.
#include "Trace.h"
#include "Room.h"
#include "gc_preset_report.h"

using namespace sp;
class Sporez : public mpc::Plugin {
    Tables tables;
    Room space;
    Genome genome;
    Controls ctrl[16]{};
    Voice voice[12]{};
    float previous[16]{};
    std::atomic<bool> clear{true};
    float sr = 44100;
    unsigned sequence = 0;
    int limit = 8, report = -1;
    // Live plant display (see the top of the file).
    static constexpr int kPlantFrames = 16, kPulseFrames = 12; // frames per film strip, as tools/art.py
    static constexpr int kLive = 13, kPerTick = 6;
    float bloom[12]{}, glow = 0, wheelSeen = 0;
    int shown[kLive], liveClock = 0, liveQuiet = 0, liveNext = 0;
    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Sporez";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('G', 'p', '8', 'C');
        i.version = 200;
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 441000;
        return i;
    }
    void bank() {
        Patch seed{};
        for (int j = 0; j < Count; j++) {
            auto d = descriptor(j);
            if (j == kkeep || j >= kviz1)
                d.automatable = false;
            addParam(d);
            seed[j] = d.def;
        }
        auto save = [&](const char *name, const Patch &p) {
            addProgram(name, std::vector<float>(p.begin(), p.end()));
        };
        auto make = [&](const char *name, std::initializer_list<std::pair<int, float>> changes) {
            Patch p = seed;
            for (auto change : changes)
                p[change.first] = change.second;
            save(name, p);
        };
        save("Dewpoint", seed);
        make("Low Orchard",
             {{kvolume, -9},    {kshapeA, 52},   {kshapeB, 75},   {kratio, 50.4f}, {kblend, 26},   {ksub, 43},
              {kindex, 0},      {kfmEnv, 56},    {kduration, 45}, {ktilt, 5},      {ksustain, 91}, {kfreq, 34},
              {kfilterEnv, 78}, {kres, 46},      {kdrive, 45},    {kroute, 4},     {kpoly, 0},     {kglide, 83},
              {kgrowth, 3},     {krelease, 125}, {keffect, 5},    {kwheel, 1}});
        make("Night Canopy",
             {{kvolume, -12}, {kshapeA, 51},    {kshapeB, 36}, {kratio, 50.9f},  {kblend, 46},  {kindex, 2},
              {kfmEnv, 57},   {kduration, 97},  {ktilt, 32},   {ksustain, 89},   {kfreq, 46},   {kres, 34},
              {kloop, 100},   {kfilterEnv, 64}, {kdepth, 42},  {krate, 21},      {kroute, 3},   {klayers, 2},
              {kpoly, 3},     {kseed, 948},     {kgrowth, 30}, {krelease, 2700}, {keffect, 83}, {kwet, 72},
              {ktail, 79},    {kchorus, 52},    {kpan, 88},    {kfocus, 3},      {kstride, 6}});
        make("Oxide Bells", {{kvolume, -12}, {kshapeA, 0},     {kshapeB, 0},    {kratio, 69.83f}, {kblend, 7},
                             {kindex, 18},   {kfmEnv, 82},     {kduration, 70}, {ktilt, 0},       {kdecay, 16},
                             {ksustain, 35}, {kfreq, 78},      {kroute, 1},     {kseed, 92},      {kgrowth, 37},
                             {kwild, 13},    {krelease, 1700}, {keffect, 72},   {kwet, 63},       {ktail, 75}});
        make("Glasswing",
             {{kshapeA, 33},    {kshapeB, 69}, {kratio, 62.5f}, {kblend, 21}, {kindex, 8},   {kfmEnv, 59},
              {kduration, 59},  {ktilt, 21},   {kloop, 29},     {ksync, 5},   {kdepth, 61},  {kbalance, 88},
              {kfilterEnv, 87}, {kfreq, 34},   {kres, 55},      {kseed, 311}, {kgrowth, 24}, {krelease, 530},
              {keffect, 73},    {kwet, 63},    {kswell, 32}});
        make("Velvet Reed",
             {{kshapeA, 71},    {kshapeB, 21},   {kblend, 23}, {kratio, 49.4f}, {knoiseA, 11}, {kcolor, 23},
              {kduration, 95},  {ktilt, 14},     {kfreq, 42},  {ksplit, 43},    {kres, 46},    {ktype, 12},
              {kfilterEnv, 55}, {kfmEnv, 57},    {kdepth, 58}, {krate, 78},     {kroute, 2},   {kgrowth, 13},
              {kseed, 978},     {krelease, 415}, {kwheel, 2},  {kvolume, -6}});
        make("Tin Rain",
             {{kvolume, -2}, {kshapeA, 31}, {knoiseA, 48},    {knoiseB, 46}, {kholdB, 82}, {kpitchA, 87},
              {kpitchB, 22}, {kratio, 67},  {kduration, 29},  {ktilt, 0},    {kdecay, 22}, {ksustain, 0},
              {kblend, 40},  {kmhold, 93},  {kfilterEnv, 90}, {kfreq, 47},   {kres, 51},   {kseed, 115},
              {kgrowth, 52}, {kwild, 72},   {keffect, 68},    {kwet, 69},    {kswell, 4},  {krelease, 370}});
        make("Bare Seed", {{kvolume, -11},
                           {kgrowth, 0},
                           {keffect, 0},
                           {knoiseA, 0},
                           {kshapeA, 0},
                           {kshapeB, 0},
                           {kblend, 0},
                           {kmixEnv, 50},
                           {kindex, 0},
                           {kfmEnv, 50},
                           {ksub, 0},
                           {kdepth, 50},
                           {kdrive, 0},
                           {kclip, 0},
                           {kfreq, 90},
                           {kduration, 94},
                           {ktilt, 8},
                           {ksustain, 100},
                           {kfilterEnv, 50}});
        Trace fit;
        if (fit.load(tables, seed))
            save("Trace WAV", seed);
    }
    void promote(Patch &p) {
        Patch child{};
        int b = int(p[kfocus]) - 1;
        genome.grow(child, b, genome.length(b));
        for (int j = G0; j < G1; j++)
            p[j] = 100 * child[j];
        for (int j = kpath1; j <= kpath12; j++)
            p[j] = 0;
        p[kgrowth] = p[kkeep] = 0;
        p[kseed] = int(p[kseed]) % 9999 + 1;
        for (int j = 1; j < G1; j++)
            if (p[j] != genome.base[j])
                set(j, p[j]);
        genome.update(p);
        report = 1;
    }
    void start(const mpc::MidiEvent &ev) {
        auto &p = genome.base;
        int ch = ev.channel(), n = ev.note(), vel = ev.velocity();
        int focus = branch(p, n, vel);
        bool stack = p[kroute] == 3;
        int paths[12]{}, num = 0;
        if (stack) {
            int wanted = std::min(limit, int(p[klayers]));
            bool seen[12]{};
            for (int i = 0; i < 24 && num < wanted; i++) {
                int ix = (focus + (i < 12 ? i * int(p[kstride]) : i)) % 12;
                if (!seen[ix] && p[klayer1 + ix] > .5f) {
                    paths[num++] = ix;
                    seen[ix] = true;
                }
            }
        }
        if (!num)
            paths[num++] = focus;
        bool legato = false;
        for (auto &v : voice)
            if (v.note >= 0 && v.ch == ch && v.down) {
                legato = true;
                if (v.note == n)
                    v.off(false);
            }
        float from = legato && p[kglide] > 0 ? previous[ch] : float(n);
        previous[ch] = float(n);
        for (int j = 0; j < num; j++) {
            Voice *pick = &voice[0];
            for (int i = 0; i < limit; i++) {
                Voice &v = voice[i];
                if (v.note < 0) {
                    pick = &v;
                    break;
                }
                if ((v.release && !pick->release) ||
                    (v.release == pick->release && (v.release ? v.amp < pick->amp : v.stamp < pick->stamp)))
                    pick = &v;
            }
            float pos = num == 1 ? 0 : bi(j / float(num - 1));
            pick->start(sr, n, ch, vel, paths[j], ++sequence, pos, 1 / std::sqrt(float(num)), from);
        }
    }
    void midi(const mpc::MidiEvent &e) {
        int ch = e.channel();
        Controls &c = ctrl[ch];
        if (e.isNoteOn()) {
            start(e);
            return;
        }
        if (e.isPitchBend())
            c.bend = e.pitchBend() / 8192.f;
        if (e.isAftertouch())
            c.pressure = e.data[1] / 127.f;
        if (e.isController()) {
            int cc = e.controller();
            float x = e.controllerValue() / 127.f;
            if (cc == 1)
                c.wheel = wheelSeen = x;
            if (cc == 64)
                c.pedal = x >= .5f;
            if (cc == 121) {
                c = Controls{};
                wheelSeen = 0;
            }
            if (cc == 120) {
                space.reset();
                space.setup(genome.base, sr);
            }
        }
        for (auto &v : voice)
            if (v.note >= 0 && v.ch == ch) {
                if (e.status() == 0xa0 && v.note == e.note())
                    v.polyPress = e.data[2] / 127.f;
                if (e.isNoteOff() && v.note == e.note())
                    v.off(c.pedal);
                if (e.isAllNotesOff()) {
                    v.off(false);
                    if (e.controller() == 120)
                        v = Voice{};
                }
                if (!c.pedal && !v.down)
                    v.release = true;
            }
    }

    // Audio thread, once a block: follow the voices, then tell the host which pictures changed (bounded).
    void plant(const Patch &p, int frames, float peak) {
        float live[12]{};
        for (auto &v : voice)
            if (v.note >= 0)
                live[v.path] = std::max(live[v.path], v.amp);
        float up = std::min(1.f, frames / (.010f * sr)), down = std::min(1.f, frames / (.42f * sr));
        for (int b = 0; b < 12; b++) {
            float x = sat(1.15f * std::sqrt(sat(live[b])));
            bloom[b] += (x > bloom[b] ? up : down) * (x - bloom[b]);
        }
        peak = sat(1.2f * std::sqrt(sat(peak)));
        glow += (peak > glow ? up : down) * (peak - glow);
        if (liveQuiet > 0) {
            liveQuiet -= frames;
            return;
        }
        if ((liveClock -= frames) > 0)
            return;
        liveClock = int(sr / 15);
        int mode = int(p[kwheel]);
        float change = mode == 0 ? wheelSeen : mode == 4 ? -wheelSeen : 0;
        for (int n = 0, sent = 0; n < kLive && sent < kPerTick; n++) {
            int j = (liveNext + n) % kLive;
            int steps = (j < 12 ? kPlantFrames : kPulseFrames) - 1;
            float x = j < 12 ? .74f * genome.length(j, change) + .26f * bloom[j] : glow;
            int k = int(sat(x) * steps + .5f);
            if (k == shown[j])
                continue;
            shown[j] = k;
            set(kviz1 + j, k / float(steps));
            notifyHostParameterChanged(kviz1 + j);
            if (++sent == kPerTick)
                liveNext = (j + 1) % kLive;
        }
    }

  public:
    Sporez() : mpc::Plugin(infoForHost()) {
        bank();
        std::fill(shown, shown + kLive, -1);
    }
    // The display parameters are pictures: no value text (and nothing for a state comparison to trip over).
    bool formatValue(int index, float, std::string &out) override {
        if (index < kviz1)
            return false;
        out.clear();
        return true;
    }
    void prepare(double, int) override { reset(); }
    void reset() override { clear.store(true, std::memory_order_release); }
    void process(mpc::ProcessContext &ctx) override {
        if (ctx.numOutputs < 1)
            return;
        Patch p;
        for (int j = 0; j < Count; j++) {
            float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }
        float rate = ctx.sampleRate >= 16000 && ctx.sampleRate <= 192000 ? float(ctx.sampleRate) : 44100;
        if (clear.exchange(false, std::memory_order_acq_rel) || sr != rate) {
            sr = rate;
            space.reset();
            sequence = 0;
            report = -1;
            for (auto &v : voice)
                v = Voice{};
            for (auto &c : ctrl)
                c = Controls{};
            wheelSeen = glow = 0;
            std::fill(bloom, bloom + 12, 0.f);
            std::fill(shown, shown + kLive, -1);
            liveQuiet = int(2 * sr);
            if (p[kkeep]) {
                p[kkeep] = 0;
                set(kkeep, 0);
            }
        }
        genome.update(p);
        if (p[kkeep] > .5f)
            promote(p);
        // A user-triggered seed pick uses the same bounded feedback principle as preset picks.
        if (report >= 0) {
            for (int j = 0; j < 16 && report < G1; j++, report++)
                notifyHostParameterChanged(report);
            if (report == G1) {
                report = -1;
                requestDisplayUpdate();
            }
        }
        space.setup(p, sr);
        const int limits[] = {1, 4, 8, 12};
        limit = limits[int(p[kpoly])];
        for (int i = limit; i < 12; i++)
            if (voice[i].note >= 0)
                voice[i].off(false);
        float bpm = float(ctx.transport.bpm);
        if (!ctx.transport.tempoValid || !(bpm >= 20 && bpm <= 400))
            bpm = 120;
        int event = 0;
        float peak = 0;
        for (int i = 0; i < ctx.numFrames; i++) {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= i)
                midi(ctx.midi[event++]);
            float l = 0, r = 0, a = 0, b = 0;
            bool held = false;
            for (auto &v : voice)
                if (v.note >= 0) {
                    held |= !v.release;
                    v.tick(tables, genome, ctrl[v.ch], sr, bpm, l, r, a, b);
                }
            space.process(tables, sr, l, r, a, b, held);
            ctx.outputs[0][i] = l;
            if (ctx.numOutputs > 1)
                ctx.outputs[1][i] = r;
            peak = std::max(peak, std::max(std::fabs(l), std::fabs(r)));
        }
        plant(p, ctx.numFrames, peak);
    }
};
GC_PLUGIN_ENTRY(Sporez)
