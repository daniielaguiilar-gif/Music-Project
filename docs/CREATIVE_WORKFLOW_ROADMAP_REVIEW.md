# Creative workflow roadmap review

Reviewed the complete design handoff, including its revision ledger, against the blueprint, backlog, decision records, development log and the Windows test branch. The handoff sets product direction. Recommended implementations and open proposals remain candidates. The Windows prototype and the offline experiments establish different levels of evidence.

## Capability and backlog reconciliation

| Handoff direction | Current evidence and gap | Existing backlog |
| --- | --- | --- |
| Capture and arrange with provenance | Windows Arrangement supports audio clips, MIDI-file placements, track edits, playback, mixer controls and recoverable input recording. Mic and computer output also have capture paths. The shared Record From interface, internal taps, comping and retrospective capture are open. The arrangement currently uses a 48 kHz coordinate system and a 30-second bound. | MP-006/007/022/031/038 |
| Reuse and reopen original context | Immutable media, revision snapshots, placement IDs, history and take origin links exist. Offline sampler and integrated-session experiments demonstrate pinned reuse. Stable named asset heads, cross-object dependency closure, usage discovery, reusable presets and project templates are partial or absent in the desktop workflow. | MP-004/008/009/012/016/025/035/036 |
| Live mixer, devices and translation | Gain, high-shelf EQ and compressor work in playback with saved parameters and MIDI targets. The overlay exists on the test branch and its Windows viewport check is unresolved. Export lacks device-chain parity. Sends, groups, routing and automation remain open. Contextual effect preview, cross-track drag-copy, and export-safe A/B audition are missing. | MP-006/011/013/014/016/017/026 |
| Shared navigation and contextual tools | Menus, shared hardware transport, an Arrangement mixer overlay and separate windows exist. The log demonstrates a command registry experiment. A unified registry in the running app, command search, live dock views, second-display layout, object pins and expandable clipboard history are open. | MP-020/021/025/035/036 |
| Versions and experimentation | Immutable undo/history can preserve earlier states. Track alternatives with their own active selection, Add as Alternative, editable audition candidates and selective restoration remain open. Audio/MIDI track types exist as placeholders. The optional universal track and safe conversions remain open. | MP-008/011/012/013/016 |
| Playground and templates | The blueprint includes projectless sessions and exploratory workflows. The dock-wide Project/Playground switch, isolated editable graph, transfer workflow and project presets are open. Exercises and listening retain their own purposes. | MP-016/028/033/036/037 |
| Sequencer, sampler and instruments | Musical-event, phrase, step-pattern and sample-voice experiments provide supporting evidence. MIDI regions in Arrangement lack instrument playback. Editable step capture/translation, layered instruments and pads, duration-preserving chromatic polyphony and pre-sum conditional processing are open. | MP-010/014/015/018/019/023/024/027/032 |
| Analysis, Notes and mobile | Notes rooms, media annotations and timestamp anchors exist, with an experimental iOS app and shared-folder exchange. Shared analysis, loudness-matched A/B, sound anatomy, object-wide references and energy mapping are open. Physical iOS and provider behavior remain unverified. | MP-026/029/034/036 |

## Revision ledger applied to the roadmap

- Update MP-028 and blueprint S06 to use project presets and a dock-wide Playground with shared tools. Keep ordinary projectless sessions and exercises available without creating a compulsory workshop. Evaluate loop banks, clock sync, monitoring defaults and whole-Playground promotion separately.
- Extend MP-021/025/035/036 for live views, direct access, nested saved-device previews, compatible drops, tool/object pins and clipboard history. Exact panel layouts, pin scopes, parameter pins and macros remain open.
- Keep lightweight audition candidates, track versions and project alternatives under MP-008/013/016/026. Retain suspended candidates with their objects. Fold loudness matching into comparison. Defer a separate experiments manager.
- Keep ordinary recording under a common Record From flow. Reserve Universal Capture for retrospective source timelines under MP-022/031. Preserve bounded buffering, source opt-in, explicit destinations and recoverable provenance.
- Keep specialized tracks and offer compatible conversion to and from an optional universal type under MP-011. Preserve mixed material through explicit resolution. Extend MP-015/023 to reusable multi-instrument pads and duration-preserving polyphony by default, with optional resampling.
- Keep energy mapping inside Notes and the dashboard under MP-026/036. Separate measured features from subjective annotations. Keep computer-keyboard MIDI deferred under MP-039 and physical validation deferred under MP-038. Windows remains the active desktop release target, with reduced iOS and macOS design deferred.

