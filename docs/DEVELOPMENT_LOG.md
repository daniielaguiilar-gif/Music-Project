# Development log

Append dated entries in chronological order. Record the outcome, verification, open issues, and links to relevant work. Add a later entry when a result changes.

## 2026-11-25 — Development foundation

- Recorded product requirements for original preservation, independent assets, branching creative history, platform coverage, and local-first operation.
- Established development instructions, preliminary module boundaries, a staged roadmap, and task and decision registers.
- Scoped this increment to documentation. Initial implementation work begins with MP-001 through MP-003 in the [Backlog](BACKLOG.md).

## 2026-11-25 — Direct ChatGPT development: discovery and creative graph experiment

- Owner selected the main ChatGPT conversation as the primary development workspace; GitHub remains the durable shared source of truth. Codex is optional for specialized execution.
- Added workflow vocabulary, mobile and desktop evaluation matrix, and 14 platform-neutral acceptance scenarios in [Creative workflows](CREATIVE_WORKFLOWS.md), [Platforms](PLATFORMS.md), and [Acceptance](ACCEPTANCE.md).
- Implemented a reversible [creative graph experiment](../experiments/creative-graph/README.md) with five check groups executed successfully against the same class and test functions in a JavaScript sandbox. No claim of Node CI, device or file-system testing.
- Preserved existing foundation branch and opened a separate discovery branch based on it. No production framework selected. Next investigate actual media byte integrity, atomic save/recovery, portable export, and candidate stacks in parallel.

## 2026-11-25 — Owner clarifies DAW-first direction

- The primary product is a DAW; integrated asset storage, Open with tools and original-project restoration are differentiating support capabilities.
- Added [DAW context](DAW_CONTEXT.md), revised vision and roadmap, appended ADR-004, extended acceptance scenarios A15–A25 and added MP-007–012. Prior creative graph work retained as evidence for supporting infrastructure.
- Proposed versioned project snapshots, typed adapters, explicit origin locators, meaningful event journal, rendered fallback, and independent backup. No production framework or snapshot format selected. No application or audio tests executed in this documentation increment; next implement/test independent audio, snapshot and adapter experiments.

## 2026-11-25 — Flagship devices and version access

- Owner expressed preference for native adaptable flagship synths, EQ, compressors, samplers and related tools, and versions across musical objects. Added [flagship devices](FLAGSHIP_DEVICES.md), proposed ADR-005, workstreams MP-013–017 and acceptance scenarios A26–A31.
- Mode composition, layer locking, EQ attribute distinctions and pinned preset/kit dependencies are proposed design details; no DSP, UI or runtime tests executed in this increment. Production framework and algorithms remain open. Previous branches retained.

## 2026-11-25 — Routable frequency components

- Added [signal decomposition](SIGNAL_DECOMPOSITION.md) specification and a dependency-free [offline FIR experiment](../experiments/band-split/README.md). Six sandbox check groups passed: delayed unity reconstruction (maximum error 1.11e-16), source unchanged, impulse reconstruction, intended tone selectivity, independent high-band gain, invalid crossovers rejected. At 48 kHz, 257 taps introduce 128 samples group delay. No real-time, audio device, stereo, compression, file storage or listening tests. Added MP-018–019 and A32–35. Production DSP choice remains open; extended PR #4 without merging.

## 2026-11-25 — Dual DAW views and implicit contextual discovery

- Owner prefers a dual arrangement/loop-based idea generation interface, with the second view functioning as the project's scratchpad rather than prioritizing live performance. Owner also requested automatic visibility of which projects use a sound or preset so earlier uses can inspire new work.
- Updated [creative direction](CREATIVE_DIRECTION.md) with proposed Idea/Arrangement views, contextual panels, reversible cross-view workflows, automatic bidirectional usage discovery, exact versus derived/historical relationship distinctions and open design questions. Documentation only; no implementation or tests. Labels and interactions are proposals.

## 2026-11-25 — Scratchpad and creative playground clarified

