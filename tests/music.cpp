// A short original arrangement. Render the actual instrument with no external FX.
#define GC_PLUGIN_ENTRY(X)
#include "../src/Sporez.cpp"
#include <algorithm>
#include <memory>
using E = mpc::MidiEvent;
constexpr int sr = 44100, beat = 26460, frames = beat * 64 + sr * 4;
struct Part {
    std::vector<E> events;
    void play(float when, int n, float length, int vel) {
        events.push_back(E::noteOn(0, n, vel, int(when * beat)));
        events.push_back(E::noteOff(0, n, int((when + length) * beat)));
    }
    void cc(float when, int val) { events.push_back(E::cc(0, 1, val, int(when * beat))); }
};
int main() {
    Part tr[7];
    int chords[4][4] = {{53, 57, 60, 64}, {53, 57, 60, 62}, {52, 55, 60, 64}, {52, 55, 59, 62}};
    int bass[] = {38, 34, 33, 36};
    for (int bar = 0; bar < 16; bar++) {
        int root = bass[bar % 4];
        auto &c = chords[bar % 4];
        float t = bar * 4;
        if (bar < 4 || (bar >= 8 && bar <= 12)) {
            int seq[] = {0, 2, 3, 1, 2, 3};
            float start[] = {0, .75f, 1.5f, 2.25f, 2.75f, 3.5f};
            for (int i = 0; i < 6; i++)
                tr[0].play(t + start[i], c[seq[i]] + 12, .66f, i == 0 ? 103 : i == 4 ? 65 : 86);
            if (bar < 4)
                for (int k = 0; k < 16; k++)
                    tr[0].cc(t + .25f * k, bar < 3 ? bar * 25 + k * 2 : 85 - 5 * k);
        }
        if (bar >= 2 && bar < 15) {
            for (int i = 0; i < 3; i++)
                tr[2].play(t + .03f * i, c[i + 1], 3.86f, bar < 4 ? 56 : 78);
        }
        if (bar >= 4 && bar < 14) {
            tr[1].play(t, root, 1.37f, 112);
            tr[1].play(t + 1.52f, root + 12, .36f, 75);
            tr[1].play(t + 2.24f, root, .92f, 95);
            tr[1].play(t + 3.51f, root + 7, .39f, 71);
            tr[6].play(t + 1, 69, .2f, 72);
            tr[6].play(t + 3, 62, .23f, 79);
            tr[6].play(t + 3.75f, 81, .11f, 47);
        }
        if (bar >= 4 && bar < 8) {
            tr[4].play(t, c[1] + 12, 3.92f, 92);
            tr[4].play(t, c[3] + 12, 3.92f, 83);
            tr[3].play(t + .5f, c[3] + 12, 1.12f, 83);
            tr[3].play(t + 2.5f, c[0] + 24, .65f, 60);
        }
        if (bar >= 8 && bar < 13) {
            tr[5].play(t + .5f, c[3] + 12, 1.36f, 99);
            tr[5].play(t + 2, c[2] + 12, .71f, 84);
            tr[5].play(t + 2.77f, c[1] + 12, .99f, 92);
        }
        if (bar == 13 || bar == 14)
            for (int i = 0; i < 4; i++)
                tr[3].play(t + .76f * i, c[3 - i] + 12, 1.51f, 82 - 7 * i);
    }
    for (int n : {50, 57, 60, 65, 76})
        tr[0].play(60 + (n - 50) * .012f, n, 3.1f, 86);
    for (int k = 0; k < 7; k++) {
        auto p = std::make_unique<Sporez>();
        p->setProgram(k);
        p->reset();
        auto &events = tr[k].events;
        std::stable_sort(events.begin(), events.end(), [](E a, E b) { return a.sampleOffset < b.sampleOffset; });
        char path[64];
        std::snprintf(path, sizeof(path), "build/track%d.raw", k);
        auto *f = std::fopen(path, "wb");
        if (!f)
            return 1;
        size_t head = 0;
        for (int i = 0; i < frames; i += 128) {
            float l[128], r[128], *out[] = {l, r};
            int size = std::min(128, frames - i);
            mpc::ProcessContext c;
            c.outputs = out;
            c.numOutputs = 2;
            c.numFrames = size;
            c.sampleRate = sr;
            c.transport.bpm = 100;
            c.transport.tempoValid = true;
            c.midi = events.data() + head;
            while (head < events.size() && events[head].sampleOffset < i + size) {
                events[head++].sampleOffset -= i;
                ++c.numMidiEvents;
            }
            p->process(c);
            float stereo[256];
            for (int j = 0; j < size; j++) {
                stereo[2 * j] = l[j];
                stereo[2 * j + 1] = r[j];
            }
            std::fwrite(stereo, sizeof(float), size * 2, f);
        }
        std::fclose(f);
    }
}
