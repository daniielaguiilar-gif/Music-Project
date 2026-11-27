# Session playback and capture boundary experiment

2026-11-25. MP-006/007/008/011/031/038. Device-independent C++17 core wraps the existing native session mixer. A bounded single-producer/single-consumer queue (32 commands) rejects new commands when full. Prepared capture buffer, explicit start/finish, selected mono input, stereo arrangement playback, no automatic input monitoring. Commands applied between blocks. Capture-before-output-clear supports input/output aliasing; output buffers must be valid and disjoint. Fault latches on reported disconnect, format mismatch, oversized block or invalid selected input, pauses playback and marks active take interrupted. Finalized take can be copied only after quiescence. A full buffer retains its prefix. No new device access, keyboard capture or physical MIDI.

Off-callback persistence: generated C++ fixture simulates disconnect and serializes completed prefix into a narrowly defined mono IEEE float32 WAV. Python bridge validates this exact layout at 48 kHz, stores original bytes and separate PCM16 media in existing content-addressed Store, and saves independent take identity with context, input channel, frame count, sample rate and completion status. Reopen verifies hashes, header, metadata and deterministic derivative. Identical sample bytes can be deduplicated without merging take identities.

## Reproduce
From repository root:
```
cmake -S experiments/session-io -B session-io-build -DCMAKE_BUILD_TYPE=Release
cmake --build session-io-build
ctest --test-dir session-io-build --output-on-failure
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/session-io/capture_fixture.cpp -o capture-fixture
python experiments/session-io/capture_checks.py ./capture-fixture -v
```

## Evidence
Eight C++ check groups passed with optimized g++ C++17 build and separately UBSan (-O1 -fsanitize=undefined -fno-sanitize-recover=all); Release CTest passed 1/1. Checks: queue saturation and 100,000 concurrent FIFO deliveries, transport and end padding, explicit capture/no monitoring/finalized take protection, in-place input capture, full buffer prefix, simulated disconnect and latched mute, missing input/nonfinite sample/rate change, block bounds/settings/output clamp. Four Python integration checks passed (0.764 s), each running real native fixture subprocess and using temporary files: exact original/PCM16 conversion, separate take identities, separate-process reopen, invalid/corrupted data rejection. Verified matching committed Git blobs: core.hpp e17c7ca82be9d91fe197ca636f11e4e35428de8e; checks.cpp 3fc14760513954f6cd1e85fa3150bd2bc6342a4f; CMakeLists.txt 18729ce48d28ac631de4f4015042c504c1949ea6; capture_fixture.cpp 3512e9361c6ae71c462e582fb3d05b4a820c6be8; capture_store.py fea378db5963a61a9adca9df83418d3103d5a240; capture_checks.py eb4c0de92bd34f26d4a63a71f57b652717c1cbb4. Local dependencies matched existing engine.hpp e5e2cadc5baa401061a178c8fad8faebc7320020 and slice.py 991b2a55dea2d009581c450ae878d93e49cc4f4a.

## Limits and next gate
No actual device callback, OS driver, GUI transport binding, recording button or live device stream. No new Windows/macOS build. Single selected input, one take per prepared core, up to 30 seconds, maximum prepared block 4096. Core snapshots/readout only after callback quiescence; no live thread-safe status publication. Queue requires one producer/one consumer, push failure must be handled by controller; stop is not priority. No ThreadSanitizer or allocation instrumentation, latency/load/long-session proof or real-time scheduling guarantee. Capacity exhaustion ends capture; no disk streaming. Invalid entire block rejected; earlier accepted prefix retained. Fault needs notification from adapter even if hardware stops callbacks; recovery needs new prepared instance and explicit resume. Clamping is protective boundary behavior, not limiter. Capture starts at block boundary independent of playback, not sample-aligned to timeline; seek rejected during recording, no punch/loop/comp. No automatic monitoring. Persistence fixture is generated-only, writes caller-specified test path (truncates); not production take writer. Save is off-callback and only after successful handoff, so process/power failure during recording still loses in-memory data; existing Store fsync/rename does not establish full crash durability or atomic multi-blob transaction. Context and status are supplied explicitly, not automatically linked to workspace snapshots. PCM16 derivative can be imported by existing editor but no automatic clip placement, take browser or full provenance resolution yet. General WAV parser/stereo/multichannel/other rates not supported by bridge. Next integrate prepared workspace and typed commands into a native device adapter and explicit take lifecycle (stop/quiesce/save/attach), add UI status and platform CI, then defer physical acceptance until owner resumes it. MP-038/039 remain deferred, MP-006 partial.

