# Architecture

## Established requirements

| Area | Required behavior |
| --- | --- |
| Preservation | An edit leaves the original media and earlier creative states available. Derived material retains a traceable relationship to its inputs. |
| Reuse | Assets have identity independent of projects and sessions. Reuse in a new context preserves access to the original asset and its history. |
| History | Alternate creative paths can diverge from earlier states. Relationships between sounds, sessions, and projects remain queryable. |
| Storage | Core workflows run offline against local storage. Storage and identity design must leave room for later synchronization. |
| Platforms | Support Windows on desktop. Evaluate mobile separately. Define and verify the initial device and OS matrix during discovery. |
| Modularity | Keep domain and persistence concerns separable from platform UI and from future recording, DSP, synthesis, sampling, and DAW adapters. |
| Verification | Automate coverage of preservation, reuse, and branching. Exercise persistence against restart and interrupted writes once a storage prototype exists. |

## Proposed module boundaries

Use an asset catalog for identity and discovery, a media store for original and derived bytes, and a history component for revisions and relationships. A workspace layer would coordinate sessions and projects through these boundaries. Platform interfaces and future audio or synchronization adapters would use the same domain contracts without owning creative history.

For the first vertical slice, test importing an original, creating a derivative, branching from an earlier state, and referencing an existing asset from a second project. Reopen the workspace offline and check that both paths and the original remain accessible.

## Open technical decisions

| Decision | Candidates or evaluation criteria |
| --- | --- |
| Identity and relationships | Compare generated IDs and content-derived identifiers for asset identity, deduplication, references, and provenance. Compare graph-shaped records and simpler typed relationships. |
| Persistence | Compare structured workspace files and embedded databases with separate media storage. Test atomicity, recovery, migration, portability, and backup and restore. |
| Revision and branch semantics | Compare immutable snapshots, operation logs, and hybrids. Define branch heads, reference pinning, and retention before selecting a representation. |
| Platform stack | Compare shared-core and platform-specific approaches using packaging, mobile file access, audio latency, accessibility, and automated test support. Language and framework choices remain open. |
| Future sync | Explore identifiers, change tracking, conflict handling, and portable media references. Keep sync infrastructure outside the initial slice. |
| Audio and interchange | Evaluate timing, formats, device access, plugin boundaries, and DAW exchange against concrete workflows when those modules enter scope. |

Record outcomes in [Decisions](DECISIONS.md) and track investigation in the [Backlog](BACKLOG.md).

## Discovery evidence

[Creative workflows](CREATIVE_WORKFLOWS.md), [platform matrix](PLATFORMS.md), and [acceptance scenarios](ACCEPTANCE.md) refine requirements. The [creative graph spike](../experiments/creative-graph/README.md) exercises separate asset identities, revision DAG relationships, pinned placements and branch heads. This is an in-memory experiment, not a production persistence or runtime selection. Multiple-parent derivations are important for blending sounds and patch layers; retain inputs and rendered outputs when reproducibility is uncertain.

## DAW-first correction (supersedes storage-first sequencing)

The primary workspace is an audio workstation. Proposed boundaries: transport/timeline and session model, real-time audio graph and device hosting, native instruments/effects, editing and arrangement UI, media/vault browser, snapshot/footstep persistence and restoration, and adapters for platform audio and interchange. Domain identity and archived snapshots link DAW operations to reusable assets. Keep real-time scheduling separate from persistence and UI; use safe non-real-time handoff for state capture. Device contracts must define source types, parameters, state capture, and compatible Open with destinations. Track routing, automation and device state are part of project context, not just asset metadata. See [DAW context](DAW_CONTEXT.md) for manifest requirements and honest degradation on missing dependencies. The first vertical slice is now an integrated playback/editor + sampler + context restore, rather than a standalone catalog. Existing in-memory graph evidence remains valid for the provenance subsystem only. Stack, durable storage, audio engine and plugin SDK choices remain open.

