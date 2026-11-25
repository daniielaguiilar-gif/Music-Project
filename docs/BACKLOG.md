# Backlog

Keep IDs stable. Update status as work progresses and link relevant experiments, decisions, and pull requests. A task is ready when its dependencies permit work to start.

| ID | Status | Task | Dependencies | Done when |
| --- | --- | --- | --- | --- |
| MP-001 | Ready | Specify the first creative workflows and domain vocabulary. | None | Examples cover original import, derivative provenance, alternate history, cross-project reuse, and offline reopen. |
| MP-002 | Ready | Define the initial Windows, macOS, and mobile evaluation matrix. | None | Candidate devices and OS baselines, file access, packaging, audio constraints, and test environments are documented. |
| MP-003 | Ready | Design platform-neutral acceptance scenarios and generated fixture requirements. | None | Scenarios specify expected original bytes, stable references, branch isolation, and recovery outcomes independently of a test runner. |
| MP-004 | Planned | Compare identity, persistence, and history designs in isolated experiments. | MP-001, MP-003 | Results cover restart, interrupted writes, reference integrity, and backup portability, with a decision proposal linked. |
| MP-005 | Planned | Compare implementation stacks and select a test harness and CI baseline. | MP-001, MP-002 | A recorded proposal compares viable candidates against the platform and workflow criteria. |
| MP-006 | Planned | Build and verify the local vertical slice. | MP-004, MP-005 and their resulting decisions | Automated acceptance scenarios pass and the storage layout and recovery behavior are documented. |
