# Backlog

Keep IDs stable. Update status as work progresses and link relevant experiments, decisions, and pull requests. A task is ready when its dependencies permit work to start.

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-001 | Specified; review pending | Specify the first creative workflows and domain vocabulary. | None | Examples cover original import, derivative provenance, alternate history, cross-project reuse, and offline reopen. |
| MP-002 | Windows desktop scope active; mobile deferred by owner | Define and maintain the Windows desktop device/OS evaluation matrix. | None | Windows device/API/driver baselines, packaging, audio constraints, and supported test environments are documented; mobile research remains historical. |
| MP-003 | Specified; review pending | Design platform-neutral acceptance scenarios and generated fixture requirements. | None | Scenarios specify expected original bytes, stable references, branch isolation, and recovery outcomes independently of a test runner. |
| MP-004 | In progress | Compare identity, persistence, and history designs in isolated experiments. | MP-001, MP-003 | Results cover restart, interrupted writes, reference integrity, and backup portability, with a decision proposal linked. |
| MP-005 | Documentary comparison underway | Compare implementation stacks and select a test harness and CI baseline. | MP-001, MP-002 | A recorded proposal compares viable candidates against the platform and workflow criteria. |
| MP-006 | Planned | Build and verify the integrated DAW vertical slice. | MP-004, MP-005, MP-007, MP-008, MP-009 | Actual playback and sampler reuse, pinned origin restoration, offline restart and recovery are demonstrated. |
| MP-007 | Experiment underway | Prototype transport, audio graph, simple track/clip playback and gain with generated WAV. | MP-001, MP-002 | Audible or offline-rendered output verified; real-time boundaries and device test limitations documented. |
| MP-008 | Experiment underway | Prototype versioned project snapshots and origin links with dependency closure and fallback. | MP-001, MP-003 | Old context resolves after later changes; missing media/device reported, fork isolates current state. |
| MP-009 | Experiment underway | Design typed Open with adapters and test sampler input reuse. | MP-001, MP-003 | Raw vs processed source distinguished; new device has pinned input and independent state. |
| MP-010 | Planned | Native recording, sequencing, pads and granular device expansion. | MP-006 | End-to-end production workflows preserve origin and editable parameters. |
| MP-011 | Planned | Mixer, automation, routing, plugin state capture and restoration tests. | MP-006 | Versioned graph restores supported state, missing dependencies shown with render fallback. |
| MP-012 | Ready for design | Footstep journal, autosave, portable archive and independent backup policies. | MP-003 | Crash recovery, creative history and independent backup distinguished; retention and real-time safety tested before adoption. |

## Owner-requested Windows arrangement revisions (2026-11-28)

These stable IDs track the latest UI and workflow revisions discussed with the owner. The status reflects inspection of the current `design/flagship-devices` branch, not assumptions from chat history. Implement one cohesive item at a time, in the order below.

| ID | Priority | Status | Task | Done when |
| --- | --- | --- | --- | --- |
| MP-040 | Low effort / Tier 1 | Planned; next recommended | Make transport position and state explicit. | A persistent readout shows bar, beat and subdivision (with the active subdivision resolution); updates during playback and scrubbing; holds on pause; resets on Stop; and distinguishes Paused from Stopped. |
| MP-041 | Low effort / Tier 1 | Planned | Add named user MIDI-mapping presets alongside existing hardware profiles. | Users can save, rename, duplicate, select and safely remove mapping sets; mappings persist across restart; existing factory device profiles and legacy `midi-mappings.json` data remain usable. |
| MP-042 | Moderate / Tier 2 | Partially implemented; layout requirement open | Redesign mixer expansion as a horizontal pivot/reveal. | Expanding the mixer does not increase channel height or cover the original track strip; the original strip and Volume, Pan, Mute, Solo and Color controls remain visible and move right as new controls appear to their left. |
| MP-043 | Moderate-high / Tier 2 | Planned | Add independent per-track recording input selection and guided recovery. | Each audio track can select a reported mono input or supported stereo pair; missing, disconnected and permission-denied states are distinguished; no silent fallback occurs; legacy global input preferences remain compatible. Verify the actual Model 12 channel map on Windows hardware before claiming support. |
| MP-044 | High effort / Tier 3 | Planned | Add sequencer per-step parameter locks and isolated per-step effects. | Steps can store validated parameter values and event-level effect settings without mutating the source pattern; processing is isolated per event/voice before track mixing, so overlapping notes are not accidentally changed by shared track-global EQ. |

