# Phrase document and file reopen experiment

2026-11-25. MP-004/008/023/024/039. Previous interrupted cycle recovered from GitHub head 36dfe7e72e14076b1881c0371711270de7630335; all 13 existing musical-events checks rerun against local files whose Git hashes match the committed blobs. No duplicate work.

Candidate bounded text exchange record MPPHRASE version 1. Stores separate phrase and revision IDs, parent token, optional instrument/kit revision token, session context, explicit phrase length in ticks, fixed BPM, edited notes, original accepted raw events, and stop-closure flag. Preserves trailing silence, allows independent revisions and instrument references, validates raw events independently from edited notes, rejects malformed/oversized/unsupported records. A generated keyboard performance is quantized, serialized and reopened; the existing sampler renders identical float samples before and after serialization using the same supplied sample fixture. Tests write a real temporary file and reopen it in a separate process.

## Reproduce

```
cmake -S experiments/phrase-document -B phrase-build -DCMAKE_BUILD_TYPE=Release
cmake --build phrase-build --config Release
ctest --test-dir phrase-build -C Release --output-on-failure
```

Eight new check groups passed locally in optimized C++17 and separate UBSan builds (seven in-process checks plus separate-process reopen; count once). Release CTest 3/3 passed, including fixture setup/write and separate-process read. Tested blobs match committed document.hpp d356a0f5046a84aca0311ac6f94707ccb556198f, checks.cpp de41c9a030c99cc6f2fd9b0f196f86ab248be4d1, CMakeLists.txt 34610f641a5d6cead305969d0787b867cd02d5f8.

Checks: deterministic round trip, raw/edited timing and span, independent fork and kit binding, render equivalence, invalid document handling, identity/range checks, raw validation/stop closure, actual separate-process reopen.

## Limits

Not a production file format, full MIDI interchange, asset catalog or durable transaction system. IDs, parent and kit references are symbolic; dependency resolution/hash integrity, missing kit fallback, stable generated IDs, branch-head transactions, atomic saves, crash recovery and integration with earlier content-addressed storage remain open. Test writer overwrites only its explicitly specified fixture path; not a user-facing save command. Source sample supplied separately, not loaded from kit token. Fixed tempo; no recorded controller events, actual OS MIDI timestamps, real-time playback, GUI or device tests. Raw held-note closure uses document span; future model must retain the original capture-stop timestamp separately from editable pattern length. No production stack or schema selected. Physical testing remains deferred.