- Owner corrected the visual direction: the scratchpad is an accessible drop area/browser destination for loops and other material across screens, not a full-screen loop grid. Owner wants a separate prompt-driven, game-like environment for smaller creative exercises such as "Make this sound more yellow," using sound design and practice without creating a full project.
- Updated [creative direction](CREATIVE_DIRECTION.md) with an explicit superseding section, candidate tray scopes, prompt families, optional hints and comparison, preservation of exercise outputs, and nonjudgmental subjective exploration. Relationship to the optional clip/loop production view remains open. Documentation only; no implementation or tests.

## 2026-11-25 — Global WIP scratchpad

- Owner clarified a second persistent scratchpad for actively developing ideas across projects. Updated [creative direction](CREATIVE_DIRECTION.md) to distinguish project tray, global WIP workbench and full library; proposed resume/editable context and non-destructive tray removal. Documentation only; no implementation or tests.

## 2026-11-25 — Musical worlds, analysis, listening and conventional coverage

- Owner endorsed the preceding brainstorm, emphasizing cohesive album audioscapes/palettes, pre/post analysis, customizable atmospheric visualizers, retrospective capture and frictionless workflow. Owner wants ordinary DAW capabilities and independent outside research to identify blind spots.
- Added [musical worlds](MUSICAL_WORLDS.md) and [DAW baseline](DAW_BASELINE.md), with an initial documentary scan of official Ableton, Logic, REAPER, Bitwig and Cubase resources. Updated vision and creative direction. No hands-on DAW comparison, outside user feedback, code or tests in this increment. Feature inventory is not exhaustive and all new UI and implementation choices remain open.

## 2026-11-25 — Reversible performance assistance

- Owner clarified loop-take comping, record-time quantization with original retention, keyboard quantize/humanize, optional scratch pitch correction, scale/chord/tempo assistance, draggable MIDI progressions and controller-free automation alongside hardware control.
- Added [performance assistance](PERFORMANCE_ASSISTANCE.md), linked creative direction and baseline. Proposed original/assisted comparisons, distinct timing/pitch operations, optional harmony following, automation passes and audition. No DSP/UI implementation or tests; algorithms and interaction details open.

## 2026-11-25 — Studio hardware and native vocoder

- Owner requires mapping for Tascam Model 12, KeyLab Essential 49 and MiniNova, with prospective Roland P-6 support, and a native vocoder. Added [hardware and vocoder](HARDWARE_VOCODER.md), linked flagship devices and DAW baseline. Manufacturer documentation informs capability constraints; exact KeyLab generation, firmware, hardware modes, mapping behavior and DSP remain untested. No code or hardware tests in this increment.

## 2026-11-25 — Mobile companion and expanded workflow gathering

- Owner clarified substantially lighter mobile DAW centered on creative-file access. Added [workflow discovery](WORKFLOW_DISCOVERY.md) and linked platform/creative direction. Gathered candidate composition, groove, recording, clip editing, spectral repair and album listening workflows using official Ableton, Logic, Cubase, REAPER and PreSonus references. Documentary discovery only; mobile subset and new features proposed, no device tests or application implementation.

## 2026-11-25 — Creative journal and process capture

- Owner endorsed the workflow discovery ideas, emphasizing connected listening notes, video diaries explaining creative decisions and a quick recording shortcut. Added [creative journal](CREATIVE_JOURNAL.md) and linked creative direction. Proposed contextual attachments, optional screen/camera capture, mobile annotations, explicit permissions, and bounded media storage. Documentation only; no capture, sync or device tests.

## 2026-11-25 — Extended discovery and consolidation preparation

- Reviewed official FL Studio, Elektron, Renoise, Bitwig, Koala, Ableton Learning and REAPER resources. Added [extended discovery](EXTENDED_DISCOVERY.md) with expressive events, reusable phrases, quick resampling, optional learning/assistance and universal command candidates. Proposed first requirements consolidation and realistic workflow audits. All new features are research-derived proposals; no runtime tests or implementation, no community feedback survey. Existing stacked pull request remains open.

## 2026-11-25 — System blueprint v0.1

- Owner endorsed Koala sampling, FL sequencing, musical operators, Logic command familiarity and deferring assistive AI. Added [system blueprint](SYSTEM_BLUEPRINT.md), mapped eight systems to shared object/action contracts, added MP-020–030 and A36–45, linked architecture. Apple US-default command references reviewed; Windows equivalents and new action bindings proposed. Documentation and planning only; no new code or runtime tests. Existing PR #4 remains open.