Implementation notes:

- MP-040 is deliberately first: the current transport already has the agreed control order, a Play/Pause button, Stop-to-zero behavior, inline BPM editing and selectable Bars/Beats/Half beats/Quarter beats ruler resolution. The remaining gap is the explicit musical-position/subdivision display and an unambiguous Paused state.
- MP-041 builds on the existing static hardware-profile selector and persistent MIDI binding file; do not replace the current profile definitions or invalidate existing mappings.
- MP-042 is not complete merely because Mute/Solo/Color buttons were added inside the revealed mixer. The current overlay still covers the arrangement area; implement the requested pivot while preserving the original track controls.
- MP-043 must not bind DAW track number to interface input number. The current recording input is global; Record From is a source chooser, not per-track routing.
- MP-044 must distinguish true per-event processing from track automation. A shared EQ change can affect overlapping notes and tails; do not describe that as isolated per-step FX.

## Discovery evidence

- MP-001: [Creative workflows and vocabulary](CREATIVE_WORKFLOWS.md).
- MP-002: [Platform evaluation matrix](PLATFORMS.md); OS candidates are provisional, device tests outstanding.
- MP-003: [Acceptance scenarios](ACCEPTANCE.md).
- MP-004: [Creative graph experiment](../experiments/creative-graph/README.md) — in-memory catalog semantics and snapshot round trip only; durable byte store, crash recovery, concurrent writes and portability remain untested.
- MP-005: compare UI/core/audio architecture candidates with the same fixtures; select CI and test harness only after evidence.

- DAW-first direction: [DAW context](DAW_CONTEXT.md). MP-007–009 and MP-012 are independent candidate workstreams; do not postpone audio until the entire vault is built.

## Flagship device workstreams

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-013 | Ready for design | Define common versioned device-state contract and mode switch/lock semantics | MP-008, MP-009 | Independent settings, source pins, automation target validation and restoration are tested in a reversible experiment. |
| MP-014 | Ready for experiments | Prototype native DSP primitives and reference renders | MP-007 | Numerical, stability, CPU and latency tests distinguish experiment from production quality. |
| MP-015 | Planned | Prototype adaptable layered flagship synth and sampler | MP-013, MP-014 | Actual sound, mode switching, layer isolation, source reuse and state reopen verified. |
| MP-016 | Ready for design | Specify preset, drum-kit and rack revision/dependency semantics | MP-008, MP-013 | Pinned kit/preset history and missing dependencies tested. |
| MP-017 | Planned | Prototype adaptive EQ and dynamics processor modes | MP-013, MP-014 | Independent band/layout/detector/phase choices evaluated; response and latency tested. |

See [flagship devices](FLAGSHIP_DEVICES.md). Independent design and reversible DSP experiments can proceed concurrently with the first DAW slice.

## Signal decomposition

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-018 | Experiment underway | Compare crossover banks and independent band ports | MP-014 | Unity reconstruction, isolation, phase, latency, stereo, streaming, and transition behavior tested. Offline FIR evidence in [experiment](../experiments/band-split/README.md). |
| MP-019 | Ready for design | Band-specific processing and sample/synth routing | MP-009, MP-013, MP-018 | Band render and live reference preserve source, processing, alignment and archived context; per-band compression and sampler reuse demonstrated. |

