# DAW-first workflow, recontextualization and context restoration

Status: product direction clarified by owner, 2026-11-25. Implementation details below are proposals unless marked as requirements. Supersedes storage-first sequencing, not prior preservation requirements.

## Product hierarchy

1. Primary: a digital audio workstation for recording, arranging, sequencing, mixing, synthesis, sampling, and sound design.
2. Differentiator: musical material is independently reusable, with native DAW tools acting as interchangeable interpretations of it.
3. Supporting subsystem: an integrated local-first vault, provenance and archived project-state system; it serves production rather than demanding administrative work. Desktop and mobile remain targets; capability parity is not required.

The DAW must be usable as a DAW without managing a separate library or manually tagging each experiment. Capturing creative footsteps is normally implicit in production actions, with explicit named save points available.

## Open with: product contract

An asset browser, clip, instrument, or saved sound can offer compatible destinations. The list depends on actual type and dependencies; unsupported conversions are explained rather than faked.

| Destination | Behavior |
| --- | --- |
| Audio editor / arrangement | Place or edit selected raw, rendered or processed revision non-destructively. |
| Sampler | Create instrument referencing selected audio, initial pitch/root mapping and independent parameters. |
| Pads | Create pad assignment or proposed slicing map; retain selected source and slice boundaries. |
| Granular synth | Use selected audio as buffer; independent grain settings, envelope and modulation. |
| Original device / rack | Reconstruct captured instrument/effects chain and dependencies when available. |
| Original project | Locate immutable project snapshot associated with the selected creation event; open archived state without replacing latest project. |
| Other contexts | Inspect other placements, derivations, later versions and associated snapshots. |

A synth preset is not automatically a sample: opening it in an audio-only tool requires a chosen render or existing rendered revision. MIDI, patch, audio, clip and rack types should have explicit adapters and conversion provenance. Distinguish raw input, clip processing, isolated post-insert audio, and contextual mix/return output; the user chooses which is passed to a new tool. Never imply a wet stem reproduces all sidechain or return interactions in isolation.

Opening material into another tool creates a new instance referencing a pinned source; later edits do not silently change earlier instruments/projects. Preserve source, parameters and output lineage. A project context can be previewed read-only, forked to continue working, or explicitly opened as the current editable head after confirmation. Do not overwrite an existing open unsaved project. Jump to original track/clip/device and highlight the originating item when possible.

## What an archived context means

A project ID identifies the work across time. A project snapshot ID identifies an immutable complete state (or a reconstructible state whose dependency closure is verified). An origin link records project ID, snapshot ID, event ID and stable track/clip/device locator for a particular creation event. An asset may originate outside a project; do not fabricate a snapshot. Distinguish original creation, later uses, and latest project head. Keep associations many-to-many; asset identity is not project identity.

Proposed snapshot manifest:
- project name/ID, schema and engine versions, parent snapshot(s), timestamp, save/event reason, tempo map, time signatures, transport/loop markers and relevant view state;
- tracks, clips, timeline offsets, MIDI events, clip edits and warp settings, source and rendered media references, sample rate;
- instrument/device graph, stable node IDs, parameter values and opaque serialized state blobs, version/format and dependency identifiers, presets, rack layers and routing;
- automation envelopes, mixer levels/pan, sends/returns, buses, master chain, sidechain routes and enabled/bypassed/muted/soloed state;
- referenced asset revisions, media digests, external dependency references, render/preview fallback with capture point, settings and timestamp;
- restoration completeness report and data needed to navigate to originating track/clip/device.

Do not promise bit-identical reconstruction with missing/incompatible third-party plugins, nondeterministic DSP, unavailable external instruments or different hardware. Preserve plugin state and version metadata as supported; do not redistribute plugin binaries, licenses or credentials. A render can preserve what was heard at a particular capture point but does not restore editability. Report native editable restoration, partial restoration and rendered fallback separately. External DAW imports may preserve audio/MIDI and known metadata only; exact restoration is strongest for projects created within our own DAW.

## Footsteps, snapshots and backups

Footsteps are meaningful events or state boundaries: recording commit, device insertion/removal, source replacement, processing/render, explicit save, selected parameter/automation edit, branch or export. Continuous parameter gestures should be coalesced and recorded off the real-time audio thread. Avoid full copies of a project or every sample value on every change. Use candidate periodic snapshots plus an append-only journal or equivalent recoverable representation; immutable content-addressed media/state blobs may be reused. Capture a stable origin snapshot at a meaningful asset creation/commit boundary (including unsaved work); origin links must never silently retarget to latest head. Autosave cadence, event granularity, render policy and retention are open design decisions.

Crash recovery (recent unsaved work), creative history (accessible versions), and backup (independent copy protecting against disk loss) are three different services. In-app history is not sufficient backup. Candidate export bundles include manifest and dependency closure; missing dependencies must be reported. Never silently prune referenced context; user-controlled retention, storage budgets, export and backup need design. No audio-thread disk writes, database queries or blocking locks; queue non-real-time persistence safely, measure underruns.

## First integrated DAW slice

Import or record a synthetic audio clip into a track; play, stop, seek and adjust gain; save a complete project snapshot; add a basic sampler device that references the audio; play a note and render or capture output as feasible; change the project, save again; reopen the old context from the clip in the vault; fork or reuse original/processed audio without mutating old state. Test restart and missing dependency behavior. Start with native simple devices before third-party hosting. Later expand to pads, granular synthesis, recording, MIDI arrangement, automation, mixing, plugins and mobile capture/editing. Order within this slice is an engineering proposal; primary DAW intent is established.

No production framework or file format selected. See [architecture](ARCHITECTURE.md), [acceptance](ACCEPTANCE.md) and [backlog](BACKLOG.md).

## Native device family extension

Version access applies to more than audio: presets, kits, racks, MIDI/patterns and processor state are versioned musical objects. Native flagship devices should adapt to the chosen production method and preserve meaningful state across compatible mode changes. See [flagship devices](FLAGSHIP_DEVICES.md) for proposals and open decisions.
