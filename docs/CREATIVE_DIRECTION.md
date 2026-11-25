# Creative direction — workspace structure

Status: working product-design proposal, not final navigation or technical architecture. Owner explicitly clarified independent device instances and wants to continue creative direction before implementation details (2026-11-25).

## Creative principles

Autonomy: independently manipulate musical material and its components wherever meaningful.
Fluidity: move material between compatible methods, devices and contexts with minimal reconstruction.
Continuity: recover earlier creative decisions, states and original context.
Modularity: compose, separate and reuse sounds, layers, devices and processing chains.
Immediacy: begin making music without filing, naming or setting up unnecessary infrastructure.

## Proposed creative environments

- Production workspace: default DAW experience; recording, arranging, sequencing, mixing and automation.
- Sound workshop: focus on a recording, patch, layer, kit or chain independently of any finished song; work within a project or independently; audition, extract, layer, reshape and return.
- Material library: available from all workspaces; discover recordings, samples, presets, kits, phrases, chains and projects. Unfiled sketches remain discoverable.
- Creative history: contextual versions, alternative paths, original project and device state, compare and fork; integrated into object and project views, not an obligatory separate task.
- Signal/routing view: reveal connections when needed; ordinary creation should not require navigating a graph.

These are overlapping perspectives on shared material, not mandatory steps or isolated file systems. Proposed default is a familiar DAW with context-sensitive panels; exact layout, names and mobile interaction remain open.

## Two equal creative starting points

Project-first: compose or record, focus on an individual sound, explore alternatives and return it to the arrangement or keep it independently.
Material-first: discover or create a sound or fragment without a song in mind, develop it in a suitable instrument, then place it in a project when useful.

Both paths preserve context and allow unfinished ideas to remain valid musical objects. Do not require an asset to be assigned to a project or a workshop result to become a song.

## Independent control

A flagship device family provides a common toolset, not a shared preset or processing behavior. Each use may have independent parameters, algorithm/mode and processing state (e.g. upward vs downward compression). Linking controls or using an actual shared bus processor must be optional, intentional, and distinguishable from independent processing. CPU and scheduling trade-offs are deferred for engineering investigation.

## Next design questions

How should workspaces relate to each other in everyday use? What constitutes a reusable musical idea versus a project? Which controls and navigation patterns should be universal? How does the user discover related sounds without interrupting production? What should the first-open and mobile creation experiences feel like? Treat proposed answers as revisable until discussed.

See [vision](VISION.md), [DAW context](DAW_CONTEXT.md), [flagship devices](FLAGSHIP_DEVICES.md), and [signal decomposition](SIGNAL_DECOMPOSITION.md).

## Dual production views (owner direction, 2026-11-25)

Owner prefers the get-in/get-out dual-interface workflow exemplified by Ableton's Session and Arrangement views, but with loop-based idea generation rather than live performance as the primary intent. Proposed working labels: Idea View and Arrangement View. Both are faces of the same project, sharing tracks, devices, assets and relevant mixer settings; they are not separate project files. Sound workshop, library, history and routing are contextual tools accessible from either face, not additional compulsory primary pages.

Idea View is a persistent project scratchpad: record or import audio/MIDI clips, loop and audition independent alternatives, combine compatible clips, collect variations, and leave unfinished ideas uncommitted to song time. Proposed interaction: one action to toggle views; quick capture, clip duplication/branching, optional synchronized audition, save a combination of clips with its relevant state, and explicit placement or capture into the arrangement. Keep original sketches when developing an arrangement. Pull an existing arrangement excerpt back into Idea View for experimentation without changing the arrangement. Clearly distinguish shared clip source from placement-specific edits and project-wide versus local device changes. Define playback ownership and switching behavior later; do not silently overwrite an arrangement or its automation when auditioning ideas. Idea generation, not performance launch optimization, is the priority.

## Implicit tags through creative relationships (owner direction)

The library should surface real usage and provenance automatically rather than requiring the musician to manually tag material. A recording, sample, preset, kit, layer or other object should show which projects and sessions used it and enable jumping to those contexts. A preset that feels uninspiring in isolation can be rediscovered through earlier musical uses. Bidirectional navigation: from asset to origin/uses and from project to its constituent assets. Distinguish the exact saved revision from descendants, rendered derivatives, later revisions and related objects; do not imply an inferred relationship is a direct use. Distinguish currently referenced and historical/archived uses. Show project name, relevant revision, clip/track/device locator and date where available. Project preview or audition may be offered if captured and supported. Opening a prior use should offer its captured context and latest project as separate destinations. Do not require all assets to have projects.

Proposed discovery affordances: compact project-use count or chips while browsing; expand a contextual inspector for actual uses, related sounds, origin, versions, alternate paths, and captured snippets. Filter by project/session, instrument/source type, direct/derived relationship and date; optional manual notes/tags remain useful but not required. Discover co-used material via explicit recorded relationships (e.g. other sounds in a selected session) and label this as co-occurrence, not similarity or causal provenance. Avoid automatic recommendations obscuring the source evidence. This is a contextual discovery system, not a conventional tag taxonomy.

## Next discussion

