# Development instructions

Start with [Vision](docs/VISION.md), [Architecture](docs/ARCHITECTURE.md), and [Backlog](docs/BACKLOG.md). Check [Decisions](docs/DECISIONS.md) before changing persistent data, module interfaces, or platform support.

- Preserve imported and recorded originals. Create derivatives or new revisions for edits. Keep provenance and existing references resolvable across branches.
- Keep assets reusable across sessions and projects. Keep core creation, retrieval, and organization available offline.
- Work in small, reviewable increments on topic branches. Keep the default branch stable. Preserve experimental branches and link their findings in the development log, including abandoned approaches. Obtain owner approval before deleting or rewriting shared experimental history.
- Proceed independently on routine, reversible engineering decisions within accepted requirements. Escalate changes to product scope, destructive data operations, and choices that create substantial migration cost or external commitments. Record architectural proposals and their evidence before adopting them.
- Add automated regression coverage for changed behavior once a test harness exists. Use reproducible fixtures with no personal media. Run relevant checks before review and record command results and platform limitations.
- Update the backlog as work moves, the roadmap when dependencies or scope shift, and architecture when contracts change. Record architectural decisions with status and rationale. Append meaningful changes, checks, and unresolved findings to the development log.
- Keep credentials and personal audio out of Git. Use generated or licensed fixtures with recorded source information.
