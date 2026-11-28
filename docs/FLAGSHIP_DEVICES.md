# Flagship devices and versioned musical objects

Status: user-proposed product direction (2026-11-25); the specific controls, module boundaries and implementation order are design proposals, not adopted production contracts. See [DAW context](DAW_CONTEXT.md).

## Product principle

The DAW supplies a coherent native suite of high-quality adaptable instruments and processors rather than requiring a collection of third-party plug-ins for ordinary production. External plug-in support remains desirable for specialist sounds and interoperability, not a prerequisite for core workflows. Fluidity means preserving the musical material and applicable settings while changing the way a tool interprets or processes it. Simple defaults and progressive disclosure are preferable to a screen showing every possible algorithm simultaneously.

## Proposed flagship families

| Family | Composable capabilities / modes |
| --- | --- |
| Synth | Per-layer/source engines: subtractive voice, wavetable, granular, additive, FM/PM, sample-based; shared modulation, envelopes, filters, voice handling, effects, mixer and routing; layer lock, independent source and settings, parallel and hybrid sound design. |
| EQ | Band layout/view: parametric, semi-parametric, graphic, shelf/filter, tilt; per-band static/dynamic behavior; selectable supported phase/latency implementation (minimum phase, linear phase or other validated option); channel routing L/R, stereo, M/S where applicable. These dimensions are not exclusive EQ categories. |
| Dynamics | Compression, limiting, expansion and gate as related behaviors; feedforward/feedback, peak/RMS detection, envelope shape, lookahead, knee, sidechain, parallel and multiband routing as appropriate. Processor topology and character are not mere labels; test actual DSP. |
| Sampler | One-shot, chromatic, sliced, mapped/multisample, looped, time/pitch treatment; pinned source revision, editable mapping and envelope; promote material to granular or drum device through explicit compatible adapters. |
| Drum instrument | Pads, step sequencer, sample and synth voices, layers/velocity and round robin, per-pad processing, kit-level bus and routing; pad or kit reusable independently. |
| Modulation and effects | Consistent source/target mapping, reusable modulator graphs, flexible delay/reverb/filter/saturation/distortion families; isolate algorithms and expose meaningful controls. |
| Arrangement / sequencing | A primary DAW workspace rather than necessarily a plug-in; clip and timeline views, piano roll, step/pattern sequencing, audio editing; common events/clips and explicit transformations between views. |

## Device state and fluidity

A proposed device instance has a stable ID, type, engine/schema version, typed source references, common parameters, per-engine configuration, modulation/routing, nested device instances, optional rendered preview and provenance. Native device/preset state is serializable. Common controls are retained only where semantics match; engine-specific settings are preserved separately. Switching engines is not generally lossless conversion of a sound. Explicitly distinguish switch/replace, duplicate/branch, add layer, and render/reinterpret. Unsupported modulation targets and incompatible parameters must be surfaced, not silently mapped. When returning to an engine, restore its earlier settings (including valid automation mappings); lock is an explicit constraint on edits, not just a UI indicator. Changing engine must not alter previously saved states or other locked layers. Safe state handoff/crossfade, voice behavior, latency compensation, CPU/memory budgets, and automation continuity require measurements. A device should use a common visual language, not necessarily a universal DSP algorithm.

## Versioned objects

| Object | Distinct state to preserve |
| --- | --- |
| Recording/sample | Original bytes, takes, edits, process/render stages, selected clip range and creation-time project snapshots. Distinguish alternate takes from transformations. |
| Synth preset | Named sound/patch identity and immutable revisions: engine selection(s), source audio/wavetable references, parameters, modulation graph, envelope, tuning/voice settings, layers, FX and device versions. Optional audition render with MIDI/velocity and capture settings, not a substitute for editable state. |
| Drum kit | Immutable kit revisions pin pad mappings, sample or synth preset revisions, slice boundaries, tuning, choke/velocity/round robin, per-pad FX, routing and kit FX. Patterns/performances are distinct objects which can pin a kit revision. |
| EQ/dynamics/FX preset | Algorithm/configuration, band settings, detector/phase mode, routing, sidechain reference requirements, automation or modulation mapping when saved as a device state. Preset alone does not claim to capture the entire project. |
| Rack / chain | Ordered or routed nested device instances, layers, source revisions, macro/control mappings and dependency graph. |
| MIDI/arrangement/pattern | Musical events, tempo/timing context, clip/track references and associated pinned instrument/kit states as applicable; independent of rendered audio. |

The proposed Versions action offers original/earlier states, branches, changes, compare/audition (only when available), Open with compatible destination, open captured project, restore as new branch and inspect dependencies. Different media takes and derived revisions remain explicit. A project reference pins the relevant revision rather than silently following latest. New edits use copy-on-write semantics; reusable kit and preset definitions are distinct from instances. Preserve complete project context for origin events where available, not every preset with an invented project. Footstep capture and archive policies remain as described in DAW context.

## Proposed independent research/prototyping tracks

1. Common typed device-state contract, version migration, lock and switch/restore semantics, source type validation, stable automation target IDs and missing-dependency reporting.
2. Native DSP primitives with deterministic reference renders and tests: oscillator, envelope/filter, sample playback, gain, EQ and dynamics. Benchmark aliasing, stability, latency, CPU and real-time safety before labeling algorithms production ready.
3. Composable synth-layer and sampler devices, with actual audio playback and archival context; independent mode settings and pinned sample state.
4. Versioned preset/kit dependency closure and project snapshot restoration, including absent samples or unavailable engine version.
5. UX experiments with mode-specific controls, basic/advanced views, comparison, routing, mobile touch layout, and low-friction audition.

No promise of full suite parity or timeline; implement and verify one end-to-end slice while evolving other modules independently. No third-party DSP code or plug-in binaries copied. Production framework, licensing, supported mode combinations, algorithms, performance and retention policy remain open.

## Shared frequency decomposition

Frequency bands should be independently routable across the native suite and available as sampling and synthesis sources, not confined to dedicated multiband effects. Sample-based, wavetable extraction, granular and spectral resynthesis are candidate synth interpretations; keep pinned input and derived-data provenance. See [signal decomposition](SIGNAL_DECOMPOSITION.md).

## Native vocoder (owner requirement)

A native vocoder is required, with quick playable internal carrier and flexible compatible carrier/modulator routing. See [hardware and vocoder](HARDWARE_VOCODER.md). Vocoding is distinct from pitch correction; independent device state, original recordings, MIDI, and rendered outputs must remain recoverable.
