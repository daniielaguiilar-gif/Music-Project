# Platform-neutral acceptance scenarios (MP-003)

Status: initial test specification. Use generated fixtures, never the owner's private media. Test actual bytes, metadata and link integrity separately.

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A01 | Import synthetic WAV A from an arbitrary path | New asset and initial revision resolve to exact original bytes; source file unchanged; no project required. |
| A02 | Import identical bytes with a different title/context | Distinct artistic asset IDs can reference one physical blob; neither asset's notes are merged. |
| A03 | Apply a deterministic gain or crop to A | Original digest remains identical; derivative has its own revision/blob and pinned parent, operation and parameters. |
| A04 | Branch twice from the same earlier revision, then advance one | Both branches resolve; other head and pinned references are unchanged; ancestry includes the earlier revision. |
| A05 | Add a revision from A to two projects | Both references remain resolvable after new edits; no redundant media required. |
| A06 | Blend two independent synthetic sounds, with layer A locked | Output records both source revisions and independent layer settings; editing the second layer does not change the first. |
| A07 | Attempt a missing-parent revision, invalid head update or invalid project reference | Rejected before catalog mutation; no dangling link. |
| A08 | Serialize and reopen the catalog offline | Stable IDs, references, branch heads, relationships, operation data and original bytes match. |
| A09 | Interrupt save before and after media publication and catalog commit | Old committed state remains readable or new complete state becomes visible; no committed reference is silently missing. Recovery identifies staging or orphan media without automatically deleting originals. |
| A10 | Move or restore a complete workspace into a new directory | Relative/content-addressed references resolve without the original absolute path; manifests validate bytes. |
| A11 | Deny microphone permission or interrupt mobile capture | No false success; previously saved material intact; retry path clear. |
| A12 | Export or later sync divergent histories from two devices | Both branches and provenance survive; no last-writer-wins loss of creative work. |
| A13 | Reopen a composite where a plugin/renderer is unavailable | Preserved rendered result remains accessible where captured; missing dependency explicitly shown. |
| A14 | Search for a sketch not attached to a project | Asset can be discovered and placed into a new context without changing its original identity. |

## Fixture requirements

Generate mono PCM WAV with known sample rate/length and deterministic values (e.g. silence, impulse, two distinguishable tones); include exact duplicate bytes under separate import names, deterministic crop and gain outputs, invalid/truncated files, metadata with Unicode, and a manifest of expected digests. Keep fixture generation reproducible without external audio. Add synthetic patch and MIDI fixtures later. Test repeated imports, multiple inputs, offline reopening, version migration, interrupted commits and portability.

A prototype may cover only catalog semantics (A02, A04–A08 in part). Do not mark byte-level, file durability, renderer, mobile or hardware scenarios passing until exercised in appropriate environments.
