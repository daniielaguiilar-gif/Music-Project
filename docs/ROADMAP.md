# Roadmap

DAW-first direction, clarified 2026-11-25. Stages express dependency gates, not mandatory serial work. Independent audio, interface and persistence experiments can proceed together.

| Stage | Modules and outcomes | Exit criteria |
| --- | --- | --- |
| Foundation and discovery | Existing identity experiments, DAW context contracts, platform evaluation, real-time audio and persistence spikes | Testable workflows and evidence-backed stack/storage/audio proposals |
| Integrated DAW slice | Track and clip, transport playback/seek, gain, basic sampler, project save/open, vault and origin-snapshot navigation | Audio is actually played, source can be opened in sampler, old project state restored and forked, source bytes unchanged; offline restart and recovery tested |
| DAW editing and instruments | Recording, audio and MIDI editing, sequencing, pads, granular synthesis, native filters/effects, layered instruments | Native tools accept compatible assets and retain lineage, parameters and editable snapshots |
| Arrangement and mixing | Multitrack arrangement, buses, sends, automation, routing, mixer and render/export | Archived project captures and restores timeline and graph; tested renders and missing-dependency handling |
| Platform and plugin expansion | Desktop/mobile packaging and audio tests, plugin hosting and interchange, portable archives and backup | Physical device smoke tests, third-party state/version tests, dependency reports and restore verification; no promise of full cross-platform plugin compatibility |
| Synchronization and durability | Device-to-device media/state transfer, divergence, recovery, user-controlled retention and backup | Offline changes and conflicts preserved; independent restore verified |

See [DAW context](DAW_CONTEXT.md) and [backlog](BACKLOG.md). The archive is an in-app capability, not a prerequisite separate product.

## Prototype delivery planning

See [stack evaluation and delivery gates](STACK_EVALUATION.md) for rough cumulative additional-cycle estimates and native framework candidates. These are subjective planning ranges, not time commitments. First integrated slice remains open and must be demonstrated with actual audio and persistence rather than only offline unit tests.
