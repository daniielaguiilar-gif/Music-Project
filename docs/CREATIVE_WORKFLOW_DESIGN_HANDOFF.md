# Music Project — Creative Workflow Design Handoff

**Date:** 2026-11-27  
**Status:** Product direction for future development; not an implementation or test report.  
**Audience:** Codex and future maintainers  
**Suggested repository location:** `docs/CREATIVE_WORKFLOW_DESIGN_HANDOFF.md`

## 1. Purpose and authority

This document consolidates the recent owner/ChatGPT design discussion about the personal DAW and creative workspace. Later owner revisions take precedence over earlier brainstorming. It complements the existing system blueprint, backlog, development log and repository instructions. Before implementation, inspect the current code and documentation, reconcile overlapping work and identify conflicts. Do not assume any feature described here is already implemented or authorize a wholesale rewrite. The owner wants fluid translation between creative representations, not an ever-growing collection of disconnected utilities.

Status terminology: **Direction** means owner-requested or explicitly agreed design intent; **Recommendation** means a proposed implementation detail that should be evaluated; **Open** means a decision not yet finalized. Examples are illustrative, not mandatory UI layouts or numerical defaults.

## 2. Product philosophy

The application is a personal music creation environment that supports sketching, production, sound design, listening, analysis and reuse without forcing a change of workspace or premature commitment to a song. Preserve the original creative material and its context. A sound may become a sample, instrument, wavetable, sequence, layer or arrangement clip without unnecessary export/import. Maintain specialized tools and familiar structure while allowing flexible translation.

Core interaction principles:

- Hover to understand: reveal meaningful information without opening an editor.
- Click to engage: make full editing accessible directly where the object is encountered.
- Drag to translate: interpret a creative object according to its destination.
- Pin to retain: keep relevant tools and objects within reach.
- Audition to explore: test changes without overwriting active settings.
- Version to preserve: retain alternative creative directions at appropriate levels.
- Dock to interact: operate real tools without leaving the primary view.

Navigation simplicity takes precedence over adding shortcuts, managers or duplicate features to compensate for poor UI. Use progressive disclosure, predictable interaction, explicit scope, non-destructive defaults and a low motivation barrier. Keep advanced functionality available without making it mandatory.

## 3. Shared creative object and interaction architecture

**Direction:** Implement consistent behavior across the application rather than separate bespoke systems per device. Maintain stable object identities, immutable source assets, versioned editable state, provenance and context references. Existing local-first, session-first and non-destructive principles remain applicable.

**Recommendation:** Reconcile existing implementations with shared services for object registry, preview descriptors, typed translation/drop capabilities, dock and layout management, context and selection, action/command registry, templates, history/versioning, audition transactions, recording-source registry and signal analysis. A device should register its capabilities rather than reinvent library, preview, drag/drop or undo behavior. Separate persistent object state from UI presentation and real-time DSP state. Use safe graph updates and avoid expensive work on audio callback threads.

Objects should include audio sources and regions, MIDI phrases, chords/voicings, groove profiles, patterns and steps, instruments, sample layers, pads, effects and chains, envelopes, automation, track configurations, notes, project alternatives and templates. Preserve source and destination context when translating. Shared references and independent copies must be distinguishable; copying should be the default for reusable material. Reject incompatible drops or offer explicit conversion, never silently discard data. Prevent circular dependencies.

## 4. Library and universal hover previews

**Direction:** Library browsing must reveal information without requiring the owner to open a sound. Support user tags, technical metadata and creative history. Hover over an asset to see waveform or other appropriate visual, origin (synth, sampler, vocoder, recording, etc.), creation date, active effects, BPM, pitch, groove, detected key/chords where applicable, and useful version/context information. Clicking should expose contextual actions. Analysis must show uncertainty, allow correction and distinguish unavailable data from confident detection. Do not invent a BPM or key for unsuitable material.

Hovering over an effect within a sound preview should show a recognizable miniature of the actual EQ, compressor, saturation, reverb or other device panel with its saved parameters. The user must be able to drag the effect itself into another channel and retain its settings. Distinguish source-pinned device settings from current live settings; external sidechains, assets and modulation dependencies require explicit resolution. Previewing must not instantiate expensive DSP unnecessarily.

Extend the same preview language to clips, MIDI, patterns, steps, mixer channels, routing links, notes, alternatives, presets and commands. Recommended progressive disclosure: brief hover for essentials, sustained hover for richer visual detail, click/pin for stable interactive inspection. Nested previews must remain reachable without disappearing while moving the pointer. On touch devices use a suitable long-press or expandable equivalent. Avoid unsolicited audio on ordinary hover.

