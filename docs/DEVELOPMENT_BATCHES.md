# Development batch ledger

This is the detailed chronological handoff for implemented batches. Read it with `PRODUCT_ROADMAP.md` before each new batch. It complements the historical development log: this ledger emphasizes the current application shape, exact verification and remaining boundaries.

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
