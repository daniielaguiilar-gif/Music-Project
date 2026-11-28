# Platform-neutral acceptance scenarios (MP-003)

Status: initial test specification. Use generated fixtures, never the owner's private media. Test actual bytes, metadata and link integrity separately.

## Active scope filter (2026-11-28)

The active application target is Windows desktop only. Mobile/iOS and macOS scenarios retained below are historical/deferred requirements, not current implementation work or CI targets. In particular, do not resume mobile-specific A45, A49 or A52 without explicit owner direction. MP-039 computer-keyboard MIDI remains deferred by the owner. The active Windows UI revision scenarios added at the end of this document are specified but not yet executed.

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

## DAW-first context scenarios (not yet executed)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A15 | Import clip, set gain and transport, play/seek/stop | Generated fixture audio matches expected output and playback state; source bytes unchanged. |
| A16 | Open raw recording in sampler and processed render in pads or granular tool | Compatible adapter references chosen pinned revision, independent device state, source relationship preserved; unsupported types are explained. |
| A17 | Save project with clip, device chain and automation, then alter current project | Original asset's Open with project restores captured snapshot, not latest head, highlights origin and leaves current state intact. |
| A18 | Fork archived project and change filter/device | New project/branch changes only its own state; old snapshot remains resolvable. |
| A19 | Restore snapshot containing missing plugin or version mismatch | Missing dependency explicitly reported; supported state and saved render available; no claim of exact editable restore. |
| A20 | Restore project with buses, sends and sidechain | Captured routing and device state restored when supported; isolated wet render not mislabeled as entire contextual mix. |
| A21 | Save asset from unsaved project and restart after subsequent changes | Creation event links to committed recoverable origin snapshot; latest and original are distinct. |
| A22 | Interrupted state capture or missing media | No false successful origin link; recovery flags unresolved dependencies; previous committed snapshots remain intact. |
| A23 | Export archived context to another location | Manifest and available media/state closure validate; missing external dependency listed. Independent backup restoration tested separately. |
| A24 | Continuous parameter gesture during playback | History coalesces edits without blocking audio thread; measure underruns and persistence latency; no per-sample full snapshots. |
| A25 | Open asset originally captured without a project | Compatible audio tools available; no fabricated original project; later uses navigable. |

## Flagship device scenarios (proposed; not executed)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A26 | Switch synth layer B from subtractive to granular and back | Mode-specific state restored; locked layer A unchanged; incompatible modulation shown explicitly. |
| A27 | Save kit revision 1, replace pad sample, save revision 2 | Older kit and projects pin earlier sample mapping, pad processing and settings; no silent update. |
| A28 | Open earlier preset with missing sample or engine | Exact editable restoration status reflects dependency availability; render fallback labeled accurately. |
| A29 | Configure graphic band layout and dynamic band or linear-phase mode where supported | Interface distinguishes independent attributes; response and latency measured; unsupported combinations surfaced. |
| A30 | Change device mode during playback | No unintended mutation of saved state; safe handoff and latency/automation behavior verified with audio tests. |
| A31 | Browse versions of recording, preset, kit and rack | Correct object-specific history, dependencies, source/project context and non-destructive restore or reuse options. |

## Frequency decomposition scenarios

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A32 | Split and sum unchanged bands | Reconstruction and latency meet documented tolerance; test impulse, tones, noise and stereo. Offline mono FIR subset passed in [experiment](../experiments/band-split/README.md); other checks pending. |
| A33 | Compress only high band and leave other bands dry | Other branches unmodified before recombination; compensation aligns paths; actual compressor and streaming checks pending. |
| A34 | Render a low band and open with sampler or synth | Pinned source, crossover, capture point, settings and project snapshot recoverable; original unchanged. |
| A35 | Change crossover points or route a band during playback | Safe graph transitions, no unintended feedback, no blocking audio callback; measure performance and artifacts. |

## Consolidation scenarios (proposed; not executed)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A36 | Trigger a mapped action via keyboard, menu or hardware adapter | Same intended action and scope; text field input unaffected; conflicting assignment reported. |
| A37 | Record loop takes with quantization enabled; comp portions | Raw takes/events unchanged; assisted version and editable comp available; source references pinned. |
| A38 | Capture recent audio into empty pad, resample into another, reuse pattern with another kit | Original retained; distinct derived sample; pattern, kit and capture relationships resolve. |
| A39 | Apply musical operators and render events | Raw phrase unchanged; transform settings and realized events recoverable; explicit deterministic replay where supported. |
| A40 | Put an asset in both trays, remove one reference, update world palette | Other references and original survive; pinned project uses unchanged; exact and historical uses distinguishable. |
| A41 | Save listening note or video journal on an earlier mix | Entry stays attached to pinned context after editing; recording visibly authorized; not mixed into song. |
| A42 | Compare input and output of a device with latency | Aligned and labeled measurements reflect actual signals; preview doesn't alter production state. |
| A43 | Route two sources to vocoder, capture output | Independent sources and settings preserved; actual envelope transfer verified; no claim of physical hardware recall without tests. |
| A44 | Complete projectless playground exercise and reuse result | Editable result and prompt context retained without song required; original unaffected. |
| A45 | Open unsupported desktop processing chain on mobile and edit compatible material offline | Unsupported state preserved; fallback clearly labeled; exchange retains divergence without destructive replacement. |