## Prepared workspace and take-placement increment

2026-11-25 manual run of hourly development task. New bridge.cpp exposes a small C ABI around the existing Core, used by bridge.py via ctypes to prepare an immutable workspace in process. Resolves actual hashed PCM16 media, clip offsets, placements, effective track gains and existing take provenance before copying into native engine. Supports serialized simulated-block transport commands and generated-input capture, position/take/rejected-command readout, and explicit finalized-take save with pinned creation workspace. No OS audio I/O. placement.py attaches a saved take to an explicitly selected track and sample position, preserving take digest in each clip. Reuse in another session and split/duplicate retain the source identity, original float audio and exact creation workspace; earlier state remains unchanged. The new prepare path checks take dependencies rather than inferring origin from shared PCM16 bytes.

Reproduce on Linux from repository root:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror -fPIC -shared experiments/session-io/bridge.cpp -o session_bridge.so
python experiments/session-io/bridge_checks.py ./session_bridge.so -v
g++ -std=c++17 -O1 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -fPIC -shared experiments/session-io/bridge.cpp -o session_bridge_ubsan.so
python experiments/session-io/bridge_checks.py ./session_bridge_ubsan.so -v
```
Five new unittest integration cases passed optimized (0.067 s) and UBSan (0.057 s), same groups counted once. Actual native library called from Python with generated fixtures and real temporary Store files. Tested pinned playback versus later mixer edits, play/pause/seek/end padding, record/finalize/save/attach/replay with exact original float bytes and PCM16 derivative, interrupted take reuse/split/duplicate, queue overflow/full capture/closed-handle behavior, invalid placement and missing take rejection. Local and committed blob hashes match: bridge.cpp 70064d04062c4f14a45e9d9bbef35cccd6e0820f, bridge.py 04d51fd6e48b298f94e5bdd3c94b7d18b4d27059, placement.py 5e5c10527b1928b0b623995024a5d10e8e9720e2, bridge_checks.py 9aae752ce52554b5034d2da527150c95c1b7ad37. All six local dependency hashes verified against branch: core.hpp e17c7ca82be9d91fe197ca636f11e4e35428de8e, engine.hpp e5e2cadc5baa401061a178c8fad8faebc7320020, capture_store.py fea378db5963a61a9adca9df83418d3103d5a240, workspace.py a2cfe3446b5c566f6fd0ca1d142aa4bf0055c122, arrangement.py e9a7e54bf6133c0877ed92355ed8bfd56259a89d, slice.py 991b2a55dea2d009581c450ae878d93e49cc4f4a.

Limits: provisional ABI and serialized harness only; ctypes allocates and copies each simulated block, is not the future real-time callback. Raw pointer contract requires valid C ABI buffers and lifetime; no concurrent status/destroy safety. One take per Core, explicit close, caller must save before destroying; no recording crash recovery, priority stop, actual device integration, UI transport binding, sample-aligned placement or automatic attach. Track position selected explicitly by caller, no timeline recording timestamp. Existing editor/export still understands PCM16 clip fields but does not independently resolve the added take reference. New prepare/origin path rejects missing take dependencies; no global recursive history validation. In-memory caps and 48 kHz mono sources retained, no new Windows/macOS builds or hardware tests. Next priority: native callback-owned status/priority stop plus GUI control and native platform build; keep generated-only tests until owner resumes hardware. MP-038/039 remain deferred.

## Priority transport and concurrent status increment

2026-11-25. A new Controlled wrapper owns the existing Core and receives one command producer's requests. Stop bypasses its 32-entry queue, rejects further ordinary requests until acknowledged, and discards waiting commands before applying Stop at the next observed block boundary. Published status includes position, playing, take state, captured frames, fault, rejected and discarded command counts. Generation-checked sequentially consistent atomics allow a reader to obtain a coherent snapshot or retry later. The stop-pending flag is a separate handshake, not part of that coherent snapshot. A post-quiescence disconnect method marks interrupted takes even when the device will issue no more callbacks. Disconnect/fault takes precedence over normal Stop if both are present. The C ABI bridge now uses Controlled and exposes status, stop acknowledgement and post-quiescence notification. No physical devices opened.

From repository root on Linux:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pthread experiments/session-io/control_checks.cpp -o control-check
./control-check
g++ -std=c++17 -O1 -Wall -Wextra -Werror -pthread -fsanitize=undefined -fno-sanitize-recover=all experiments/session-io/control_checks.cpp -o control-ubsan
./control-ubsan
```
Both builds passed five new native groups: stop with full queue while recording, explicit resume, disconnect after quiescence, fault precedence, concurrent coherent status during 12,000 generated blocks. Rebuilt the existing shared-library bridge with optimized and UBSan commands from the preceding section: all seven bridge tests passed (0.074 s and 0.072 s), including five existing regressions and two new tests for priority stop/status and quiesced disconnect. Seven new groups/cases total, not twelve new; sanitizer reruns are not extra tests. Exact tested blobs verified: core.hpp 8618474f84fd3275a82ae2de97e1477b686bab53; control.hpp 84c9bdc43f715d7ca306ffd37dc67809d5ec4cf5; control_checks.cpp 6e5cf665d212b78e7f7781ab87e25596cb6be81d; bridge.cpp 96ea253913ee251d754ab812d57abdb9e1668774; bridge.py c5e14fe41d7f513b05a9a76de57b4b407b1fc0da; bridge_checks.py 568f1a2e45ffc02f19ea56fc01e965e7839c658e. Local prior dependency hashes matched branch at start.