Library actions should include open original context, find uses, save version, edit tags, audition, pin, drag individual components, and create alternatives. Support reusable instruments, effects, racks, sequences, chords, automation, grooves, routing and channel configurations. Usage history should be automatically indexed, not solely dependent on manual tags.

## 5. Universal drag-and-drop translation

**Direction:** Allow creative objects and components to move directly between compatible tools, including across dock and main display. The destination determines the appropriate interpretation. Examples:

| Source | Destination | Result |
|---|---|---|
| Audio recording | Arrangement / sampler / sequencer step | Clip / playable sample / step content |
| Audio region | Wavetable or granular synth | Derived oscillator or granular source; original retained |
| Detected chord | Sequencer / piano roll | Editable chord with voicing and notes |
| Groove profile | Pattern | Reusable timing/accent transformation |
| EQ or compressor | Channel / layer | Copy settings and compatible dependencies |
| Effect chain | Library / track | Reusable rack / applied chain |
| Envelope or automation | Compatible parameter | Reuse behavior with explicit range/unit conversion |
| Sample layer or pad | Instrument / sequencer | Reuse playable construction |
| Sequence step, row or whole pattern | Timeline | Editable musical material or explicit audio render |
| Timeline selection | Sequencer / sampler | Reverse translation with source linkage |
| Note | Timeline / device / asset | Contextual annotation |
| Playground channel | Project | Transfer instrument, processing and relevant material |

**Recommendation:** Highlight valid destinations; hovering with a dragged object can expand the relevant dock panel (e.g., synth reveals wavetable input, sequencer reveals steps). Restore prior layout after drop if appropriate. Offer contextual choices only when ambiguous. All transformations should be undoable and preserve originals. Parameter-level dragging is useful but should not displace straightforward device navigation.

## 6. Dock, displays and navigation

**Direction:** Desktop supports two displays: primary application and detachable universal dock/toolbelt. Also support single-display docking. Dock is not the exclusive access path; tools can be opened directly elsewhere. Expanded dock tools are live views of the actual instance in their current context, not disconnected replicas. Editing a project sequencer step from the dock changes the same pattern visible in its full editor. Users can work in sampler on one screen and sequence on the other.

Panels expand/collapse independently, can be reordered/customized, and expose user-selected controls or information when collapsed. Adapt to what is open on either display (e.g., collapse redundant synth panel), but respect manual and pinned visibility. Preserve layout, context, selection, playback and relevant tool state across navigation. Recommended presentation levels: hover preview, compact panel, expanded in-place editor, full editor. Opening a compressor or EQ should be quick enough that pinning individual knobs is not necessary for ordinary editing.

Dock candidates: library, synth, sampler, sequencer, mixer, effects, notes, project dashboard, scratchpad, clipboard, visualizer, comparison, sound anatomy and relevant transport/capture controls. These are configurable, not a mandatory always-visible list.

**Direction:** Universal Pin to Dock distinguishes tools from objects. Objects may include a saved sound, live effect, chord, note or reference recording. **Recommendation:** Global/project/album/session/temporary scopes, explicit live versus fixed revision pins, optional parameter pins for simultaneous performance or monitoring. Parameter pinning is secondary to improving navigation; cross-device macros are promising but not a finalized requirement.

## 7. Dock-wide Playground (revised design)

**Direction:** A single dock-wide Project/Playground toggle switches the dock's creative context. Project mode operates on active project instances. Playground mode provides independent instruments, sampler, sequencer, mixer, EQ/effects and other editable tools, allowing fast creation without changing project data. This supersedes the earlier sequencer-only playground and dedicated workshop concepts. The primary project can remain open while the dock is independent.

Use the same tool implementations and audio engine, not a second application. Keep editable graph/state, history and routing independent. Library and clipboard may be shared. Clearly indicate context on all relevant panels, including pins and drop targets. Recommended optional tempo/key synchronization, monitoring alongside the project or isolation, explicit input focus and output levels. Global analyzers can choose sources across contexts. Notes should identify their context.

Playground sequencer is a fast sketching and loop-construction surface, inspired by Ableton Session View but also able to construct material. Save/recall loops, drag individual steps/rows/patterns into project or library, and transfer instruments or whole channels directly without mandatory intermediate saving. Recommended persistent loop banks, synchronized launch and capture of combined loop performance. Preserve playground state when collapsing or changing views; persistence across project changes and application restarts should be designed explicitly. Promotion of entire playground to a new project is a recommendation.