## 2026-11-25 — Owner approves recovered concepts; blueprint v0.2

- Owner requested all recovered concepts be incorporated and prior working preferences guide architecture. Added [integrated workflows](INTEGRATED_WORKFLOWS.md), updated blueprint v0.2, architecture and AGENTS.md, added MP-031–037 and A46–53. Eight design walkthroughs cover projectless capture, sound translation, groove, album, room restore, mobile, learning and hardware. Earlier concepts in intended scope; exact gestures, algorithms, schema and stack remain open. No runtime tests or application code in this increment. First integrated slice unchanged. PR #4 remains open.

## 2026-11-25 — Command dispatch experiment

- Added [command registry](../experiments/command-registry/README.md) to test shared interaction contract. Six synthetic check groups passed in JS sandbox: cross-input dispatch, scoped precedence, focus/repeat protection, unavailable actions, conflicts and unknown inputs. Exact tested functions committed. No Node/CI, physical controls, recording, UI or persistence tests. MP-021 experiment underway, A36 partial synthetic evidence only.

## 2026-11-25 — Session-first direction and offline audio slice

- Owner confirmed sessions alongside projects to enter creative mindset without detailed production obligation. Updated integrated workflows and blueprint. Added [offline session slice](../experiments/session-slice/README.md) using standard-library Python. Eight tests passed on real temporary files in Linux (`python checks.py -v`, 0.050 s); exact tested Git blob hashes match committed source and checks. Covers numeric render/seek, original byte preservation/deduplication, projectless reopen via new Store, independent raw sampler settings, fork isolation, missing and corrupt media, invalid range/type. No real-time audio, actual recording, separate-process restart, crash injection, hardware, full schema/identity integration or command bridge. Python is experimental only. MP-004/007/008/009/031 partial evidence, MP-006 and stack selection remain open; PR #4 unmerged.

## 2026-11-25 — Offline transport, pitched sample and stack evaluation

- Extended [session slice](../experiments/session-slice/README.md) with block transport and stable action-ID invocation, note-number-triggered linear rate resampling, pinned snapshot mix, separate-process reopen and injected pre-rename failure. Ran `python -m unittest -v checks transport_checks` on Linux; 15/15 passed (8 regression + 7 new, 0.868 s); tested blob hashes match fetched commits. Not real-time playback, actual hardware, registry bridge, production sampler or crash/power-loss recovery. Added [stack evaluation](STACK_EVALUATION.md) using official framework documentation and cumulative subjective delivery gates; no licence selected or native build performed. Existing PR #4 remains open. Next prioritize actual interactive audition/native framework proof and transport-to-device integration.

## 2026-11-25 — Driver-first validation

- Added [audio device gate](AUDIO_DEVICE_GATE.md), MP-038 and [native boundary probe](../experiments/audio-boundary/probe.cpp). Eight check groups passed in optimized C++17 and UBSan builds (same groups). Exact tested blob 8f169fb371f96bfdfd2776fddec799a93f210859 verified. No physical sound device, ASIO/Core Audio, actual callback, concurrency or latency tests. Next native diagnostic build and physical device proof; no SDK/license or production stack selected.

## 2026-11-25 — Device diagnostic first increment

- Added [device diagnostic](../experiments/device-diagnostic/README.md): seven synthetic native check groups passed optimized/UBSan, Release CMake/CTest 1/1 target passed (same groups), actual PortAudio read-only host scan returned ALSA/OSS and zero devices. Verified core/checks/scan source blobs against locally tested hashes; CMake configuration/build without JUCE succeeded. Native opt-in JUCE configure failed find_package; dependency unavailable and network DNS blocked. Native adapter source uncompiled; no physical audio, latency, ASIO/Core Audio, callback concurrency, sustained stability or capture export proof. Repaired previous architecture/acceptance documentation where possible. MP-038 remains gate. No licence or production stack selected.

## 2026-11-25 — Native session processing; hardware tests deferred