## Recovered-concept scenarios (specified, not executed)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A46 | Start/stop a projectless session using a supported mapped control | Source, take, session context retained; no mandatory project/name; failed recording flagged; physical hardware test required. |
| A47 | Extract region or band in splicer and open compatible tool | Source revision, selection, transform and independent result preserved; approximate source separation distinguished. |
| A48 | Preview a randomized variation with locked layer | Locked parameters/state unchanged; original and pinned uses unaffected; branch explicit and realized result recoverable. |
| A49 | Play snapped/free pitch and lock notes on touch surface; interrupt app | Independent voices and clear release/panic; no stuck notes; alternative accessible controls; physical device test. |
| A50 | Add file to multiple curated and generated views; clear/archive tray | Reference operations do not duplicate or delete media; saved query membership computed from metadata; archival context remains accessible. |
| A51 | Reopen earlier room while newer project edits exist | Correct pinned musical context, compatible view/reference restoration, explicit missing dependencies, unsaved work protected. |
| A52 | Use edge navigation or precision controls on mobile | Intentional gestures, no accidental destructive action, OS conflict/permission handled, accessible alternative. |
| A53 | Complete a first-principles exercise using actual device | Optional guidance, accurate measurement where used, no mandatory artistic score; original and editable result preserved. |

## Audio device gate (hardware tests pending)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A54 | Open Model 12 over ASIO or Core Audio | Actual negotiated channel map, rate and buffer verified; duplex capture/playback tested. |
| A55 | Sustain audio and measure loopback | Measured round-trip latency, xruns and stable settings recorded. |
| A56 | Disconnect/change format during recording | Safe stop/mute, preserve interrupted take, no silent rerouting, explicit validated restart. |
| A57 | Exercise callback and overload | Bounded queues and visible discontinuity; no blocking or allocations in owned callback; synthetic boundary partial evidence only. |

## Musical typing (proposed, hardware/GUI pending)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A58 | Enable musical typing in projectless session, play chord, shift octave while holding a note | Correct independent note-on/off, adjustable velocity, no repeated key retrigger, original held pitch released; raw performance recordable. |
| A59 | Switch instrument, focus text editor, invoke modified shortcut or lose focus | Typing releases original destination voices, no accidental note or command, safe panic, typing mode visible; actual OS integration required. |


## Owner-requested Windows arrangement UI scenarios (specified; not executed)

| ID | Given / action | Expected outcome |
| --- | --- | --- |
| A60 | Start playback, pause, resume, scrub and stop while the ruler is in Beats mode at each supported subdivision. | A persistent readout exposes bar, beat and subdivision, identifies the active subdivision resolution, updates while playing and after scrubbing, holds its position while paused, resets to the start on Stop, and never labels Paused as Stopped. |
| A61 | Save a MIDI mapping set under a user name, duplicate it, edit the copy, switch between it and a factory hardware profile, close and reopen the app. | The selected mapping set and its assignments persist; editing a duplicate does not mutate its source; factory profiles remain available; existing legacy mappings load without migration loss. |
| A62 | Expand and collapse the mixer with multiple tracks and existing lane controls configured. | Track/channel height remains stable; the original track strip and Volume, Pan, Mute, Solo and Color controls remain visible; the strip shifts right as new mixer controls reveal to its left; timeline content and scroll position remain intact. |
| A63 | Assign different audio inputs to two tracks, record, disconnect an input, then retry with no input selected and with permission denied. | Each track retains its own validated input or stereo pair; the app distinguishes no selection, disconnected endpoint and permission failure; no silent rerouting or track-number-to-input-number assumption; legacy global input settings remain readable. |
| A64 | Apply a parameter lock and an effect to one step while another note overlaps on the same track. | The lock affects only its intended event/step; isolated event FX do not alter other overlapping notes or tails; track-level automation remains a separate scope; the original pattern and prior revisions remain recoverable. |