## 8. Project presets and reusable configurations

**Direction:** Project presets replace the need for a dedicated workshop. User can launch a sound-design setup with several loaded synths, a sampling/sequencing setup, or a quick-capture project with drum loop, audio track and synth preset ready to play. Templates should minimize setup and support normal production as well as exploration.

**Recommendation:** Selectively save tracks, instruments, routing, effects, samples/loops, tempo/key, monitor/dock layout, hardware mappings, macros, notes templates and arrangement content. Allow compatible portions to be imported into an existing project. Separate global hardware configuration from project-specific assignments where appropriate; avoid silently arming inputs or overwriting routing.

## 9. Versioning, alternatives and track structure

**Direction:** Keep specialized tracks (audio, instrument, MIDI, sequencer, group/return as appropriate) and offer an optional universal track for mixed material. Allow specialized-to-universal conversion without loss. Universal-to-specialized conversion should select a compatible type based on contents. If mixed contents cannot fit, explicitly offer separation, rendering or preservation in an inactive alternative; never silently discard. Maintain routing, source identity and undo. Universal tracks may use independent lanes and shared output processing; exact graph design remains open.

**Direction:** Save as Alternative for project-level exploration; track versions for alternate channel interpretations. Provide contextual **Add as Alternative** when adding compressors, synth presets or other compatible material. Automatically create a new track alternative inheriting existing state, with the addition/replacement as the initial difference. Original remains intact. Distinguish adding an effect from replacing an instrument. Make active alternative visible and easy to switch. Reuse immutable media rather than duplicate files or run every version simultaneously.

**Recommendation:** Version scope may include clips, devices, instruments and tracks. Support explicit shared versus independent components, selective restoration of a prior effect chain, recording, kit, routing or automation without restoring an entire project. Dependency checks and preview are necessary. Exact sharing defaults and version merge semantics are open. Automated version switching and branch merging are not initial requirements.

## 10. Application-wide audition and comparison

**Direction:** Audition is a universal philosophy, not just library preview. Most editable tools should offer Edit/Audition modes where meaningful. Edit changes active state; Audition creates an isolated candidate that can be heard and adjusted without overwriting existing settings. Provide A/B, apply, discard and preserve as alternative. Example: experiment with vocal EQ, compare original and candidate, then commit or discard. Extend to synth, sampler, sequencer, mixer, routing, piano roll, automation, arrangement and sound assemblies as feasible.

Closing a panel should not force premature commitment. Retain candidate state within the object where appropriate; a dedicated suspended-experiments manager is deferred unless a real need emerges. Distinguish suspended candidate from actively audible candidate. Handle base revision changes explicitly rather than overwriting concurrent edits. Preview must not silently enter saved project state or exported mix.

**Direction:** Library manager has an audition toggle. Selecting a sound permits immediate audition without assigning it to a project track. MIDI keyboard addresses the selected library instrument/sample instead of the armed track. Samples are playable chromatically and polyphonically. Recommended independent audition gain/bus, explicit focus indication, safe note-off on switching, and options for solo, alongside arrangement, selected MIDI phrase, tempo-matched loops and saved or selected processing. No accidental recording into project tracks.

**Direction:** Before/after comparison tool and visualizer should be available from dock and compatible objects. Include automatic loudness matching as a comparison option; monitoring compensation must not modify saved gain. Recommended source-selectable A/B, frequency spectrum, waveform, spectrogram, dynamics, stereo, phase, parameter differences and aligned difference signal where meaningful. Match equivalent time windows and account for latency; difference signals are not meaningful without appropriate alignment. Share analysis engine between visualizer, comparison and sound anatomy. Loudness estimates should suit short samples as well as longer material; avoid clipping and misleading comparisons.

## 11. Recording source selection and retrospective capture

**Direction:** Ordinary recording uses a universal **Record From** selector, not a redundant capture application. Sources include microphone/interface inputs, computer output and internal synth/channel/Playground outputs where supported. Computer loopback can record a synth performance but may include unrelated sounds; direct internal taps are preferred for isolation. Use the same selector in arrangement, sampler, sequencer and other recording surfaces. Recommended pre/post-effects and bus taps with explicit monitoring and feedback protection.