The exact grid orientation, clips/scenes/combination semantics, cross-view behavior and default launch state remain open. Explore how individual ideas should relate to one another within a project and how to collect reusable groups (e.g. guitar phrase plus instrument chain or a groove of several clips), before settling UI or storage contracts.

## Correction: scratchpad tray and creative playground (owner direction, 2026-11-25)

This section supersedes the earlier treatment of Idea View as the project scratchpad. The owner distinguishes temporary/retrievable material from a dedicated idea-generation experience.

### Scratchpad as a browser destination

A lightweight drop area or browser collection, adjacent to Library/Project Files, accessible from multiple screens. Drag a loop, recording, sample, preset, device chain or compatible idea into the tray and retrieve it elsewhere without exporting, naming a project or interrupting work. Preserve the relevant source revision and context when capturing it. Removing a tray entry should not delete its underlying material. Project-scoped and cross-project personal trays are candidate options, not settled requirements. Do not require a full-screen clip grid, arranging, categorization or naming just to retain something.

### Creative playground (working name)

A distinct screen for small-scale, prompt-driven creative practice and idea generation, rather than performance or full-song production. The user can enter with no project, choose or receive an open-ended prompt such as "Make this sound more yellow," then manipulate an initial sound with the actual native DAW tools. This is a creative exercise, not a substitute for the production environment. Provide a source from generated material or the user's chosen library/scratchpad; optionally start empty. Candidate flow: choose/refresh prompt, audition source, experiment with tools, compare original and variants, optionally reflect, save an independent sound/preset/chain or drop it into scratchpad, and exit. Retain prompt, meaningful steps, editable state and origin links as creative context when saving; do not require a song project.

Candidate prompt families: subjective translation (color, texture, scene, feeling), technical technique practice, constraint-based exploration, recontextualization of old material, and sound matching or analysis. Difficulty, duration, guided hints and constraints should be opt-in. Subjective prompts do not have an objectively correct answer; avoid assigning numerical creativity scores or judging a user's interpretation. Technical exercises can optionally verify explicitly measurable targets without equating correctness with artistry. Hints should encourage experimentation before giving a recipe. The playground can suggest possibilities without automatically doing the sound design. Avoid gamification that imposes completion, streaks or mandatory progression. An unrestricted exploratory session can continue beyond the prompt.

The DAW's production interface remains central. Retain the desire for quick switching and loop-based composition, but whether a separate clip/loop production view is still needed, and how the playground relates to that view, are open. Do not force the scratchpad into the primary navigation or conflate a prompt exercise with a project. No UI, DSP, prompt-generation or storage implementation selected.

### Global WIP scratchpad (owner clarification)

Provide two scratchpads: a project-scoped tray for material kept close during production, and a persistent global tray accessible across projects and creation screens for actively developing ideas. The global tray is a running creative workbench, not the entire archive or a mandatory task list. A sound, recording, clip, preset, kit, chain or compatible experiment can be placed there and resumed in its editable context without creating a song or manually locating its origin. Retain meaningful versions and links to originating project/session where applicable. Moving or removing a tray entry must not silently delete underlying assets or historical context. The library remains the wider durable collection. Proposed affordances: resume last edited state, inspect versions, open with, move/copy references between trays, optional pinning and ordering; no required completion, deadline or status taxonomy. Whether edits update the active WIP entry automatically or require explicit promotion remains open; project placements and archived revisions must remain pinned unless intentionally changed.

## Owner-endorsed expansion

The owner endorses the earlier brainstorming ideas (creative palettes, comparison, retrospective capture, contextual audition, reusable assemblies, sound dissection, references, rediscovery, alternatives, workspace layouts) for exploration. Albums/worlds, accurate pre/post signal visualization, separate customizable aesthetic listening visualizer and retrospective capture are specifically emphasized. See [musical worlds](MUSICAL_WORLDS.md). Maintain a [conventional DAW coverage inventory](DAW_BASELINE.md) informed by external research; owner workflow remains primary. Specific interaction choices are still proposals.

## Performance assistance and automation (owner direction)

Owner prefers repeated-loop take capture and selective comping in the style of Logic; record-time quantization with raw performance preserved; accessible quantize/humanize shortcuts; optional closest-pitch correction for quick sketches with original audio retained; chord/scale and tempo-aware material adaptation; draggable MIDI chord progressions; and smoother controller-free automation alongside hardware support. See [performance assistance](PERFORMANCE_ASSISTANCE.md) for working requirements and proposed interactions. Separate MIDI timing, audio warping, monophonic correction and polyphonic adaptation. No algorithm or UI finalized.

## Portable creation and further workflow discovery

Owner clarified a deliberately lighter mobile companion centered on creative-file access and reduced DAW functionality. See [workflow discovery](WORKFLOW_DISCOVERY.md) for proposed platform boundaries and additional composition, recording, audio editing, mixing and album listening ideas informed by official external references. These new features are candidates for discussion, not settled requirements.

## Creative journal (owner direction)

Owner endorsed further workflow ideas, especially the connected listening notebook, and requested vlog-style video documentation of creative decisions and a fast recording shortcut. See [creative journal](CREATIVE_JOURNAL.md) for proposed contextual text/voice/video/screen capture, retrieval and mobile listening workflows. Capture is optional, explicit and separate from song audio. Exact modes, bindings and UI remain open.
