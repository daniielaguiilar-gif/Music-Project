# Backlog

Keep IDs stable. Update status as work progresses and link relevant experiments, decisions, and pull requests. A task is ready when its dependencies permit work to start.

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-001 | Specified; review pending | Specify the first creative workflows and domain vocabulary. | None | Examples cover original import, derivative provenance, alternate history, cross-project reuse, and offline reopen. |
| MP-002 | Specified; review pending | Define the initial Windows, macOS, and mobile evaluation matrix. | None | Candidate devices and OS baselines, file access, packaging, audio constraints, and test environments are documented. |
| MP-003 | Specified; review pending | Design platform-neutral acceptance scenarios and generated fixture requirements. | None | Scenarios specify expected original bytes, stable references, branch isolation, and recovery outcomes independently of a test runner. |
| MP-004 | In progress | Compare identity, persistence, and history designs in isolated experiments. | MP-001, MP-003 | Results cover restart, interrupted writes, reference integrity, and backup portability, with a decision proposal linked. |
| MP-005 | Ready for investigation | Compare implementation stacks and select a test harness and CI baseline. | MP-001, MP-002 | A recorded proposal compares viable candidates against the platform and workflow criteria. |
| MP-006 | Planned | Build and verify the local vertical slice. | MP-004, MP-005 and their resulting decisions | Automated acceptance scenarios pass and the storage layout and recovery behavior are documented. |

## Discovery evidence

- MP-001: [Creative workflows and vocabulary](CREATIVE_WORKFLOWS.md).
- MP-002: [Platform evaluation matrix](PLATFORMS.md); OS candidates are provisional, device tests outstanding.
- MP-003: [Acceptance scenarios](ACCEPTANCE.md).
- MP-004: [Creative graph experiment](../experiments/creative-graph/README.md) — in-memory catalog semantics and snapshot round trip only; durable byte store, crash recovery, concurrent writes and portability remain untested.
- MP-005: compare UI/core/audio architecture candidates with the same fixtures; select CI and test harness only after evidence.
