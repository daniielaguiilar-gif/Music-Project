# Native session block renderer (MP-007, MP-009, MP-021, MP-031)

2026-11-25. Owner requested continued development without physical testing for now. Physical driver acceptance remains deferred, not waived. Dependency-free C++17 experiment, not a production framework selection.

Prepared session accepts generated mono floating-point media, revision/context tokens and independent left/right clip gains. It validates ranges before playback, mixes overlapping clip regions into caller-provided stereo buffers on demand, and implements transport action IDs, pause/resume, stop, seek and looping (including multiple wraps within one block). A prepared session owns immutable copies of source data and clip configuration. Sampler opens a separate raw region with source revision/context tokens and independent gain/root note; linear rate-based pitch render is offline and changes pitch and duration together.

## Reproduce

```
cmake -S experiments/native-session -B native-session-build -DCMAKE_BUILD_TYPE=Release
cmake --build native-session-build --config Release
ctest --test-dir native-session-build -C Release --output-on-failure
```

Ten check groups passed locally with g++ C++17 -O2 -Wall -Wextra -Werror and a separate UBSan build (-fsanitize=undefined -fno-sanitize-recover=all), plus Release CMake/CTest 1/1 target (same ten groups). Exact tested Git blobs: engine.hpp e5e2cadc5baa401061a178c8fad8faebc7320020; checks.cpp f029f32bff623a87aa4193ed72e4c81c87d57327; CMakeLists.txt 2e322cbf04a98c8a3388e2284aa0aac30f342a84.

Tests: stereo gains/overlapping clips/source offset/end padding, transport controls, multiple loop wraps, invalid commands, immutable prepared state, raw region sampler and pitch, invalid source/range/note, empty session, block partition invariance for fixture, large timeline offset without signed overflow.

Limits: all input generated; no actual files or physical audio in this experiment, no real-time callback/thread safety, timing or allocation instrumentation, streaming, resampling between device/session rates, smoothing, live gain edits, graph swap, actual MIDI voices, DSP anti-aliasing, multichannel/stereo source, recording, persistent asset identity or UI. Media is loaded/copied up front; pull does not pre-render whole arrangement. Internal float mix is deliberately unclipped; actual output needs safe level management. Context and revision strings are illustrative references, not persisted provenance. Caller must own valid disjoint output buffers; control calls serialized between blocks. Next connect prepared media from real storage, design bounded command handoff and device-independent capture; validate same fixture across platforms before using in a hardware adapter.
