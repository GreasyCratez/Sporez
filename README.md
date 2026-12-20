# GreasyCratez Sporez 0.3.0

![Sporez](docs/screenshots/sporez.png)

Standalone instrument • own skin • standard MIDI • 20 December 2026

Play a seed, grow a few variations, and turn a favorite into the next seed. 108 sounds, a local WAV fitting experiment and six touch pages.

The skin is drawn for this instrument: a brushed aluminium panel, a black glass bulb in a ring of twelve note names, bead sliders on arcs round it, and three notebook pages beside a helix for the deep settings. The plant in the bulb is alive. Each of its twelve branches is as long as that branch is grown (Grow, its own length on BRANCH, the wheel), and while a branch sounds it blooms: it brightens and lets spores go from its tips, further the louder it plays. The seed in the middle lights with the output. Q-Links are vertical groups of four on every page.

## Install and test

1. Unzip the MPC package. Copy the entire **GreasyCratez - VST - Sporez** folder into **VST2 Plugins** at the root of the drive. Keep both binaries, the skin and Content together. Avoid nesting it inside an extra folder.
2. On MPC OS 3.10.1 or newer, open Preferences → Enhancements (Beta) and enable both Enhancements and External Plugin Support. Restart with the drive mounted. Add Sporez to an instrument track in an empty project. This instrument does not run on MPC Sample.
3. Begin at modest monitor level with **Dewpoint**. Hold a chord and turn Grow from 0 to 60. Lower Atonality for keyboard work. Turn it up for unstable pitch and percussion. Try Seed for another set of directions without losing the original seed sound.
4. Switch Map to **Clone**, lower the mod wheel to zero and select Branch 1–12. Sweep Grow, then use **Replant** once to keep that branch's underlying tone. It resets all lengths and Grow, advances Seed and updates the sound controls. It does not bake MIDI expression, reverb history, stereo location or a whole stack. Save a project copy first. **Back** (GROW page) undoes it.
5. Change to **Keys** and grow the next generation. Try **Night Canopy** for stacked pads and **Oxide Bells** for velocity changes. Test fast retriggers, sustain, preset changes, save and reopen. If the CPU meter climbs, reduce Voices and Layers on BRANCH.

## Presets

| Program | First move |
| --- | --- |
| Dewpoint | Play minor ninths and push CC1 to hear each note move differently. |
| Low Orchard | Overlap bass notes for mono glide. Use the wheel to open the filter. |
| Night Canopy | Hold a three-note chord. Two detuned branches play per note. |
| Oxide Bells | Play one key softly and then firmly. The strike selects a different branch. |
| Glasswing | Set the project tempo. Hold a chord for the repeating contour. |
| Velvet Reed | Cross six-key zones. Add vibrato with the wheel. |
| Tin Rain | Play short high notes and move B Hold to change the digital texture. |
| Bare Seed | Start dry. Turn up FM Env, B Ratio and then Drive. |

Programs 9 to 108 are four sets of 25. All are set to the same loudness with a test phrase.

| Set | Programs | What it is | Names |
| --- | --- | --- | --- |
| Garden | 9-33 | Living seed sounds in the spirit of the classic seed synth. Most use Map = Keys, Zones or Strike, so notes differ from each other | Morning Moss, Pollen Pluck, Glass Fern, Thistle Harp, Wet Bark, Honeycomb Keys, Rosin Vine, Creeper Strings, Root Bass, Mycelium Bass, Seed Pod Kit, Cricket Choir, Dragonfly, Nectar Bells, Frost Petal, Hollow Reed, Lichen Texture, Rain on Leaves, Bumblebee Lead, Compost Drone, Greenhouse Pad, Chlorophyll Arp, Bamboo Mallet, Autumn Strings, Overgrowth |
| Modern | 34-58 | Current staples that play evenly over the keys | Wide Supersaw, Future Chords, Hyper Pluck, Rage Lead, Sliding 808, Wide Reese, Rubber House, Donk Bass, Neo Soul Keys, Lo-Fi Keys, Dream Strings, Cinema Strings, Drill Strings, Log Drum, Felt Keys, Night Drive Brass, Pop Glass Pluck, Trance Gate, Warehouse Stab, Techno Rumble, Chopped Vox, Airy Pad, Phonk Cowbell, Sugar Bells, Garage Organ |
| Mutant | 59-83 | Wild festival sound design: crushed, bent, torn. Try hard and soft hits on the Strike ones | Broken Supersaw, Wet Metal, Elastic Chords, Shattered Lead, Rubber Creature, Crushed Orchid, Gravity Drop, Mutant Vox, Liquid Bass, Paper Shredder, Swarm Strings, Glass Crusher, Stutter Bloom, Alien Pluck, Torn Strings, Bent Choir, Hydraulic Arm, Static Flower, Neon Gristle, Wobble Chords, Data Petals, Zipper Lead, Pressure Valve, Molten Pad, Strike Roulette |
| Cellar | 84-108 | Early-90s ambience and braindance: sour tunings, worn tape, acid, rolls, machine noise | Cellar Ambience, Tin Cathedral, Warped Tape Strings, Lonely Strings, Drill Roll, Snare Rush, Cellar Acid, Sour Squelch, Modem Weather, Prepared Wires, Sour Music Box, Sleepwalk Pad, Broken Dictaphone, Radiator Hum, Rusted Ratchet, Pinball Relay, Sour Choir, Stone Chimes, Rust Texture, Basement Kit, Window Buzz, Hollow Triangle, Slow Fog, Uneasy Strings, Metal Insects |

