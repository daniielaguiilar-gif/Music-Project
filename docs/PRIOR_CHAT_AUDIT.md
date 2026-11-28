# Retrospective discovery audit — prior conversations

Date: 2026-11-25. Based on retrieved prior-chat excerpts, not an exhaustive transcript review. Cross-checked against System Blueprint v0.1, hardware and platform specifications. Earlier design preferences are historical evidence, not automatic current requirements. Recent explicit direction (DAW first, lighter mobile, quick capture, AI deferred, local-first with eventual exchange) takes priority.

| Earlier discussion | User-originated idea | Blueprint gap / proposed disposition |
| --- | --- | --- |
| 2025-08-01 (touch-oriented music app) | Integrated synth, sampler, audio splicer, DAW; recorded/uploaded audio can be spliced into separate multitracks and transferred among tools | S01/S02/S04 cover parts; specify explicit audio-splicer workflow, distinguish user slicing/routing from approximate source separation. |
| 2025-08-01 | Left/right edge vertical swipe wheels; dedicated horizontal navigation zones; Vault/folders on left; hold/drag into Project Folder; wheel overflow, haptics, cursor, magnifier | S08 has touch but not these interaction ideas. Recover as mobile/touch prototype candidates; avoid OS gesture conflicts and maintain accessible alternatives. |
| 2025-08-01 | Touch synth with XY pitch/effect control, snapping, persistent locked notes, live feedback; deliberate lock gesture; later piano-roll/fretless input | Current XY concept is automation, not a playable expressive instrument. Consider playable pitch/timbre surface with free/snap modes, held/locked voices and clear release/panic; exact range, polyphony and axes provisional. |
| 2025-08-01 | Blank user-recordable pads, long-press upload, capture pad performance and transfer to DAW | Koala workflow covers much; retain direct pad performance capture and import gesture as candidates. |
| 2025-08-01 | Shared Project Folder persists after closing; clear confirmation and option to archive; drag/drop rather than metadata editing; custom folders, one file in multiple folders without duplicate, naming prompt and optional origin/user tags | Scratchpads and reference collections cover most. Add explicit archive/clear behavior and user folder membership. Naming preference conflicts with later frictionless capture: candidate immediate temporary name and optional later rename, no mandatory interrupt. |
| 2026-05-16 | Session Mode: guitar, pedal/button toggles recording, session track stored in filesystem | Add minimal no-song capture workflow and hands-free commands; verify supported footswitch/MIDI/keyboard hardware. Distinct from bounded retrospective capture and explicit journal capture. |
| 2026-05-16 | Creative drifting modes, random plugin/creative options; 'all the contexts the project exists in'; stream-of-consciousness design | Playground/usage index partially cover. Candidate opt-in rule-based discovery/variation within current workspace; preview and branch, preserve locked components. No AI dependency. |
| 2026-06-18 | 'open a room not a project'; interactive library-like room with references, prior uses and notes; session journals and video moments on alternate routes | Worlds, journal and history cover much. Candidate resume an interactive working context with tools/references/trays/selected material, not just timeline; journal references can follow branches. Clarify project snapshot vs UI context. |
| 2026-06-18 | Metadata creates additional views/folders, e.g. manufacturer; overlapping concepts cross-referenced | Implicit usage tags cover relationships but not faceted/generated collections. Candidate saved queries by source, manufacturer, instrument type, world, version/usage, with manual collections independent of physical files. |
| 2026-11-20 | Personal DAW/music organization tool for translation/recontextualization, dual preset layering and Photoshop-like locked layers | Already covered in flagship synth/device design; retain intentional layering and lock semantics in acceptance. Earlier standalone plugin reportedly coded by owner; do not assume its source is currently accessible or reusable. |

## Working-style evidence and implications

- User prioritizes low-friction capture outside DAW, quick coffee-table sketches, clean signal and tactile tools; avoids gear/setup becoming a prerequisite. Support no-project capture, recall hardware profiles, quick capture destination and configurable gestures. Actual compatibility and storage remain untested.
- User thinks in album worlds and artistic relationships, prefers preserving evolving material rather than finality ('songs are footprints, not checkpoints'). Preserve alternate paths and unfinished objects; support context-first listening and discovery.
- User likes layered, editable sound design and electronic/acoustic translation; interests include airy/brass/vocal textures, intentional phrasing, subtle dynamics, groove and nonconventional structures. Use these as workflow/learning fixtures and subjective prompts, not rigid defaults or style scores.
- User learns from physical first principles and causal relationships, wants rigorous theory kept intact, with decision guides rather than recipes. Separate optional musicianship and engineering learning tracks, then connect them through actual tools and listening experiments. Avoid flattening theory into presets or arbitrary artistic rules.
- User values both exploratory work and depth, modular navigation with detail on demand, and outside feedback rather than requiring them to enumerate all features. Keep research register and iterative review, distinguish requirements from candidates and test evidence.

## Proposed additions for next design review

1. Session capture and configurable hands-free record controls (S01/S05/S08).
2. Explicit splicer/region workflow and compatible extracted components (S01/S02/S04).
3. Contextual creative drift/variation recipes with locks and reversible audition (S02/S04/S06).
4. Playable XY/free-pitch touch instrument and gesture navigation prototypes (S02/S03/S08).
5. Reference-based custom collections and automatic saved metadata views, streamlined tray archival (S04/S05).
6. Room/context resume with relevant tools and journal references, independent of full project ownership (S04/S05/S06/S08).
7. First-principles learning tracks with decision guides and real device controls (S06/S07).

No old UI specification reinstated verbatim; mobile scope is reduced and specific wheel/gesture defaults remain proposals. No implementation, tests, new automation or architecture selection in this retrospective. See SYSTEM_BLUEPRINT for current responsibilities and BACKLOG for existing tasks.