## Consolidated system workstreams (proposed, blueprint v0.1)

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-020 | Specified; review pending | Consolidate product systems, requirement authority and dependency map | MP-001, MP-002 | Blueprint links current specifications and realistic workflows; conflicting earlier proposals reconciled; review recorded. |
| MP-021 | Experiment underway | Stable action registry, context-aware Logic-style shortcuts, mapping conflicts | MP-020 | Same action dispatches from menu/keyboard/hardware adapter; text-entry focus and conflicts tested; no unintended mutation. |
| MP-022 | Planned | Loop recording, comping and retrospective capture | MP-007, MP-008, MP-012 | Captured raw takes and original timing retained; selected comp and bounded retrospective capture recoverable. |
| MP-023 | Initial experiment underway | Pattern sequencer, pad sampler and event operators | MP-010, MP-013 | Grid and piano roll reflect compatible events; capture/resample, pattern/kit independence and raw/transformed event replay verified. |
| MP-024 | Quantization experiment underway | Reversible harmony, timing, pitch and groove assistance | MP-023, MP-014 | Raw versus assisted events/audio accessible; optional scope, manual overrides, latency and limitations tested. |
| MP-025 | Ready for design | Library usage index, project/global WIP trays and world palettes | MP-004, MP-008, MP-020 | Exact uses, derivatives and historical references distinguished; tray removal preserves assets; palette changes don't alter pinned placements. |
| MP-026 | Planned | Listening, analysis and creative journal | MP-007, MP-008, MP-012 | Aligned pre/post measurements, pinned listening notes, explicit commentary capture and context reopen verified. |
| MP-027 | Planned | Native vocoder and studio hardware profiles | MP-013, MP-014, MP-018, MP-021 | Carrier/modulator routing and actual DSP tested; Model 12, KeyLab and MiniNova physically verified; P-6 conditional. |
| MP-028 | Initial application experiment underway | Playground and independent creative workshop | MP-009, MP-015, MP-025 | Projectless exercise uses actual devices, retains original and editable result, and transfers to tray/project. |
| MP-029 | Deferred by owner; outside current scope | Reduced mobile companion and conflict-safe exchange | MP-002, MP-004, MP-008, MP-025 | Revisit only if the owner explicitly reopens mobile scope. |
| MP-030 | Ready for discovery | External workflow audit and realistic scenario walk-through | MP-020 | Evidence-backed gaps and owner preferences recorded without treating candidates as commitments. |

See [system blueprint](SYSTEM_BLUEPRINT.md). IDs MP-001–019 remain unchanged. No new task is marked implemented.

## Recovered concepts and integrated workflows (v0.2)

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-031 | Initial application experiment underway | Minimal session capture and hands-free actions | MP-021, MP-022 | Projectless captures survive reopen with session context; mapped input controls verified, failure visible. |
| MP-032 | Planned | Focused audio splicer and compatible extraction routes | MP-009, MP-014, MP-019 | Region/band extracts pin source and selection; approximate separation explicitly distinguished; originals unchanged. |
| MP-033 | Planned | Contextual creative drift and constrained variation | MP-013, MP-028 | Preview and branch compatible recipe; locked state preserved; output replayable or captured. |
| MP-034 | Deferred by owner; outside current scope | Expressive touch instrument and mobile precision navigation | MP-023, MP-029 | Revisit only if the owner explicitly reopens mobile scope. |
| MP-035 | Ready for design | Custom collections, generated views and tray archive | MP-025 | Multiple memberships without duplicated media; saved queries and curated refs distinct; clear/archive doesn't delete originals. |
| MP-036 | Ready for design | Resume creative room with pinned context and references | MP-008, MP-025, MP-026 | Restore supported context and tools, report missing dependencies, fork without overwriting current work. |
| MP-037 | Planned | First-principles musicianship and engineering learning | MP-028, MP-026 | Distinct learning paths, real-device exercises, optional guidance, saved results and subjective/technical assessment distinction. |

[Integrated workflows](INTEGRATED_WORKFLOWS.md) W01–W08 are design walkthroughs. MP-030 remains open for independent research and gap analysis. Owner approved recovered concepts; precise UI and feasibility remain provisional. All tasks remain unimplemented unless existing evidence explicitly covers a subset.

- MP-021: [command registry experiment](../experiments/command-registry/README.md) passed six synthetic dispatch check groups; OS, device, real commands, persistence and undo remain untested.

- MP-023/028: the Creative Dock now has a project-isolated 16-step Playground draft that creates a self-contained MIDI source only through an explicit transfer to a MIDI track. The transferred region retains its Playground step positions and source tempo. Generated persistence coverage verifies original workspace isolation, exact MIDI bytes and reopening. Instrument playback, durable Playground sessions, pads and project presets remain open.

- MP-004/007/008/009/031: [offline session slice](../experiments/session-slice/README.md), eight real-file Linux unittest cases passed; exact committed code verified by blob hashes. Mono PCM16 offline render, digest store, projectless snapshot, raw sampler and fork. No real-time playback, recording, process restart, crash durability, hardware or full schema validation. MP-006 remains planned; MP-021 actual action integration and MP-005 stack comparison outstanding.