Limits: single producer and single processing owner required; lifecycle/copy/destroy still require quiescence. Stop request during a block takes effect at a subsequent observed boundary, not instant hardware silence. If no callback follows, device owner must first quiesce then notify disconnect. Acknowledgement coalesces repeated stop requests; no per-command sequence acknowledgements. Older legacy getters individually read published snapshots; prefer mp_read_status for consistent fields. Snapshot read may report busy after 16 retries; UI should retain previous status and retry. Lock-free atomic support enforced at compile time, verified only on local Linux architecture. No ThreadSanitizer, deadline/load/allocation instrumentation, native device adapter, actual GUI transport, streaming capture, new platform build or hardware verification. The old Core direct interface remains single-owner. No final ABI or stack decision. Existing bridge still processes generated arrays with allocations off the prospective real-time path; raw pointer and output buffer preconditions unchanged. Next connect an explicitly controlled native adapter and GUI to the new command/status contract, add platform builds. MP-038/039 remain deferred.

## Disk-backed recording and recovery

Build the [optional JUCE bridge](../arrangement-ui/README.md#native-output-adapter).
Use the [device diagnostic](../device-diagnostic/README.md) to find a named duplex device.
Open or create a workspace in the editor and copy its snapshot ID. From the repository root:

```sh
python experiments/session-io/recording.py --store ./local-session-store record --workspace SNAPSHOT --library /path/to/session_bridge --api "API name" --device "Device name" --seconds 10
python experiments/session-io/recording.py --store ./local-session-store tracks SNAPSHOT
python experiments/session-io/recording.py --store ./local-session-store place SNAPSHOT TAKE TRACK 0
```

Open the workspace ID printed by `place` in the arrangement editor. The recorder selects the first input and the first stereo output pair on the same named device at 48 kHz. There is no software input monitoring. The command records for the requested duration of 1–30 seconds. Ctrl+C ends the take early. For process failure, use the journal ID printed at recording start once the original recorder has exited:

```sh
python experiments/session-io/recording.py --store ./local-session-store recover JOURNAL
```

The published prefix of the preallocated native buffer is appended in checksummed blocks and synced from the recorder thread outside the callback. Recovery preserves complete blocks, ignores a truncated final block, rejects checksum corruption, and preserves the pinned creation workspace. The float WAV is immutable, with a separate PCM16 derivative used by the timeline. Recovery is repeatable for an unchanged journal. Placement is explicit in frames, and each placement creates a new workspace. Journals remain on disk. Frames still in memory when the process exits can be lost, and power-loss durability has not been tested. The experiment retains the current 30-second native buffer and 48 kHz mono capture limits. The command-line recording path is ready for hardware verification after platform compilation. Physical input, latency and sustained capture are still unverified.