- Owner requested continuing without physical tests. Added [native session block renderer](../experiments/native-session/README.md) with prepared immutable session, stereo block mixing, transport/loops and raw region sampler. Ten checks passed in optimized and UBSan Linux C++17 runs, CTest 1/1 target (same checks); tested blobs verified after commit. No physical device, live callback, concurrent control, file integration or timing proof. Corrected native diagnostic CI run 45658174703 previously passed Windows/macOS compile and CLI help; packaging run 45668619375 macOS successful and archive present, Windows in progress at observation. Physical driver gate remains open; continue independent tasks. No production framework or license choice made.

## 2026-11-25 — Musical typing and polyphonic note experiment

- Owner requested computer keyboard MIDI as alternative to physical keyboard. Added [musical typing](../experiments/musical-typing/README.md), MP-039 and A58–59. Eight synthetic C++ check groups passed optimized and UBSan Linux builds; verified committed blobs match locally tested files. Chromatic keyboard mapping, chords, velocity/octave, repeated key suppression, explicit release on mode exit/simulated focus loss, source voice slots and offline sine samples. No GUI key events, hardware MIDI, MIDI file, timing capture, audio device, concurrent callbacks, envelopes or real command router bridge. Exact mapping provisional; raw performance and portable sessions remain requirements. Hardware tests deferred per owner.

## 2026-11-25 — Musical events and sequencing foundation

- Added [musical events](../experiments/musical-events/README.md) integrating existing Typing and Sampler types. 13 new check groups passed with optimized C++17 and UBSan Linux builds (same groups counted once); exact committed blobs verified. Captured accepted raw note timing in projectless session, separate start-only quantization, fixed-tempo sample frame scheduling, 32-voice sampled rendering with overflow indication, step-grid note conversion and alternate instrument/independent edits. Full simulated typing-to-sampler workflow tested. No real OS timestamps, persistent pattern or kit identity, live transport, actual audio device, MIDI file, GUI or real-time tests. Physical testing remains deferred. Next build integrated persistence, command/timing boundary and usable native application; avoid counting synthetic checks as complete features.

## 2026-11-25 — Recovered sequencing checkpoint and phrase persistence

- Interrupted response did not lose prior sequencing commits: verified head 36dfe7e72e14076b1881c0371711270de7630335, read existing code/log and reran all 13 musical-events checks against matching local Git blobs. Added [phrase document](../experiments/phrase-document/README.md). Eight new check groups passed optimized and UBSan Linux C++17; Release CTest 3/3 targets (same checks plus fixture setup, not extra unique groups). Verified all three source/build blobs. Real separate-process file reopen, independent raw/edited events, explicit length and instrument/revision references, render equivalence. No atomic production save, reference resolution, timestamp capture, hardware or GUI; format provisional, raw closure tied to span must be decoupled. PR #4 remains open. Next connect native document to content-addressed store and command/audio session lifecycle, then build usable UI. Physical tests deferred.

## 2026-11-25 — Integrated offline session application

- Added [integrated offline session](../experiments/integrated-session/README.md): native C++ worker and Python orchestration using existing tested components. Real import -> pinned source -> simulated typing capture -> immutable raw and quantized revisions -> stereo WAV export -> reopen/compare. Five integration tests passed across separate invocations (four completed before suite execution limit; remaining origin test passed independently). Initial compiler warnings corrected; exact committed source hashes verified. Original media and source context preserved; missing/corrupt dependencies rejected; no overwrite of existing export. One source/phrase, fixed settings, generated fixtures, no actual audio device/GUI/OS input/recording or new platform builds. Experimental bridge only; MP-006 remains partial. Physical tests deferred. PR #4 stays open.

## 2026-11-25 — Audio-only arrangement, musical typing deferred

- Owner requested holding off on computer-keyboard MIDI integration. Verified previous integrated-session checkpoint persisted at f06c02353ea6d449ae996af1bca340fd451b2621; its five earlier checks are recorded, not rerun in this cycle. Added [audio arrangement](../experiments/audio-arrangement/README.md), using previous Store and native block mixer without musical input. Eight new Linux integration cases passed with optimized worker (1.178 s) and UBSan worker (1.359 s); exact three committed code blobs verified. Multi-source overlap, stereo gain, nondestructive edits, earlier snapshot reopen, source integrity and clipping reporting; no export overwrite. No GUI, actual device, record path, native platform builds, full schema or production file format. Physical testing remains deferred. MP-039 paused; MP-006 partial. PR #4 open. Next audio-only interface and tracks, then capture path.