- MP-005: [stack evaluation](STACK_EVALUATION.md) compares JUCE, Tracktion Engine, iPlug2 and Web Audio; documentary only; native stack and licence undecided. MP-004/007/008/009/021: session slice extension tested 15/15 Linux unittest cases including 7 new. Separate-process reopen, injected rename error, offline transport/action IDs, pinned mix and note-number rate-change sampling. Existing JS registry is not bridged to actual hardware or native callbacks. No full crash durability, recording or native builds.

## Driver-first validation

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-038 | Native compile passed; physical testing deferred | Audio-device diagnostic and Model 12 driver proof | MP-005, MP-007 | Physical Windows ASIO enumeration, duplex channel mapping, latency and interruption tests documented. |

MP-038 is an early gate for physical MP-006 acceptance; offline work can continue. See [audio device gate](AUDIO_DEVICE_GATE.md).

- MP-038: [Device diagnostic increment](../experiments/device-diagnostic/README.md): native source and CMake recipe committed; seven synthetic groups passed (Release and UBSan), actual PortAudio host scan found ALSA/OSS but zero devices. JUCE native build blocked by unavailable dependency/network. Physical device gate remains open.

- MP-007/009/021/031: [native session block renderer](../experiments/native-session/README.md) passed ten synthetic groups in optimized and UBSan Linux C++ builds and Release CTest. Block mix, loops, transport action IDs, sampler reuse; no physical audio or concurrent callback. MP-038 physical testing deferred at owner request; native compile succeeded earlier, macOS packaging verified, Windows package pending at observation. Continue independent implementation.

## Musical typing

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-039 | Deferred by owner; experiment retained | Computer-keyboard MIDI and shared musical input | MP-021, MP-023 | GUI keyboard routing and customizable mapping, note release/focus/panic, chords, velocity/octave, recorded raw events and instrument playback tested; hardware and touch use compatible event contract. |

Eight new check groups in [musical typing](../experiments/musical-typing/README.md); no physical device or OS keyboard test. MP-038 hardware gate remains deferred.

- MP-023/024/039: [Musical events experiment](../experiments/musical-events/README.md) passed 13 Linux C++ check groups: simulated keyboard capture, raw and quantized phrase, common step-grid adapter, sample-offset polyphonic render and independent sample choices. Initial implementation evidence; GUI, timing handoff, durable identity, kit mapping, tempo maps, loop scheduler and hardware remain open.

- MP-004/008/023/024/039: [phrase document experiment](../experiments/phrase-document/README.md) eight new Linux C++ groups passed; raw vs edited notes, fixed-tempo span, independent instrument and revision tokens, real separate-process reopen and render equivalence. All 13 preceding musical-events checks independently rerun. Production storage, original capture-stop timestamp independent of edited span, kit resolution and atomic saves remain open.

- MP-006 partial integration: [integrated offline session](../experiments/integrated-session/README.md) joins existing C++ session/typing/events/phrase/sampler and Python SHA-256 Store through a single CLI. Five real-file/separate-process scenarios passed across invocations. Live playback, recording, GUI, native command bridge, full project schema, hardware and dependency closure remain open.

- Owner deferral: MP-039 computer-keyboard MIDI integration paused; retain existing source and requirements for later consideration. MP-038 physical tests remain deferred. Continue audio-only work independently. [Audio arrangement](../experiments/audio-arrangement/README.md): eight new offline integration tests passed, using immutable source-backed clip edits and native stereo render. MP-006 still partial; UI, live audio, recording, track/bus structure and production storage remain open.

- MP-006/007/008/011/031: [desktop arrangement editor](../experiments/arrangement-ui/README.md) adds track workspace snapshots, mixer controls, measured waveform and clip editing UI, history navigation and native offline export. Six Linux tests passed including real Tk window under Xvfb. Not live playback/recording or full production GUI. Session browser, responsive editing, native builds and device tests remain open. MP-039/038 remain deferred.

- MP-006/007/008/011/031: workflow editor increment in [arrangement UI](../experiments/arrangement-ui/README.md): four new passing Linux workflow tests and six earlier UI regression tests rerun. Browser discovers multiple branch tips; bounded waveform cache; horizontal drag and pinned asynchronous export. No durable head index, naming, cross-track drag, edge trim, live playback/capture or new platform verification. MP-038/039 deferred. Next prioritize playback path and explicit capture/persistence, refine UI alongside.