- **Strings**: Rosin Vine, Creeper, Autumn, Dream, Cinema, Drill, Swarm, Torn, Warped Tape, Lonely and Uneasy Strings.
- **Textures**: Cricket Choir, Lichen Texture, Rain on Leaves, Compost Drone, Overgrowth, Static Flower, Molten Pad, Radiator Hum, Rust Texture, Slow Fog, Metal Insects.
- The wheel opens Grow on most of them, so push it slowly on a held chord. Change Seed for a new version of the same idea.
- Some are out of tune on purpose: the bells and metals (Tin Cathedral, Stone Chimes, Glass Crusher, Prepared Wires), the sour Cellar sounds, and the kits, where each key is its own hit.
- These are our own sounds built from style and genre, not copies of anyone's patches.

## Page guide

- **GROW**. Three banks, left to right. Left of the bulb: Volume, Grow, Atonality, Seed. Right of the bulb: Release, Space, Tune, Velocity. Each has a bead on an arc beside the bulb and its name and value in the column next to it. Far right: Map, Branch, Rotate, Replant. Under the side panels: **Back** (left) and **Shuffle** (right), touch only. Shuffle gives a new seed and nudges the sound of what is loaded, leaving Volume, pitch and play settings alone; after many presses in a row an occasional result is very quiet. Back returns to the sound before the last Shuffle or Replant, up to 16 steps; picking a preset or reloading empties the steps. Rotate turns the note names round the ring. Branch lights its piece of the ring. Volume, global growth, pitch freedom and mutation seed. Map selects the addressing mode. Branch chooses the focus for Clone, Layers and Replant. Rotate offsets Keys, Strike or Zones. Release sets note-off decay. Space changes stereo spread and ambience together. Tune is in semitones. Velocity sets the loudness response.
- **BRANCH**. The same bulb with one slider per branch, so you watch a branch grow as you lengthen it. The twelve percentages are individual amounts added to the available growth. With Grow and all lengths zero you hear the base settings. Keys repeats C through B. Strike divides 1–127 into twelve bands. Zones starts at MIDI 24 in six-key steps and extends the edge zones. Clone plays the selected path across the keyboard. Layers starts at Branch and steps by Stride, skipping disabled paths. If the step cycles early it fills from the next available path. All layers disabled falls back to the focus. The voice budget is shared across all notes. Glide works on overlapping notes.
- **CONTOUR** (notebook page I). Time controls overall length. Above 90% it holds. Tilt shifts time from decay to attack. Rise and Decay change curvature. Sustain begins above 50%, Fade above 75%. Shorter Loop values retrigger the contour. Mod Rise and Fall bend the modulation shape, Step quantizes it near the top of its range and Mod Vel changes sensitivity. LFO Amt is neutral at 50% with opposite oscillator movement below center. LFO Mix moves from pitch to level.
- **TONE** (notebook page II). Both forms sweep sine, triangle, saw, square and narrow pulse. A Color shapes noise. A and B Sweep are bipolar pitch contours. B Hold is neutral at 50%, pitch-relative below, fixed-rate above. Pitch at 50% plays concert tuning. B Ratio at 25, 37.5, 50, 62.5 and 75% sets −2, −1, 0, +1 and +2 octaves. Sub adds a sine an octave below A. A to B sets the blend. FM sets depth. FM Env and Mix Env are bipolar. Drive colors each voice.
- **FILTER** (notebook page III). Cutoff, Resonance, Filter Env and Key Track drive two state-variable stages. Filter travels from band-pass through serial and parallel low-pass to notch. Spread separates the stages. Bass and Treble adjust the output. Send, Bloom, Tail, Damping, Chorus and Size shape the reverb. Width controls branch panning. Soft Clip adds output color.
- **PERFORM**. Wheel assigns CC1 to growth, filter, vibrato, space or retraction. Pressure sets the filter response to channel and poly pressure. Bend sets the semitone range. Sync overrides the free loop and LFO rate. The twelve switches enable individual layers. MIDI also supports sustain (CC64), controller reset (121), all notes off (123) and sound off (120).

