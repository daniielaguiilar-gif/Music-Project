# Development instructions

Before every development batch, read [Vision](docs/VISION.md), [Architecture](docs/ARCHITECTURE.md), [Backlog](docs/BACKLOG.md), [Decisions](docs/DECISIONS.md), [Product roadmap and design guide](docs/PRODUCT_ROADMAP.md), [Development batch ledger](docs/DEVELOPMENT_BATCHES.md), [Development log](docs/DEVELOPMENT_LOG.md), [Acceptance scenarios](docs/ACCEPTANCE.md), and the relevant feature/experiment documents. The **Current handoff** section at the top of `DEVELOPMENT_BATCHES.md` is the canonical next-batch brief; do not rely on chat history alone. Re-check the live branch head and PR stack before writing.

At the end of every batch, append one entry to `DEVELOPMENT_BATCHES.md` using its required template. Record status (complete/partial/blocked/deferred), scope, backlog/acceptance IDs, files changed, branch and commit(s), PR, exact tests actually run, CI runs actually observed, Windows runtime status, audio/device/hardware status, compatibility or migration notes, blockers, and one next recommended batch. Update `DEVELOPMENT_LOG.md`, `BACKLOG.md`, `ACCEPTANCE.md`, and `PRODUCT_ROADMAP.md` where the batch changes their information. The ledger is append-only: correct old information with a dated follow-up rather than silently rewriting history. Distinguish implemented behavior from proposals and tests added from tests executed.

- Preserve imported and recorded originals. Create derivatives or new revisions for edits. Keep provenance and existing references resolvable across branches.
- Keep assets reusable across sessions and projects. Keep core creation, retrieval, and organization available offline.
- Work in small, reviewable increments on topic branches. Keep the default branch stable. Preserve experimental branches and link their findings in the development log, including abandoned approaches. Obtain owner approval before deleting or rewriting shared experimental history.
- Proceed independently on routine, reversible engineering decisions within accepted requirements. Escalate changes to product scope, destructive data operations, and choices that create substantial migration cost or external commitments. Record architectural proposals and their evidence before adopting them.
- Add automated regression coverage for changed behavior once a test harness exists. Use reproducible fixtures with no personal media. Run relevant checks before review and record command results and platform limitations.
- Update the backlog as work moves, the roadmap when dependencies or scope shift, and architecture when contracts change. Record architectural decisions with status and rationale. Append meaningful changes, checks, and unresolved findings to the development log.
- Keep credentials and personal audio out of Git. Use generated or licensed fixtures with recorded source information.

## DAW-first direction

Read [DAW context](docs/DAW_CONTEXT.md) before implementing a feature. The DAW is the primary production environment; the vault/history is an integrated support system. Prioritize actual audio workflows and context restoration together, not a standalone catalog product. Keep persistence, hashing and plugin-state serialization off the real-time audio thread. Never claim exact editable restoration where dependencies are missing; record limitations and render fallback. Batch independent work within a cycle, with tests and documented decisions.

## Owner workflow and historical continuity

Read [System Blueprint](docs/SYSTEM_BLUEPRINT.md), [Prior Conversation Audit](docs/PRIOR_CHAT_AUDIT.md) and [Integrated Workflows](docs/INTEGRATED_WORKFLOWS.md) before system/architecture choices. Owner approved incorporating all recovered concepts into intended scope; do not silently drop them. Specific historical UI/technology details remain candidates, and current explicit direction wins in conflicts. Design for capture, drift, develop, compose, study and reflect; prioritize low setup friction, tactile control, reversible exploration, album/world relationships, first-principles understanding and detail on demand. Maintain conventional DAW coverage and independent research; AI deferred. Do not require a song project to record, design a sound, learn or reflect. Evaluate changes against W01–W08, and record decisions, tradeoffs and tests. Avoid unnecessary approvals for reversible routine work within scope.

## Development handoffs

At the end of every development increment, give the owner a concise breakdown of the revisions, the verification performed, any remaining limitations, and one recommended next step with its purpose. Keep the recommendation tied to the current roadmap and identify any owner decision that blocks it.


## Active platform and release constraints

- The active application target is **Windows desktop only**. Treat mobile/iOS and macOS experiments and requirements as historical or deferred; do not extend them or add their build/CI targets unless the owner explicitly reopens that scope.
- Keep development on `design/flagship-devices` and preserve the existing stacked pull requests. Do not merge, rebase, rename or delete branches, or change repository settings.
- Preserve the existing in-app updater implementation and its configured target in `experiments/arrangement-ui/updates.py`. Do not change updater branch, artifact, authentication or installation behavior as part of unrelated work.
- Keep project/session data local-first and non-destructive. Preserve original media and prior snapshots. Do not perform file I/O, persistence, hashing or unbounded work on an audio callback.


## Required revision-log record

Every development batch—including documentation-only, partial and blocked batches—must have a dated entry in `docs/DEVELOPMENT_BATCHES.md`. Use the template in that file. Never mark an item complete merely because it was discussed, specified, or added to the backlog. Record the actual repository commit/PR and separate local test results, CI observations, packaged smoke tests, Windows runtime tests and physical audio/hardware tests. If a verification category was not performed, say so explicitly.
