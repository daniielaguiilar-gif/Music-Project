# Stack evaluation and prototype delivery gates (MP-005)

2026-11-25. Initial documentary comparison, not a production stack selection. No external dependency installed, no licence accepted, no money spent.

| Candidate | Strength | Risk / evaluation |
| --- | --- | --- |
| JUCE C++ with our own graph and domain model | Cross-platform native audio/MIDI, DSP and plug-in hosting building blocks, desktop and mobile targets | More transport/recording/graph engineering; UI custom design and mobile testing; AGPLv3 or appropriate JUCE licence |
| Tracktion Engine + JUCE | Existing timeline/edit model, playback, rendering, loop recording and comping, automation, racks | Evaluate whether independent sessions, pinned assets, typed band ports and device state can be adapted without fighting framework; Tracktion GPLv3/commercial terms and separate JUCE terms |
| iPlug2 | Cross-platform audio plug-in and standalone application building blocks; permissive zlib-like licence | Plugin-centered rather than complete DAW; timeline, graph, hosting and storage need further engineering |
| Web Audio / browser | Fast interactive concept demonstration and portable UI experiments | Native multichannel device access, plug-in hosting, latency, offline storage and mobile lifecycle not established; not production choice by default |

Official references consulted: https://github.com/juce-framework/JUCE ; https://juce.com/features/ ; https://juce.com/get-juce/ ; https://github.com/Tracktion/tracktion_engine ; https://www.tracktion.com/develop/tracktion-engine ; https://engine.tracktion.com/agreement ; https://github.com/iPlug2/iPlug2 ; https://iplug2.github.io/ . Version and distribution terms must be rechecked for actual selected release and intended use.

Recommendation: prioritize a native C++ audio core evaluation, compare a thin JUCE-only path against Tracktion Engine using identical generated clips, transport, independent sampler, session context and snapshot fixture. Keep creative identity, immutable media and history contracts independent of engine-specific object serialization. For mobile retain a reduced UI/tool set over portable semantics. Prefer no new paid licence or external dependency commitment before technical evaluation and owner review of material cost/terms. Python/JS prototypes are evidence, not production stack decisions. Measure real callback timing, playback, routing, independent native devices, recording, state recovery, packaging and physical device support before adoption. iPlug2 is a comparison candidate for individual devices.

## Planning ranges (additional substantial cycles from this checkpoint; subjective, cumulative, not deadlines)

- 3–5: interactive audio prototype, including actual audition and transport on at least one supported desktop environment.
- 8–12: basic recording/composition workstation, simple MIDI and instruments, session/project editing and persistence.
- 15–25: integrated desktop prototype with recording, arrangement, MIDI/drums, native basic instruments/effects, save/reopen and source context restoration; target tested primary hardware paths where available, explicit missing capabilities.
- 30–50: broaden native device families and personal workflows including palettes, WIP, journal, analysis and richer routing.
- 50–80+: mature personal ecosystem including mobile, cross-device exchange, flagship tool breadth, reliability and hardware tests. Not a promise of exhaustive parity or production readiness.

A substantial cycle is a bounded set of implementation, verification and checkpointing tasks; not a unit of elapsed time. Update after native proof, actual device tests and user trials. Physical platform access, framework/licensing fit, DSP performance, storage reliability and complexity may materially change estimates. Do not mark a milestone delivered on documents or synthetic tests alone.