**Direction:** Universal Capture is primarily retrospective. Select a source (e.g., synth output), reveal a timeline of its recent audio, select/trim the desired passage, audition and bounce to sampler, sequencer, arrangement, library or scratchpad. Owner example: last five minutes available, capture a selected minute. Source must already be buffered; do not imply retroactive access to unbuffered audio. Recommended waveform zoom, bar/transient snapping, rolling buffer snapshot while trimming, configurable duration/source enrollment, audio plus MIDI capture when applicable, and preservation of instrument/settings provenance. Avoid silent microphone/system capture; explicit opt-in and visible status. At 48 kHz stereo float32, five minutes is about 115.2 MB per source (decimal); use bounded buffers/disk strategy, not unrestricted buffering of every channel. Handle device changes, discontinuities and feedback safely.

## 12. Sequencer and harmonic exploration

**Direction:** Steps are flexible containers, not merely on/off triggers. Assign samples, MIDI notes, chords or compatible layered material. Record audio directly into a step. Drag samples into steps, select chords via exploratory dropdown, and drag individual steps or entire sequences into timeline. Support editable chord voicings and note representation. Preserve source and timing context. Dock and full editor manipulate the same project instance when in Project mode.

**Recommendation:** Step-level duration, velocity, probability, offset, repeats, pitch, processing and automation; grid trigger position is distinct from sound duration. Chord explorer offers root, quality, inversion, voicing, extensions, related/borrowed chords and optional key suggestions, with audition and manual correction. Support reverse translation from timeline, editable pattern placement, explicit rendered alternatives, loop banks and synchronized launch. Existing quantization, humanization, groove, MIDI chord library and reversible musical transformation direction remains relevant. Do not silently force detected harmony or key onto creative material.

## 13. Sampler, layered instruments and pads

**Direction:** Sampler is an instrument-building tool. A clap can be layered with a separately recorded stomp to add body; record new layers directly while retaining earlier layers. Drag samples into layers and preserve original recordings. Independent layer editing and shared output processing. Blend multiple sounds/presets and save as a new playable instrument; MIDI itself is event data, not audio. Retain editable assembly and optionally render a derivative or multisample instrument for portability/performance.

**Direction:** Pads are containers for multiple playable instruments, not just audio files. A pad may host layered samples, synths, granular instruments or compatible assemblies, with independent processing and trigger behavior. A layered pad should be reusable outside a drum rack as a standalone instrument, and a synth can be dropped into a pad for sequencing. Avoid circular nesting and excessive voice counts. Preserve simple pad workflow while exposing advanced controls progressively.

**Recommendation:** Per-layer gain, pan, pitch, offset, trim, fades, polarity, envelopes, filters/effects, mute/solo and alignment; shared bus processing. Overdub with existing layers monitored. Layer trigger modes: simultaneous stack, velocity zones, crossfade/blend, round-robin and key zones. Conditional layer behavior can add stomp or saturation with harder playing. Offer attack/body/tail extraction, transient slicing, frequency selection, looping with crossfades, granular and wavetable derivation. Regions should be independently draggable, with source offsets and provenance. Different interpretations of one immutable source can coexist.

**Direction:** Chromatic sample playback should preserve duration by default regardless of pitch, including polyphonic intervals/chords. Higher notes must not finish earlier solely because they are higher. Independent per-voice pitch/time processing is required; gate/one-shot/loop and envelope behavior may intentionally alter duration. Retain traditional resampling as an optional creative mode. Recommended root detection/manual assignment, formant preservation, tonal/transient/complex/granular algorithms, cached renders where appropriate, velocity layers and per-voice envelopes. Pitch-shift artifacts, CPU use and latency must be evaluated; no promise of artifact-free large transpositions.

## 14. Synthesizer, conditional processing and routing

**Direction:** Blend multiple presets/sounds into layered instruments, independently edit or lock layers, save new playable assemblies. Maintain subtractive, wavetable, additive and granular direction from earlier blueprint. Note-specific processing (e.g., EQ only C notes or progressively boost lows for higher notes) and velocity-based processing (harder performance increases saturation/compression) should be fluid and reusable across synth and sampler. Acoustic input uses amplitude/transient or other measured features unless actual MIDI velocity is available.

