# Development batch ledger

This is the detailed chronological handoff for implemented batches. Read it with `PRODUCT_ROADMAP.md` before each new batch. It complements the historical development log: this ledger emphasizes the current application shape, exact verification and remaining boundaries.

## Current handoff — read before coding

**Baseline inspected for this handoff:** branch `design/flagship-devices`, commit `dc2ded76f6d3a47ad403e2f7e7895ae2cd545550` (`Expand Notes and retain mixer controls`, 2026-11-28). Verify the live head again before the next batch.

**PR state at inspection:** PRs #1, #2, #3 and #4 were all open. PR #4 is the current feature PR titled “Design adaptable native flagships and versioned musical objects.” Preserve the stack; do not merge or retarget any PR.

**Active product/release constraints:** Windows desktop only; preserve the existing updater target and behavior in `experiments/arrangement-ui/updates.py`; keep project/session data local-first and non-destructive. Historical mobile experiments remain in the repository but are not active scope.

**Effort-first policy:** complete one coherent, reviewable feature group at a time. Start with low-effort usability work that strengthens existing code paths; defer larger routing and DSP changes until their contracts and tests are ready.

### Current revision status from source inspection

**Already implemented on this branch**
- Transport controls are ordered Start, Record, Play/Pause, Stop, Nearest bar, End.
- The Play/Pause control changes its label while playing; Stop resets to the start.
- BPM is directly editable in the transport bar.
- Beats ruler offers Bars, Beats, Half beats and Quarter beats.
- Notes room list/editor were enlarged.
- Mixer reveal now duplicates Mute, Solo and Color controls inside the revealed channel header.

**Partially implemented; do not mark complete**
- Transport status still maps every non-playing state to “Stopped”; the position readout is elapsed time, not explicit bar/beat/subdivision.
- Mixer controls are accessible inside the overlay, but the overlay still covers the arrangement area. The requested horizontal pivot that keeps the original track strip visible is not implemented.
- Record From offers source selection, but recording input remains a shared/global setting. Missing input currently produces a generic Audio Settings error rather than guided per-track recovery.

**Not yet implemented**
- Named user-saveable/duplicable MIDI mapping presets. Existing device profiles are static; bindings persist in `midi-mappings.json`.
- Independent audio input selection per DAW track.
- Sequencer per-step parameter locks and isolated per-step effects. The current step pattern stores row/column activations only.

### Next implementation queue

1. **MP-040 — Transport position/state clarity (low effort).** Add explicit bar/beat/subdivision readout and distinct Paused state; cover playback, pause, stop, scrubbing and ruler-resolution changes with deterministic tests.
2. **MP-041 — MIDI mapping presets (low effort).** Add named save/duplicate/select/rename/remove behavior while preserving factory device profiles and existing mapping files.
3. **MP-042 — Mixer pivot/reveal (moderate).** Keep the original track strip and controls visible while new controls reveal horizontally; preserve track height and timeline geometry.
4. **MP-043 — Per-track input and recovery (moderate-high).** Introduce track-scoped source selection and explicit no-input/disconnected/permission recovery without silent fallback or legacy preference loss.
5. **MP-044 — Step parameter locks and isolated FX (high effort).** Define event-level parameter/effect data and isolated processing before implementing the deeper DSP path.

### Required batch protocol

1. Re-check branch head, PR stack and updater target; read `AGENTS.md`, this handoff, `PRODUCT_ROADMAP.md`, `DEVELOPMENT_LOG.md`, `ACCEPTANCE.md`, `BACKLOG.md` and relevant architecture/feature docs.
2. Select the highest-priority unfinished item above or explain with evidence why another item is more urgent. Do not scatter partial implementations across unrelated features.
3. Implement a complete vertical slice across UI, logic/data, deterministic tests and docs where appropriate. Preserve existing snapshots, media, mapping files and updater behavior.
4. Append a dated ledger entry for every run. Distinguish tests actually run from tests merely added and CI runs merely observed. Explicitly state whether Windows runtime, audio-device and physical hardware tests occurred.
5. Commit/push to `design/flagship-devices` and update PR #4 where supported. Do not merge, rebase, retarget or delete branches.

