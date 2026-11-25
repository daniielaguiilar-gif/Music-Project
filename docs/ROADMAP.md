# Roadmap

Stages describe dependencies and exit criteria. Sequence within a stage can change as experiments produce evidence.

| Stage | Modules and outcomes | Exit criteria |
| --- | --- | --- |
| Foundation | Establish development rules, architecture questions, backlog, and decision and development records. | The documents are reviewed and ready to guide implementation. |
| Discovery | Specify asset, session, project, and revision behavior. Compare platform and persistence candidates through small spikes. | Core workflows have testable acceptance criteria and initial implementation choices have recorded evidence. |
| Local vertical slice | Implement catalog, media storage, session and project references, and branching history behind a minimal interface. | An automated workflow imports, derives, branches, reuses, and reopens a workspace offline while preserving original bytes and provenance. |
| Platform support and durability | Validate supported desktop and mobile workflows, packaging, migration, backup and restore, and interrupted-write recovery. | The selected platform matrix has smoke coverage and recovery checks pass. |
| Audio and interchange modules | Add recording, processing, sampling, synthesis, and DAW exchange in workflow-driven increments. | Each shipped module demonstrates its workflow and retains provenance in the catalog. |
| Synchronization | Prototype device-to-device changes and media transfer once local identity and persistence contracts stabilize. | Tests cover interrupted transfers, divergent edits, and offline work across devices without losing either path. |