## Product system consolidation

[System blueprint v0.1](SYSTEM_BLUEPRINT.md) defines eight conceptual responsibilities and shared candidate contracts. It does not select a language, database, framework, scheduler or final module layout. Earlier DAW-first vertical slice remains the first integrated implementation target. Logic-style actions, Koala-inspired capture, FL-inspired sequencing, musical operators and deferred assistive AI are owner preferences.

## v0.2: Context and interaction boundaries

See [integrated workflows](INTEGRATED_WORKFLOWS.md). Distinguish activity session, composition project, world and resumable room; none exclusively owns source media. Separate musical snapshots from UI workspace configuration. Shared typed commands and capture/transform operations support desktop, mobile, hardware and accessible alternatives. Collections and trays use references; generated views are queries. No production schema, audio engine or stack chosen; recovered features must influence interface contracts without blocking initial MP-006 slice.

## Audio device gate

Owner prioritizes drivers. See [audio device gate](AUDIO_DEVICE_GATE.md) for platform adapters, callback constraints, channel mapping and failure behavior. [Device diagnostic](../experiments/device-diagnostic/README.md) separates native backend from bounded test core. Actual driver proof and production stack remain open.

## Shared musical input boundary

Owner requires computer-keyboard MIDI. [Musical typing experiment](../experiments/musical-typing/README.md) separates keyboard adapter from instrument note events. Candidate common input stream for typing, MIDI, sequencer and touch; retain raw timing and source/destination, queue safely, release held notes on context changes. Existing command registry requires integration refinement so unconsumed shortcut keys remain usable in typing mode. No live event bridge yet.

## Musical event scheduling experiment

[Musical events](../experiments/musical-events/README.md) connects keyboard input, captured raw events and independent editable notes, step-grid conversion and a fixed-capacity sample voice scheduler. Candidate integer musical clock (960 PPQ) converts to absolute sample frames; preserve accepted raw events and separately generated assisted notes. Grid and eventual piano roll share underlying notes; kit/device reference is independent. No persistent schema, source-rate or tempo-map contract adopted; no realtime integration.

## Phrase persistence experiment

[Phrase document](../experiments/phrase-document/README.md) tests a versioned, bounded exchange record with separate identity/revision and optional instrument binding, phrase span, raw events and edited notes. Native reader/writer and sample render round trip tested. Candidate only: no permanent schema, kit resolution or durable transaction; original capture-stop timestamp must be independent of edited phrase length before adoption.

## Integrated offline session application

[Integrated session](../experiments/integrated-session/README.md) tests a replaceable Python orchestration/content-addressed storage boundary and C++ worker combining audio arrangement and scheduled sampled notes. Import pins source clip and origin snapshot; phrase and session revisions remain immutable. CLI is an offline integration path, not a production stack or real-time process boundary. Future UI should invoke shared typed actions and prepared engine state without subprocess or file I/O on audio thread.

## Desktop arrangement integration

[Track workspace experiment](../experiments/arrangement-ui/README.md) adds separate immutable workspace snapshots over arrangement snapshots, track membership and mixer settings. Native offline renderer consumes derived gains; no UI dependency in engine. Tkinter is a temporary interface for validating workflows, not a production stack commitment. Live audio, responsive data handoff and durable session heads remain open.

## Session playback/capture boundary

[Session I/O](../experiments/session-io/README.md) demonstrates a prepared device-independent engine, bounded SPSC command handoff, explicitly started input capture separate from playback, latched fault behavior and post-quiescence take handoff. Off-callback persistence experiment stores exact float WAV and separate PCM16 derivative plus independent take metadata. This is not a final production schema or real-time implementation guarantee; device notification, command/status integration, timeline alignment and durable streaming are open.

## Prepared workspace bridge and take placement

