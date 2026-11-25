# Conventional DAW capability register

Status: initial research-backed coverage inventory, not a feature-completeness claim or implementation commitment. The owner wants a personal DAW with familiar core functions, independent research to avoid blind spots, and creative differentiators. Revisit the register as discovery advances; record evidence, implementation status, platform limitations, and deliberate deferrals. No feature below is marked implemented.

## Coverage inventory

| Area | Expected core capabilities | Further candidates to investigate |
| --- | --- | --- |
| Session and transport | New/open/save, play/stop/record, seek, loop, count-in/metronome, tempo/time-signature maps, markers, undo/redo | Multiple projects, sync to external clock, pre-roll, project templates |
| Recording | Mono/stereo and multichannel audio, MIDI, input selection, arming, monitoring, overdub, punch in/out, take lanes and comping | Retrospective audio/MIDI, independent capture taps, external instruments, cue mixes, recording recovery |
| Arrangement | Tracks, clips, groups, timeline, selection, split/trim/move/duplicate, snap, fades/crossfades, range editing, loop composition | Alternate arrangements, ripple editing, linked copies, reusable multitrack sections |
| Audio editing | Clip gain, pitch, reverse, consolidate, nondestructive trim/fade, time stretch, tempo warping, resampling | Transient editing, pitch correction, audio alignment, spectral editing, source separation |
| MIDI and composition | Piano roll, velocity, note length, quantize, transpose, CC editing, step sequencer, groove | Humanization, groove extraction, scale/chord helpers, expression/MPE, drum maps, notation/interchange |
| Instruments | Native synth, sampler, pads/drum instrument; presets and independently configurable instances | Flagship hybrid modes, multisample mapping, modulation, external plug-in instruments |
| Mixing | Fader, pan, mute/solo, groups, inserts, sends/returns, buses, meters, sidechain, gain staging, automation | VCA/control linking, pre/post taps, per-band routing, latency compensation, multichannel and cue routing |
| Effects | Native EQ, compressor/dynamics, limiter, gate, delay, reverb, filters, saturation, chorus/modulation, utility gain/phase | De-esser, transient shaper, pitch and spectral effects, convolution, adaptive flagship modes |
| Automation/modulation | Parameter lanes, drawing, recording, editing, read/write behavior and clear overrides | Per-clip modulation, macro mappings, reusable modulation graphs, automation editing modes |
| Rendering/interchange | Audio mixdown, stems, MIDI import/export, common audio formats, sample-rate/bit-depth selection, offline/real-time render | Dither, loudness measurement, batch render, clip/track bounce, freeze/unfreeze, third-party plug-in state and interchange |
| Hardware and operation | Device settings, sample rate, buffer size, MIDI mapping, keyboard shortcuts, device hotplug handling, file browser, zoom and navigation | Control surfaces, touch, USB interfaces, low-latency monitoring, multiple displays, accessible shortcuts |
| Reliability | Crash recovery, backups, missing-file relinking, project portability, stable references, safe undo, performance reporting | Dependency inspection, selective rendering, per-path CPU profiling, mobile sync, fault-isolated plug-in hosting |
| Listening and mastering | Level/peak metering, reference playback, export preview, basic stereo and mono checks | LUFS/true peak, spectrum, spectrogram, phase/correlation, A/B loudness matching, album sequence and mastering continuity |

Treat core functions as expected product coverage, not all required in first build. Each should eventually have an explicit status (unreviewed, planned, prototype, verified, deferred with reason). Distinguish widely shared fundamentals from advanced capabilities found in some DAWs.

## Initial external references (reviewed 2026-11-25)

- Ableton Live: [concepts](https://www.ableton.com/en/manual/live-concepts/), [comping](https://www.ableton.com/en/manual/comping/), [warping](https://www.ableton.com/en/manual/audio-clips-tempo-and-warping/), [routing](https://www.ableton.com/en/manual/routing-and-i-o/), [Capture MIDI](https://help.ableton.com/hc/en-us/articles/360000776450-Capture-MIDI). Reference for clip/arrangement workflow, take lanes, tempo manipulation, hardware routing and capture.
- Logic Pro: [user guide](https://support.apple.com/guide/logicpro/welcome/mac). Reference for alternatives, backups, take folders, Flex Time/Pitch, Flashback Capture.
- REAPER: [feature overview](https://www.reaper.fm/about.php), [user guide index](https://www.reaper.fm/userguide.php). Reference for multichannel routing, pre/post FX recording, flexible tracks, automation, batch rendering, customization.
- Bitwig Studio: [unified modulation](https://www.bitwig.com/userguide/latest/the_unified_modulation_system/), [bouncing to audio](https://www.bitwig.com/userguide/latest/bouncing_to_audio/). Reference for consistent modulation, hybrid workflows and device-stage bounce.
- Cubase: [audio alignment](https://www.steinberg.help/r/cubase-pro/16.0/en/cubase_nuendo/topics/parts_events/parts_and_events_tempo_matching_audio_alignment_c.html), [VariAudio](https://www.steinberg.help/r/cubase-pro/16.0/en/cubase_nuendo/topics/sample_editor_variaudio/sample_editor_variaudio_section_r.html). Reference for timing/pitch editing and harmonic workflow.

This is an initial documentary scan, not hands-on testing, a systematic market survey or direct user feedback. Future audits should include actual workflow demonstrations where available, community pain points with source attribution, other production paradigms (FL Studio, Studio One, Renoise, Pro Tools, hardware workflows, mobile tools), and owner evaluations. Adopt proven ideas where helpful; do not copy proprietary UI/assets/code. Record what is missing, not just what is interesting. No recurring research task activated here.

## Owner-specific coverage refinements

See [performance assistance](PERFORMANCE_ASSISTANCE.md) for prioritized loop comping, raw and assisted recording, quantize/humanize shortcuts, pitch and tempo adaptation, MIDI chord progression browser, pointer/touch automation and hardware integration. Keep these in the conventional DAW coverage inventory with personal interaction requirements; implementation and testing remain outstanding.

## Initial hardware acceptance targets

Prioritize Model 12, KeyLab Essential 49, MiniNova, and prospective P-6 integration; native vocoder is required. See [hardware and vocoder](HARDWARE_VOCODER.md) for documented capabilities, proposed mappings and limitations. Hardware compatibility remains unverified in runtime.
