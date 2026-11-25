# Audio device reliability gate

Owner identifies drivers as primary concern, 2026-11-25. Physical audio-device proof is an early gate before expanding the DAW UI. No custom kernel drivers. Windows: Model 12 manufacturer ASIO, WASAPI shared/exclusive as optional distinct paths. Mac: Core Audio. iOS: Core Audio/AVAudioSession with permission, route and interruption handling. JUCE first native adapter candidate; Tracktion comparison remains open. Verify SDK licensing before integration or distribution; no license accepted or dependency installed.

Model 12 multichannel target: up to 12 inputs (10 input channels plus main mix L/R) and 10 outputs at 44.1/48 kHz; verify mode, actual channel labels and USB return configuration, driver/firmware, control surface coexistence. Query actual supported formats and buffers. Single clock/interface first. Keep MIDI/control separate.

## Contract
Separate device negotiation, lifecycle and notifications from the processing graph. Preallocate callback buffers; no blocking locks, file I/O, allocations, UI or logging in owned callback. Bounded control/capture queues and explicit discontinuities. Distinguish actual negotiated settings, reported and measured latency, callback load and xruns where observable. Explicit routes, default monitor off, safe mute on invalid route, no silent device substitution; preserve and label interrupted takes. Revalidate and explicitly resume after device changes. Direct monitoring and software monitoring must remain distinct.

## Physical test gate (proposed)
- Native diagnostic build: enumerate device APIs, channels, sample rates and supported buffer sizes; display selected and actual settings. No auto playback or recording.
- Verify low-level output signal and individual input channels, with monitor levels reduced and no automatic input-to-output loop; avoid main-mix feedback.
- Test duplex capture/playback and exact frame count, driver-reported versus measured round-trip latency, 44.1/48 kHz and supported 64/128/256/512-frame settings. Compare existing DAW on same hardware. Proposed baseline 30 minutes without observed dropouts at stable settings on each primary desktop OS. Attempt 128 frames or lower only when stable. No guaranteed latency.
- Use proper line-level loopback only, never amplified speaker output into input; avoid feedback. Test busy device, disconnect, replug, format change, sleep/wake, interruption and recording failure. Log OS/driver/firmware, rates, channels, latency, xruns, duration and failures. No device exposed here.

Sources: https://www.tascam.eu/en/downloads/model12 ; https://docs.juce.com/master/classjuce_1_1AudioIODeviceType.html ; https://docs.juce.com/develop/classjuce_1_1AudioDeviceManager.html ; https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/low-latency-audio ; https://developer.apple.com/documentation/avfaudio/avaudiosession ; https://developer.apple.com/documentation/avfaudio/responding-to-audio-route-changes ; https://www.steinberg.net/developers/ .

## Evidence
[Native boundary experiment](../experiments/audio-boundary/probe.cpp): g++ C++17 -O2 -Wall -Wextra -Werror and separate UBSan build passed same eight synthetic check groups. Exact committed blob 8f169fb371f96bfdfd2776fddec799a93f210859. Explicit 12-in/10-out mapping, disconnect mute, prepared block mismatch, channel mismatch, invalid settings, nonfinite input, explicit reprepare/clamp and in-place alias. Single-threaded, preallocated scratch; valid buffer contract required; no physical driver, audio callback, concurrency, latency, audio output or native platform builds tested. Clamp is probe safety only, not DAW DSP. Next build actual native diagnostic adapter with compatible dependencies. MP-006 physical acceptance remains gated on device evidence.

## Diagnostic increment

[Device diagnostic](../experiments/device-diagnostic/README.md) adds opt-in JUCE console source and build recipe, seven passing synthetic C++ groups and real read-only PortAudio enumeration (ALSA/OSS, zero devices). Native JUCE configuration failed due missing dependency and network DNS restriction. No native executable, ASIO/Core Audio proof or physical audio yet. Prioritize successful native build and device validation next.

## Owner deferral

Physical device testing deferred for now at owner request, not waived. Native compilation passed on Windows and macOS in [CI run 45658174703](https://github.com/daniielaguiilar-gif/Music-Project/actions/runs/45658174703); no device streams opened. Continue native transport, storage, musical events and recording-path development on generated fixtures. Do not represent the DAW as hardware-verified until physical tests occur.

## Session I/O increment

[Session I/O](../experiments/session-io/README.md) extends the existing native session renderer with generated-input capture, queue and fault-state checks (eight groups optimized/UBSan; four take persistence cases). Disconnect/rate mismatch/invalid input simulations preserve completed prefix and mute output. No device opened, new Windows/macOS build or latency measurements. Must verify callback cessation notification, channel mapping, priority stop and status handoff before physical acceptance; owner deferral remains in effect.

## Priority stop/status increment

[Controlled wrapper](../experiments/session-io/README.md#priority-transport-and-concurrent-status-increment) tests queue-independent Stop, coherent status and explicit quiesced disconnect, using synthetic blocks only. Stop is acknowledged at an observed block boundary; the adapter must quiesce processing and notify on device cessation without relying on a future callback. Physical routing, callback lifecycle, real-time timing, platform verification and hardware acceptance remain open.