- MP-006/007/008/031/038: [session I/O experiment](../experiments/session-io/README.md), eight new native C++ check groups and four new persistence integration cases passed on Linux. Bounded SPSC commands, prepared mono capture and stereo render, interruption prefix, exact float original and PCM16 derivative. Still needs device adapter, thread-safe status, durable recording streaming, timeline alignment, workspace placement, live GUI and physical testing. MP-038/039 remain deferred.

- MP-006/007/008/009/031: [prepared workspace and take placement](../experiments/session-io/README.md#prepared-workspace-and-take-placement-increment) five new Linux integration cases passed optimized and UBSan. In-process native Core preparation from verified workspace and effective mixer, generated capture save, explicit provenance-preserving track placement and playback; cross-session reuse and earlier states verified. Device adapter, UI transport, priority stop/status, crash-safe streaming, native OS builds and automatic sample-aligned recording remain open. MP-038/039 deferred.

- MP-006/007/031/038: [priority stop and concurrent status](../experiments/session-io/README.md#priority-transport-and-concurrent-status-increment) five new native groups and two new bridge cases passed optimized/UBSan; five prior bridge regressions also passed. Queue-independent block-boundary Stop, discard accounting, ack, coherent atomic status, post-quiescence disconnect handling. Actual GUI/native device lifecycle, disk capture, platform CI and physical acceptance remain open; no latency or scheduling guarantee. MP-038/039 deferred.

- MP-006/007: [simulated native editor transport](../experiments/arrangement-ui/README.md#simulated-native-transport) connects Play, Stop and Seek to a pinned workspace with native status. The integrated slice remains partial. Device-backed playback, graphical smoke testing and disk-backed capture are open. MP-038/039 remain deferred.

- MP-006/007/038: [native output adapter](../experiments/arrangement-ui/README.md#native-output-adapter) adds explicit stereo output selection and native callback playback to the editor. Generated audio verifies callback and fault behavior. Physical routing, timing and Model 12 acceptance remain deferred. Capture is outside this output increment.

- MP-006/031/038: [disk-backed mono recording and recovery](../experiments/session-io/README.md#disk-backed-recording-and-recovery) now has a command-line capture/recover/place workflow. Generated audio covers native append, process exit with a torn final write, immutable take recovery and timeline playback. A real input session remains the recording acceptance gate. Editor recording controls, longer capture and multichannel recording remain open.

- MP-006/007/013/031: The Windows arrangement hub now has a playhead, transport, selectable track lanes, track colors and Time / Beats views. MIDI file placement and front-panel effect settings are in the prototype. Instrument playback, tempo conform, more DSP and native device-chain processing remain open.

- MP-006/007/013/031: Live gain, high-shelf EQ and compression, block-boundary settings, per-track peak metering and effect-instance MIDI targets are in the desktop experiment. Reversible track removal, typed track creation and lane controls are in Arrangement. Physical hardware verification, live structural edits and export parity remain open.

- MP-006/007/031: Arrangement mixer overlay, RGB track colors, precise fader entry, pan knob and compressor metering implemented. Per-track I/O routing, sends, grouping and automation remain open.

### Creative workflow handoff reconciliation

See the [creative workflow roadmap review](CREATIVE_WORKFLOW_ROADMAP_REVIEW.md) for current evidence, superseded directions, the mapping to existing items and proposed acceptance gates. MP-028 uses project presets and the dock-wide Project/Playground direction in place of a dedicated workshop.

- MP-006/007/011: Windows WAV export uses the native playback effects graph. Saved-EQ preview, transfer to a track alternative and isolated audition are the next vertical slice under MP-008/009/013/026.

- MP-021/025/026/028/035/036: The desktop experiment has a detachable Creative Dock with independently expandable sections and command search. The next functional slice is pinned EQ preview and copy to a track alternative with isolated A/B.

- MP-008/009/013/026: Library can stage a high-shelf EQ on another track. Compare auditions the candidate and can discard it or save a separately reopenable version. Drag-and-drop and comparison analysis remain open.

- MP-006/007/038: Windows Arrangement import accepts additional PCM and float WAV formats and preserves stereo. Audio Settings supports independent recording and playback endpoints. Physical monitor playback and Model 12 capture checks remain open.
