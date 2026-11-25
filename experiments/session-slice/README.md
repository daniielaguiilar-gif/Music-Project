# Offline session slice experiment

2026-11-25. MP-004, MP-007, MP-008, MP-009, MP-031: preliminary evidence only. Python standard library is an exploratory test harness, not the production stack.

Run from repository root: `python experiments/session-slice/checks.py -v`.

The code writes real generated mono PCM16 WAV bytes to a temporary local media store, keyed by SHA-256, and saves immutable JSON snapshots by digest. It renders sample-frame ranges with timeline placement, trim and gain, opens an independent raw-audio sampler referencing a pinned clip selection and origin snapshot, and demonstrates a fork into a project from a projectless session. Sampler gain is independent; the source range is raw, not a post-clip-gain render. Missing or corrupted media is rejected. Temporary files are written, flushed, fsynced and renamed; this is not a proof of crash durability.

Eight unittest cases passed in the Linux development container (0.050 s). Git blob IDs of locally tested source and checks match the fetched committed blobs: slice.py 991b2a55dea2d009581c450ae878d93e49cc4f4a; checks.py 0c1851edbcd4703d29f074df59fca22a41d7d508. Tests cover exact offline sample values and seek window, original bytes/deduplication, reopen with a new Store in the same process, independent sampler settings, fork isolation, missing and corrupt media detection, invalid render range and incompatible sampler type.

Limitations: no real-time playback or recording, no transport state machine, no pitch-triggered/polyphonic sampler, no GUI, hardware or OS-specific tests, no separate-process restart or interrupted-write tests, no concurrent writer/locking tests, no directory fsync, no complete schema validation or asset identity integration, no revision catalog or branch-head transaction, no backup or sync, no actual command registry bridge. Store.save validates referenced WAV bytes but not all clip parameters; invalid ranges are rejected during render. Only mono PCM16, matching sample rates, short in-memory fixtures; output clips to PCM16 range. No user media. Missing dependencies are rejected rather than restored with fallback. Full MP-006 acceptance remains open.
