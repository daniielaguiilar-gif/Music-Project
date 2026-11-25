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