ADR-001, ADR-002 and ADR-004 already support immutable originals, local-first operation and production-first contextual storage. ADR-003 and ADR-005 remain implementation proposals. Existing snapshot, device-state and native playback experiments give evidence for selective adoption. The fixed-tempo ruler is an experiment and leaves the future musical clock open.

## Shared foundations and risks

1. **Identity and transactions** build on existing media keys and track, device and region IDs. Add pinned revision references, typed dependencies and context labels at actual points of reuse. Keep project history, recoverable state and temporary audition distinct. Test prior-snapshot reopen and dependency errors before replacing any storage.
2. **Commands, previews and translation** share a context resolver, one action per intent and one typed compatibility contract. Use inexpensive cached preview descriptors and resolve the pinned source only when needed. Copy compatible settings by default, expose dependencies and roll back failed conversions atomically.
3. **Prepared audio graph and source registry** share typed audio/event/control endpoints, safe graph handoff and explicit monitoring. Establish playback/export parity for the supported effects, bounded voice/CPU budgets, latency alignment and bounded capture. Keep preparation, disk writes and analysis off the audio callback. Never infer note-specific control reliably from a summed polyphonic signal.
4. **Shared tool context and analysis** keep one live instance regardless of view, with separate project, Playground and audition scopes. Protect MIDI focus and note-off; keep candidates out of saved export. Use common analysis for comparison, visualizer and sound anatomy. Report uncertainty and keep labels/manual interpretations editable.

## Incremental sequence and owner choices

1. **Protect the Windows slice.** Finish the mixer release check, preserve scroll/playhead/capture behavior and test playback/export parity on generated material. Keep capture and recovery regressions in CI. No new physical validation in this slice.
2. **Prove one translation through production.** Reopen a pinned saved sound and its EQ, preview the saved settings in context, drag a copy to an existing track as an alternative, audition A/B, discard or commit, then reopen. Verify source bytes, source EQ, original track and export isolation. Use only the shared identity, action, preview and graph contracts this workflow exercises.
3. **Prove live views and isolation.** Show one tool in a dock and full editor bound to the same instance. Add one flexible sequencer step and one Project/Playground transfer with explicit focus. Evaluate project presets and dual-display layouts after context behavior is reliable.
4. **Extend proven seams.** Implement Record From and one internal tap, then bounded retrospective capture. Grow layered sampler/pads and duration-preserving polyphony after benchmarking. Extend Notes anchors, clipboard and analysis through the same identity and preview paths.

The first two slices need no new product choice. Before the affected later slices, confirm whether Playground survives project changes and restarts and whether it defaults to isolated monitoring. Confirm when reusable versions stay linked versus copy independently, beyond the established copy default. Before retrospective capture, confirm sources to enroll, retention and disk budgeting. Before broad instrument rollout, discuss acceptable pitch range, CPU cost and latency after measured trials. Dock geometry, pin scopes, template granularity, editable graph swaps, nested-pad limits, confidence thresholds and macro UI remain open. Prefer generated workflow tests to freezing a stack, schema or visual spec early.

## Playback and WAV export milestone

Windows Arrangement export now renders a pinned workspace through the native playback graph at 48 kHz. Generated checks cover active EQ and compressor, bypass, panning, isolation, overlapping placements, block-size independence and clipping. This completes the audio-path prerequisite for the saved-EQ audition slice.
