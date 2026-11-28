# Extended discovery — sequencing, sampling, learning and workflow

Status: research-derived candidates for owner discussion; not approved scope or implemented behavior. Official documentation reviewed 2026-11-25.

## Sequencing and instrument programming

- Immediate step grid, piano roll and optional detailed event inspector should represent the same underlying musical events wherever compatible. Preserve kit, pattern and captured performance as distinct reusable objects. Per-event pitch, velocity, timing, duration, probability, repeat, sample selection and compatible device parameter overrides. Support conditional triggers, independent lane length and optional Euclidean rhythm proposals; retain deterministic seed and explicit realized event sequence for replay/export. Distinguish event-level overrides from continuous automation and modulation; restore normal values according to explicit precedence. Avoid mandatory complexity.
- Reusable instrument phrases: a pad/key may trigger an editable rhythm, chord or melodic phrase rather than only a single sample; keep phrase and instrument references independent. Define polyphony, note-off behavior, timing and nested-trigger limits.
- Candidate reference workflows: [FL Studio Channel Rack](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/channelrack.htm), [Digitakt II](https://www.elektron.se/explore/digitakt-ii), [Renoise Phrase Editor](https://tutorials.renoise.com/wiki/Phrase_Editor), [Bitwig Operators](https://www.bitwig.com/userguide/latest/operators/) and [operator functions](https://www.bitwig.com/userguide/latest/operator_functions/). Inspired by these tools; no copied proprietary code/UI.

## Sampling and resampling

- Quick record into an empty pad or sampler slot, drag existing audio to pad, manual/transient/grid slicing, nondestructive start/end/loop, reverse, tuning, fades, choke/voice policies, velocity layers and round robin. Play chromatically or map across pads. Multiple interpretations of the same recording can coexist.
- Render selected pad, band, device, loop or mix into a new sample from a clearly indicated tap. Preserve original and version/context link; capture tails and latency as appropriate. Resample into a new slot and continue developing without breaking existing dependencies. A captured texture or phrase is immediately eligible for scratchpad and world palette.
- Candidate references: [Koala sample screen](https://manual.koalasampler.com/mobile/4-sample/), [Koala quick guide](https://manual.koalasampler.com/mobile/3-quick-guide/), [Ableton racks](https://www.ableton.com/en/manual/instrument-drum-and-effect-racks/), [instrument reference](https://www.ableton.com/en/manual/live-instrument-reference/). Koala's direct resample-to-pad workflow is especially relevant to mobile and low-friction capture.

## Learning and intelligent assistance

- Extend playground with optional learning paths, ear training and reference matching: identify differences, reconstruct an envelope or timbre, predict an EQ change then listen, build a groove, compare voicings and explain choices. Keep subjective prompts non-graded. Technical comparisons can use clearly defined measurements; reference match is not a measure of artistic worth.
- Use actual device controls and saved personal sounds in exercises, plus generated fixtures where useful; save results as editable assets. Optional progressively revealed hints, annotated pre/post analysis and brief reflection; link relevant reference material. No mandatory curriculum/streak/points.
- Optional assistive search: evidence-backed project use, similar timbre candidates, source analysis and chord/tempo estimates with confidence, related journal notes/transcripts, suggestions for experiments. AI is not required for deterministic search/analysis. Any generative or external model use must be opt-in, previewable, distinguish suggestions from facts and preserve original state. No automatic destructive edits, cloud upload or mandatory subscriptions. No AI service selected.
- References: [Ableton Learning Music](https://learningmusic.ableton.com/), [Learning Synths](https://learningsynths.ableton.com/), [Learning Synths playground](https://learningsynths.ableton.com/en/playground).

## Interaction and overlooked conveniences

- Unified command search with context-aware actions; customizable shortcuts, mouse modifiers, MIDI bindings and optional named action sequences (e.g. capture recent audio, open in sampler, add to WIP tray). Show destructive steps and support undo/preview where feasible. REAPER's [action/script integration](https://www.reaper.fm/sdk/reascript/reascript.php) and [user guide](https://www.reaper.fm/userguide.php) are references. Expose consistent commands rather than requiring scripting.
- Contextual defaults: preferred device starting state, last-used input profile, favorite destinations and workspace restoration. Optional keyboard-first and touch layouts; keep common actions obvious.
- Additional blind-spot candidates: tap tempo, free-time capture, count-in, tuning, click/cue customization, mono/phase checks, sample-rate conversion, file format and export profiles, plugin scanning/failure recovery, relink missing media, undo across edits, disk/resource diagnostics, accessibility, portable backup and recovery. Reconcile against baseline rather than duplicating feature systems.

## Consolidation gate

A feature inventory is now broad enough to begin a first consolidation while discovery stays open. Separate owner-explicit requirements, endorsed directions, researched candidates and engineering assumptions. Organize features by shared underlying capabilities and workflows; identify prerequisites, non-goals and platform-specific limits. Map recent features to engineering backlog and acceptance tests before scheduling implementation. Run realistic workflows (quick studio sketch, independent sound creation, album production/listening, mobile capture/handoff, hardware recording, original context restoration), noting remaining gaps. Select initial integrated slice and stack only after evidence. External feedback is still documentary, not a community survey or hands-on test.