**Recommendation:** Shared modulation sources include exact note/pitch class, range, velocity, aftertouch, pitch bend, envelopes, LFO, input amplitude/transients and automation. Support threshold and continuous mappings. Note-specific polyphonic effects must occur per voice or on appropriately separated signals before summation; a post-mix EQ cannot isolate an arbitrary note reliably. Shared processing after layer/voice summation remains useful. Universal cross-track macros and optional visual patching are proposals, not finalized requirements. Existing flexible routing, independent frequency-band processing, vocoder and flagship processors remain in scope. Signal-flow navigation is agreed: inspect source, clip processing, channel effects, group/return and master stages; preview, open, compare or copy appropriate stages. Typed routing and feedback/latency safeguards are required.

## 15. Notes, energy mapping and sound anatomy

**Direction:** Integrate energy mapping with project/general notes so the owner can write while referencing the diagram. Dock can act as project dashboard. Notes may be general or attached to a time range, track, device, sound, alternative or other context. Show associated notes when browsing relevant objects. Preserve existing Notes work and avoid a duplicate journal system.

**Recommendation:** Energy map is an alternate timeline view with manually annotated intention/perception (energy, density, intimacy, tension, movement etc.) and separately identified measured audio features. Use it to compare sections/alternatives, identify contrast and plan album pacing. Clicking a region can reveal related notes and timeline position. Quiet does not mean emotionally low energy. Optional user-defined macro automation from an energy curve is exploratory, not required. Sound anatomy should identify musical information (key/chord/pitch/BPM/groove where applicable), spectral, temporal and spatial characteristics. Where meaningful, translate detected chords into MIDI, groove into timing profiles or spectral findings into editable processing suggestions. Show confidence and manual overrides; do not treat analysis as a creative authority.

## 16. Clipboard, scratchpad and commands

**Direction:** Creative clipboard has expandable history of previously copied/saved objects. Support reusable material beyond audio. Recommended searchable persistent history, pinning, library promotion, original context and configurable retention. Scratchpad remains a place for unfinished ideas, not a duplicate permanent library. Reuse existing global/project scratchpad concepts.

**Direction:** Searchable context-aware command palette and easy access to full keyboard shortcut list. Existing universal action registry should be extended rather than replaced. Logic-style shortcut preference, customizable mappings and discoverable conflicts/context scopes. Recommended interactive keyboard reference and compatible hardware mappings. Computer-keyboard MIDI remains deferred per existing owner direction; shortcut support is distinct from keyboard MIDI.

## 17. Revision ledger — latest direction supersedes earlier ideas

| Earlier concept | Current direction |
|---|---|
| Dedicated workshop / distinct creative rooms | Project presets and dock-wide Playground; shared tools, not compulsory environments |
| Sequencer-only playground | Whole dock switches between Project and independent Playground |
| Dock as shortcut list | Live expandable tool views, detachable second display, customizable collapsed controls |
| Pin every frequently used parameter | Navigation first; optional pins for simultaneous control/reference |
| Library metadata-only hover | Nested visual device previews, musical analysis and draggable components throughout browsing |
| Separate temporary audition environment | Application-wide Edit/Audition candidate states plus persistent alternatives |
| Track versions as sole experiment mechanism | Track versions, Add as Alternative and lightweight audition coexist |
| Separate suspended-experiments manager | Retain audition state locally; defer central manager |
| Separate loudness tool | Integrate loudness matching into before/after comparison and visualizer ecosystem |
| Universal capture for all recording | Record From for ordinary capture; retrospective source timeline for rolling capture |
| Single sample per pad | Pads contain multiple playable instruments and layered constructions |
| Pitch tied to sample playback rate | Duration-preserving chromatic polyphony default; resampling optional |
| All tracks universal | Specialized tracks plus optional convertible universal track |
| Energy map as isolated analysis feature | Integrate with project/general notes and dashboard |
| Conventional one-item clipboard | Expandable creative object history |

## 18. Suggested implementation order (recommendation, not a new authorized schedule)

1. Reconcile existing architecture and backlog; preserve current working vertical slices. Establish stable IDs, context boundaries, versioned state, typed drop/preview descriptors and shared action registry. Verify persistence/undo and native audio graph compatibility.
2. Build one end-to-end workflow: library sound preview with nested effect panel, drag effect to track, Add as Alternative, audition/compare and reopen saved state. Establish dock live-view semantics and navigation before multiplying panels.
3. Extend dock to independent Playground context with mixer/instrument/sequence state, explicit focus/monitoring and transfer into project. Add project templates and customizable layouts. Implement a flexible sequencer step vertical slice.
4. Implement layered sampler/pad instrument graph, direct recording layers, duration-preserving polyphony, conditional triggering and reusable assemblies. Benchmark DSP and preserve source media. Extend synth/shared modulation and compatible translations.
5. Generalize Record From, internal taps and retrospective audio/MIDI buffers; integrate capture destinations. Expand comparison, analysis and notes/energy map. Add clipboard history and selective restoration.
6. Expand remaining devices, translation pairs, mobile touch equivalents, accessibility, performance and hardware validation as the foundation stabilizes. Do not sacrifice production reliability for breadth.

