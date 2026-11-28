# Product roadmap and design guide

This is the maintained orientation document for every development batch. It consolidates established direction from the vision, DAW context, system blueprint, decisions, backlog and owner discussions. It does not replace those sources or silently approve exploratory ideas.

## Product purpose

Music-Project is a private, local-first, Windows-first DAW. It should make recording, arranging, sequencing, mixing, sampling, synthesis and sound design feel immediate while retaining enough context to reopen, reuse, compare and branch work without destroying its origin. The DAW is the primary workspace; notes, rooms, provenance and organization support creation rather than becoming a separate catalog product.

## Established principles

1. **Creative fluidity.** Fewer navigation barriers, source-first actions, compact progressive disclosure and clear temporary-versus-saved state. Do not add redundant panels to compensate for confusing interaction.
2. **Non-destructive work.** Preserve imported and recorded bytes. Edits, alternatives, captures and transformations create new immutable revisions with traceable origins.
3. **Local-first reliability.** Core work remains available offline. Persist, hash, export and analyze outside audio callbacks. Device failure must be visible and never silently reroute audio.
4. **Translation between tools.** Audio, notes, MIDI, device settings and reusable material should move through typed, provenance-preserving actions. Copy compatible state by default; expose dependencies and fallbacks.
5. **Windows-only active scope.** The active application target is Windows desktop. Do not add iOS, mobile or macOS implementation or CI scope unless the owner explicitly reopens it. Existing mobile experiments remain historical.
6. **Evidence over claims.** Generated checks, CI and packaged smoke tests are different from audible Windows runtime and physical hardware verification. Document that distinction every batch.

## Current working application seams

- Arrangement: immutable workspaces, audio/MIDI regions, timeline, track colors, transport, mixer overlay, WAV import/export and a prepared native playback graph.
- Capture: interface input, Windows microphone, computer-output loopback, Notes media capture and a device-free internal arrangement-mix derivative. The common Record From entry is the active consolidation seam.
- Devices: persistent track chains, initial gain/high-shelf/compressor processing, Model 12/MiniNova/KeyLab visual maps, MIDI learn and shared transport mappings. Physical behavior stays deferred.
- Context: Creative Dock, Project/Playground separation, transfer of a 16-step draft into project MIDI, saved EQ alternatives, Notes rooms and timestamped media comments.
- Distribution: private Windows package, in-app updater configuration and CI artifact workflow. Preserve the existing target and branch configuration.

## Delivery sequence

1. Protect the Windows slice: keep generated playback/export/capture regressions and packaged-app smoke coverage healthy.
2. Complete one source-first capture flow: common Record From UI, typed source/provenance descriptors, explicit destinations and clear cancellation/failure state.
3. Extend capture carefully: one live internal tap, then bounded retrospective capture only after source opt-in, retention and disk-budget decisions.
4. Extend the proven translation paths: reusable sound/device previews, alternatives, Notes anchors and safe project transfers.
5. Expand instruments, pads, sampler and deeper mixer/routing features after the foundational graph, persistence and workflow seams have evidence.

## Deferred or unresolved decisions

- Retrospective source enrollment, retention duration and disk budget.
- Full project/device dependency closure, named reusable heads and durable current-session heads.
- Production UI framework, storage implementation, plug-in hosting and final real-time graph architecture.
- MIDI instrument playback, tempo maps, automation, sends, groups, comping and live internal-tap behavior.
- Physical Model 12/MiniNova/KeyLab validation and actual Windows audio-device runtime measurements.

## Batch discipline

Read this document and `DEVELOPMENT_BATCHES.md` before implementation. Select one coherent feature group, preserve compatibility, add deterministic coverage, record exact verification, update the ledger and recommend one next batch. A new UI skeleton is valid when it clarifies a future workflow, but it must label unavailable behavior instead of pretending it works.

## Effort-first sequencing

Prefer lower-effort, high-clarity improvements that strengthen existing seams before taking on broader persistence, graph, routing or hardware work. A batch should first exhaust safe UI, interaction, validation and deterministic-test improvements in the active workflow. Defer higher-effort changes until their shared contracts and acceptance conditions are clear. Effort-first does not mean avoiding foundational work; it means sequencing it after the simplest useful steps have reduced uncertainty.

Favor larger cohesive batches over isolated micro-batches when the work shares one workflow, data boundary and verification path. Keep batch size reviewable: do not combine unrelated subsystems merely to make a batch larger.


## Owner-requested Windows UI revisions

The concrete low-effort-first queue is maintained in [Backlog](BACKLOG.md) as MP-040–MP-044. The current implementation status, next recommended batch and detailed Codex handoff are maintained at the top of [Development batch ledger](DEVELOPMENT_BATCHES.md). Keep that ledger and this roadmap synchronized when sequencing or scope changes.