### Required entry template for every new batch

```markdown
## YYYY-MM-DD — <batch title> [DB-YYYYMMDD-NN]

- Status: complete | partial | blocked | deferred
- Priority/backlog/acceptance: <IDs>
- Branch and baseline: <branch + starting SHA>
- Commit(s): <SHA(s); if this is the containing ledger commit, say so>
- PR: <number, state, URL>

### Scope and revisions
- <what changed and what did not>

### Files changed
- `path` — <purpose>

### Verification actually performed
- <exact command/check and result>
- Tests added but not executed: <list or none>

### CI observed
- <workflow/run ID, status and link; distinguish pre-existing runs>

### Windows runtime, audio and hardware
- <what was actually exercised; explicitly list what was not>

### Compatibility, limits and blockers
- <legacy data, migration, known gaps>

### Next recommended batch
- <one cohesive feature group and why>
```

Historical entries below are retained. New entries must use this template; do not silently rewrite earlier results.

## 2026-11-28 — Device-free internal arrangement mix capture

### Scope and revisions

- Added the Project Dock and Capture-menu action **Internal arrangement mix**.
- Rendered the pinned saved workspace through the existing offline playback graph without opening an input/output device.
- Stored exact generated stereo WAV bytes in `internal-captures`; imported normalized stereo media into a child workspace on a muted `Internal Mix N` track.
- Added validated provenance with source workspace digest, original generated-file digest and rendered frame count. The source workspace remains unchanged.
- Added source-capacity handling, integration coverage, CI execution and packaged-app smoke coverage.

### Verification actually performed

- Local Linux generated checks: native bridge (14), internal capture (3), device/workspace (7), hardware/mapping/routes (10), and Notes (2): **36 passed**.
- GitHub Actions Windows run 94: native configure/build, core and session tests, mapping/effects/capture/Notes tests, packaged-app smoke test and private artifact upload: **passed**.

### Limits and Windows verification

- This captures a saved arrangement render only. It does not capture live monitor output, browser/system audio, a live graph tap or retrospective audio.
- CI verified a packaged executable flow; audible runtime behavior, real endpoint selection and physical hardware behavior were not performed in this batch.

### Next recommendation

Consolidate existing mic, loopback, interface and internal-mix actions behind a source-first **Record From** workflow while preserving each existing implementation and provenance behavior.

## 2026-11-28 — Unified Record From entry point

### Scope and revisions

- Replaced parallel Arrangement capture menu and Dock buttons with a single **Record From** entry.
- Added a source chooser for interface input 1, Windows microphone, computer output and internal arrangement mix.
- Kept actual capture paths unchanged: source choice dispatches to their established implementation rather than duplicating device logic.
- Added source-routing regression coverage.
- Added this ledger and `PRODUCT_ROADMAP.md`; future batches must read both before implementation.

### Verification actually performed

- Local Linux generated checks: Record From routing (2), mapping/routes (10), device/workspace (7), and internal capture (3): **22 passed**.
- Windows CI coverage was added for Record From routing; its result is recorded after the batch is published.

### Limits and Windows verification

- The chooser is an application scaffolding and routing consolidation. It does not prove audio devices, capture permissions or hardware behavior.

### Next recommendation

Introduce a typed capture-request record shared by Arrangement and Notes, so source identity, destination, duration limit, original bytes and resulting provenance are described consistently before implementing live internal taps.

## 2026-11-28 — Transport and beat-ruler clarity

### Scope and revisions

- Adopted effort-first sequencing as a repository design rule.
- Reordered transport controls to Start, Record, Play/Pause, Stop, Nearest bar and End.
- Kept Play/Pause as a position-preserving toggle with state-reflecting icon text; Stop retains its existing reset-to-zero behavior.
- Replaced the tempo prompt with direct BPM entry in the transport container.
- Added Bars, Beats, Half beats and Quarter beats ruler resolution. Full beat divisions remain labeled and use stronger lines than subdivisions.

### Verification actually performed

- Local Linux generated device/workspace checks (7) and mapping/routes checks (10): **17 passed**.

### Limits and Windows verification

- The packaged Windows UI smoke and actual Windows interaction have not run for this batch. Transport audio behavior and physical hardware were not tested.