## 2026-11-25 — First desktop arrangement interface

- Added [desktop arrangement editor](../experiments/arrangement-ui/README.md) using prior native audio renderer and content-addressed store. Six tests passed under Linux Xvfb/Tk 8.6 (0.371 s); exact committed source blobs verified. Actual window, pointer selection, controls, history, waveform extrema, track membership, mixer export and invalid control checks. No real audio playback/recording, live mixer, new Windows/macOS build, drag editing or production stack choice. Tk temporary UI; synchronous render/redraw and digest-based reopen require improvement. MP-006 partial, MP-038/039 deferred. PR #4 remains open.

## 2026-11-25 — Arrangement workflow refinement

- Added [workflow editor](../experiments/arrangement-ui/workflow.py): session/branch-tip browser, bounded waveform cache, horizontal mouse drag with single immutable commit on release, pinned background WAV export. All six prior UI regressions and four new workflow checks passed on Linux Xvfb; exact tested blobs verified. Prior source and renderer dependencies unchanged. Edits/new session blocked during active export; history navigation permitted; no live device, recording or keyboard MIDI. Catalog scan, session naming, drag visual/edge resizing, async import and waveform generation, atomic export and Windows/macOS builds remain open. MP-006 partial, MP-038/039 deferred; PR #4 open.

## 2026-11-25 — Native session playback/capture boundary and take persistence

- Added [session I/O experiment](../experiments/session-io/README.md). Eight new C++ groups passed optimized and UBSan and Release CTest; four new Python/native-file integration cases passed (0.764 s). Verified all six source/build blobs and original dependency hashes. Bounded concurrent SPSC queue, prepared transport/capture, independent input/no monitoring, exact prefix on simulated interruption or capacity, fault mute, generated float WAV original plus separate PCM16 derivative and independent take record in existing Store, separate-process reopen. No actual device stream, GUI binding, sample-aligned timeline recording, streaming, production persistence, new OS builds or verified real-time latency; fixture writer only, context supplied by caller, in-memory take lost on process crash until saved. MP-006 partial, MP-038 and MP-039 deferred; PR #4 open. Next native workspace adapter and explicit take finalization/placement, platform builds and UI transport/status.

## 2026-11-25 — Manual hourly-task run: native workspace bridge and take placement

- Recovered live checkpoint 723ae361f3e399c3ae1bb3ce12da1b0736a1f388, PR #4 open, preceding scheduled run complete. Added [prepared workspace bridge](../experiments/session-io/README.md#prepared-workspace-and-take-placement-increment) and explicit take placement. Five new real native-library/Python integration cases passed optimized and UBSan (0.067/0.057 s); all four committed source blobs and six dependency hashes verified. Actual pinned workspace transport with effective track gains; generated take finalized, saved with exact creation workspace, attached at chosen track/frame, replayed; original float bytes and source identity retained through cross-session reuse, split and duplicate. Invalid placement, missing take, queue/full capacity and close checks. No actual audio device, live UI, new platform build, concurrent status, priority stop, crash-safe streaming or automatic placement. Temporary ctypes ABI and explicit lifecycle, not production callback. MP-006 partial; MP-038/039 deferred. PR #4 remains open; next connect GUI/native device boundary with status and priority stop.

## 2026-11-25 — Priority transport stop and coherent status

- Verified open PR #4 and checkpoint 1da7178e02fd494e25656e342b25af8cacf25003; preceding hourly run complete with no additional commits. Added Controlled wrapper and connected C ABI/Python bridge, [evidence](../experiments/session-io/README.md#priority-transport-and-concurrent-status-increment). Five native groups passed optimized/UBSan; seven bridge cases passed both builds (five regressions plus two new). Exact six changed source blobs match tested files. Stop bypasses saturated queue, discards queued work and blocks new commands until ack; coherent generation-checked atomic status; quiesced disconnect retains partial take even when callbacks cease; fault precedence tested. Generated fixtures only, no device/GUI/actual callback or new platform verification, no deadline guarantee, lifetime requires quiescence. Seven new checks. PR stays open; MP-006 partial, MP-038/039 deferred. Next native adapter and graphical transport, then disk-backed capture.

