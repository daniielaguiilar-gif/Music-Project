# Architectural decisions

Use stable decision IDs and record status, date, context, decision, and consequences. Link supporting experiments and any decision a later entry supersedes. Proposed entries can be revised during evaluation. Preserve accepted and superseded entries as historical records.

## ADR-001 Preserve originals and independent asset identity

- **Status** Accepted as a product constraint.
- **Date** 2026-11-25.
- **Context** A creative session must preserve early material and make it reusable in new contexts.
- **Decision** Preserve originals, represent edits as derived material or new revisions, and let sessions and projects reference assets with independent identities. Preserve divergent creative paths.
- **Consequences** Acceptance coverage must verify original bytes, provenance links, earlier states, and cross-project reuse. Storage layout and identifier scheme remain open.

## ADR-002 Make the core workflow local-first

- **Status** Accepted as a product constraint.
- **Date** 2026-11-25.
- **Context** Creation and retrieval must remain available offline across the intended platforms, with synchronization added later.
- **Decision** Design core workflows around local storage and keep future synchronization separate from the ability to use a local workspace.
- **Consequences** Validate local reopen and recovery first. Database, file format, and conflict-resolution choices remain open.
