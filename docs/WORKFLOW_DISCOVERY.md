# Composition, recording, editing and listening — discovery round

Status: candidate creative features, not owner-approved implementation requirements. Owner clarified a substantially lighter mobile application centered on creative-file access and a reduced DAW toolset. Continue broad gathering before consolidation.

## Portable companion

Desktop is the complete studio; mobile prioritizes creative material access and genuine but reduced creation. Proposed mobile emphasis: library and contextual uses, worlds/palettes, both scratchpads, offline selected material, quick audio capture, simple sampling/pads/MIDI sketching, basic multitrack arrangement/mix and essential effects, listening and timestamped notes. Selected synth modes and playground exercises may be useful. Defer advanced routing, intensive analysis, full flagship editing, desktop plugin hosting and mastering to desktop unless evidence supports otherwise. Preserve unsupported desktop device/automation state and provide clearly labeled rendered previews/proxies where available; never discard unsupported state merely by opening on mobile. Offline changes need stable IDs and conflict-safe exchange; do not require cloud or claim sync implemented. Exact mobile capability boundaries, first OS and storage/transfer approach remain open.

Reference: [Ableton Note manual](https://www.ableton.com/en/note/manual/) demonstrates portable sketch/capture/sample workflow; [Ableton Cloud FAQ](https://help.ableton.com/hc/en-us/articles/7355427492380-Ableton-Cloud-FAQ) documents that a modified imported Live Set cannot reopen on iOS/Move. Investigate a more bidirectional, asset-level handoff without requiring project parity.

## Composition at multiple scales

- Arrangement sections as editable objects: label, reorder, duplicate, audition alternatives, extract a reusable multitrack section; maintain local tempo, meter, chord and automation context. Explicitly decide how spanning notes, tails and automation move. References: [Logic arrangement markers](https://support.apple.com/guide/logicpro/edit-arrangement-markers-lgcpf7c0a3d7/mac), [track alternatives](https://support.apple.com/en-au/guide/logicpro/lgcp002c4e63/10.7/mac/11.0).
- Optional chord timeline and musical-context following (see performance assistance); chord inversions, voice-leading suggestions, harmonization audition and user-defined patterns; suggestions are not prescriptions. Reference: [Cubase Follow Chord Track](https://www.steinberg.help/r/cubase-artist/15.0/en/cubase_nuendo/topics/chord_functions/chord_functions_using_follow_chord_track_t.html).
- Reusable groove objects derived from selected audio/MIDI; transfer timing and optional velocity independently, adjust strength, preserve original, retain source context and analysis uncertainty. [Ableton Groove Pool and Extract Groove](https://www.ableton.com/en/manual/using-grooves/).
- Independent rhythmic/pitch/velocity phrase transforms; pattern variations, selective probability, polyrhythms/polymeter and non-grid timing as optional candidates. Preserve intentional irregularity; support freely changing meter/tempo and recording without a click. No automatic form/genre constraint.

## Recording and audio editing

- Studio input/monitoring profiles for microphone/guitar/hardware, named input channels, multi-input capture, cue and monitor paths. Fast record from a selected input, no project required. Raw source and wet monitoring/capture clearly distinguished. Latency-aware recording mode with explicit temporarily bypassed devices and restoration; avoid double monitoring. [Logic input monitoring latency](https://support.apple.com/en-ie/105040).
- Nondestructive per-clip processing: local gain, fades, reverse, pitch, time stretch, envelopes and effects, alongside conventional track chain. Reusable extracted audio includes source, range and effect-state references.
- Transient markers, slip editing, audio alignment and reversible warp points; preserve freely performed timing and support mapping tempo to a performance, not only performance to tempo. [Logic Flex Time/Pitch](https://support.apple.com/en-mn/guide/logicpro/lgcp15968647/mac).
- Time-frequency selection for repair or creative extraction; distinguish spectral attenuation from accurate source separation. [REAPER feature overview](https://www.reaper.fm/about.php). Grouped range edits, multitrack phase-coherent timing when appropriate, alternate clip/take treatments.
- Editing operations need quick selection/shortcut access, fine adjustment and non-destructive preview. Technical algorithms and performance not chosen.

## Listening, mixing and world-level continuity

- A listening notebook: timestamped text/voice comments on specific pinned song or album versions, accessible on mobile, jump back to the relevant position on desktop. Keep unresolved observations distinct from actions; never require a task list.
- Album sequencing: reorder songs, choose gaps/crossfades, compare transitions, identify alternate renders and play continuously without opening each project. [Studio One Project mastering concept](https://support.presonus.com/hc/en-us/articles/210050353-Studio-One-3-Start-Page).
- Reference comparison at matched loudness, optional mono/stereo and listening-level checks, reference routing that does not pass through the project master chain by default; distinguish audition calibration from actual mix gain.
- Version-aware mix snapshots and temporary solo/mute/listen states. Optional export presets, batch mixes/stems/versions, render reports and portable listening bundles. [REAPER feature overview](https://www.reaper.fm/about.php).

## Remaining discovery

Continue independent review of FL Studio, Renoise, hardware samplers, mobile production apps, plugin design, and musician workflow pain points; investigate education/playground and optional intelligent assistance later. Current sources are official documentary examples, not hands-on tests or community consensus. All new creative features remain candidate proposals except owner-directed mobile scope. No code or tests in this round.

## Extended discovery

See [extended discovery](EXTENDED_DISCOVERY.md) for additional researched sequencing, sampling, learning and interaction candidates and proposed consolidation gate. This is a first documentary pass, not a closed feature inventory.