[Session I/O bridge](../experiments/session-io/README.md#prepared-workspace-and-take-placement-increment) tests a temporary C ABI with a serialized Python harness, replacing per-transport subprocess rendering for generated test blocks only. Preparation resolves pinned workspace and effective mixer off callback and copies into the native Core. A finalized take records creation workspace digest; clip placement retains take digest independently of deduplicated PCM16 media; origin resolution verifies take and workspace dependencies. Earlier workspaces remain immutable. This is not the final schema/ABI or a real-time callback path; concurrent lifecycle/status, priority stop, complete dependency validation and durable capture remain open.

## Priority transport control and published status

[Controlled wrapper](../experiments/session-io/README.md#priority-transport-and-concurrent-status-increment) separates priority Stop from ordinary bounded requests, publishes generation-checked atomics for consistent readout and provides an explicit post-quiescence disconnect transition. Adopt as an experimental adapter contract only; one producer/one processing owner, bounded retries, copy/destroy require quiescence. Stop is observed at block boundaries, not guaranteed physical mute timing. Device callback ownership, status polling UI, streaming capture and native integration remain open.

## Simulated editor transport

The [arrangement workflow editor](../experiments/arrangement-ui/README.md#simulated-native-transport) optionally uses the prepared-workspace bridge. A Tk timer owns simulated processing and reads the native status after each block. Workspace changes cancel pending ticks before releasing the native handle. Timer processing and workspace preparation occur on the editor thread. The future device adapter owns callback scheduling and lifecycle.

## Native session output

The optional JUCE output adapter opens the explicitly named API and device, validates the negotiated stereo configuration and owns callback processing. The UI remains the sole command producer, polls published status and closes the device before releasing the prepared session. Callback faults latch and mute output. The next UI poll quiesces the device and marks the session disconnected. Reopening requires a fresh prepared session. See the [editor run instructions](../experiments/arrangement-ui/README.md#native-output-adapter).

## Disk-backed mono takes

The callback writes the preallocated take buffer and publishes the captured frame count. A recorder thread reads only samples below that published count, which the callback never rewrites. Journal writes and synchronization stay outside the callback. Recovery promotes the complete, checksummed prefix to the existing immutable take store with a pinned workspace and a separate PCM16 placement derivative. The first duplex adapter selects one physical input from the same explicitly named output device. See [session I/O](../experiments/session-io/README.md#disk-backed-recording-and-recovery).

## Track-device workspace

A track snapshot can contain an ordered device chain. Each instance has its own stable ID, device type, state version, bypass and typed parameter values. A track from an earlier snapshot with no device field reads as an empty chain. Device edits create new workspace revisions and do not alter source media. IDs survive reorder and parameter changes, so a future control binding can address the same instance after reopening.

The Devices workspace renders the selected track's clip sum through its ordered chain for a pre-fader mono comparison. Processing functions are independent of the editor and shared with the earlier Effects test. The preview pins its workspace revision before rendering. Playback and the arrangement export use the existing mixer until a unified processing graph is integrated. The next graph increment can implement these same instance and parameter contracts in the native callback.

### Arrangement timeline and panel parameter catalog

A workspace snapshot can carry optional track colors, project tempo and MIDI regions. Legacy snapshots open with palette-derived colors, a 120 BPM ruler and no MIDI regions. Both ruler views use the same 48 kHz timeline positions. The Beats grid projects a constant tempo in 4/4. MIDI regions retain content-addressed Standard MIDI File originals and display their source-tempo duration. They are independent of the audio render graph until instrument scheduling is integrated.

The device catalog groups versioned parameter definitions by front-panel family. Model 12 input gain, high-shelf EQ and compressor reference the existing software preview algorithms. Other panel parameter entries retain typed settings independently of a DSP implementation. The KeyLab entries are destinations for instrument control. Hardware audio processing remains a separate signal path.

### Live track effects and reversible track removal

The prepared session retains per-clip channel gains and routes clips to bounded stereo track buffers. Each track sums its audio before applying the versioned Gain, High-shelf EQ and Compressor stages in chain order. Mute, solo, volume and pan apply after the chain. The audio callback reads validated settings through bounded commands and publishes peak pairs without allocating or accessing storage. An accepted parameter or bypass edit leaves the prepared playback position intact. Structural edits prepare a new playback snapshot on the next start. The offline mix export inherits the existing mixer and still requires graph integration.

Track type defaults to Audio for legacy snapshots. An empty arrangement is valid. Removing a track omits its audio and MIDI placements from the new workspace while preserving earlier snapshots and source bytes. Learned effect targets use stable track and device IDs.

### Arrangement mixer overlay

The Windows mixer is a clipped sibling of the timeline. Its right edge and control rail animate together without repacking or scrolling the timeline. Track colors accept RGB hex values and remain optional in old snapshots. The exact fill is shared by headers and clips. The lane blends that color with the neutral background. The mixer converts hundredth-decibel attenuation to the existing linear fader setting. The callback reports maximum compressor attenuation per track over the current block, independently of EQ and gain.

### Windows playback and export graph

Arrangement export opens a separate native prepared session from the saved workspace revision and processes it offline at the 48 kHz timeline rate. The device callback keeps its peak clamp. The offline adapter receives the same graph output before that clamp to count clipped PCM16 channel samples accurately. Export does not access the active device or playback position.

### Device-free internal arrangement capture

The initial internal capture action pins the current saved workspace and renders it through that same offline graph without opening any input or output device. It stores the exact generated stereo WAV in a separate `internal-captures` namespace, then creates a child workspace with a new muted `Internal Mix N` audio track whose normalized stereo media and `internal_capture` provenance record the source workspace, generated-file digest and frame count. The muted destination prevents doubled playback, and neither the source workspace nor its original media is changed. This is a saved-arrangement render rather than a live loopback, monitor capture or retrospective buffer; those source types need their own bounded capture contracts.

### Common Record From entry

Arrangement capture begins with an explicit source choice: interface input, Windows microphone, computer-output loopback or the device-free internal arrangement mix. The chooser dispatches to the established source implementation rather than copying device logic. This is the UI boundary for a future typed capture request; destination, duration, source-specific configuration and persistence remain owned by the existing implementations until that shared request contract is adopted.

### Creative Dock layout experiment

A single desktop controller owns the Creative Dock's temporary view state. One scrollable stack exposes independently expandable tool sections. Docking and detaching rebuild its widgets from that controller, which retains expansion state and the scroll position. Project Library reads the active arrangement and device settings. The Playground sketch has separate in-memory steps and no project recording actions. The command palette searches the same action table used by the Windows menus.

### Playground pattern transfer

The Playground step draft remains owned by the dock controller until the user transfers it. Transfer serializes a bounded 16-step layout into an immutable format-0 MIDI source, then creates a normal project MIDI region through the existing workspace action. The region may carry a validated `playground-step-sketch` origin with the source tempo and selected row and step positions. This lets an earlier project revision remain unchanged while the resulting region can reopen independently. The draft is still temporary and does not yet survive application restart. MIDI event playback, pattern editing after transfer and reusable kits remain separate work.

### Transient EQ audition

A staged high-shelf copy pins the current saved workspace, source device and destination track. The controller allocates an independent device ID and reserves the next available slot on the destination. Compare applies or bypasses that slot in the prepared session through the existing block-boundary effect command. Only the explicit Save operation writes an alternative revision and its provenance. The audio export graph always prepares from the committed key. Changing versions or editing the arrangement ends B so a candidate cannot follow an incompatible graph.

### Imported audio channels and independent audio routes

Windows WAV import retains original bytes and stores each normalized 48 kHz PCM16 channel as an immutable media blob. A stereo clip takes one lane placement and emits separate left-only and right-only placements to the native mixer. Mono clips retain their existing behavior. The recording interface and playback endpoint have independent saved driver formats. Legacy single-endpoint settings load into both fields. Capture retains the existing input-1 bridge, and playback opens the selected output separately.
