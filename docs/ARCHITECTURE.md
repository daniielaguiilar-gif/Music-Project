# Architecture

## Established requirements

| Area | Required behavior |
| --- | --- |
| Preservation | An edit leaves the original media and earlier creative states available. Derived material retains a traceable relationship to its inputs. |
| Reuse | Assets have identity independent of projects and sessions. Reuse in a new context preserves access to the original asset and its history. |
| History | Alternate creative paths can diverge from earlier states. Relationships between sounds, sessions, and projects remain queryable. |
| Storage | Core workflows run offline against local storage. Storage and identity design must leave room for later synchronization. |
| Platforms | Support Windows, macOS, and mobile. Define and verify the initial device and OS matrix during discovery. |
| Modularity | Keep domain and persistence concerns separable from platform UI and from future recording, DSP, synthesis, sampling, and DAW adapters. |
| Verification | Automate coverage of preservation, reuse, and branching. Exercise persistence against restart and interrupted writes once a storage prototype exists. |

## Proposed module boundaries

Use an asset catalog for identity and discovery, a media store for original and derived bytes, and a history component for revisions and relationships. A workspace layer would coordinate sessions and projects through these boundaries. Platform interfaces and future audio or synchronization adapters would use the same domain contracts without owning creative history.

For the first vertical slice, test importing an original, creating a derivative, branching from an earlier state, and referencing an existing asset from a second project. Reopen the workspace offline and check that both paths and the original remain accessible.

## Open technical decisions

| Decision | Candidates or evaluation criteria |
| --- | --- |
| Identity and relationships | Compare generated IDs and content-derived identifiers for asset identity, deduplication, references, and provenance. Compare graph-shaped records and simpler typed relationships. |
| Persistence | Compare structured workspace files and embedded databases with separate media storage. Test atomicity, recovery, migration, portability, and backup and restore. |
| Revision and branch semantics | Compare immutable snapshots, operation logs, and hybrids. Define branch heads, reference pinning, and retention before selecting a representation. |
| Platform stack | Compare shared-core and platform-specific approaches using packaging, mobile file access, audio latency, accessibility, and automated test support. Language and framework choices remain open. |
| Future sync | Explore identifiers, change tracking, conflict handling, and portable media references. Keep sync infrastructure outside the initial slice. |
| Audio and interchange | Evaluate timing, formats, device access, plugin boundaries, and DAW exchange against concrete workflows when those modules enter scope. |

Record outcomes in [Decisions](DECISIONS.md) and track investigation in the [Backlog](BACKLOG.md).

## Discovery evidence

[Creative workflows](CREATIVE_WORKFLOWS.md), [platform matrix](PLATFORMS.md), and [acceptance scenarios](ACCEPTANCE.md) refine requirements. The [creative graph spike](../experiments/creative-graph/README.md) exercises separate asset identities, revision DAG relationships, pinned placements and branch heads. This is an in-memory experiment, not a production persistence or runtime selection. Multiple-parent derivations are important for blending sounds and patch layers; retain inputs and rendered outputs when reproducibility is uncertain.
