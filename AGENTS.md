# Development instructions

Start with [Vision](docs/VISION.md), [Architecture](docs/ARCHITECTURE.md), and [Backlog](docs/BACKLOG.md). Check [Decisions](docs/DECISIONS.md) before changing persistent data, module interfaces, or platform support.

Before every development batch, also read [Product roadmap and design guide](docs/PRODUCT_ROADMAP.md) and [Development batch ledger](docs/DEVELOPMENT_BATCHES.md). Update the ledger at the end of the batch with scope, files, verification actually performed, limitations, and the next recommended batch. Keep the roadmap current when established direction, sequencing, or cross-cutting constraints change. Do not treat proposed features as accepted requirements.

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
