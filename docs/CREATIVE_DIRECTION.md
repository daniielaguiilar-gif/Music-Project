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
