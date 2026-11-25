# Audio arrangement desktop experiment

2026-11-25. MP-006/007/008/011/031. Computer-keyboard MIDI and physical device testing remain deferred. Tkinter desktop experiment over the existing Python Store and C++ audio-only renderer; not production UI or framework selection.

A workspace snapshot pins an arrangement snapshot, track identities and controls, clip-to-track memberships, and parent workspace. Adds named tracks, track assignment, volume, linear balance pan, mute and solo (mute wins); derived render state does not alter the workspace or original clip gains. Waveform extrema come from actual selected source samples. UI supports projectless sessions, explicit snapshot reopening, back/forward through current navigation path, import WAV, click selection, numeric move/trim/split/duplicate, remove clip, assign track, apply track controls and stereo export with clipping count. Every applied edit saves an immutable workspace. Existing exports protected by underlying renderer.

## Run
From repository root with Python 3/Tk and C++17 compiler:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/audio-arrangement/worker.cpp -o arrangement-worker
python experiments/arrangement-ui/desktop.py --store ./local-session-store --worker ./arrangement-worker
```
Use --snapshot plus a saved workspace digest to reopen directly. Linux virtual display checks:
```
xvfb-run -a python experiments/arrangement-ui/checks.py ./arrangement-worker -v
```

## Evidence
Six unittest cases passed (0.371 s) under Xvfb with Tk 8.6 on Linux using prior native arrangement worker. Tests: exact rendered track gain/pan, mute/solo precedence, membership after split/duplicate/remove and earlier snapshots, assign and measured waveform extrema, invalid track controls, actual Tk window and generated pointer click selection plus mixer apply/back/forward/render. Exact local tested blobs matched commits: workspace.py a2cfe3446b5c566f6fd0ca1d142aa4bf0055c122; desktop.py 5aae4316304cb96acd41fa87dca0e8d8763deadb; checks.py 2195fdd76783941c7e4b007a4f079a58cd46877b. Local dependencies matched known committed arrangement.py, worker.cpp, engine.hpp, slice.py hashes. No new physical device or native OS builds.

## Limitations
Offline editor, no playback/recording or physical MIDI, no keyboard MIDI integration. Generated short fixtures; GUI smoke test is not exhaustive interaction testing, file dialog workflows not tested end-to-end. Mono 48 kHz PCM16 source, stereo export, 30-second span, 16 tracks/sources and 64 clips. Numeric sample positions, no drag/resize, no track renaming/reordering/delete, no time zoom, no live meters, no inserts/buses or real-time mixer. Linear pan/balance candidate, not equal-power. Synchronous file reads/render may block GUI; waveform recomputes on redraw, no caching. No session browser or durable current-head index: copy digest to reopen. Navigation forward stack is process-local. Controls only saved upon Apply track; no unsaved control prompt. Source dependency integrity inherited, full schema and history closure unverified. Derived snapshots created for render, even if export fails; no GC. No crash-safe atomic export, concurrent edits, native audio device or actual Windows/macOS GUI verification. Next: reduce interaction friction, cached waveforms, persistent session browser and explicit audio playback/capture path. MP-006 remains partial.