## Optional Trace WAV

Put one isolated note in **Sporez Samples/Reference.wav** at the root of the same drive as the plugin. Alternatively use **Content/Reference.wav** inside the instrument. The drive-level copy wins. Load a new instance. A valid file adds **Trace WAV** at the end of PRESET. Start around the source note and adjust by ear. Save the resulting project before replacing the file.

Use a close-trimmed mono WAV, ideally 44.1 kHz PCM16, less than two seconds and at most 2 MiB. Analysis uses the left channel, searches for an onset within two seconds and compares about 384 ms after it. Missing, malformed, silent or unusably short files may leave only the standard 108 programs. Try Content if the drive path is unavailable. Fitting runs when the instrument opens and can slow loading. No network connection, sample playback or live audio input. This is a bounded numerical approximation. Complex chords, long evolving textures and noisy transients may yield very different sounds.

## Build and verification

The new programs come from tools/factory_bank.py (edit BANK there, then run it with --level), which writes src/sporez_bank.h. tests/bank_audit.py measures loudness, balance and tuning.

Put the source folder under the official SDK's plugins folder, or set MPC_SDK. Use SDK 1.2, Zig, Python, Pillow and NumPy. Run `python tools/build_all.py`. The script regenerates Params.h from tools/panel.py and draws the skin (tools/art.py, tools/make_skin.py) into skins/, with previews of every page in docs/skin-preview. Preserve parameter order, IDs and UID Gp8C. Native tests generate fixtures in build. Test results are under docs. The demo can be rebuilt by compiling tests/music.cpp with Zig C++17, optimization and the SDK framework include path, running it in this directory and running `python tools/music.py` with NumPy.

Both ARM builds passed SDK static validation. The Windows native plugin passed host simulation and preset reporting, and the skin opens in the SDK's desktop editor.

0.2.0 appends thirteen display parameters after the sound (Sprout 1 to 12 and Pulse, indices 92 to 104). They drive the plant, are not automatable and show no value. The engine reports them to the MPC at most 90 times a second and only when a picture changes. Sounds and projects from 0.1.0 load unchanged. On GROW, banks 2 and 3 swapped places compared with the temporary 0.1.0 panel so that banks read left to right.

Tested on an MPC Key 61 (MPC OS 3.11.0.12) on 2026-12-18 with 0.2.0 and on 2026-12-20 with 0.3.0 (the 100 new programs and the Shuffle and Back buttons; `tested.json`). Not tried on a 64-bit (Gen2) MPC or in the MPC desktop software. Details not separately checked and worth watching: the live plant (25 pictures on one page that follow the engine), the arc beads under a finger (they follow an up and down drag), the GROW Q-Link frames (they sit round the name and value columns while the beads are beside the bulb), hardware CPU, load time, WAV discovery and project recall. The skin unpacks to about 52 MB of pictures when the instrument opens, so the first load takes a moment. The desktop twelve-voice test consumed about 4% of one core at 44.1 kHz. No desktop release or hardware CPU figure is claimed.

## Changes

- **0.3.0**: 100 new programs (9 to 108). The first eight, all parameters and saved projects are unchanged. Tested on an MPC Key 61 (MPC OS 3.11.0.12), see `tested.json`.
- **0.2.0**: first public release. New skin drawn for this instrument, with a live plant in the bulb. Thirteen display parameters (Sprout 1 to 12 and Pulse) appended after the sound; sounds and projects from 0.1.0 load unchanged. On GROW, banks 2 and 3 swapped places compared with the 0.1.0 panel so that banks read left to right.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez).

## Licence

Original code, artwork and shared preset reporter under MIT. The skin is drawn from code in tools/art.py. Nothing in it is copied from another product. Lettering uses Barlow Semi Condensed (OFL) and DejaVu Serif (its own free licence), both in tools/fonts with their licences. Copyright (c) 2026 GreasyCratez. See LICENSE in the source. Uses the official MPC Plugin SDK, including its MIT state-variable filter and WAV reader. The Greasy.wtf logo identifies the maker.
