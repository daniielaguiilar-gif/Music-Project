# Native device diagnostic, first increment (MP-038)

2026-11-25. Source prototype, not a released executable or driver certification. The test core and native adapter are separate. No driver/SDK downloaded, installed or bundled. No production framework selected.

## Evidence

Linux: `g++ -std=c++17 -O2 -Wall -Wextra -Werror core_checks.cpp -o core_checks && ./core_checks` and a separate UBSan build passed the same seven groups. Release CMake/CTest: 1/1 test target passed (contains those seven groups, not an additional independent test). Exact locally tested source blobs: probe_core.hpp 174164d2c5431eefa93f1b893bbfbf2f7510e448; core_checks.cpp ad58bcfcb8b264a17508888d41508570e1e46d4a; CMakeLists.txt 37562db55ee36a0b9662e083f84a818cb28f5433. Tests cover selected channels, -30 dBFS bounded tone and ramp, capture, exact frame count/end silence, missing/invalid input, fault mute, capture-only/in-place alias and invalid settings. Synthetic single-thread callback invocation; no thread safety/performance or physical device proof.

`python host_scan.py` invoked actual installed PortAudio V19.6.0-devel revision 396fe4b6699ae929d3a685b3ef8a7e97396139a4. ALSA and OSS host APIs enumerated; zero devices. Backend stderr contained ALSA/JACK diagnostics; enumeration returned successfully. No stream opened. Exact tested host_scan.py blob 97e54d0b9214636ed16da435237a8ee2727b1b13. PortAudio is a read-only independent diagnostic, not replacement production backend. On Windows its ASIO support depends on installed library build.

Attempted native CMake configuration with MP_BUILD_NATIVE=ON: failed at find_package(JUCE), no JUCE installed. Network Git fetch failed DNS resolution. Native adapter has NOT compiled or run. No access to Model 12, ASIO, Core Audio or physical audio in this environment.

## Build recipe

From this directory:
```
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

For native target, obtain compatible JUCE separately after reviewing applicable licensing; use installed JUCE package or MP_JUCE_SOURCE pointing to checked-out source. This recipe is not yet verified with JUCE:
```
cmake -S . -B native-build -DMP_BUILD_NATIVE=ON -DMP_JUCE_SOURCE="/path/to/JUCE"
cmake --build native-build --config Release --target music_device_diagnostic
```
For Windows ASIO evaluation enable MP_ENABLE_ASIO=ON only with a compatible JUCE/SDK configuration and licence. Recent JUCE versions may supply ASIO headers; older versions may require a separately configured SDK. Pin dependency version after successful build. Install Tascam manufacturer driver separately. No auto fetch or licence agreement.

## Proposed native CLI (after successful target build)

- `music_device_diagnostic list`: enumerate exact API and device names. No stream started.
- `music_device_diagnostic inspect "API name" "input device name" "output device name"`: construct selected device and report advertised channel labels/rates/buffers; no test signal or recording started. Driver-specific discovery/initialization side effects possible.
- `music_device_diagnostic run "API name" "input device name" "output device name" 48000 256 0 0 2 --confirm`: explicit short capture and tone probe on selected zero-based channel indices. Replace placeholders and settings with actual enumerated/supported values; not a verified Model 12 command. Use "-" for unused device and -1 for unused channel. Same name required for duplex in this initial prototype. No fallback routing. Reduce physical monitor volume first, disable input monitoring, avoid feedback. No live input-output monitoring. Report actual negotiated format, reported latency, captured frames/peak/RMS and xrun counter or unavailable. Captured samples held in memory and discarded on exit. No file export or measured round-trip latency yet. Run fails on negotiated settings mismatch, callback restart, invalid data, incomplete frames or reported xruns; unsupported xrun counter is explicitly unavailable, not proof of no dropouts. Bounded 1–30 s diagnostic, not sustained test. Timeout requires device start/stop return normally; no out-of-process watchdog.

Adapter reviewed against JUCE API docs, not compiled. Validate channel-array semantics with actual backend and confirm startup/shutdown behavior before relying on it. Callback core assumes serial callbacks and valid nonoverlapping output buffers; no lock-free atomic/performance proof, no concurrency testing, and an asynchronous fault may race a current block. No persistent recordings. Actual driver build, selection, duplex, full channel matrix, loopback latency and long soak tests remain open.

References: https://docs.juce.com/master/classjuce_1_1AudioIODevice.html ; https://docs.juce.com/master/classjuce_1_1AudioIODeviceCallback.html ; https://docs.juce.com/master/classjuce_1_1AudioIODeviceType.html ; https://portaudio.com/docs/v19-doxydocs/api_overview.html . See docs/AUDIO_DEVICE_GATE.md.
