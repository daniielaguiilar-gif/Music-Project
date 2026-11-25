# Creative workflows and domain vocabulary (MP-001)

Status: discovery specification, not a commitment to a final schema. The product should lower the motivation barrier to creating, not demand filing or a finished song before capturing material. “Songs are footprints, not checkpoints.” A footprint is a retained creative event or state, not a productivity score.

## Vocabulary

| Concept | Meaning |
| --- | --- |
| Media blob | Immutable bytes of a recording, rendered audio, MIDI, or another payload. Identical bytes may share storage without merging artistic identities. |
| Asset | Independently identifiable musical material (recording, sound, patch, phrase, arrangement, note); metadata and relationships survive reuse. |
| Revision | Immutable description of a particular asset state with pinned inputs, operation, parameters, and optional rendered media. A revision may be reproducible only when the relevant renderer and dependencies are available; retain rendered media when needed. |
| Derivation | Directed relationship from an output revision to one or more input revisions; inputs can belong to different assets. |
| Footprint | Meaningful captured creative action or state, optionally linked to a session, time, notes, revisions, and context; granularity must not interfere with creation. |
| Branch | Named evolving path through revisions; abandoning or switching paths does not destroy revisions. |
| Session | A working context or span of activity, not necessarily part of a song. |
| Project | A collection of references, ideas, and arrangements; not the exclusive owner of a sound. |
| Placement | A reference to a particular revision in a project/session, optionally with a local transformation. Pinned by default; following a branch requires an explicit choice. |
| Layer | A separately controllable constituent in a composite sound or arrangement; a locked layer retains its settings while other layers are explored. |
| Vault | Discoverable collection of assets, revisions, and context rather than a folder containing only finished exports. |

## First workflow set

1. Capture: open a scratch surface, record or import audio without naming a project, retain original bytes immediately, add context later. A failed capture is distinguishable from a saved capture; optional future retrospective capture must be explicitly enabled.
2. Explore: take an acoustic sketch, crop or transform it non-destructively, audition the original and result; persist parameters, input revision, optional render and meaningful footprint. Undo is not deletion of creative history.
3. Branch: return to an earlier state and make an alternate treatment. Both paths remain discoverable and neither changes another project's pinned reference.
4. Recontextualize: discover the guitar fragment or a synth sound by ear, tags, notes, or genealogy. Place it in a new project without moving the original or necessarily copying media.
5. Compose a sound: start with a hollow buzz, lock that layer, add a complementary sound, blend independently, retain source patches or rendered sounds and their separate lineage. Save the blend as a reusable composite asset. This is an important target, not a promise that the first prototype synthesizes audio.
6. Mobile creation: capture, audition, annotate, branch or layer an idea on the phone; resume work later on a computer after explicit export or future sync. The offline version must work even without studio hardware.
7. Revisit: open a project or asset and navigate inputs, outputs, abandoned alternatives, and contexts. Search must include orphaned ideas that were never promoted to projects.
8. Recover: reopen offline after restart or interrupted save; never expose a committed reference to a missing blob as if it were intact. Provide clear recovery status, portable export, and eventual backup verification.

## UX constraints

Capture should be possible without categorization; default to a recoverable inbox. Do not require a branch name for every experiment. Automatic footprints and explicit meaningful checkpoints may coexist; establish retention and visibility rules before enabling automatic high-frequency capture. Avoid flattening a blend into its output alone. Avoid implying that more saved history means a better song. Original bytes are not edited in place; explicit deletion/retention policies are still open. No personal recordings in the repository. For first implementation, prioritize a small end-to-end flow over a feature-complete DAW.

See [acceptance scenarios](ACCEPTANCE.md), [platform matrix](PLATFORMS.md), and [architecture](ARCHITECTURE.md).

## DAW-first extension

The previous capture/explore/reuse examples occur within a DAW, not a separate organization tool. A producer opens a recorded clip into a sampler, pad or granular synth without losing the source; later opens the exact captured project context to inspect tracks, routing and devices. Origin links point to a pinned project snapshot and locator, not the latest project. Archive browsing and independent audio backup are distinct. See [DAW context](DAW_CONTEXT.md) for the expanded workflow and proposed snapshot semantics.
