# Sporez 0.1.0 verification | 2026-12-18

## Scope

Windows x64 native audio render, static inspection of both ARM libraries and offline skin previews. No connected MPC, desktop DAW session, macOS test, WSL sanitizer run or comparison against the commercial instruments. No installation or publishing. The device remains the final judge of performance.

The Windows sandbox prevented Zig 0.17.1 from renaming cache objects. For this build the SDK 1.2 driver supplied its usual parameters, with the compiler stage using Zig's Clang front end and LLD directly. It linked the installed Zig runtime archives for each target and required resolved ARM imports. The native DLL used the Windows GNU target. The project builds through the standard SDK script on an unrestricted setup. The temporary machine-specific compiler adapter is outside this source tree.

| Check | Result |
| --- | --- |
| SDK validation | 0 errors, 0 warnings. ARM32 ELF hard-float flags 0x05000400 and ARM64 ELF. Both export VSTPluginMain only. Max requested GLIBC version 2.27 on both. |
| SDK host simulator | 19 passed, 0 warnings or failures. Sample-offset audio, three block sizes, invalid chunk tolerance, silence, state round trip, finite output, no clipping in the main pass. |
| Family preset checker | 92 of 92 values correct for first and last preset in two callbacks, no feedback loop. |
| Family project checker | No Sporez project issues in a staged index. Four environment copy checks reported missing or different workflow copies in the isolated build context. No changes made to installed tools. |
| UI | Six Q-Link maps in range. Six pages rendered and inspected. Logo check passed. Corrected badge size and verified 0 preview problems. |
| Runtime stress | 6,600 randomized blocks with 32 to 512 frames at 44.1, 48 and 96 kHz. Both channels finite and bounded. Tested note offset, pitch classes, velocity bands, zones, sustain, panic, replant and state. |
| Callback review | Scanner flagged the instance allocator and the WAV file open. Both are constructor paths. Only the bounded control reports from a preset or Replant selection call the host from the audio thread. |
| Tuning | Dry Bare Seed peaks at 440.0 Hz for note 69 and 5919.9 Hz for note 114. Sine-fit residuals −70.8 and −67.0 dBc using samples 5000 through 39999. Residual includes all distortion and tuning error. |
| Growth | Same branch with reset rendered identically. Two branches differed by 0.12333 RMS. Dry replant difference 0.00033836 RMS for the tested clone, about −69.4 dBFS. |
| Optional analysis | SDK host saw eight programs normally and nine with a generated mono test WAV. Fitter estimated 219.2 Hz for a decaying 220 Hz tone. Its internal loss fell from 3.48366 to 0.24371 in 22.9 ms on the development PC. Guard rejects a nonfinite test. No accuracy claim for real recordings. |
| CPU | Desktop native simulator mean 0.72% of callback time. A sustained 12-voice test at 44.1 kHz averaged 3.71% with a worst observed 128-frame callback of 0.161 ms. Test runs vary with scheduling. These figures cannot predict Key 61 CPU. |
| Memory | Native sizeof instrument 509,568 bytes including the table bank and delay storage. Each voice 656 bytes. Excludes SDK dynamic storage, stack and optional transient WAV analysis buffers. |

## Evidence and listening guide

The probe log records unnormalized single-note levels per program. The test plays MIDI 57 at velocity 108 for about a second, then lets the note decay. All eight factory sounds produced finite output, with left-channel peaks between −17.52 and −9.87 dBFS. Individual branches can lean to either side. The seven musical stems were checked separately.

First Light is 42.4 seconds of native Sporez renders at 100 BPM. The opening explores Dewpoint with the wheel. Night Canopy fades in behind it. At 9.6 s the bass, bells, repeating Glasswing and Tin Rain enter. At 19.2 s Velvet Reed takes the lead. The last chord lands at 36 s. Only track gain, an end fade and peak normalization were applied outside the synth. Stereo RMS is −15.78 and −15.41 dBFS. Peak is −1.11 dBFS.

## 0.2.0 skin and live plant | 2026-12-18

Built with the standard SDK script (tools/build_all.py, Zig from the SDK). The offline checks below ran on a Windows PC; the device test is recorded in tested.json (MPC Key 61).

| Check | Result |
| --- | --- |
| SDK validation | 0 errors, 0 warnings for the hand-written skin (six tabs, Q-Link maps in columns) and both ARM libraries. |
| SDK host simulator | 19 passed, 0 warnings or failures. State round trip restores all 105 parameters. |
| Family preset checker | PASS. |
| Logo check | PASS (Greasy.wtf mark drawn, no text logo). |
| Engine probe | All 0.1.0 checks still pass. New live-plant test: no display reports in the 2 s after a load, the sounding branch blooms while silent branches rest, the seed lights, Grow draws every branch, at most 6 reports a block and 90 a second, values sit on film-strip frames, the plant folds back to the seed in silence, display parameters have no value text and are not automatable. |
| Previews | Six pages rendered by tools/make_skin.py (docs/skin-preview, with and without Q-Link frames) and by the SDK's preview_ui.py (docs/skin-preview/sdk, 0 problems). The SDK render shows a bare seed because no engine runs there. |
| Desktop editor | tools/desktop_all.py Sporez --snap: built, six tabs drawn, no snapshot problems. |
| Skin size | 78 images. Film strips and pictures unpack to 51.5 MB, the six page backgrounds to 19.3 MB. |
| CPU | Host simulator mean 0.72% of callback time, unchanged from 0.1.0. The plant costs one pass over the twelve voices a block. |

Checked on an MPC Key 61 (2026-12-18, see tested.json). Not separately measured on hardware: CPU figures, load time, and a 64-bit (Gen2) MPC.
