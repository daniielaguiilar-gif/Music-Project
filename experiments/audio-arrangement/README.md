# Audio-only arrangement integration

2026-11-25. MP-004/006/007/008/031. Owner deferred computer-keyboard MIDI integration as well as physical hardware testing. Existing experiments preserved; this increment has no musical input or device integration. The previous interrupted response's integrated session commits and five recorded checks were recovered at head f06c02353ea6d449ae996af1bca340fd451b2621.

Audio-only session API uses the existing Python SHA-256 Store, original WAV bytes, immutable parent-linked snapshots and distinct clip placement IDs. Supports import of several sources, move, independent left/right gain, non-destructive trim, split, duplicate, remove, reopen older states and native C++ offline stereo rendering. Split and duplication share original media bytes. Export reports saturated channel sample count and refuses to overwrite an existing destination.

From repository root:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/audio-arrangement/worker.cpp -o arrangement-worker
python experiments/audio-arrangement/checks.py ./arrangement-worker -v
```
Eight unittest cases passed locally (1.178 s), and the same eight passed with the worker compiled with -O1 -fsanitize=undefined -fno-sanitize-recover=all (1.359 s). Exact tested hashes: worker.cpp 46e851f582f275ee47e2d9e26ac32fbc1ab772e0; arrangement.py e9a7e54bf6133c0877ed92355ed8bfd56259a89d; checks.py ead1b103b439aae966150a2a6a80009d9944a8cc. Dependencies engine.hpp e5e2cadc5baa401061a178c8fad8faebc7320020 and slice.py 991b2a55dea2d009581c450ae878d93e49cc4f4a match earlier commits. Tested overlap and stereo gains, split output equivalence, trim/move/duplicate, removal and historical restore, separate-process reopen, invalid edit rejection, clipping count/export protection, corrupt media rejection. Tests use generated short WAV files and real native render subprocesses.

Limits: experimental API, not end-user UI. Mono PCM16 48 kHz sources, 30-second timeline, at most 16 source digests and 64 placements, stereo PCM16 export. Internal text manifest is a temporary offline bridge; not suitable for real-time audio. No stereo source import, track/bus IDs, waveform view, full schema validation or dependency closure, persistent branch heads, crash-safe atomic export, streaming, sample-rate conversion, live transport, recording, driver validation or musical keyboard integration. No new Windows/macOS compilation. Parent history not recursively validated; inherited Store durability limits remain. Invalid imports may leave unreferenced media. No production format or framework selection. Next prioritize a usable audio-only arrangement interface, waveform display, track structure and explicit capture path.
