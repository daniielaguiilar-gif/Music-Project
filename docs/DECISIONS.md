# Architectural decisions

Use stable decision IDs and record status, date, context, decision, and consequences. Link supporting experiments and any decision a later entry supersedes. Proposed entries can be revised during evaluation. Preserve accepted and superseded entries as historical records.

## ADR-001 Preserve originals and independent asset identity

- **Status** Accepted as a product constraint.
- **Date** 2026-11-25.
- **Context** A creative session must preserve early material and make it reusable in new contexts.
- **Decision** Preserve originals, represent edits as derived material or new revisions, and let sessions and projects reference assets with independent identities. Preserve divergent creative paths.
- **Consequences** Acceptance coverage must verify original bytes, provenance links, earlier states, and cross-project reuse. Storage layout and identifier scheme remain open.

## ADR-002 Make the core workflow local-first

- **Status** Accepted as a product constraint.
- **Date** 2026-11-25.
- **Context** Creation and retrieval must remain available offline across the intended platforms, with synchronization added later.
- **Decision** Design core workflows around local storage and keep future synchronization separate from the ability to use a local workspace.
- **Consequences** Validate local reopen and recovery first. Database, file format, and conflict-resolution choices remain open.

## ADR-003 Separate creative identity from media identity

- **Status** Proposed; candidate validated for in-memory catalog semantics only.
- **Date** 2026-11-25.
- **Context** Identical bytes may have different artistic meanings, and blends may have several source revisions.
- **Proposal** Independent asset/revision IDs; content-derived media keys for physical deduplication; immutable revision DAG, mutable named branch heads, pinned placements by default. Keep action metadata and renderer availability explicit.
- **Evidence** [Creative graph experiment](../experiments/creative-graph/README.md) passed five check groups with synthetic blob tokens. No actual byte integrity, durability, storage or platform results yet.
- **Open** Compare embedded database and portable manifest approaches, test recovery, and decide ID generation, blob hashing, schema evolution, and backup before adopting the storage contract.

## ADR-004 DAW-first, contextual storage second

- **Status** Accepted product direction; implementation proposals remain open.
- **Date** 2026-11-25.
- **Context** Owner clarified that the application is primarily a DAW and wants Open with sampler/pad/granular synth or original project, with archived creative state and running footsteps.
- **Decision** Integrate creative provenance and restoration into production workflows. Preserve creation-time context and independent asset identity; capture sufficient project/device state for restoration and clearly expose unavailable dependencies. Reorder first slice around a working audio workflow, not an isolated vault.
- **Consequences** Existing graph experiment remains supporting evidence. Audio engine, project-state contract and compatible device adapters are now first-class workstreams. [DAW context](DAW_CONTEXT.md) defines candidate implementation contract. Snapshot cadence, retention, file format, plugin hosting and production stack remain open.

## ADR-005 Native flagship families and versioned device state

- **Status** Proposed design direction; user expressed preference for adaptable native flagships over dependence on external plug-ins.
- **Date** 2026-11-25.
- **Context** User wants alternate recording versions and their equivalents for presets and kits, and selectable synthesis and processor methods.
- **Proposal** Share interaction and device-state contracts across native families, compose compatible modes and layers, retain per-engine state, pin nested assets/presets/kit references, and make versions available across musical objects. Distinguish orthogonal EQ attributes from exclusive algorithm switches.
- **Open** DSP algorithms, supported combinations, migration, lock semantics, latency, mobile performance, and UI remain to be evaluated. See [flagship devices](FLAGSHIP_DEVICES.md).

## Arrangement ruler and initial panel effect definitions

**Accepted for the desktop experiment.** Keep frame positions canonical and project a separate fixed-tempo 4/4 ruler. Preserve imported MIDI originals and their source duration without performing a tempo conversion or requiring an instrument. Extend existing versioned device settings with hardware-inspired parameter definitions and reuse the established preview processors where available. This preserves legacy snapshots and keeps media parsing and settings persistence off the audio thread. Multi-tempo arrangements, MIDI scheduling, and native graph processing remain open.

## Live track processing increment

**Accepted for the desktop experiment.** Insert a bounded native track stage into the prepared session, with graph preparation outside the callback and validated block-boundary updates on its existing command path. Track meter readings are published independently of the transport state. Keep snapshot-based history and stable device IDs as the persistence and mapping contracts. Export parity and structural edits during playback remain open.

## Mixer overlay and track colors

**Accepted for the Windows experiment.** Use a clipped overlay to keep the timeline's geometry and viewport fixed. Store the exact RGB color in the existing optional field and derive display contrast and lane tint at draw time. Keep the fader's existing linear gain contract and convert the entered dB value at the UI boundary. The current fader range tops out at unity.

## Windows arrangement export parity

**Accepted for the Windows experiment.** Render saved arrangements through the existing prepared playback graph using a device-free instance. Keep project snapshots pinned at export start and preserve the existing exclusive output creation and clipping report. Export at the timeline rate. Device-rate playback uses the negotiated rate and is not compared sample-for-sample against a differently sampled file.

## Device-free internal arrangement capture

**Accepted for the Windows experiment.** Treat an internal arrangement mix as a new derived capture, not an in-place bounce. Pin the saved source workspace, store its exact generated WAV independently, and attach normalized stereo media to a new muted destination track in a child workspace with the source key and frame count. The action must not open a device, alter the source workspace or infer live computer/monitor output. Live internal taps, external loopback and retrospective capture remain separate proposals under MP-022 and MP-031.

## Saved EQ audition increment

**Accepted for the Windows experiment.** Compare a pinned original against a temporary high-shelf copy in an unused playback slot. Saving creates a sibling choice in the saved-version browser through the immutable revision chain and retains the original base as a visible choice. Reuse the native device command for audition and the existing prepared graph for playback and export.

## WAV import and hardware endpoint separation

**Accepted for the Windows experiment.** Normalize uncompressed mono and stereo WAV files to one or two existing media-format blobs while retaining the original WAV separately. Keep the 48 kHz timeline and existing clip and source bounds. Select the recording interface independently of the playback endpoint and preserve the legacy single-route settings on load.

## Playground step transfer

**Accepted for the Windows experiment.** Keep Playground step drafts outside saved project state until the user explicitly transfers one. Generate a bounded standard MIDI source and place it through the existing immutable MIDI-region action at the current playhead. Store its source tempo and selected steps as validated origin metadata on that region. Use the three-row, one-bar note layout as a provisional application test. Durable Playground sessions, editable project patterns, kit binding and MIDI instrument playback remain open.