This order may be adjusted to fit existing backlog and dependencies. No specific implementation framework, DSP library, deadline or backlog ID is mandated here. Maintain Windows-first desktop, reduced touch-first iOS, deferred macOS trackpad-first design, CPU-first DSP and local-first persistence. Owner-reported iOS version compatibility remains unverified. Physical hardware testing and computer-keyboard MIDI remain deferred until explicitly revisited. Existing native transport, durable recording, export/playback parity and driver reliability work must not be displaced.

## 19. Acceptance scenarios for future development

- Hover over a saved guitar sound, see source metadata and actual saved EQ settings, drag EQ to a vocal track, and verify identical compatible parameters without changing the guitar or requiring an intermediate preset export.
- Add a compressor as an alternative; original track chain and media remain unchanged, alternative contains new compressor, both reopen correctly and can be switched safely.
- Adjust EQ in Audition, compare A/B with optional loudness matching, discard and verify original settings; repeat and preserve candidate as an alternative. No preview leaks into saved export.
- With sampler on primary display, drop sample into project sequencer dock step; full sequencer immediately reflects same state. Switch dock to Playground, edit steps/mixer/synth and verify project state unchanged. Transfer selected loop back explicitly.
- Save and recall a quick-capture project template with loaded loop and instruments. Verify template source is unchanged by new project edits.
- Record clap and stomp as independent layers; align, process and save as a pad. Trigger both, use velocity-dependent blend, reopen original layers and reuse pad as playable instrument.
- Play simultaneous pitches of a four-second sample with duration preservation enabled; all one-shot voices have the same intended duration (within documented algorithm tolerance), with different pitch. Verify resampling mode intentionally changes duration.
- Select library audition, play selected sample/synth with MIDI while arrangement continues; no project track receives unintended MIDI or state changes. Switch focus without stuck notes.
- Record isolated synth output while other tracks play. Retrospectively select a previously buffered passage, trim and transfer to sampler; verify correct source and provenance. Unbuffered source must clearly report unavailable history.
- Convert specialized track to universal and back when compatible; mixed-content conversion requires explicit resolution and preserves material.
- Attach note to energy map region and effect; reopen project, navigate to associated timeline and see note in relevant preview. Manual annotations remain distinct from measured data.
- Expand clipboard history, recall older copied object, pin it and reuse it with provenance. Search command palette and inspect full shortcut mapping.
- Verify all operations preserve undo/history, context labels, immutable sources and recovery behavior; benchmark real-time processing, graph changes and bounded memory use. Hardware-specific claims require actual validation when permitted.

## 20. Open decisions and guardrails

Exact dock geometry, panel defaults, pin scopes, template granularity, playground persistence/clock/monitoring defaults, simultaneous audition scopes, track-version sharing rules, graph update semantics, nested pad limits, pitch-shift algorithms, buffer enrollment/retention, analysis confidence thresholds and macro/patching UI remain open. Do not treat illustrative mockups or sample values as approved UI specifications. Constraints-based exercises, creative branching/merging beyond established alternatives, automatic energy-to-macro control and dedicated experiment management are optional/deferred. No AI dependency is implied by analysis or command search. Existing learning/playground and listening notebook ideas should be reconciled, not discarded or conflated with dock-wide Playground.

The success criterion is not the number of features: it is whether a creative idea can be captured, understood, translated, experimented with, preserved and integrated with minimal interruption and without losing its original context.

## 21. Handoff instruction for Codex

Read this document alongside AGENTS.md, docs/SYSTEM_BLUEPRINT.md, docs/BACKLOG.md and docs/DEVELOPMENT_LOG.md (verify paths and current branch). Identify implemented, partial and missing capabilities; map them to existing backlog entries before creating new ones. Surface conflicts and decisions requiring owner confirmation. Prefer incremental vertical slices and tests over a broad rewrite. Preserve existing deferred work and record design decisions in the repository's established documentation process. This handoff is a reference for future authorized development, not permission to modify the repository immediately.