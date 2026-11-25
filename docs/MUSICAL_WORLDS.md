# Musical worlds, listening environments and flow

Status: owner-endorsed creative direction; particular UI and behaviors are proposals. Related [creative direction](CREATIVE_DIRECTION.md), [DAW context](DAW_CONTEXT.md), [baseline register](DAW_BASELINE.md).

## Worlds

The owner thinks in musical worlds rather than isolated songs: albums should have cohesive audioscapes and shared sonic vocabulary across compositions. A World is a proposed optional creative context above/across projects, not a required folder hierarchy. It may exist before songs or be used for an album, a collection, or an exploratory atmosphere. Projects remain independently editable; world membership and cross-world reuse are possible without moving originals.

Candidate world contents: project references, curated album palette (recordings, synth presets, kits, device chains, phrases, textures, reusable assemblies), references and artistic notes, optional shared visual identity, and album sequencing/listening with chosen renders or project states. Include palette versions and show use across songs. Reuse pinned assets by default; evolving the palette must not silently change historical songs. Cohesion is a creative aid, not a restriction or automated style score. Album-level transition listening, cross-song comparison and shared processing references are proposals, not requirements for global linked audio state.

## Comparison and analysis

Owner wants closer analysis of versions and pre/post processing, e.g. visualizing compression. Make analysis accessible at compatible device/track/clip/bus/band taps and archived versions. Candidate tools: time-aligned input/output waveform overlay or split view, oscilloscope, amplitude envelopes, gain reduction trace, spectrum/spectrogram, peak/RMS/loudness, stereo correlation and phase, A/B audition, optional loudness match, zoom/freeze and captured comparison snapshots. Label capture points, time alignment, latency, scale, averaging and gain normalization; level matching for listening is distinct from raw measurements. Compression example should show actual processed signal and gain reduction rather than a decorative waveform; no implication of correctness based solely on plots. Difference/null listening only when comparable and aligned. Analysis should not mutate production state and must be optional/bounded for performance.

## Atmospheric listening visualizer

Separate from analytical monitoring, an optional aesthetic listening mode that uses audio-reactive motion, customizable colors, gradients, textures, backgrounds, intensity, sensitivity and motion style to establish the tone of a project/world. Candidate saved visual themes per world/project with independent overrides, clean playback/full-screen display, secondary monitor support, reduced-motion/static option, and optional display of track title/lyrics. Visuals should not alter audio or imply a calibrated measurement. A calm listening mode should support reflection rather than demand editing. Preserve visual theme as creative context when desired; no mandatory visual design.

## Retrospective capture and flow

Owner considers retrospective capture major. Provide opt-in, visible, bounded rolling audio and MIDI capture where supported, at selected recording inputs or processing taps, with a fast shortcut to retain a recent interval in project or global WIP scratchpad or library. Capture timestamps, source/tap and relevant editable context; distinguish raw audio, processed audio and recorded MIDI. Never silently record microphone inputs; retention, device permissions, memory/disk limits and behavior on transport/engine changes must be explicit. Captured audio can preserve a moment without necessarily reproducing all dynamic state. Explore safe implementation later.

Other flow aids endorsed for investigation: contextual A/B audition and temporary replacements, reusable multitrack assemblies, sound dissection/characteristic transfer, reference desk with timestamped notes, rediscovery of unused material, project alternatives, configurable workspaces. Avoid treating each as a separate compulsory page. Both scratchpads remain readily accessible. Default conventional controls and shortcuts, quick capture, drag/drop and minimal setup matter more than a feature count. Personal owner workflow has priority; external references expose blind spots rather than overriding it.