## 2026-11-27 — Simulated transport in the arrangement editor

- Added opt-in [native editor transport](../experiments/arrangement-ui/README.md#simulated-native-transport) with Play, priority Stop, frame-based Seek and engine status. Workspace changes cancel pending ticks and release the previous prepared session. Linux C++17 optimized and UBSan builds each passed three new headless editor transport tests and seven native bridge regressions. Five workspace and two workflow regressions also passed. The transport processes and discards output on a Tk timer. The environment had no usable display for the graphical smoke test. No device stream, physical tests, audible playback or timing measurements. MP-006 remains partial. MP-038 and MP-039 remain deferred.

## 2026-11-27 — Optional native output adapter

- Added [JUCE output adapter](../experiments/arrangement-ui/README.md#native-output-adapter) to the session bridge with exact device selection, output-only 48 kHz stereo, callback-owned playback and explicit reopen after reported device loss. Linux generated-output C++ checks passed in optimized and UBSan builds. Five headless editor checks and seven bridge regressions passed. JUCE and CMake were unavailable locally. The Windows/macOS compile workflow covers the optional backend without opening a stream. Graphical smoke, audible playback and physical disconnect validation remain open.

## 2026-11-27 — Recoverable recording and duplex input

- Added [disk-backed recording](../experiments/session-io/README.md#disk-backed-recording-and-recovery), opt-in JUCE duplex input 1 and CLI capture/recover/place. A recorder reads the published immutable sample prefix and syncs checksummed blocks while capture proceeds. Linux checks exercise generated native input, silent monitoring, abrupt subprocess exit, torn-tail recovery, corruption rejection, idempotent promotion and placed audio replay. Added the generated recording round trip to CTest. Physical input and Model 12 recording confirmation remain open.

## 2026-11-27 — Windows-only desktop and portable test build

- Removed macOS from the active desktop target and artifact pipeline. Historical experiment results remain in the log. Added a private Windows x64 ZIP with the Tk editor, ASIO bridge, diagnostic, arrangement worker and bundled Python runtime. The launcher can scan, select a device, record and place a ten-second test take, and play the arrangement. See [Windows test instructions](WINDOWS_TEST_BUILD.md).

## 2026-11-27 — Audio settings and diagnostic history

- Added explicit 44.1/48 kHz device settings, driver buffer selection, and local diagnostic history with build and error details. Device callbacks report the negotiated buffer and measured frame count. Original takes preserve device-rate samples. The 48 kHz timeline uses a separate converted derivative; generated tests verify 44.1 kHz capture, placement and playback at both rates. Conversion uses linear interpolation for this test increment.

## 2026-11-27 — Expanded device panels and shared transport

- Added scrollable schematics for the supplied Model 12, MiniNova and KeyLab Essential 49 front panels, with local hardware controls identified and MIDI Learn on map-capable controls. The mapping view keeps multiple Windows MIDI ports connected. Generated tests verify transport dispatch from two different ports, release suppression, bounded seek, and stopping a take from the shared transport. Hardware verification is pending.

## 2026-11-27 — Front-panel MIDI Learn layouts

- Replaced control rows with original device outlines and approximate front-panel positions for the Model 12, MiniNova and KeyLab Essential 49. Removed piano keys from the mapping diagrams. Kept stable control names for existing maps and added hover labels, an armed highlight and panel section navigation. Tests cover all retained controls, representative section placement and shared transport.

## 2026-11-27 — iOS Notes and Windows folder exchange

- Added an iOS/iPadOS Notes prototype for local audio, voice, text and video, input and channel selection with capture diagnostics, and MIDI Learn for Record and Stop. The desktop Notes window reads and publishes the same immutable note format. Shared-folder exchange uses a user-selected file provider and preserves local copies. Hardware routing, camera permissions, provider sync and full mobile mapping parity still need physical verification. See [iOS Notes](../experiments/mobile-notes/README.md).

## 2026-11-27 — Windows Notes rooms and shared capture

- Added room items and media timestamps, preserving audio/video comments and the source media position independently of general notes. Added direct Windows mic and WASAPI output capture to Notes and Arrangement, the existing ASIO input path to Notes, and a Windows camera helper. Automated cases use generated PCM and room fixtures; camera, loopback and physical Model 12 paths need Windows hardware validation.

## 2026-11-27 — Mixer and versioned Devices workspace

- Added Mixer and Devices pages and persistent track device chains. Hardware-free tests cover legacy snapshot reopen, independently versioned parameter edits, bypass, order and actual processing of a pinned track preview. The device model is the starting contract for native graph integration. Live playback and arrangement export still use the existing mixer.

## 2026-11-27 — MiniNova Perform Rows

- Added six row-specific Tweak assignments and selector-message learning. Generated MIDI tests verify that the same knob message can address two different targets depending on the active row, and that a learned selector message switches the row. Physical selector signaling remains unverified.

### Arrangement hub and front-panel effects foundations

Added the Windows arrangement transport and playhead, selectable color-coded tracks, MIDI placement and a Time / Beats ruler. Profile-based device settings persist in immutable track workspaces. The MiniNova mapping displays all six Perform rows and highlights the active selector position. The fixed 48 kHz timeline and original-media handling stay available to W01–W08 workflows. Local generated-fixture checks cover palette and tempo persistence, MIDI import and move, the mapping selector and preview behavior. Windows portable build smoke covers drawing and navigation. Physical selector messages and device DSP remain unverified.

### Transport, track controls and native playback effects

Moved app commands into a Windows menu, added a dedicated transport with nearest-bar, start and end navigation, and moved sliders, mute, solo, color and removal into track lanes. Added typed track creation and reversible removal. Native stereo track processing runs the initial effect stages with live updates and peak metering. The MIDI mapping target includes the track and device identity. Generated fixtures check live edits and bypass, isolated track processing at 44.1 kHz, priority Stop behavior, stable mapping targets and reversible track removal. Physical testing remains deferred.

### Arrangement mixer reveal and track colors

Added a sliding mixer panel and traveling arrow rail over the fixed timeline. Colors fill track headers and clips directly, with lightly tinted lanes. The overlay exposes channel settings, EQ, FX, shared I/O settings, compressor attenuation, pan and precise fader entry, with routing and automation slots visible for future work. Generated fixture coverage checks colors, attenuation and persistence. The packaged smoke test opens and closes the mixer and checks timeline geometry and scroll position.

### Creative workflow handoff review

Reviewed the consolidated handoff and revision ledger against the blueprint, backlog, decisions and running prototype. The [roadmap review](CREATIVE_WORKFLOW_ROADMAP_REVIEW.md) records existing evidence, shared foundations, superseded proposals and the first production translation slice. Broader handoff implementation remains separate from mixer release work.

### Windows playback and WAV export parity

Added offline rendering through the native playback graph for Windows Arrangement. Generated bridge checks compare the stereo PCM16 result with differently sized playback blocks, exercise bypass and solo/pan, confirm original source bytes and check clipping and exclusive output creation. Native recording and transport regressions passed locally. Device and physical hardware validation remain deferred.

### Creative Dock visual scaffold

Added a detachable Creative Dock, Project/Playground context switching, Arrangement item previews, temporary pins and clipboard history, instrument layouts, step sketching, A/B and capture layouts, Notes with an energy-map preview, and search over existing menu commands. The packaged smoke includes the dock, context isolation and reattachment. Added the standing development handoff rule to AGENTS.md.

### Creative Dock expandable toolbelt

Replaced the dock's tabbed navigation with a single scrollable stack of independently expandable cards. The visual reference was the shared design conversation's dark toolbelt with compact section summaries and trailing chevrons. Open sections, scroll position and tool state survive moving the dock between windows. The local GUI smoke verified independent expansion, scrolling and Project/Playground state through detach and reattach. Compare remains a layout preview for the upcoming saved-EQ workflow.

### Saved EQ audition and alternatives

Connected Library's high-shelf EQ preview to Compare with a destination selector. Generated native tests cover cursor continuity during A/B, original export isolation during B, settings and provenance after reopening, and source-track preservation. The GUI smoke stages an EQ, switches context, retains the candidate, saves and reopens the alternative. Physical listening remains unverified.

### Stereo WAV import and separate playback output

Expanded Windows WAV import with common PCM and float formats, 48 kHz placement conversion, stereo-preserving playback and export, and original-file provenance. Split Audio Settings into recording input and playback output with independent sample rates and buffers. Generated tests cover stereo routing, float validation, original bytes, legacy preferences, an NVIDIA-style output-only endpoint and saved split settings. The 30-second arrangement limit and physical validation constraints still apply.

### Playground step transfer

Turned the Creative Dock Playground sketch into an isolated, editable 16-step draft with Sample, Notes and Chord rows. An explicit transfer writes a format-0 MIDI source at the playhead to a selected MIDI track, focuses that track in Arrangement and preserves the generated step positions and tempo as region origin metadata. The existing project remains unchanged until transfer. Generated persistence coverage passed for byte-exact MIDI media, prior-workspace isolation and reopen. The Windows package smoke now exercises the transfer flow. The default note layout is provisional, and MIDI instrument playback, durable Playground sessions, pads and presets remain open. No physical hardware validation is required for this increment.

### Device-free internal arrangement mix capture

Added an `Internal arrangement mix` action to the Project Creative Dock and Capture menu. It renders a pinned saved arrangement through the existing offline graph without opening a device, preserves the exact generated stereo WAV in a dedicated content-addressed namespace, and places normalized stereo media on a new muted `Internal Mix N` track in a child workspace. Generated integration coverage verifies empty-workspace rejection, source-snapshot isolation, exact original bytes, stereo media, frame-count provenance and malformed provenance rejection. Existing device, mapping and Notes suites remain green; the Windows workflow now runs the capture check and exercises the packaged-app path. This is an offline saved-arrangement render only. Live internal taps, loopback and retrospective capture remain scoped separately; no physical testing is required.

### Unified Record From and development controls

Consolidated Arrangement capture navigation behind one source-first Record From chooser while preserving the existing interface, microphone, computer-output and internal-mix implementations. Added a deterministic dispatch check. Added `PRODUCT_ROADMAP.md` and `DEVELOPMENT_BATCHES.md` as mandatory pre-batch context and end-of-batch handoff controls; they distinguish established direction from deferred proposals and record exact verification and remaining Windows work.


## 2026-11-28 — Canonical owner revision queue and structured batch handoff

- Inspected the live `design/flagship-devices` branch, PR stack and current source. Confirmed that `DEVELOPMENT_BATCHES.md` and `PRODUCT_ROADMAP.md` already existed, but the ledger did not yet carry the latest owner-requested UI queue or a complete commit/PR/verification handoff schema. This batch extends the existing system rather than creating a duplicate log.
- Added the current handoff, evidence-based completed/partial/pending status, append-only batch template and next-batch instruction to [Development batch ledger](DEVELOPMENT_BATCHES.md). Strengthened [AGENTS.md](../AGENTS.md) so Codex must read the live handoff and record every batch, including blocked or documentation-only work.
- Added MP-040–MP-044 to [Backlog](BACKLOG.md) and A60–A64 to [Acceptance](ACCEPTANCE.md): transport position/state, named MIDI mapping presets, mixer pivot, per-track input/recovery and isolated per-step processing. Existing transport, BPM, ruler, Notes and mixer work is recorded as complete or partial only where source inspection supports it.
- Clarified Windows desktop as the only active application target; mobile tasks MP-029 and MP-034 are deferred by owner. Existing historical mobile experiment files and history were not deleted.
- No application code changed and no automated tests were executed in this documentation/process batch. The pre-change branch commit `dc2ded76f6d3a47ad403e2f7e7895ae2cd545550` had a successful Windows recording test build workflow (run 97): native configure/compile, synthetic core/session tests, mapping/effects/capture/Notes tests and packaged-app smoke. That CI observation predates this documentation batch and is not a claim of interactive Windows runtime or physical hardware verification.
- PR #1–#4 were open when inspected; no PR was merged and no branch, updater target or repository setting was changed. Next recommended implementation is MP-040, followed by MP-041.
