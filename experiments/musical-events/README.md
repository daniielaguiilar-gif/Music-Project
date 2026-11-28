# Musical events, step grid and sampled performance (MP-023/024/039)

2026-11-25. Native C++17 experiment integrating the existing Typing and native-session Sampler contracts. No production stack choice; no device or OS access.

A Recorder accepts ordered note-on/off events with source/voice identity and explicitly supplied ticks, retains the accepted raw event stream, pairs notes, and creates an editable phrase in a projectless session context. Stop can close held notes and flags this separately from actual raw events. Start-only quantization creates a copy with strength 0–100%; preserves durations, raw events and context. Fixed 960 ticks/quarter, integer BPM 20–400, rate 8–192 kHz; absolute rational frame conversion, same-frame releases before new note-ons. Grid adapter converts steps (pitch, velocity, tick offset, duration) to the same note representation; an edited copy and alternate sampler demonstrate independent musical material. A prepared Player schedules a phrase at exact sample offsets, renders a mono mix with 32 fixed sample voices and linear rate resampling; source region and gain are taken from existing Sampler. A saturated voice pool drops new voices and reports overflow. Note-off or source exhaustion ends a voice immediately.

## Verification

From repository root:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/musical-events/checks.cpp -o /tmp/events-check && /tmp/events-check
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/musical-events/pattern_checks.cpp -o /tmp/pattern-check && /tmp/pattern-check
```

13 new check groups passed in Linux optimized and separate UBSan builds (same groups counted once). Exact tested Git blobs match committed files: events.hpp f023ab233de9f4452b1098cc189037a7584ca763; checks.cpp 27eb3f8b0e194d6d8ceb72d3fc3a19b90d612b05; pattern.hpp 5a440ef0147d7c00315e0d1f92eb0600be36d833; pattern_checks.cpp c43749aaef1fb1129e6d5f05cc73b6c5375c4b2b. Tests exercise typing capture, reversible timing, source identity and closure, tempo conversion/release ordering, invalid pattern/clock, sampled polyphony, buffer partition invariance, voice overflow, grid offsets, independent note edits, invalid grid steps, alternate sample source and end-to-end simulated keyboard -> captured phrase -> quantization -> sampler render.

## Limits and next work

Tick timestamps are caller-supplied, not captured from an OS or audio clock; same-tick short note-off is rejected; no input timestamp conversion or physical latency compensation. Accepted raw events retained in memory only; rejected inputs are not captured. No MIDI file export, persisted phrase identity, version history, GUI grid/piano roll, round-trip grid projection, repeat/loop scheduler, tempo/meter maps, actual kit or pad mapping, sustained/looping voices, envelope or anti-aliasing, sample-rate conversion (source assumed same rate), voice stealing or real-time threading/performance tests. Render sums are unclipped; use safe output management before hardware. Grid adapter bounds notes to pattern span; trailing silence/loop length is not stored in Phrase yet. No real-time quantization (cannot move sounded note back in time). Existing registry, audio transport, and new sampler scheduler not yet connected in a live application. Next: shared persistent pattern/kit IDs and placement lengths, timing and command handoff, audio envelopes, capture/recording and integrated GUI. Physical driver gate remains deferred by owner.