### Next recommendation

Apply the next low-effort UI improvement: expand Notes text entry/read containers. Then revisit the mixer pivot redesign before adding persistent input-routing contracts.

## 2026-11-28 — Notes readability and mixer continuity

- Expanded Notes item list and text editor so room writing has substantially more visible space.
- Added compact mute, solo and color controls to revealed mixer channel headers, retaining direct access to familiar track controls while detailed channel settings are visible.
- Updated roadmap sequencing to prefer larger cohesive workflow batches without combining unrelated work.
- Local Notes (2) and device/workspace (7) checks passed. Windows packaged UI review remains pending.


## 2026-11-28 — Canonical owner revision queue and structured batch handoff [DB-20261128-05]

- **Status:** Complete — documentation and development-process batch.
- **Priority/backlog/acceptance:** MP-040–MP-044; A60–A64.
- **Branch and baseline:** `design/flagship-devices`, starting at `dc2ded76f6d3a47ad403e2f7e7895ae2cd545550`.
- **PR:** #4, open at inspection; PRs #1–#4 preserved open.
- **Commits:** AGENTS `86a706a39e377583e2f109b4039d853999fb0354`; backlog `008397f55aad00477c65af0229825864c345a214`; acceptance `3d2647f3b384a7215e22eefc24cc5f0b50a0ba25`; roadmap `f9655a077bafa026c3c86af773b182483690435c`; development log `4a504f089f799a562910924b0fcac76119e5ff82`; this ledger entry is the final commit in the same PR branch.

### Scope and revisions
- Confirmed the ledger and roadmap already existed; improved the existing system rather than creating a duplicate revision log.
- Added a live owner-revision queue, source-backed completion/partial status, required batch protocol and reusable entry template.
- Added stable backlog IDs MP-040–MP-044 and Windows acceptance scenarios A60–A64.
- Clarified Windows desktop as the active target and marked mobile backlog work MP-029/MP-034 deferred by owner.
- Strengthened AGENTS.md so Codex reads this handoff and records commits, PRs, files, actual tests, CI, Windows runtime and hardware status after every batch.

### Files changed
- `AGENTS.md` — mandatory pre-batch reading, Windows-only scope, updater/PR preservation and required ledger fields.
- `docs/DEVELOPMENT_BATCHES.md` — current handoff, revision status, queue, protocol, template and this batch record.
- `docs/BACKLOG.md` — MP-040–MP-044 and mobile deferrals.
- `docs/ACCEPTANCE.md` — A60–A64 and active-scope filter.
- `docs/PRODUCT_ROADMAP.md` — Windows-only active target and queue links.
- `docs/DEVELOPMENT_LOG.md` — dated record of this process batch.

### Verification actually performed
- Read the live branch instructions, roadmap, backlog, acceptance, development log, architecture, current source files and recent commit diff.
- Confirmed the source-backed statuses listed in the Current handoff section.
- No application tests were run in this documentation-only batch. Markdown files were written through GitHub's file API; post-write re-fetch validation is still required.

### CI observed
- Pre-change commit `dc2ded76f6d3a47ad403e2f7e7895ae2cd545550`, Windows recording test build run 97: **success**. Steps included native configure/compile, synthetic core/session tests, mapping/effects/capture/Notes tests, portable app build and packaged smoke.
- This run predates the documentation commits and is not evidence of interactive Windows runtime or physical hardware verification.

### Windows runtime, audio and hardware
- No interactive Windows session, real audio endpoint, Model 12, KeyLab or MiniNova was exercised in this batch.
- CI packaged smoke is the only Windows application evidence recorded above; actual device and physical verification remain open.

### Compatibility, limits and blockers
- No application code, updater file, branch target, PR base, project/session schema or media was changed.
- Historical mobile experiment files were retained; only their active backlog status was deferred.
- The ledger is now the canonical handoff, but Codex must continue updating it after every future batch.

### Next recommended batch
- Implement **MP-040: transport position/state clarity**. It is a contained UI/state improvement on existing transport and ruler code, and it should add deterministic tests for playback, pause, stop, scrubbing and subdivision changes before moving to MIDI mapping presets.
