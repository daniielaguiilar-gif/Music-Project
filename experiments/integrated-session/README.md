# Integrated offline session application

2026-11-25. MP-006 partial integration, MP-004/007/008/009/023/024/031/039. A single command-line workflow combines the earlier native audio/session engine, Musical Typing, note recorder, phrase document, polyphonic sample player and Python content-addressed Store. This is a reversible integration experiment, not the selected production stack.

## Build and run (Linux verified)

From repository root:

```
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/integrated-session/worker.cpp -o session-worker
python experiments/integrated-session/checks.py ./session-worker -v
python experiments/integrated-session/session.py --store ./local-test-store --worker ./session-worker --help
```

Commands: new (projectless session, unique ID), import (mono PCM16 48 kHz WAV, optional source range), capture (text file of tick/down-or-up/key rows, e.g. 13 down A then 250 up A; actual typing adapter but simulated timestamps), quantize (new immutable phrase and session revision), inspect (JSON and referenced-byte checks), render (native C++ mixes source clip and polyphonic sampled phrase into stereo PCM16 WAV). Each mutation prints a JSON-encoded snapshot hash; use the returned hash for the next command. Existing exports are never overwritten. Explicit prior snapshot keys reopen older states without replacing current work. See checks.py for complete executable workflow.

Import preserves original WAV bytes by SHA-256, independent clip asset identity and source selection. Sampler instance pins source clip and exact imported snapshot through a hashed instrument record. Capture saves raw accepted events, editable notes and independent phrase IDs. Quantization creates a child snapshot and preserves raw events. Native worker resolves the provided source region and validates phrase/instrument binding; Python verifies origin snapshot/clip and media/phrase hashes before rendering. Render uses fixed gains (clip 0.25 each side, sampler 0.125), fixed 48 kHz and 256-frame blocks, one source and one phrase; output PCM saturates, no limiter or master gain controls.

## Evidence

Compiled worker with g++ C++17 -O2 -Wall -Wextra -Werror. Five integration tests passed across separate invocations: four tests completed in a suite run before execution time limit interrupted final test; final origin test passed independently (8.838 s). Real temporary WAV/files, independent CLI subprocesses, generated 220 Hz fixture only. Results: origin and original byte preservation; raw vs quantized revisions; stereo 96,000-frame 48 kHz render with nonzero data, byte-identical repeated render, different quantized render and existing-export protection; corrupt/missing dependency rejection; rejected key input creates no session snapshot. Initial compiler warnings corrected before testing. Tested source blobs verified: worker.cpp 52f6596a0d2863e6d2bc563e2bd21aa9611a435f; session.py 8d1dfe18b37231e1a32973fe6f530d01f597566c; checks.py 17c14d3086c2e9c66277bb2d8fba0fccf9c67cd5. Dependency blobs match prior tested versions.

## Limits and next increment

One imported clip and one phrase per session, fixed tempo, up to 30 seconds source/render. No live GUI, physical keyboard event hook, actual recording, live audio callback, synth preview, graphical step grid, multi-track editor, full dependency closure validation, persistent branch heads or device rebind UI. No new Windows/macOS builds. Inspect checks immediate dependency hashes but does not fully decode phrase or recursively validate history; no full hostile-file schema hardening. Invalid imports can leave unreferenced blobs; no GC. Export is exclusive create, not atomic on write failure. Store inherits earlier durability/concurrency limitations. Internal media token in worker stands in for instrument reference; full native asset/revision binding still open. Capture timestamp and editable span remain coupled in phrase format v1. Python orchestration is a temporary bridge, not a real-time path. Physical driver testing remains deferred per owner. MP-006 not complete. Next prioritize usable interface and native audio-session bridge, explicit typed actions and live keyboard handling, while retaining offline regression workflow.
