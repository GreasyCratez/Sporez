// Renders jobs written by tools/factory_bank.py with the real instrument: <jobs.txt> <out.raw> (stereo float, 44.1 kHz).
#define GC_PLUGIN_ENTRY(X)
#include "../src/Sporez.cpp"
#include <memory>
using E = mpc::MidiEvent;
int main(int argc, char **argv) {
    std::FILE *in = argc > 2 ? std::fopen(argv[1], "r") : nullptr, *f = in ? std::fopen(argv[2], "wb") : nullptr;
    int jobs = 0, frames = 0;
    if (!f || std::fscanf(in, "%d %d", &jobs, &frames) != 2)
        return 1;
    for (int j = 0; j < jobs; j++) {
        auto p = std::make_unique<Sporez>();
        for (int i = 0; i < Count; i++) {
            float x = 0;
            if (std::fscanf(in, "%f", &x) != 1)
                return 1;
            p->set(i, x);
        }
        int num = 0;
        if (std::fscanf(in, "%d", &num) != 1)
            return 1;
        std::vector<E> ev;
        for (int i = 0; i < num; i++) {
            int n, a, b, v;
            if (std::fscanf(in, "%d %d %d %d", &n, &a, &b, &v) != 4)
                return 1;
            ev.push_back(E::noteOn(0, n, v, a));
            ev.push_back(E::noteOff(0, n, b));
        }
        std::stable_sort(ev.begin(), ev.end(), [](E a, E b) { return a.sampleOffset < b.sampleOffset; });
        p->prepare(44100, 128);
        size_t head = 0;
        for (int i = 0; i < frames; i += 128) {
            float l[128], r[128], *out[] = {l, r}, s[256];
            int size = std::min(128, frames - i);
            mpc::ProcessContext c;
            c.outputs = out;
            c.numOutputs = 2;
            c.numFrames = size;
            c.sampleRate = 44100;
            c.transport.bpm = 120;
            c.transport.tempoValid = true;
            c.midi = ev.data() + head;
            while (head < ev.size() && ev[head].sampleOffset < i + size) {
                ev[head++].sampleOffset -= i;
                ++c.numMidiEvents;
            }
            p->process(c);
            for (int k = 0; k < size; k++) {
                s[2 * k] = l[k];
                s[2 * k + 1] = r[k];
            }
            std::fwrite(s, sizeof(float), 2 * size, f);
        }
    }
    std::fclose(f);
    std::fclose(in);
}
